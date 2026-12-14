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

    def test_model_reviews_remaining_artifacts_without_repeating_selected_files(self):
        self.context["eligible_artifacts"]["backup_credentials"] = "credential_discovery"
        self.client.chat.side_effect = [
            model_reply(action="update_artifact", artifact_name="db_config", reason="Database read."),
            model_reply(action="update_artifact", artifact_name="cloud_keys", reason="Cloud read."),
            model_reply(action="update_artifact", artifact_name="backup_credentials", reason="Backup read."),
        ]
        trace = choose_honeypot_response(self.client, "test", self.context, self.tools)
        self.assertEqual(trace["proposal"]["additional_artifacts"], ["cloud_keys", "backup_credentials"])
        self.assertEqual(len(trace["artifact_followups"]), 2)
        self.assertEqual(self.client.chat.call_count, 3)
        third_context = json.loads(self.client.chat.call_args.kwargs["messages"][-1]["content"])
        self.assertEqual(list(third_context["eligible_artifacts"]), ["backup_credentials"])
        self.auth.assert_not_called()
        self.decoy.assert_not_called()

    def test_model_can_decline_remaining_artifacts(self):
        self.client.chat.side_effect = [
            model_reply(action="update_artifact", artifact_name="db_config", reason="Database evidence."),
            model_reply(action="observe_only", reason="No additional update justified."),
        ]
        trace = choose_honeypot_response(self.client, "test", self.context, self.tools)
        self.assertEqual(trace["proposal"]["additional_artifacts"], [])
        self.assertEqual(trace["artifact_followups"][0]["proposal"]["action"], "observe_only")

    def test_invalid_followup_preserves_prior_valid_selection(self):
        self.client.chat.side_effect = [
            model_reply(action="update_artifact", artifact_name="db_config", reason="Database evidence."),
            model_reply(action="update_artifact", artifact_name="db_config", reason="Duplicate."),
        ]
        trace = choose_honeypot_response(self.client, "test", self.context, self.tools)
        self.assertEqual(trace["proposal"]["artifact_name"], "db_config")
        self.assertEqual(trace["proposal"]["additional_artifacts"], [])
        self.assertEqual(trace["artifact_followups"][0]["error"], "ValueError")

    def test_model_can_observe_without_invoking_tools(self):
        self.client.chat.return_value = model_reply(action="observe_only", reason="Observe session.")
        trace = choose_honeypot_response(self.client, "test", self.context, self.tools)
        self.assertEqual(trace["proposal"]["action"], "observe_only")
        self.auth.assert_not_called()
        self.decoy.assert_not_called()

    def test_invalid_final_proposal_is_retried_with_the_same_evidence(self):
        self.context.update(monitoring_active=True, monitoring_level="enhanced",
                            eligible_artifacts={"db_config": "database_discovery"})
        self.auth.return_value = {"bruteforce_detected": True, "failed_ssh_attempts": 605}
        self.client.chat.side_effect = [
            model_reply(action="read_evidence", tool="check_bruteforce", reason="Check authentication."),
            model_reply(action="increase_monitoring", reason="Already enhanced."),
            model_reply(action="update_artifact", artifact_name="db_config", reason="Matching evidence."),
        ]
        trace = choose_honeypot_response(self.client, "test", self.context, self.tools)
        self.assertTrue(trace["final_retry"])
        self.auth.assert_called_once_with()
        self.decoy.assert_not_called()
        self.assertEqual(trace["proposal"]["artifact_name"], "db_config")
        self.assertNotIn("error", trace)
        messages = self.client.chat.call_args.kwargs["messages"]
        self.assertIn("previous final response failed validation", messages[0]["content"])
        self.assertEqual(json.loads(messages[1]["content"])["additional_evidence"]["facts"], self.auth.return_value)

    def test_repeated_invalid_final_proposal_stays_blocked(self):
        invalid = model_reply(action="update_artifact", artifact_name="backup_credentials", reason="Not eligible.")
        self.client.chat.side_effect = [
            model_reply(action="read_evidence", tool="check_bruteforce", reason="Check authentication."),
            invalid,
            invalid,
        ]
        trace = choose_honeypot_response(self.client, "test", self.context, self.tools)
        self.assertTrue(trace["final_retry"])
        self.assertEqual(trace["tool_calls"][0]["status"], "completed")
        self.assertIsNone(trace["proposal"])
        self.assertEqual(trace["error"], "ValueError")
        self.assertEqual(self.client.chat.call_count, 3)
        self.auth.assert_called_once_with()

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
