"""
Shared API client used by all dashboard pages.
Sends JWT from Streamlit session_state on authenticated requests.
"""

import streamlit as st
import requests
from typing import Any, Dict, Optional
import os

API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000/api/v1")


def api_request(
    endpoint: str,
    method: str = "GET",
    data: Optional[Dict[str, Any]] = None,
    auth: bool = True,
) -> Dict[str, Any]:
    url = f"{API_BASE_URL}/{endpoint.lstrip('/')}"
    headers = {}
    if auth and st.session_state.get("token"):
        headers["Authorization"] = f"Bearer {st.session_state.token}"

    try:
        if method == "GET":
            r = requests.get(url, headers=headers, timeout=30)
        elif method == "POST":
            r = requests.post(url, json=data, headers=headers, timeout=30)
        elif method == "PUT":
            r = requests.put(url, json=data, headers=headers, timeout=30)
        elif method == "DELETE":
            r = requests.delete(url, headers=headers, timeout=30)
        elif method == "PATCH":
            r = requests.patch(url, json=data, headers=headers, timeout=30)
        else:
            return {"success": False, "error": f"Unsupported method: {method}"}

        if r.status_code >= 400:
            ct = r.headers.get("content-type", "")
            detail = r.json().get("detail", r.text) if "application/json" in ct else r.text
            return {"success": False, "error": detail}
        return r.json()
    except requests.exceptions.ConnectionError:
        return {"success": False, "error": "Cannot connect to backend. Is the server running?"}
    except Exception as e:
        return {"success": False, "error": str(e)}


def api_upload_file(
    endpoint: str,
    file_bytes: bytes,
    file_name: str,
    extra_fields: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    """Upload a file via multipart/form-data."""
    url     = f"{API_BASE_URL}/{endpoint.lstrip('/')}"
    headers = {}
    if st.session_state.get("token"):
        headers["Authorization"] = f"Bearer {st.session_state.token}"

    files = {"file": (file_name, file_bytes)}
    data  = extra_fields or {}

    try:
        r = requests.post(url, headers=headers, files=files, data=data, timeout=60)
        if r.status_code >= 400:
            ct = r.headers.get("content-type", "")
            detail = r.json().get("detail", r.text) if "application/json" in ct else r.text
            return {"success": False, "error": detail}
        return r.json()
    except requests.exceptions.ConnectionError:
        return {"success": False, "error": "Cannot connect to backend."}
    except Exception as e:
        return {"success": False, "error": str(e)}


def api_download_file(note_id: str) -> Optional[bytes]:
    """Download a note file and return raw bytes, or None on failure."""
    url     = f"{API_BASE_URL}/notes/download/{note_id}"
    headers = {}
    if st.session_state.get("token"):
        headers["Authorization"] = f"Bearer {st.session_state.token}"
    try:
        r = requests.get(url, headers=headers, timeout=60)
        return r.content if r.status_code == 200 else None
    except Exception:
        return None
