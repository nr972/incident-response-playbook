import requests

from irp_frontend.config import API_URL


class APIError(Exception):
    """Raised when the API returns a non-2xx response."""


class APIClient:
    def __init__(self, base_url: str = API_URL):
        self.base_url = base_url.rstrip("/")

    def _request(self, method: str, path: str, **kwargs):
        url = f"{self.base_url}{path}"
        resp = requests.request(method, url, timeout=10, **kwargs)
        if not resp.ok:
            raise APIError(f"Request failed ({resp.status_code}): {resp.text}")
        return resp.json()

    def get(self, path: str, params=None):
        return self._request("GET", path, params=params)

    def post(self, path: str, json=None):
        return self._request("POST", path, json=json)

    def put(self, path: str, json=None):
        return self._request("PUT", path, json=json)

    def delete(self, path: str):
        return self._request("DELETE", path)

    def health_check(self):
        return self.get("/api/health")
