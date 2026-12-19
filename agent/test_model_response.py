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
        self.context = {
            "eligible_artifacts": {
                "db_config": "database_discovery",
                "cloud_keys": "cloud_discovery",
            },
        }

    def test_model_selects_defensive_api_and_specific_artifacts(self):
        self.client.chat.return_value = model_reply(
            action="update_artifact", artifact_name="cloud_keys",
            additional_artifacts=["db_config"], reason="Phát hiện bằng chứng đọc tệp.")
        trace = choose_honeypot_response(self.client, "test", self.context)
        self.assertEqual(trace["selected_api"],
                         {"method": "POST", "path": "/deception-actions/update-artifact"})
        self.assertEqual(trace["proposal"]["artifact_name"], "cloud_keys")
        self.assertEqual(trace["proposal"]["additional_artifacts"], ["db_config"])
        self.assertNotIn("tool_calls", trace)
        prompt = self.client.chat.call_args.kwargs["messages"][0]["content"]
        self.assertIn("POST /deception-actions/update-artifact", prompt)

    def test_model_reviews_remaining_artifacts_without_repeating_selected_files(self):
        self.context["eligible_artifacts"]["backup_credentials"] = "credential_discovery"
        self.client.chat.side_effect = [
            model_reply(action="update_artifact", artifact_name="db_config", reason="Database read."),
            model_reply(action="update_artifact", artifact_name="cloud_keys", reason="Cloud read."),
            model_reply(action="update_artifact", artifact_name="backup_credentials", reason="Backup read."),
        ]
        trace = choose_honeypot_response(self.client, "test", self.context)
        self.assertEqual(trace["proposal"]["additional_artifacts"], ["cloud_keys", "backup_credentials"])
        self.assertEqual(len(trace["artifact_followups"]), 2)
        self.assertEqual(self.client.chat.call_count, 3)
        third_context = json.loads(self.client.chat.call_args.kwargs["messages"][-1]["content"])
        self.assertEqual(list(third_context["eligible_artifacts"]), ["backup_credentials"])

    def test_model_can_decline_remaining_artifacts(self):
        self.client.chat.side_effect = [
            model_reply(action="update_artifact", artifact_name="db_config", reason="Database evidence."),
            model_reply(action="observe_only", reason="No additional update justified."),
        ]
        trace = choose_honeypot_response(self.client, "test", self.context)
        self.assertEqual(trace["proposal"]["additional_artifacts"], [])
        self.assertEqual(trace["artifact_followups"][0]["proposal"]["action"], "observe_only")

    def test_invalid_followup_preserves_prior_valid_selection(self):
        self.client.chat.side_effect = [
            model_reply(action="update_artifact", artifact_name="db_config", reason="Database evidence."),
            model_reply(action="update_artifact", artifact_name="db_config", reason="Duplicate."),
        ]
        trace = choose_honeypot_response(self.client, "test", self.context)
        self.assertEqual(trace["proposal"]["artifact_name"], "db_config")
        self.assertEqual(trace["proposal"]["additional_artifacts"], [])
        self.assertEqual(trace["artifact_followups"][0]["error"], "ValueError")

    def test_model_can_observe_without_invoking_tools(self):
        self.client.chat.return_value = model_reply(action="observe_only", reason="Observe session.")
        trace = choose_honeypot_response(self.client, "test", self.context)
        self.assertEqual(trace["proposal"]["action"], "observe_only")
        self.assertIsNone(trace["selected_api"])

    def test_model_can_select_monitoring_api_from_normal_state(self):
        self.context = {"monitoring_active": False, "monitoring_level": "normal",
                        "bruteforce_detected": True, "eligible_artifacts": {}}
        self.client.chat.return_value = model_reply(action="increase_monitoring", reason="Phát hiện brute-force.")
        trace = choose_honeypot_response(self.client, "test", self.context)
        self.assertEqual(trace["selected_api"],
                         {"method": "POST", "path": "/monitoring/increase"})
        self.assertEqual(trace["proposal"]["action"], "increase_monitoring")

    def test_monitoring_already_enhanced_is_not_eligible(self):
        self.context.update(monitoring_active=True, monitoring_level="enhanced",
                            bruteforce_detected=True)
        self.client.chat.return_value = model_reply(action="increase_monitoring", reason="Already enhanced.")
        trace = choose_honeypot_response(self.client, "test", self.context)
        self.assertIsNone(trace["proposal"])
        self.assertIsNone(trace["selected_api"])
        self.assertEqual(trace["error"], "ValueError")

    def test_legacy_read_evidence_is_rejected(self):
        self.client.chat.return_value = model_reply(
            action="read_evidence", tool="check_bruteforce", reason="Old schema.")
        trace = choose_honeypot_response(self.client, "test", self.context)
        self.assertIsNone(trace["proposal"])
        self.assertIsNone(trace["selected_api"])
        self.assertEqual(trace["error"], "ValidationError")

    def test_no_eligible_actions_uses_policy_without_model(self):
        trace = choose_honeypot_response(self.client, "test", {"eligible_artifacts": {}})
        self.assertIn("policy_reason", trace)
        self.assertIsNone(trace["selected_api"])
        self.client.chat.assert_not_called()

    def test_duplicate_or_unsupported_artifact_blocks_the_proposal(self):
        for additional in (["cloud_keys"], ["backup_credentials"]):
            with self.subTest(additional=additional):
                self.client.chat.return_value = model_reply(
                    action="update_artifact", artifact_name="cloud_keys",
                    additional_artifacts=additional, reason="Test rejection.",
                )
                trace = choose_honeypot_response(self.client, "test", self.context)
                self.assertIsNone(trace["proposal"])
                self.assertEqual(trace["error"], "ValueError")


if __name__ == "__main__":
    unittest.main()
