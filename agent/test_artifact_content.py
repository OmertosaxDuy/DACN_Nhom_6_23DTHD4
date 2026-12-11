import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from agent.artifact_content import render_artifact
from scripts import init_lab_artifacts


def fields(content):
    return dict(line.split("=", 1) for line in content.splitlines())


class ArtifactContentTests(unittest.TestCase):
    def test_updates_rotate_only_the_credential_field(self):
        for name, key in (
            ("db_config", "DB_PASSWORD"),
            ("backup_credentials", "BACKUP_PASSWORD"),
            ("cloud_keys", "SECRET_ACCESS_KEY"),
        ):
            with self.subTest(artifact=name):
                before = fields(render_artifact(name, include_manifest=True))
                after = fields(render_artifact(name, include_manifest=True))
                self.assertNotEqual(before.pop(key), after.pop(key))
                self.assertEqual(before, after)

    def test_lab_addresses_and_manifest_are_consistent(self):
        database = fields(render_artifact("db_config"))
        backup = fields(render_artifact("backup_credentials", include_manifest=True))
        cloud = fields(render_artifact("cloud_keys"))
        manifest_path = Path(__file__).resolve().parents[1] / "cowrie/honeyfs/srv/archive/nightly/manifest.txt"
        manifest = fields("\n".join(line for line in manifest_path.read_text().splitlines() if not line.startswith("#")))
        self.assertEqual(database["DB_HOST"], manifest["BACKUP_DATABASE"])
        self.assertEqual(backup["BACKUP_PATH"], manifest["BACKUP_STORAGE"])
        self.assertTrue(database["DB_HOST"].endswith(".invalid"))
        self.assertTrue(backup["BACKUP_HOST"].endswith(".invalid"))
        self.assertTrue(cloud["ENDPOINT"].endswith(".invalid"))
        self.assertIn("lab", cloud["ACCESS_KEY_ID"])
        self.assertNotIn("DECEPTION_SESSION", backup)

    def test_initializer_creates_only_missing_artifacts(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with patch.object(init_lab_artifacts, "HONEYFS_ROOT", root):
                init_lab_artifacts.main()
                first = {path.name: path.read_bytes() for path in root.iterdir()}
                init_lab_artifacts.main()
                self.assertEqual(first, {path.name: path.read_bytes() for path in root.iterdir()})
            self.assertEqual(len(first), 3)
            self.assertNotIn("BACKUP_MANIFEST", fields(first["backup_credentials.txt"].decode()))

    def test_unknown_artifact_is_rejected(self):
        with self.assertRaises(KeyError):
            render_artifact("unknown")
