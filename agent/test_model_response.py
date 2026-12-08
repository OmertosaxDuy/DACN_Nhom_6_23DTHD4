"""Offline regression checks for model-directed defensive actions."""

import json
import unittest
from unittest.mock import Mock

from agent.model_response import choose_honeypot_response


def model_reply(**fields):
    return {"message": {"content": json.dumps(fields)}}


class ModelResponseTests(unittest.TestCase):
    def setUp(self):
        self.client = Mock()
        self.auth = Mock(return_value={"bruteforce_detected": False})
        self.decoy = Mock(return_value={"nmap_http_probe_detected": False})
        self.tools = {"check_bruteforce": self.auth, "get_decoy_activity": self.decoy}
        self.context = {
            "eligible_artifacts": {
                "db_config": "database_discovery",
                "cloud_keys": "cloud_discovery",
            },
        }

    def test_model_selects_tool_then_specific_artifacts(self):
        self.client.chat.side_effect = [
            model_reply(action="read_evidence", tool="get_decoy_activity", reason="Check related telemetry."),
            model_reply(action="update_artifact", artifact_name="cloud_keys",
                        additional_artifacts=["db_config"], reason="Matching evidence."),
        ]
        trace = choose_honeypot_response(self.client, "test", self.context, self.tools)
        self.auth.assert_not_called()
        self.decoy.assert_called_once_with()
        self.assertEqual(trace["tool_calls"][0]["status"], "completed")
        self.assertEqual(trace["proposal"]["artifact_name"], "cloud_keys")
        self.assertEqual(trace["proposal"]["additional_artifacts"], ["db_config"])
        second_prompt = self.client.chat.call_args.kwargs["messages"][-1]["content"]
        self.assertEqual(json.loads(second_prompt)["additional_evidence"]["tool"], "get_decoy_activity")

    def test_model_can_observe_without_invoking_tools(self):
        self.client.chat.return_value = model_reply(action="observe_only", reason="Observe session.")
        trace = choose_honeypot_response(self.client, "test", self.context, self.tools)
        self.assertEqual(trace["proposal"]["action"], "observe_only")
        self.auth.assert_not_called()
        self.decoy.assert_not_called()

    def test_duplicate_or_unsupported_artifact_blocks_the_proposal(self):
        for additional in (["cloud_keys"], ["backup_credentials"]):
            with self.subTest(additional=additional):
                self.client.chat.return_value = model_reply(
                    action="update_artifact", artifact_name="cloud_keys",
                    additional_artifacts=additional, reason="Test rejection.",
                )
                trace = choose_honeypot_response(self.client, "test", self.context, self.tools)
                self.assertIsNone(trace["proposal"])
                self.assertEqual(trace["error"], "ValueError")


if __name__ == "__main__":
    unittest.main()
