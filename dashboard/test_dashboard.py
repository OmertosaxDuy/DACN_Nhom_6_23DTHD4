import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from dashboard import data, progress, telemetry


def result():
    return {"observation": {"sessions": {"latest_root_session_id": "s1"}},
        "analysis": {"command_analysis": [
            {"command": "echo marker", "classification_source": "literal_echo_rule"},
            {"command": "whoami", "classification_source": "inventory_rule"},
            {"command": "ps aux", "classification_source": "llm"},
            {"command": "ps aux", "classification_source": "llm", "cache_hit": True},
            {"command": "old record"}]},
        "decision": {"recommended_action": "update_artifact", "reason": "test"},
        "action_result": {"status": "executed", "content": "MUST_NOT_BE_SAVED"}}


class DashboardTests(unittest.TestCase):
    def test_source_counts_keep_unknown_and_cache_distinct(self):
        row = telemetry.summarize(result(), "192.168.255.130", 0.1, 2.5)
        self.assertEqual(row["source_counts"], dict(rule=2, llm=1, cache=1, unknown=1))

    def test_does_not_save_full_observation_or_artifact_contents(self):
        row = telemetry.summarize(result(), "192.168.255.130")
        self.assertNotIn("observation", row)
        self.assertNotIn("MUST_NOT_BE_SAVED", json.dumps(row))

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

    def test_pin_evidence_requires_new_pinned_connection(self):
        addr = "192.0.2.10"
        def event(route, reason, timestamp, status="connected"):
            return dict(src_ip=addr, route=route, reason=reason,
                        timestamp=timestamp, status=status)

        decoy = event("route_to_decoy", "source_ip_not_trusted", "2026-12-04T03:00:00Z")
        before = event("route_to_honeypot", "agent_pin", "2026-12-04T03:00:01Z")
        failed = event("route_to_honeypot", "agent_pin", "2026-12-04T03:00:03Z", "backend_error")
        confirmed = event("route_to_honeypot", "agent_pin", "2026-12-04T03:00:04Z")
        pinned = data.event_timestamp("2026-12-04T03:00:02Z")
        self.assertEqual(data.pin_route_evidence(addr, pinned, [failed, before, decoy]), (decoy, None))
        self.assertEqual(data.pin_route_evidence(addr, pinned, [confirmed, failed, before, decoy]),
                         (decoy, confirmed))

    def test_pin_cycle_matches_source_session_and_time(self):
        pin = {"src_ip": "192.0.2.10", "session_id": "s1",
               "pinned_at": data.event_timestamp("2026-12-04T03:00:05Z")}
        decoy = {"timestamp": "2026-12-04T03:00:01Z"}
        correct = dict(pin, cycle_id="good", timestamp="2026-12-04T03:00:03Z",
                       decision={"route": "route_to_honeypot"})
        cycles = [dict(correct, session_id="s2"), dict(correct, src_ip="192.0.2.11"),
                  dict(correct, timestamp="2026-12-04T03:00:06Z"),
                  dict(correct, timestamp="2026-12-04T03:00:00Z")]
        self.assertIsNone(data.pin_analysis_evidence(pin, decoy, cycles))
        self.assertEqual(data.pin_analysis_evidence(pin, decoy, cycles + [correct]), correct)

    def test_pin_evidence_returns_first_cowrie_after_pin(self):
        ip = "192.0.2.10"
        stamp = "2026-12-04T03:00:02Z"
        before = dict(src_ip=ip, route="route_to_decoy", status="connected", timestamp=stamp)
        first = dict(src_ip=ip, route="route_to_honeypot", reason="agent_pin", status="connected",
                     timestamp="2026-12-04T03:00:03Z")
        later = dict(first, timestamp="2026-12-04T03:00:04Z")
        self.assertEqual(data.pin_route_evidence(ip, data.event_timestamp(stamp), [later, first, before]),
                         (before, first))

    def test_progress_records_completion_and_preserves_errors(self):
        ip = "192.0.2.10"
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(progress, "PROGRESS_DIR", Path(directory)):
                self.assertIsNone(progress.read_progress(ip))
                with progress.track_analysis(ip, "s1"):
                    running = progress.read_progress(ip)
                    self.assertEqual(running["status"], "running")
                done = progress.read_progress(ip)
                self.assertEqual(done["status"], "completed")
                self.assertEqual(done["started_at"], running["started_at"])
                with self.assertRaisesRegex(RuntimeError, "offline"):
                    with progress.track_analysis(ip, "s2"):
                        raise RuntimeError("offline")
                error = progress.read_progress(ip)
                self.assertEqual(error["status"], "error")
                self.assertEqual(error["session_id"], "s2")
                self.assertNotIn("offline", json.dumps(error))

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
