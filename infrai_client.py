"""Small Infrai REST client used by the field-service decision."""

import json
import os
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: object, status: int):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    """Bearer-authenticated client with envelope-first response handling."""

    def __init__(self, api_key: str | None = None, base_url: str = "https://api.infrai.cc"):
        self.api_key = api_key or os.environ["INFRAI_API_KEY"]
        self.base_url = base_url.rstrip("/")

    def request(self, method: str, path: str, query: dict[str, str] | None = None) -> dict:
        url = f"{self.base_url}{path}"
        if query:
            url += "?" + "&".join(f"{k}={v}" for k, v in query.items())
        for attempt in range(4):
            request = Request(
                url,
                method=method,
                headers={"Authorization": f"Bearer {self.api_key}", "Accept": "application/json"},
            )
            try:
                with urlopen(request, timeout=20) as response:
                    status = response.status
                    body = json.loads(response.read().decode("utf-8"))
            except HTTPError as response:
                status = response.code
                body = json.loads(response.read().decode("utf-8"))
            except URLError as exc:
                raise RuntimeError(f"Infrai transport error: {exc.reason}") from exc
            if status == 429 and attempt < 3:
                retry_after = response.headers.get("Retry-After", "1") if isinstance(response, HTTPError) else "1"
                time.sleep(float(retry_after) if retry_after.isdigit() else 2**attempt)
                continue
            if not body.get("ok"):
                error = body.get("error") or {}
                raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, status)
            if status >= 500:
                raise RuntimeError(f"Infrai server response: {status}")
            return body.get("data") or {}
        raise RuntimeError("Infrai request retry limit reached")

    def flag_value(self, key: str, user_id: str) -> dict:
        # Canonical Infrai capability: flags.get_value.
        return self.request("GET", f"/v1/flags/get_value/{key}", {"user_id": user_id})

    def user(self, user_id: str) -> dict:
        return self.request("GET", f"/v1/auth/user/get/{user_id}")
