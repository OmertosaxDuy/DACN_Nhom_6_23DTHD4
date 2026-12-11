"""Synthetic data for the isolated lab's three controlled artifacts."""

from secrets import token_urlsafe


DB_HOST = "db-prod.internal.invalid"
BACKUP_PATH = "/srv/archive/nightly"


def render_artifact(artifact_name: str, *, include_manifest: bool = False) -> str:
    secret = token_urlsafe(18)
    if artifact_name == "db_config":
        return (
            f"DB_HOST={DB_HOST}\n"
            "DB_PORT=3306\n"
            "DB_NAME=customer_portal\n"
            "DB_USER=app_backup\n"
            f"DB_PASSWORD={secret}\n"
        )

    if artifact_name == "backup_credentials":
        content = (
            "BACKUP_HOST=backup.internal.invalid\n"
            "BACKUP_USER=svc_backup\n"
            f"BACKUP_PASSWORD={secret}\n"
            f"BACKUP_PATH={BACKUP_PATH}\n"
        )
        if include_manifest:
            content += f"BACKUP_MANIFEST={BACKUP_PATH}/manifest.txt\n"
        return content

    if artifact_name == "cloud_keys":
        # This is an isolated mock storage profile with no real cloud identity.
        return (
            "ENDPOINT=https://storage.lab.invalid\n"
            "ACCESS_KEY_ID=lab-storage-reader\n"
            f"SECRET_ACCESS_KEY={secret}\n"
            "REGION=ap-southeast-1\n"
            "BUCKET=company-backup-prod\n"
        )

    raise KeyError(artifact_name)
