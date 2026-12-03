"""Power, speed presets, and airflow direction for the room fan."""

from homeassistant.components.fan import (
    DIRECTION_FORWARD,
    DIRECTION_REVERSE,
    FanEntity,
    FanEntityFeature,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import DIRECTIONS, MODES
from .coordinator import FanCoordinator, FanEntry
from .entity import RoomFanEntity, add_fan_entities

PRESET_IDS = {name: value for value, name in MODES.items()}
POWER_FEATURES = FanEntityFeature.TURN_ON | FanEntityFeature.TURN_OFF


async def async_setup_entry(
    hass: HomeAssistant,
    entry: FanEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add a fan for each AC Infinity room fan."""
    add_fan_entities(
        entry, async_add_entities, lambda c, fan_id: [AcInfinityFan(c, fan_id)]
    )


class AcInfinityFan(RoomFanEntity, FanEntity):
    """Native control for the motor and its operating mode."""

    _attr_name = None
    _attr_icon = "mdi:fan"
    _attr_speed_count = 10

    def __init__(self, coordinator: FanCoordinator, fan_id: str) -> None:
        super().__init__(coordinator, fan_id, "fan")
        self._attr_preset_modes = list(MODES.values())

    @property
    def supported_features(self) -> FanEntityFeature:
        features = POWER_FEATURES | FanEntityFeature.SET_SPEED
        if self.is_on:
            features |= FanEntityFeature.PRESET_MODE
            if self.controls.get("atType") != 4:
                features |= FanEntityFeature.DIRECTION
        return features

    @property
    def is_on(self) -> bool | None:
        power_state = self.controls.get("powerState")
        return None if power_state is None else power_state == 1

    @property
    def percentage(self) -> int | None:
        limit = self.controls.get("onSpead")
        return (
            limit * 10
            if self.is_on and isinstance(limit, int)
            else (0 if self.is_on is False else None)
        )

    @property
    def preset_mode(self) -> str | None:
        return MODES.get(self.controls.get("atType")) if self.is_on else None

    @property
    def current_direction(self) -> str | None:
        # AI may change direction autonomously. Use live telemetry for that mode.
        source = (
            self.readings if self.preset_mode == "ai_differential" else self.controls
        )
        return DIRECTIONS.get(source.get("toward"))

    async def async_turn_on(
        self, percentage: int | None = None, preset_mode: str | None = None, **kwargs
    ) -> None:
        if percentage == 0:
            await self.async_turn_off()
            return
        if preset_mode is None and percentage is None:
            await self.coordinator.change(self.fan_id, {"powerState": 1})
            return
        mode = {"atType": PRESET_IDS[preset_mode]} if preset_mode is not None else {}
        speed = {"onSpead": (percentage + 9) // 10} if percentage is not None else {}
        await self.coordinator.change(
            self.fan_id,
            mode or speed,
            power_on_first=True,
            after_power=speed if mode else None,
        )

    async def async_turn_off(self, **kwargs) -> None:
        await self.coordinator.change(self.fan_id, {"powerState": 0})

    async def async_set_percentage(self, percentage: int) -> None:
        if percentage == 0:
            await self.async_turn_off()
            return
        level = (percentage + 9) // 10
        await self.coordinator.change(
            self.fan_id, {"onSpead": level}, power_on_first=True
        )

    async def async_set_preset_mode(self, preset_mode: str) -> None:
        await self.coordinator.change(
            self.fan_id, {"atType": PRESET_IDS[preset_mode]}, needs_power=True
        )

    async def async_set_direction(self, direction: str) -> None:
        level = {DIRECTION_FORWARD: 0, DIRECTION_REVERSE: 1}[direction]
        await self.coordinator.change(
            self.fan_id, {"toward": level}, needs_power=True, manual_direction=True
        )
