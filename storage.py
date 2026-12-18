"""File storage for receipts / invoices.

* Online: Supabase Storage (private bucket "resit") when `supabase_url` and
  `supabase_key` (the project's secret / service_role key) are in Streamlit secrets.
* Local: the folder data/uploads otherwise.
"""
from __future__ import annotations

import re
import uuid
from datetime import datetime
from pathlib import Path
from urllib.parse import quote

import requests
import streamlit as st

import db

BUCKET = "resit"
LOCAL_DIR = db.DATA_DIR / "uploads"
MAX_MB = 10


def _cfg() -> tuple[str, str] | None:
    url, key = db._secret("supabase_url"), db._secret("supabase_key")
    if url and key:
        return url.rstrip("/"), key
    return None


def backend() -> str:
    """'supabase', 'local', or 'none' (online database but no storage configured)."""
    if _cfg():
        return "supabase"
    return "none" if db.is_online() else "local"


def _headers(key: str, content_type: str | None = None) -> dict:
    h = {"apikey": key}
    if key.startswith("eyJ"):  # legacy JWT service_role key
        h["Authorization"] = f"Bearer {key}"
    if content_type:
        h["Content-Type"] = content_type
    return h


@st.cache_resource(show_spinner=False)
def _ensure_bucket() -> bool:
    url, key = _cfg()
    r = requests.post(f"{url}/storage/v1/bucket", headers=_headers(key, "application/json"),
                      json={"id": BUCKET, "name": BUCKET, "public": False}, timeout=20)
    # 200 = created; 400/409 = already exists
    if r.status_code not in (200, 400, 409):
        r.raise_for_status()
    return True


def _safe_name(name: str) -> str:
    stem = re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("._") or "fail"
    return stem[-80:]


def save(data: bytes, filename: str, content_type: str | None) -> str:
    """Store a file and return its path (kept in the receipts table)."""
    if len(data) > MAX_MB * 1024 * 1024:
        raise ValueError(f"Fail melebihi {MAX_MB} MB")
    path = f"{datetime.now():%Y%m}/{uuid.uuid4().hex[:10]}_{_safe_name(filename)}"
    b = backend()
    if b == "supabase":
        _ensure_bucket()
        url, key = _cfg()
        r = requests.post(f"{url}/storage/v1/object/{BUCKET}/{quote(path)}",
                          headers=_headers(key, content_type or "application/octet-stream"),
                          data=data, timeout=60)
        r.raise_for_status()
    elif b == "local":
        dest = LOCAL_DIR / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
    else:
        raise RuntimeError("Storan fail belum disediakan")
    return path


@st.cache_data(ttl="30m", max_entries=30, show_spinner=False)
def load(path: str) -> bytes:
    if backend() == "supabase":
        url, key = _cfg()
        r = requests.get(f"{url}/storage/v1/object/authenticated/{BUCKET}/{quote(path)}",
                         headers=_headers(key), timeout=60)
        r.raise_for_status()
        return r.content
    return (LOCAL_DIR / path).read_bytes()


def delete(path: str) -> None:
    b = backend()
    if b == "supabase":
        url, key = _cfg()
        requests.delete(f"{url}/storage/v1/object/{BUCKET}", headers=_headers(key, "application/json"),
                        json={"prefixes": [path]}, timeout=30)
    elif b == "local":
        Path(LOCAL_DIR / path).unlink(missing_ok=True)
    load.clear()
