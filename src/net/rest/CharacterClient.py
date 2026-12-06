from __future__ import annotations

import requests


class CharacterClient:
    """Character/content HTTP transport; callers own creation state and presentation."""

    def __init__(self, base_url: str, *, auth_client=None):
        self.base_url = base_url
        self.auth_client = auth_client

    def api_url(self, endpoint: str) -> str:
        return f"{self.base_url.rstrip('/')}/api/v1/{endpoint.strip('/')}"

    def fetch_content(self, endpoint: str):
        # Preserve the creation catalog's existing request/status contract.
        url = f"{self.base_url}/api/v1{endpoint}"
        response = requests.get(url)
        if response.status_code != 200:
            raise Exception(f"Failed to fetch JSON from {url}: {response.status_code}")
        return response.json()

    def fetch_json(self, endpoint: str):
        headers = self.auth_client.get_auth_headers() if self.auth_client is not None else {}
        response = requests.get(self.api_url(endpoint), headers=headers, timeout=10)
        response.raise_for_status()
        return response.json()

    def post_json(self, endpoint: str, payload_json: str):
        headers = {"Content-Type": "application/json"}
        if self.auth_client is not None:
            headers.update(self.auth_client.get_auth_headers())
        response = requests.post(self.api_url(endpoint), headers=headers, data=payload_json, timeout=10)
        response.raise_for_status()
        if response.content:
            return response.json()
        return None
