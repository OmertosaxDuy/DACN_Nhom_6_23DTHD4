import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from dashboard import data, telemetry


def result():
    return {"observation": {"sessions": {"latest_root_session_id": "s1"}},
        "analysis": {"command_analysis": [
            {"command": "echo marker", "classification_source": "literal_echo_rule"},
            {"command": "ps aux", "classification_source": "llm"},
            {"command": "ps aux", "classification_source": "llm", "cache_hit": True},
            {"command": "old record"}]},
        "decision": {"recommended_action": "update_artifact", "reason": "test"},
        "action_result": {"status": "executed", "content": "MUST_NOT_BE_SAVED"}}


class DashboardTests(unittest.TestCase):
    def test_observed_ips_group_and_sort_recent_activity(self):
        rows = data.observed_ip_rows([
            {"session_id": "a", "src_ip": "192.0.2.1", "start_time": "2026-01-01T01:00:00", "end_time": "2026-01-01T01:10:00"},
            {"session_id": "b", "src_ip": "192.0.2.2", "start_time": "2026-01-01T02:00:00", "end_time": None},
            {"session_id": "c", "src_ip": "192.0.2.1", "start_time": "2026-01-01T03:00:00", "end_time": None},
            {"session_id": "d", "src_ip": "invalid"},
        ])
        self.assertEqual([row["src_ip"] for row in rows], ["192.0.2.1", "192.0.2.2"])
        self.assertEqual(rows[0]["sessions"], 2)
        self.assertEqual(rows[0]["open_sessions"], 1)

    def test_observed_ips_empty_and_invalid_response(self):
        self.assertEqual(data.observed_ip_rows([]), [])
        with self.assertRaises(ValueError):
            data.observed_ip_rows(None)

    def test_source_counts_keep_unknown_and_cache_distinct(self):
        row = telemetry.summarize(result(), "192.168.255.130", 0.1, 2.5)
        self.assertEqual(row["source_counts"], dict(rule=1, llm=1, cache=1, unknown=1))

    def test_relative_decoy_and_literal_write_sources_are_rules(self):
        cycle = result()
        cycle["analysis"]["command_analysis"] = [
            {"classification_source": source}
            for source in ("relative_decoy_name_rule", "literal_tmp_write_rule",
                           "known_decoy_read_rule", "inventory_rule")
        ]
        row = telemetry.summarize(cycle, "192.168.255.130")
        self.assertEqual(row["source_counts"], dict(rule=4, llm=0, cache=0, unknown=0))
        self.assertTrue(all(x["display_source"] == "rule" for x in row["commands"]))

    def test_does_not_save_full_observation_or_artifact_contents(self):
        row = telemetry.summarize(result(), "192.168.255.130")
        self.assertNotIn("observation", row)
        self.assertNotIn("MUST_NOT_BE_SAVED", json.dumps(row))

    def test_api_selection_and_execution_metadata_match(self):
        cycle = result()
        cycle["model_response"] = {"proposal": {"action": "update_artifact"},
            "selected_api": {"method": "POST", "path": "/deception-actions/update-artifact"}}
        call = {"method": "POST", "path": "/deception-actions/update-artifact",
                "response_status": "success"}
        cycle["action_result"] = {"action": "update_artifact", "status": "executed",
            "artifact_results": [{"artifact_name": "db_config", "status": "executed",
                "action": "update_artifact", "api_call": call,
                "result": {"event_id": 194, "content": "SECRET_PAYLOAD"}}],
            "api_call": call}
        row = telemetry.summarize(cycle, "192.168.255.130")
        self.assertEqual(row["model_response"]["selected_api"]["path"], call["path"])
        self.assertEqual(row["execution"]["artifacts"][0]["api_call"], call)
        self.assertEqual(row["execution"]["artifacts"][0]["event_id"], 194)
        self.assertNotIn("SECRET_PAYLOAD", json.dumps(row))

    def test_monitoring_api_id_is_preserved(self):
        cycle = result()
        cycle["action_result"] = {"action": "increase_monitoring", "status": "executed",
            "api_call": {"method": "POST", "path": "/monitoring/increase", "response_status": "success"},
            "result": {"status": "success", "result": {"id": 6, "active": True}}}
        row = telemetry.summarize(cycle, "192.168.255.130")
        self.assertEqual(row["execution"]["monitoring_id"], 6)
        self.assertEqual(row["execution"]["api_call"]["path"], "/monitoring/increase")

    def test_logging_returns_same_object_and_readback_filters_session(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with patch.object(telemetry, "DATA_DIR", root / "var/dashboard"), patch.object(data, "ROOT", root):
                original = result()
                self.assertIs(telemetry.record_cycle(original, "192.168.255.130"), original)
                self.assertEqual(len(data.local_cycles(session_id="s1")), 1)
                self.assertEqual(data.local_cycles(session_id="wrong"), [])

    def test_logger_failure_does_not_break_agent(self):
        with patch.object(telemetry, "summarize", side_effect=OSError("fixture")):
            original = result()
            self.assertIs(telemetry.record_cycle(original, "ip"), original)

    def test_rotation_is_bounded_and_tail_preserves_records(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with patch.object(telemetry, "DATA_DIR", root / "var/dashboard"), patch.object(data, "ROOT", root), patch.object(telemetry, "MAX_BYTES", 1):
                for _ in range(7):
                    telemetry.record_cycle(result(), "ip")
                self.assertEqual(len(list((root / "var/dashboard").glob("cycles.jsonl*"))), 4)
                self.assertEqual(len(data.local_cycles()), 4)

    def test_partial_json_line_ignored(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "var/dashboard"
            path.mkdir(parents=True)
            (path / "cycles.jsonl").write_text('{"partial":')
            with patch.object(data, "ROOT", root):
                self.assertEqual(data.local_cycles(), [])

    def test_deception_history_is_not_shell_verification(self):
        rows = data.history_rows([{"action": "update_artifact", "result": "updated:db_config:12345678"}])
        self.assertEqual(rows[0]["Artifact"], "db_config")
        self.assertNotIn("verified", json.dumps(rows))

    def test_timestamp_is_converted_to_vietnam(self):
        self.assertEqual(data.display_time("2026-11-17T03:00:00Z"), "17/11 10:00:00")

    def test_ip_validation_and_path_encoding(self):
        with self.assertRaises(ValueError):
            data.valid_ip("bad/path")
        self.assertEqual(data.segment("a/b"), "a%2Fb")

    def test_no_redirect_carries_api_key(self):
        self.assertIsNone(data.NoRedirect().redirect_request(None, None, 302, "", {}, "http://other"))

    def test_no_embedded_credentials_in_base_url(self):
        with self.assertRaises(ValueError):
            data.API("http://user:password@host", "key")


if __name__ == "__main__":
    unittest.main()
