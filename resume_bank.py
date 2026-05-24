import json
import os
import uuid
from datetime import datetime
import requests

BLOB_TOKEN = os.environ.get("BLOB_READ_WRITE_TOKEN", "")
BLOB_API = "https://blob.vercel-storage.com"


def _blob_headers():
    return {"authorization": f"Bearer {BLOB_TOKEN}"}


def _blob_put(path, content, content_type="application/json"):
    resp = requests.put(
        f"{BLOB_API}/{path}",
        headers={**_blob_headers(), "content-type": content_type, "x-cache-control-max-age": "0"},
        data=content.encode("utf-8") if isinstance(content, str) else content,
    )
    resp.raise_for_status()
    return resp.json()


def _blob_get(path):
    resp = requests.get(f"{BLOB_API}/{path}", headers=_blob_headers())
    if resp.status_code == 404:
        return None
    resp.raise_for_status()
    return resp.text


def load_index():
    raw = _blob_get("bank/metadata.json")
    if raw is None:
        return []
    return json.loads(raw)


def save_index(index):
    _blob_put("bank/metadata.json", json.dumps(index, indent=2))


def search_bank(skills: list, title: str) -> str | None:
    """Return HTML of the best-matching resume, or None if bank is empty."""
    index = load_index()
    if not index:
        return None

    title_words = set(title.lower().split())
    skill_set = {s.lower() for s in skills}

    best_id = None
    best_score = -1
    for entry in index:
        score = 0
        entry_skills = {s.lower() for s in entry.get("skills", [])}
        score += len(skill_set & entry_skills) * 2
        entry_title_words = set(entry.get("title", "").lower().split())
        score += len(title_words & entry_title_words)
        if score > best_score:
            best_score = score
            best_id = entry["id"]

    if best_id is None:
        return None

    return _blob_get(f"bank/{best_id}.html")


def save_resume(html: str, metadata: dict) -> str:
    """Save resume HTML + metadata to Vercel Blob. Returns the new resume id."""
    resume_id = str(uuid.uuid4())[:8]
    _blob_put(f"bank/{resume_id}.html", html, content_type="text/html")

    index = load_index()
    index.append({"id": resume_id, "date_added": datetime.utcnow().isoformat(), **metadata})
    save_index(index)
    return resume_id


def save_job(jd_text: str, jd_metadata: dict) -> str:
    """Persist the job description. Returns job id."""
    job_id = str(uuid.uuid4())[:8]
    payload = json.dumps({"text": jd_text, **jd_metadata}, indent=2)
    _blob_put(f"jobs/{job_id}.json", payload)
    return job_id


def save_application(job_id: str, resume_id: str):
    app_id = str(uuid.uuid4())[:8]
    payload = json.dumps({
        "id": app_id,
        "job_id": job_id,
        "resume_id": resume_id,
        "date": datetime.utcnow().isoformat(),
    }, indent=2)
    _blob_put(f"applications/{app_id}.json", payload)
