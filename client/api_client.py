"""HTTP-клиент REST API: единственная точка взаимодействия клиента с сервером."""
from __future__ import annotations

from typing import Any

import httpx


class ApiError(Exception):
    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code


class ApiClient:
    def __init__(self, base_url: str = "http://127.0.0.1:8000"):
        self.base_url = base_url.rstrip("/")
        self.token: str | None = None
        self.user: dict[str, Any] | None = None

    @property
    def logged_in(self) -> bool:
        return self.token is not None

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.token}"} if self.token else {}

    def _request(self, method: str, path: str, **kwargs: Any) -> httpx.Response:
        try:
            with httpx.Client(base_url=self.base_url, headers=self._headers(), timeout=15.0) as client:
                response = client.request(method, path, **kwargs)
        except httpx.HTTPError as exc:
            raise ApiError(f"Нет связи с сервером: {exc}") from exc
        if response.is_error:
            try:
                detail = response.json().get("detail")
            except ValueError:
                detail = None
            raise ApiError(str(detail or response.text[:200]), response.status_code)
        return response

    def login(self, login: str, password: str) -> dict[str, Any]:
        response = self._request("POST", "/api/login", json={"login": login, "password": password})
        payload = response.json()
        self.token = payload["token"]
        self.user = payload["user"]
        return self.user

    def logout(self) -> None:
        self.token = None
        self.user = None

    def get(self, path: str, **params: Any) -> Any:
        return self._request("GET", path, params={k: v for k, v in params.items() if v not in (None, "")}).json()

    def post(self, path: str, data: dict[str, Any] | None = None) -> Any:
        response = self._request("POST", path, json=data or {})
        return None if response.status_code == 204 else response.json()

    def put(self, path: str, data: dict[str, Any]) -> Any:
        return self._request("PUT", path, json=data).json()

    def delete(self, path: str) -> None:
        self._request("DELETE", path)

    def upload(self, path: str, file_bytes: bytes, filename: str) -> Any:
        response = self._request(
            "POST", path, files={"file": (filename, file_bytes, "application/vnd.ms-excel")}
        )
        return response.json()

    def download(self, path: str) -> tuple[bytes, str]:
        response = self._request("GET", path)
        disposition = response.headers.get("Content-Disposition", "")
        filename = "file"
        if "filename=" in disposition:
            filename = disposition.split("filename=", 1)[1].strip('"')
        return response.content, filename

    def health(self) -> bool:
        try:
            return bool(self._request("GET", "/health").json().get("status") == "ok")
        except ApiError:
            return False
