"""Create fake lab artifacts without overwriting existing files."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
HONEYFS_ROOT = PROJECT_ROOT / "cowrie" / "honeyfs" / "root"

FAKE_ARTIFACTS = {
    "backup_credentials.txt": (
        "# Synthetic lab data only\n"
        "username=backup_demo\n"
        "password=FAKE_LAB_PASSWORD_NOT_VALID\n"
    ),
    "db_config.txt": (
        "# Synthetic lab data only\n"
        "host=database.example.invalid\n"
        "database=demo\n"
        "username=demo_reader\n"
        "password=FAKE_DATABASE_PASSWORD_NOT_VALID\n"
    ),
    "cloud_keys.txt": (
        "# Synthetic lab data only\n"
        "access_key_id=FAKE_LAB_ACCESS_KEY_NOT_VALID\n"
        "secret_access_key=FAKE_LAB_SECRET_NOT_VALID\n"
    ),
}


def main():
    HONEYFS_ROOT.mkdir(parents=True, exist_ok=True)

    for filename, content in FAKE_ARTIFACTS.items():
        path = HONEYFS_ROOT / filename
        try:
            with path.open("x", encoding="utf-8") as stream:
                stream.write(content)
        except FileExistsError:
            print(f"KEEP: {filename}")
        else:
            print(f"CREATED: {filename}")


if __name__ == "__main__":
    main()
