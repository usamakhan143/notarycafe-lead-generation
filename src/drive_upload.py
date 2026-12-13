"""Optional Google Drive upload via service account."""

from __future__ import annotations

import logging
from pathlib import Path

log = logging.getLogger(__name__)


def upload_json_to_drive(
    local_path: Path,
    *,
    service_account_file: Path,
    folder_id: str,
    drive_file_name: str,
) -> str:
    """
    Upload or update a JSON file in a Drive folder shared with the service account.

    Returns the Drive file ID.
    Setup:
      1. Create a GCP project + enable Google Drive API
      2. Create a Service Account + download JSON key
      3. Share a Drive folder with the service account email (Editor)
      4. Put folder ID in GOOGLE_DRIVE_FOLDER_ID
    """
    from google.oauth2 import service_account
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload

    if not local_path.exists():
        raise FileNotFoundError(local_path)
    if not service_account_file.exists():
        raise FileNotFoundError(
            f"Service account file missing: {service_account_file}"
        )
    if not folder_id:
        raise ValueError("GOOGLE_DRIVE_FOLDER_ID is required for Drive upload")

    scopes = ["https://www.googleapis.com/auth/drive.file"]
    creds = service_account.Credentials.from_service_account_file(
        str(service_account_file),
        scopes=scopes,
    )
    service = build("drive", "v3", credentials=creds, cache_discovery=False)

    query = (
        f"name = '{drive_file_name}' and '{folder_id}' in parents "
        "and trashed = false"
    )
    existing = (
        service.files()
        .list(q=query, spaces="drive", fields="files(id, name)", pageSize=5)
        .execute()
        .get("files", [])
    )

    media = MediaFileUpload(
        str(local_path),
        mimetype="application/json",
        resumable=True,
    )

    if existing:
        file_id = existing[0]["id"]
        service.files().update(fileId=file_id, media_body=media).execute()
        log.info("Updated Drive file %s (%s)", drive_file_name, file_id)
        return file_id

    meta = {"name": drive_file_name, "parents": [folder_id]}
    created = (
        service.files()
        .create(body=meta, media_body=media, fields="id")
        .execute()
    )
    file_id = created["id"]
    log.info("Created Drive file %s (%s)", drive_file_name, file_id)
    return file_id
