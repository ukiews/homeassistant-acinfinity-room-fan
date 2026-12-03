"""Fan setpoints and panel brightness."""

from dataclasses import dataclass

from homeassistant.components.number import (
    NumberDeviceClass,
    NumberEntity,
    NumberEntityDescription,
)
from homeassistant.const import EntityCategory, UnitOfTemperature, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import FanCoordinator, FanEntry
from .entity import RoomFanEntity, add_fan_entities


@dataclass(frozen=True, kw_only=True)
class FanNumberDescription(NumberEntityDescription):
    api_key: str
    factor: int = 1
    required_mode: int | None = None


NUMBERS = (
    FanNumberDescription(
        key="temperature_target",
        api_key="devHtf",
        required_mode=2,
        native_min_value=32,
        native_max_value=104,
        native_step=1,
        device_class=NumberDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.FAHRENHEIT,
    ),
    FanNumberDescription(
        key="ai_differential",
        api_key="targetHumi",
        required_mode=4,
        native_min_value=1,
        native_max_value=10,
        native_step=1,
        native_unit_of_measurement="Δ°F",
        icon="mdi:thermometer-chevron-up",
    ),
    FanNumberDescription(
        key="timer_duration",
        api_key="acitveTimerOff",
        factor=60,
        required_mode=3,
        native_min_value=1,
        native_max_value=480,
        native_step=1,
        device_class=NumberDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.MINUTES,
    ),
    FanNumberDescription(
        key="display_brightness",
        api_key="devLight",
        native_min_value=1,
        native_max_value=3,
        native_step=1,
        entity_category=EntityCategory.CONFIG,
        icon="mdi:brightness-6",
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: FanEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the settings accepted by the standalone fan."""
    add_fan_entities(
        entry,
        async_add_entities,
        lambda c, fan_id: [FanNumber(c, fan_id, d) for d in NUMBERS],
    )


class FanNumber(RoomFanEntity, NumberEntity):
    """A confirmed numeric device setting."""

    def __init__(
        self,
        coordinator: FanCoordinator,
        fan_id: str,
        description: FanNumberDescription,
    ) -> None:
        super().__init__(coordinator, fan_id, description.key)
        self.entity_description = description

    @property
    def available(self) -> bool:
        mode = self.entity_description.required_mode
        return (
            super().available
            and self.native_value is not None
            and (
                mode is None
                or (
                    self.controls.get("powerState") == 1
                    and self.controls.get("atType") == mode
                )
            )
        )

    @property
    def native_value(self) -> float | None:
        value = self.controls.get(self.entity_description.api_key)
        return (
            value / self.entity_description.factor
            if isinstance(value, (int, float))
            else None
        )

    async def async_set_native_value(self, value: float) -> None:
        desc = self.entity_description
        changes = {desc.api_key: round(value) * desc.factor}
        if desc.key == "temperature_target":
            changes["devHt"] = round((changes["devHtf"] - 32) * 5 / 9)
        await self.coordinator.change(
            self.fan_id,
            changes,
            required_mode=desc.required_mode,
            needs_power=desc.required_mode is not None,
        )
