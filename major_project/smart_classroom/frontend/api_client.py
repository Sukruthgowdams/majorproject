"""
Shared API client used by all dashboard pages.
Sends JWT from Streamlit session_state on authenticated requests.
"""

import streamlit as st
import requests
from typing import Dict, Any, Optional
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
