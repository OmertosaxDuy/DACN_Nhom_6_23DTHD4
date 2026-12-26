"""Offline regression checks for literal inventory and decoy-name attempts."""
import unittest
from agent.analysis_agent import AnalysisAgent, decoy_reference
from agent.routing_policy import calculate_risk_score

class NoModel:
    def chat(self, **kwargs):
        raise AssertionError("Literal rule unexpectedly called model")

def classify(*commands):
    return AnalysisAgent(llm_client=NoModel()).analyze({
        "derived_facts":{"recent_attacker_commands":list(commands)}})

class LiteralAnalysisTests(unittest.TestCase):
    def test_directory_listing(self):
        for command in ("ls", "ls -la /root", "ls -a /home", "ls /opt", "ls -l -- /tmp"):
            with self.subTest(command=command):
                row=classify(command)["command_analysis"][0]
                self.assertEqual(row["behaviors"],["file_discovery"])
                self.assertFalse(row["suspicious"])

    def test_relative_names(self):
        for command,expected in (
            ("cat backup_credentials.txt","credential_discovery"),
            ("cat ./cloud_keys.txt","cloud_discovery"),
            ("cat -- 'db_config.txt'","database_discovery"),
        ):
            with self.subTest(command=command):
                row=classify(command)["command_analysis"][0]
                self.assertEqual(row["behaviors"],[expected])
                self.assertTrue(row["suspicious"])
                self.assertIn("chưa xác định thư mục",row["reason"])

    def test_ambiguous_punctuation_is_not_confirmed_target(self):
        for command in ("cat /root.cloud_keys.txt","cat cloud_keys,txt",
                        "cat /root/backup_credentials,txt"):
            with self.subTest(command=command):
                result=classify(command)
                row=result["command_analysis"][0]
                self.assertEqual(row["behaviors"],[])
                self.assertFalse(row["suspicious"])
                self.assertEqual(row["classification_source"],"ambiguous_decoy_reference_rule")
                self.assertEqual(calculate_risk_score(result["facts"]),0)

    def test_shell_syntax_and_unrelated_paths_not_shortcut(self):
        for command in ("cat cloud_keys.txt | head", "cat $(echo cloud_keys.txt)",
                        "echo cloud_keys.txt", "cat /tmp/cloud_keys.txt",
                        "cat cloud_keys.txt backup_credentials.txt"):
            self.assertIsNone(decoy_reference(command))

    def test_absolute_rule_unchanged(self):
        row=classify("cat /root/db_config.txt")["command_analysis"][0]
        self.assertEqual(row["classification_source"],"known_decoy_read_rule")
        self.assertEqual(row["behaviors"],["database_discovery"])

    def test_combined_session(self):
        result=classify("ls -la /root","cat /root/db_config.txt","ls",
                        "cat /root.cloud_keys.txt","cat cloud_keys,txt",
                        "cat cloud_keys.txt","cat backup_credentials.txt")
        self.assertEqual(len(result["command_analysis"]),7)
        self.assertEqual(result["facts"]["suspicious_command_count"],3)
        self.assertEqual(set(result["facts"]["detected_behaviors"]),
                         {"file_discovery","database_discovery","cloud_discovery","credential_discovery"})
