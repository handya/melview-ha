from __future__ import annotations

import json
import logging
from typing import Any

from aiohttp import ClientSession, ClientResponseError

from .const import API_URL

_LOGGER = logging.getLogger(__name__)


class MelViewApi:
    def __init__(self, session: ClientSession, auth_cookie: str) -> None:
        self._session = session
        self._auth_cookie = auth_cookie.strip()

    async def _post(self, payload: dict[str, Any]) -> dict[str, Any]:
        # API wants: content-type form-urlencoded, but body is raw JSON string.
        body = json.dumps(payload, separators=(",", ":"))

        headers = {
            "Cookie": f"auth={self._auth_cookie}",
            "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
            "Accept": "application/json, text/plain, */*",
        }

        resp = await self._session.post(API_URL, data=body, headers=headers)
        try:
            resp.raise_for_status()
            data = await resp.json(content_type=None)
        except ClientResponseError:
            _LOGGER.exception("MELView HTTP error")
            raise
        except Exception:
            text = await resp.text()
            _LOGGER.error("MELView non-JSON response: %s", text)
            raise

        # Typical response has {"error": "ok"} or similar
        if isinstance(data, dict) and data.get("error") not in (None, "ok"):
            _LOGGER.warning("MELView API returned error=%s payload=%s", data.get("error"), payload)

        return data

    async def get_status(self, unit_id: str, v: int = 5) -> dict[str, Any]:
        return await self._post({"unitid": str(unit_id), "v": v})

    async def send_command(self, unit_id: str, command: str, v: int = 5, lc: int = 1) -> dict[str, Any]:
        # command examples: PW1, PW0, MD3, TS26.5, FS6
        payload = {"unitid": str(unit_id), "v": v, "lc": lc, "commands": command}
        return await self._post(payload)
