"""Offline tests of contextual coverage and preservation of factual labels."""
import json
import unittest
from copy import deepcopy

from agent.analysis_agent import AnalysisAgent
from agent.session_context import assess_session_context
from dashboard.telemetry import summarize


class ContextModel:
    def __init__(self, invalid=False):
        self.invalid = invalid
        self.calls = []

    def chat(self, **kwargs):
        self.calls.append(kwargs)
        payload = json.loads(kwargs["messages"][1]["content"])
        indices = [row["index"] for row in payload["ordered_telemetry"]]
        rows = [{"index": i, "intent": "environment_discovery", "confidence": .8,
                 "reason": "Các lệnh liên tiếp cho thấy hoạt động tìm hiểu môi trường.",
                 "evidence_indices": [i, 999 if self.invalid else next(j for j in indices if j != i)]}
                for i in payload["target_indices"]]
        return {"done_reason": "stop", "message": {"content": json.dumps({"assessments": rows})}}


def observation(commands):
    return {"sessions": {"latest_root_session_id": "session-test"},
            "derived_facts": {"recent_attacker_commands": commands}}


class ContextTests(unittest.TestCase):
    def test_rule_rows_receive_fresh_context_without_changing_evidence(self):
        client = ContextModel()
        result = AnalysisAgent(client).analyze(observation(["whoami", "pwd", "ls", "cat /root/db_config.txt", "uname -a"]))
        self.assertEqual(result["context_coverage"]["reviewed"], 5)
        self.assertGreaterEqual(result["context_coverage"]["ratio"], .4)
        self.assertEqual(len(client.calls), 1)
        self.assertFalse(client.calls[0]["think"])
        self.assertEqual(result["command_analysis"][3]["behaviors"], ["database_discovery"])
        self.assertTrue(result["command_analysis"][3]["suspicious"])
        self.assertEqual(result["facts"]["suspicious_command_count"], 1)
        self.assertTrue(all("context_analysis" in row for row in result["command_analysis"]))
        cycle = summarize({"analysis": result}, "192.0.2.1")
        self.assertEqual(cycle["source_counts"]["rule"], 5)
        self.assertEqual(cycle["context_coverage"]["reviewed"], 5)
        self.assertIn("context_analysis", cycle["commands"][0])

    def test_invalid_evidence_cannot_raise_coverage_or_change_policy_facts(self):
        result = AnalysisAgent(ContextModel(invalid=True)).analyze(observation(["whoami", "cat /root/db_config.txt"]))
        self.assertEqual(result["context_coverage"]["reviewed"], 0)
        self.assertTrue(result["command_analysis"][1]["suspicious"])
        self.assertNotIn("context_analysis", result["command_analysis"][0])

    def test_context_is_not_cached_across_sequence_changes(self):
        client = ContextModel()
        analyzer = AnalysisAgent(client)
        analyzer.analyze(observation(["whoami", "pwd"]))
        analyzer.analyze(observation(["whoami", "ls"]))
        self.assertEqual(len(client.calls), 2)
        self.assertIn('"ls"', client.calls[1]["messages"][1]["content"])

    def test_single_command_does_not_claim_context(self):
        client = ContextModel()
        result = AnalysisAgent(client).analyze(observation(["whoami"]))
        self.assertEqual(result["context_coverage"]["ratio"], 0)
        self.assertEqual(client.calls, [])

    def test_windows_preserve_occurrences_and_order(self):
        client = ContextModel()
        rows = [{"command": "pwd", "behaviors": ["system_discovery"]} for _ in range(20)]
        saved = deepcopy(rows)
        result = assess_session_context(client, "qwen3:1.7b", rows)
        self.assertEqual(set(result), set(range(1, 21)))
        self.assertEqual(len(client.calls), 3)
        self.assertEqual(rows, saved)

    def test_model_failure_preserves_deterministic_analysis(self):
        class Offline:
            def chat(self, **kwargs):
                raise RuntimeError("offline")
        result = AnalysisAgent(Offline()).analyze(observation(["whoami", "ls"]))
        self.assertEqual(result["context_coverage"]["reviewed"], 0)
        self.assertEqual(result["facts"]["detected_behaviors"], ["account_discovery", "file_discovery"])
