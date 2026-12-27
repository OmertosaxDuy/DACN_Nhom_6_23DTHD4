"""Offline regression checks: no API, SSH or model service calls."""
import json
import unittest
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import patch

from agent.analysis_agent import AnalysisAgent
from agent import campaign_performance as perf


def observation(command="stat /opt", sid="campaign-a", score=1):
    return {"sessions": {"latest_root_session_id": sid},
            "derived_facts": {"recent_attacker_commands": [command],
                              "test_score": score}}


class CacheTests(unittest.TestCase):
    def setUp(self):
        perf.clear_analysis_cache()
        self.client = object()
        self.calls = []

    def analyzer(self, client=None, model="test-model"):
        analyzer = AnalysisAgent(llm_client=self.client if client is None else client,
                                 model=model)

        def chat(**kwargs):
            prompt = kwargs["messages"][0]["content"]
            commands, _ = json.JSONDecoder().raw_decode(
                prompt.rsplit("Observed commands:\n", 1)[1].lstrip())
            self.assertEqual(len(commands), 1)
            command = commands[0]
            self.assertEqual(kwargs["format"]["properties"]["command_analysis"]["items"]
                             ["properties"]["command"]["enum"], commands)
            self.calls.append(command)
            behaviors = ["credential_discovery"] if "shadow" in command else ["system_discovery"]
            return {"message": {"content": json.dumps({"command_analysis": [{
                "command": command, "behaviors": behaviors,
                "suspicious": "shadow" in command, "confidence": 1.0,
                "reason": "Offline fixture classification."}]})}}

        analyzer._chat_with_budget = chat
        return analyzer

    def test_cache_survives_new_analyzer_instances(self):
        first = self.analyzer().analyze(observation())
        second = self.analyzer().analyze(observation())
        self.assertEqual(len(self.calls), 1)
        self.assertTrue(second["command_analysis"][0].pop("cache_hit", False))
        self.assertEqual(first, second)

    def test_new_commands_only(self):
        self.analyzer().analyze(observation())
        obs = observation()
        obs["derived_facts"]["recent_attacker_commands"].append("stat /var")
        self.analyzer().analyze(obs)
        self.assertEqual(self.calls, ["stat /opt", "stat /var"])

    def test_repeated_occurrences_keep_order_and_counts(self):
        obs = observation("cat /etc/shadow")
        obs["derived_facts"]["recent_attacker_commands"] *= 2
        result = self.analyzer().analyze(obs)
        self.assertEqual(len(self.calls), 1)
        self.assertEqual(len(result["command_analysis"]), 2)
        self.assertEqual(result["facts"]["suspicious_command_count"], 2)
        self.assertEqual([x["command"] for x in result["command_analysis"]],
                         ["cat /etc/shadow"] * 2)

    def test_current_facts_not_cached(self):
        self.analyzer().analyze(observation(score=1))
        result = self.analyzer().analyze(observation(score=99))
        self.assertEqual(result["facts"]["test_score"], 99)
        self.assertEqual(len(self.calls), 1)

    def test_session_model_and_client_partition(self):
        self.analyzer().analyze(observation())
        self.analyzer().analyze(observation(sid="campaign-b"))
        self.analyzer(model="other").analyze(observation())
        self.analyzer(client=object()).analyze(observation())
        self.assertEqual(len(self.calls), 4)

    def test_mutating_output_does_not_poison_cache(self):
        result = self.analyzer().analyze(observation())
        result["command_analysis"][0]["behaviors"].append("cloud_discovery")
        cached = self.analyzer().analyze(observation())
        self.assertEqual(cached["command_analysis"][0]["behaviors"], ["system_discovery"])

    def test_exceptions_not_cached(self):
        analyzer = self.analyzer()
        with patch.object(analyzer, "_chat_with_budget", side_effect=RuntimeError("test")):
            with self.assertRaises(RuntimeError):
                analyzer.analyze(observation())
        analyzer.analyze(observation())
        self.assertEqual(len(self.calls), 1)

    def test_bounded_lru(self):
        with patch.object(perf, "MAX_CACHE_ENTRIES", 2):
            for command in ("stat /opt", "stat /var", "stat /home", "stat /opt"):
                self.analyzer().analyze(observation(command))
        self.assertEqual(len(self.calls), 4)

    def test_multi_argument_literal_marker_skips_model(self):
        result = self.analyzer().analyze(observation("echo DACN_RUN_ID=DACN_ABCDEF123456 STEP=3"))
        self.assertFalse(self.calls)
        self.assertFalse(result["command_analysis"][0]["suspicious"])

    def test_compound_echo_and_expansion_do_not_use_literal_rule(self):
        compound = self.analyzer().analyze(observation("echo marker; cat /etc/shadow"))
        self.assertEqual([row["command"] for row in compound["command_analysis"]],
                         ["echo marker", "cat /etc/shadow"])
        self.assertEqual(compound["command_analysis"][0]["classification_source"], "literal_echo_rule")
        self.assertTrue(compound["command_analysis"][1]["suspicious"])
        for command in ("echo $(id)", "echo marker > /tmp/a"):
            result = self.analyzer().analyze(observation(command))
            self.assertEqual(result["command_analysis"][0]["command"], command)
            self.assertEqual(result["command_analysis"][0]["classification_source"], "llm")
        self.assertEqual(self.calls, ["cat /etc/shadow", "echo $(id)", "echo marker > /tmp/a"])

    def test_inventory_rules_bypass_llm_and_preserve_current_facts(self):
        for command, behavior in (("uname -a", "system_discovery"),
                                  ("ps aux", "system_discovery"), ("id", "account_discovery")):
            result = self.analyzer().analyze(observation(command, score=99))
            self.assertEqual(result["facts"]["test_score"], 99)
            self.assertEqual(result["command_analysis"][0]["classification_source"], "inventory_rule")
            self.assertEqual(result["facts"]["detected_behaviors"], [behavior])
        self.assertEqual(self.calls, [])

    def test_known_decoy_read_still_uses_rule(self):
        result = self.analyzer().analyze(observation("cat /root/db_config.txt"))
        self.assertFalse(self.calls)
        self.assertEqual(result["facts"]["detected_behaviors"], ["database_discovery"])


def initial_result():
    return {"decision": {"recommended_action": "update_artifact",
                         "action_params": {"artifact_name": "cloud_keys"}},
            "action_result": {"status": "executed"},
            "observation": observation(), "analysis": {"snapshot": "original"}}


class DrainTests(unittest.TestCase):
    def setUp(self):
        self.remaining = ["db_config", "backup_credentials"]
        self.writes = []
        self.refreshes = []
        self.valid = True
        self.status = "executed"

        def prepare(obs, analysis, sid):
            self.assertEqual(analysis, {"snapshot": "original"})
            self.assertEqual(sid, "campaign-a")
            self.refreshes.append(sid)
            obs["pending_adaptation_behavior"] = self.remaining[0] if self.remaining else None
            obs["evidence_fingerprint"] = "test-fingerprint"

        def execute(**kwargs):
            self.assertEqual(kwargs["session_id"], "campaign-a")
            artifact = kwargs["decision"]["action_params"]["artifact_name"]
            self.writes.append(artifact)
            if self.status == "executed":
                self.remaining.remove(artifact)
            return {"status": self.status}

        class Decider:
            def decide(self, analysis, observation):
                return {"recommended_action": "update_artifact", "action_params": {
                    "artifact_name": observation["pending_adaptation_behavior"]}}

        self.agent = SimpleNamespace(EXECUTE_ACTIONS=True,
            prepare_artifact_adaptation=prepare, DecisionAgent=Decider,
            validate_decision=lambda decision, obs: (self.valid, "test validation"),
            execute_decision=execute)

    def drain(self, result=None):
        return perf.drain_pending_artifacts(self.agent, result or initial_result(),
                                            "192.168.255.130", "campaign-a")

    def test_drain_other_two_from_snapshot(self):
        original = initial_result()
        saved = deepcopy(original)
        result = self.drain(original)
        self.assertEqual(self.writes, ["db_config", "backup_credentials"])
        self.assertEqual(len(self.refreshes), 2)
        self.assertEqual(original, saved)
        self.assertEqual(result["decision"]["action_params"]["artifact_name"], "backup_credentials")

    def test_dry_run_does_not_write(self):
        self.agent.EXECUTE_ACTIONS = False
        self.drain()
        self.assertFalse(self.writes)

    def test_failed_initial_action_does_not_drain(self):
        result = initial_result()
        result["action_result"]["status"] = "error"
        self.drain(result)
        self.assertFalse(self.refreshes)

    def test_wrong_session_blocked(self):
        result = initial_result()
        result["observation"]["sessions"]["latest_root_session_id"] = "wrong"
        with self.assertRaises(ValueError):
            self.drain(result)
        self.assertFalse(self.writes)

    def test_invalid_decision_blocked(self):
        self.valid = False
        with self.assertRaises(ValueError):
            self.drain()
        self.assertFalse(self.writes)

    def test_stale_history_cannot_repeat_completed_artifact(self):
        self.remaining = ["cloud_keys"]
        with self.assertRaises(ValueError):
            self.drain()
        self.assertFalse(self.writes)

    def test_failed_pending_write_stops_following_write(self):
        self.status = "error"
        with self.assertRaises(RuntimeError):
            self.drain()
        self.assertEqual(self.writes, ["db_config"])

    def test_no_pending_does_not_write(self):
        self.remaining = []
        self.drain()
        self.assertFalse(self.writes)


if __name__ == "__main__":
    unittest.main()
