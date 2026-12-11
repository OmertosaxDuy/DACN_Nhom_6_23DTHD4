"""Create fake lab artifacts without overwriting existing files."""

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
HONEYFS_ROOT = PROJECT_ROOT / "cowrie" / "honeyfs" / "root"

if __package__ in (None, ""):
    sys.path.insert(0, str(PROJECT_ROOT))

from agent.artifact_content import render_artifact

FAKE_ARTIFACTS = ("backup_credentials", "db_config", "cloud_keys")


def main():
    HONEYFS_ROOT.mkdir(parents=True, exist_ok=True)

    for artifact_name in FAKE_ARTIFACTS:
        filename = f"{artifact_name}.txt"
        path = HONEYFS_ROOT / filename
        try:
            with path.open("x", encoding="utf-8") as stream:
                stream.write(render_artifact(artifact_name))
        except FileExistsError:
            print(f"KEEP: {filename}")
        else:
            print(f"CREATED: {filename}")


if __name__ == "__main__":
    main()
