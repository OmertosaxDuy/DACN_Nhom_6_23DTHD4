import unittest

from agent.analysis_agent import AnalysisAgent, literal_decoy_read


class LiteralReadImprovementTests(unittest.TestCase):
    def test_configured_read_attempts(self):
        cases = {
            "head -n 7 ./db_config.txt": "database_discovery",
            "tail -4 /root/backup_credentials.txt": "credential_discovery",
            "more -- cloud_keys.txt": "cloud_discovery",
            "less '/root/db_config.txt'": "database_discovery",
            "sed -n '2,7p' /root/cloud_keys.txt": "cloud_discovery",
        }
        for command, label in cases.items():
            with self.subTest(command=command):
                result = AnalysisAgent._classify_readonly_inventory(command, {})
                self.assertEqual(result["facts"]["detected_behaviors"], [label])
                self.assertTrue(result["command_analysis"][0]["suspicious"])
                self.assertEqual(result["facts"]["suspicious_command_count"], 1)

    def test_no_unsafe_or_ambiguous_literal_inference(self):
        for command in (
            "echo head db_config.txt",
            "head /tmp/db_config.txt",
            "head db_config,txt",
            "head db_config.txt other.txt",
            "head db_config.txt > /tmp/output",
            "head ${FILE}",
            "head db_config.txt; pwd",
            "sed -i '2d' db_config.txt",
            "sed -n '2w /tmp/out' db_config.txt",
            "tail -f cloud_keys.txt",
        ):
            with self.subTest(command=command):
                self.assertIsNone(literal_decoy_read(command))

    def test_existing_behavior_preserved(self):
        for command, expected in (
            ("cat db_config.txt", ["database_discovery"]),
            ("cat db_config,txt", []),
            ("ls /tmp", ["file_discovery"]),
            ("whoami", ["account_discovery"]),
        ):
            with self.subTest(command=command):
                result = AnalysisAgent._classify_readonly_inventory(command, {})
                self.assertEqual(result["facts"]["detected_behaviors"], expected)


if __name__ == "__main__":
    unittest.main()
