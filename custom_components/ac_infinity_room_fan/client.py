"""AC Infinity's HTTPS app API for standalone room fans."""

from __future__ import annotations

import asyncio
import json
from typing import Any

from aiohttp import ClientError, ClientSession, ClientTimeout

from .protocol import DISPLAY_FIELDS, MODE_ACTIONS, MODE_FIELDS

BASE_URL = "https://www.acinfinityserver.com"
LOGIN = "/api/user/appUserLogin"
LIST = "/api/user/devInfoListAll"
SETTINGS = "/api/dev/getdevModeSettingList"
WRITE = "/api/dev/modeAndSetting"
FAN_TYPE = 33
TIMEOUT = ClientTimeout(total=10)
DISPLAY_KEYS = {"backlightSwitch", "keytoneSwitch", "devLight", "devCompany"}


class CloudError(Exception):
    """The cloud API or fan could not complete the operation."""


class InvalidAuth(CloudError):
    """The app credentials are invalid."""


class SessionExpired(CloudError):
    """The cloud rejected the token."""


class SettingsPending(CloudError):
    """The cloud is waiting for the fan to finish applying a change."""


class FanCloud:
    """Access an AC Infinity account using Home Assistant's HTTP session."""

    def __init__(self, session: ClientSession, email: str, password: str) -> None:
        self.session = session
        self.email = email
        self._password = password
        self._token: str | None = None
        self._auth_lock = asyncio.Lock()

    async def _request(
        self,
        path: str,
        values: dict[str, Any],
        token: str | None = None,
        *,
        write: bool = False,
    ) -> Any:
        headers = {"User-Agent": "okhttp/4.12.0"}
        if path in (SETTINGS, WRITE):
            headers["minversion"] = "3.5"
        if token is not None:
            headers["token"] = token
        try:
            async with self.session.request(
                "PUT" if write else "POST",
                BASE_URL + path,
                headers=headers,
                params=values if write else None,
                data=None if write else values,
                timeout=TIMEOUT,
                allow_redirects=False,
                raise_for_status=False,
            ) as response:
                if response.status in (401, 403):
                    raise (
                        InvalidAuth("Sign-in was rejected")
                        if path == LOGIN
                        else SessionExpired()
                    )
                if response.status != 200:
                    raise CloudError(f"AC Infinity returned HTTP {response.status}")
                result = await response.json()
        except (ClientError, TimeoutError, ValueError):
            raise CloudError(
                "AC Infinity cloud did not return a usable response"
            ) from None
        if not isinstance(result, dict):
            raise CloudError("Unexpected AC Infinity cloud response")
        code = result.get("code")
        if code != 200:
            if path == LOGIN and code not in (429, 500, 999999):
                raise InvalidAuth("Sign-in was rejected")
            if code == 409 and path == SETTINGS:
                raise SettingsPending("AC Infinity is still updating the fan")
            if code in (401, 403):
                raise SessionExpired()
            safe_code = code if isinstance(code, int) else "unknown"
            raise CloudError(f"AC Infinity rejected the request (code {safe_code})")
        return result.get("data")

    async def _authenticate(self, expired_token: str | None = None) -> str:
        async with self._auth_lock:
            if self._token is None or self._token == expired_token:
                data = await self._request(
                    LOGIN, {"appEmail": self.email, "appPasswordl": self._password[:25]}
                )
                if not isinstance(data, dict) or not data.get("appId"):
                    raise CloudError("AC Infinity returned no session token")
                self._token = str(data["appId"])
            return self._token

    async def _call(
        self, path: str, values: dict[str, Any], *, write: bool = False
    ) -> Any:
        token = await self._authenticate()
        for attempt in range(2):
            try:
                body = {"userId": token} if path == LIST else values
                return await self._request(path, body, token, write=write)
            except SessionExpired:
                if attempt:
                    raise InvalidAuth(
                        "AC Infinity did not accept a fresh session"
                    ) from None
                token = await self._authenticate(token)
        raise AssertionError("Unreachable")

    async def fans(self) -> dict[str, dict[str, Any]]:
        data = await self._call(LIST, {})
        if not isinstance(data, list):
            raise CloudError("AC Infinity returned an invalid device list")
        return {
            str(item["devId"]): item
            for item in data
            if isinstance(item, dict)
            and item.get("devType") == FAN_TYPE
            and item.get("devId") is not None
        }

    async def settings(self, fan_id: str, *, wait: bool = True) -> dict[str, Any]:
        for delay in (0, 1, 2, 4, 6, 8) if wait else (0,):
            if delay:
                await asyncio.sleep(delay)
            try:
                data = await self._call(SETTINGS, {"devId": fan_id, "port": 0})
                break
            except SettingsPending:
                continue
        else:
            raise SettingsPending("AC Infinity is still updating the fan")
        if not isinstance(data, dict) or not isinstance(data.get("devSetting"), dict):
            raise CloudError("AC Infinity did not return the fan's settings")
        return data

    async def write(
        self,
        fan_id: str,
        fan: dict[str, Any],
        settings: dict[str, Any],
        changes: dict[str, int],
    ) -> None:
        await self._call(WRITE, payload(fan_id, fan, settings, changes), write=True)


def payload(
    fan_id: str, fan: dict[str, Any], settings: dict[str, Any], changes: dict[str, int]
) -> dict[str, str | int | float]:
    """Use the app action for the edited setting and keep the other device values."""
    flat = settings["devSetting"] | settings
    mode = changes.get("atType", flat.get("atType"))
    fields = MODE_FIELDS
    if changes.keys() <= DISPLAY_KEYS:
        fields = DISPLAY_FIELDS
        info = fan.get("deviceInfo") or {}
        flat.update(
            devName=fan.get("devName", ""),
            insideRoomName=info.get("insideRoomName", ""),
            outsideRoomName=info.get("outsideRoomName", ""),
        )
        action = "[32,33,37]"
    elif "powerState" in changes:
        action = "[22]"
    elif changes.keys() == {"toward"}:
        action = "[17]"
    elif changes.keys() == {"onSpead"}:
        action = "[18]"
    elif mode in MODE_ACTIONS:
        action = MODE_ACTIONS[mode]
    else:
        raise CloudError("Select an operating mode before changing this setting")

    flat.update(changes, devId=fan_id, port=0)
    result = {}
    for field in sorted(fields):
        value = flat.get(field)
        if isinstance(value, (dict, list, bool)):
            value = json.dumps(value, separators=(",", ":"))
        result[field] = 0 if value is None else value
    result["modeAndSettingIdStr"] = action
    return result
