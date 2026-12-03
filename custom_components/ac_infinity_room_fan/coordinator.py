"""Serialize edits with refreshes and read settings back from the fan."""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from datetime import timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .client import CloudError, FanCloud, InvalidAuth
from .const import DOMAIN, MODES

_LOGGER = logging.getLogger(__name__)


@dataclass
class FanState:
    """Device telemetry and independently refreshed controls."""

    device: dict[str, Any]
    settings: dict[str, Any] | None

    @property
    def info(self) -> dict[str, Any]:
        return self.device.get("deviceInfo") or {}

    @property
    def online(self) -> bool:
        return self.device.get("online") == 1

    @property
    def controls(self) -> dict[str, Any]:
        return self.settings["devSetting"] | self.settings if self.settings else {}


type FanEntry = ConfigEntry[FanCoordinator]


class FanCoordinator(DataUpdateCoordinator[dict[str, FanState]]):
    """Poll each account once per minute and share the result across entities."""

    def __init__(self, hass: HomeAssistant, entry: FanEntry, cloud: FanCloud) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=timedelta(minutes=1),
        )
        self.cloud = cloud
        self._lock = asyncio.Lock()

    async def _async_update_data(self) -> dict[str, FanState]:
        try:
            async with self._lock:
                fans = await self.cloud.fans()
                result = {}
                for fan_id, device in fans.items():
                    settings = None
                    if device.get("online") == 1:
                        try:
                            settings = await self.cloud.settings(fan_id, wait=False)
                        except InvalidAuth:
                            raise
                        except CloudError as err:
                            _LOGGER.debug("Could not refresh fan settings: %s", err)
                    result[fan_id] = FanState(device, settings)
                return result
        except InvalidAuth as err:
            raise ConfigEntryAuthFailed from err
        except CloudError as err:
            raise UpdateFailed(str(err)) from err

    async def change(
        self,
        fan_id: str,
        changes: dict[str, int],
        *,
        required_mode: int | None = None,
        needs_power: bool = False,
        manual_direction: bool = False,
        power_on_first: bool = False,
        after_power: dict[str, int] | None = None,
    ) -> None:
        """Read, write once, and confirm without overwriting an intervening HA edit."""
        try:
            async with self._lock:
                device = (await self.cloud.fans()).get(fan_id)
                if not device or device.get("online") != 1:
                    raise HomeAssistantError("The fan is offline")
                settings = await self.cloud.settings(fan_id)
                state = FanState(device, settings)
                current = state.controls
                if needs_power and current.get("powerState") != 1:
                    raise HomeAssistantError("Turn the fan on to use this control")
                if required_mode is not None and current.get("atType") != required_mode:
                    raise HomeAssistantError(
                        f"Select {MODES[required_mode].replace('_', ' ')} mode first"
                    )
                if manual_direction and current.get("atType") == 4:
                    raise HomeAssistantError(
                        "Airflow direction is automatic in AI Differential mode"
                    )
                if power_on_first:
                    await self._apply(fan_id, state, {"powerState": 1})
                await self._apply(fan_id, state, changes)
                if after_power:
                    await self._apply(fan_id, state, after_power)
                # Telemetry may lag after a verified settings change. Refresh it independently.
                try:
                    state.device = (await self.cloud.fans()).get(fan_id, state.device)
                except CloudError:
                    pass
                # Commit the verified values before a second entity action acquires the lock.
                data = dict(self.data or {})
                data[fan_id] = state
                self.async_set_updated_data(data)
        except InvalidAuth as err:
            assert self.config_entry is not None
            self.config_entry.async_start_reauth(self.hass)
            raise HomeAssistantError("Sign in to AC Infinity again") from err
        except (CloudError, TimeoutError) as err:
            await self.async_request_refresh()
            message = (
                str(err)
                if isinstance(err, CloudError)
                else "The fan did not confirm in time"
            )
            raise HomeAssistantError(message) from err
        except HomeAssistantError:
            await self.async_request_refresh()
            raise

    async def _apply(
        self, fan_id: str, state: FanState, changes: dict[str, int]
    ) -> None:
        """Skip redundant writes and allow the cloud's device readback to settle."""
        if all(state.controls.get(key) == value for key, value in changes.items()):
            return
        assert state.settings is not None
        await self.cloud.write(fan_id, state.device, state.settings, changes)
        async with asyncio.timeout(45):
            for delay in (1, 2, 4, 6):
                await asyncio.sleep(delay)
                state.settings = await self.cloud.settings(fan_id)
                if all(
                    state.controls.get(key) == value for key, value in changes.items()
                ):
                    return
        raise HomeAssistantError("The fan did not confirm the requested setting")
