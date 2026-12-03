"""Measurements from both sides of the fan and its current operating status."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import EntityCategory, UnitOfTemperature, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import DIRECTIONS
from .coordinator import FanCoordinator, FanEntry
from .entity import RoomFanEntity, add_fan_entities


@dataclass(frozen=True, kw_only=True)
class FanSensorDescription(SensorEntityDescription):
    value: Callable


def _temperature(info, key):
    value = info.get(key)
    return value / 100 if isinstance(value, (int, float)) else None


def _last_report(info):
    value = info.get("lastDataTime")
    return (
        datetime.fromtimestamp(value, UTC)
        if isinstance(value, (int, float)) and value > 0
        else None
    )


SENSORS = (
    FanSensorDescription(
        key="room_1_temperature",
        value=lambda info: _temperature(info, "insideTemp"),
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        suggested_display_precision=1,
    ),
    FanSensorDescription(
        key="room_2_temperature",
        value=lambda info: _temperature(info, "outsideTemp"),
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        suggested_display_precision=1,
    ),
    FanSensorDescription(
        key="running_speed",
        value=lambda info: 0 if info.get("powerState") == 0 else info.get("speak"),
        icon="mdi:fan-speed-2",
    ),
    FanSensorDescription(
        key="airflow_direction",
        value=lambda info: DIRECTIONS.get(info.get("toward")),
        options=list(DIRECTIONS.values()),
        device_class=SensorDeviceClass.ENUM,
        icon="mdi:swap-horizontal",
    ),
    FanSensorDescription(
        key="remaining_time",
        value=lambda info: info.get("remainTime") if info.get("curMode") == 3 else 0,
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.SECONDS,
    ),
    FanSensorDescription(
        key="last_report",
        value=_last_report,
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: FanEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the room temperatures and operating data as sensors."""
    add_fan_entities(
        entry,
        async_add_entities,
        lambda c, fan_id: [FanSensor(c, fan_id, d) for d in SENSORS],
    )


class FanSensor(RoomFanEntity, SensorEntity):
    """A reading from the fan's device report."""

    _require_controls = False

    def __init__(
        self,
        coordinator: FanCoordinator,
        fan_id: str,
        description: FanSensorDescription,
    ) -> None:
        super().__init__(coordinator, fan_id, description.key)
        self.entity_description = description

    @property
    def native_value(self):
        return self.entity_description.value(self.readings)

    @property
    def extra_state_attributes(self):
        field = {
            "room_1_temperature": "insideRoomName",
            "room_2_temperature": "outsideRoomName",
        }.get(self.entity_description.key)
        return (
            {"room_name": self.readings[field]}
            if field and self.readings.get(field)
            else None
        )
