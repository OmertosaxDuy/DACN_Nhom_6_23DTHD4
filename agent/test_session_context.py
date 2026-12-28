"""Offline regression tests for actual primary SLM classification."""
import json
import unittest
from agent.analysis_agent import AnalysisAgent
from dashboard.telemetry import summarize


class ContextModel:
    def __init__(self, invalid=False):
        self.invalid = invalid
        self.calls = []

    def chat(self, **kwargs):
        self.calls.append(kwargs)
        prompt = kwargs["messages"][0]["content"]
        commands, _ = json.JSONDecoder().raw_decode(
            prompt.rsplit("Observed commands:\n", 1)[1].lstrip())
        rows = [{
            "command": command,
            "behaviors": ["credential_discovery" if self.invalid else "system_discovery"],
            "suspicious": self.invalid, "confidence": .85,
            "reason": "Nhận định từ chuỗi hoạt động quan sát."
        } for command in commands]
        return {"done_reason": "stop", "message": {"content": json.dumps({"command_analysis": rows})}}


def observation(commands):
    return {"sessions": {"latest_root_session_id": "session-test"},
            "derived_facts": {"recent_attacker_commands": commands}}


class ContextTests(unittest.TestCase):
    def test_model_classifies_inventory_and_preserves_guarded_reads(self):
        client = ContextModel()
        result = AnalysisAgent(client).analyze(observation(
            ["whoami", "pwd", "ls", "cat /root/db_config.txt", "uname -a"]))
        self.assertEqual(result["context_coverage"]["reviewed"], 4)
        self.assertEqual(result["context_coverage"]["ratio"], .8)
        self.assertEqual(len(client.calls), 1)
        self.assertFalse(client.calls[0]["think"])
        self.assertIn("Adjacent session telemetry", client.calls[0]["messages"][0]["content"])
        self.assertEqual(result["command_analysis"][0]["behaviors"], ["system_discovery"])
        self.assertEqual(result["command_analysis"][3]["behaviors"], ["database_discovery"])
        self.assertTrue(result["command_analysis"][3]["suspicious"])
        cycle = summarize({"analysis": result}, "192.0.2.1")
        self.assertEqual(cycle["source_counts"]["rule"], 1)
        self.assertEqual(cycle["source_counts"]["llm"], 4)

    def test_rejected_model_result_stays_rule(self):
        result = AnalysisAgent(ContextModel(invalid=True)).analyze(
            observation(["whoami", "ls"]))
        self.assertEqual(result["context_coverage"]["reviewed"], 0)
        self.assertEqual(result["facts"]["detected_behaviors"], ["account_discovery", "file_discovery"])

    def test_new_sequence_is_classified_again(self):
        client = ContextModel()
        analyzer = AnalysisAgent(client)
        analyzer.analyze(observation(["whoami", "pwd"]))
        analyzer.analyze(observation(["whoami", "ls"]))
        self.assertEqual(len(client.calls), 2)
        self.assertIn('"ls"', client.calls[1]["messages"][0]["content"])

    def test_single_inventory_command_keeps_rule(self):
        client = ContextModel()
        result = AnalysisAgent(client).analyze(observation(["whoami"]))
        self.assertEqual(result["context_coverage"]["ratio"], 0)
        self.assertEqual(client.calls, [])

    def test_model_failure_preserves_deterministic_analysis(self):
        class Offline:
            def chat(self, **kwargs):
                raise RuntimeError("offline")
        result = AnalysisAgent(Offline()).analyze(observation(["whoami", "ls"]))
        self.assertEqual(result["context_coverage"]["reviewed"], 0)
        self.assertEqual(result["facts"]["detected_behaviors"], ["account_discovery", "file_discovery"])
