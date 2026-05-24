import json
import os
from datetime import datetime
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaInMemoryUpload

SCOPES = ["https://www.googleapis.com/auth/drive.file"]


def _get_service():
    sa_json = os.environ.get("GOOGLE_SERVICE_ACCOUNT_JSON", "")
    if not sa_json:
        raise RuntimeError("GOOGLE_SERVICE_ACCOUNT_JSON env var not set")
    info = json.loads(sa_json)
    creds = service_account.Credentials.from_service_account_info(info, scopes=SCOPES)
    return build("drive", "v3", credentials=creds, cache_discovery=False)


def upload_resume(html_content: str, title: str, company: str) -> str:
    """Upload resume HTML to Google Drive. Returns the file URL."""
    folder_id = os.environ.get("GOOGLE_DRIVE_FOLDER_ID", "")
    service = _get_service()

    date_str = datetime.utcnow().strftime("%Y-%m-%d")
    safe_title = title.replace("/", "-").replace("\\", "-")[:50]
    safe_company = company.replace("/", "-").replace("\\", "-")[:30]
    filename = f"{safe_title} — {safe_company} — {date_str}.html"

    file_metadata = {"name": filename, "mimeType": "text/html"}
    if folder_id:
        file_metadata["parents"] = [folder_id]

    media = MediaInMemoryUpload(
        html_content.encode("utf-8"),
        mimetype="text/html",
        resumable=False,
    )

    result = (
        service.files()
        .create(body=file_metadata, media_body=media, fields="id,webViewLink")
        .execute()
    )

    # Make it readable by anyone with the link
    service.permissions().create(
        fileId=result["id"],
        body={"type": "anyone", "role": "reader"},
    ).execute()

    return result.get("webViewLink", "")
