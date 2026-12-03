"""Show whether a room fan can reach the AC Infinity cloud."""

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import FanEntry
from .entity import RoomFanEntity, add_fan_entities


async def async_setup_entry(
    hass: HomeAssistant,
    entry: FanEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the cloud connection indicator."""
    add_fan_entities(
        entry,
        async_add_entities,
        lambda c, fan_id: [FanConnectivity(c, fan_id, "connectivity")],
    )


class FanConnectivity(RoomFanEntity, BinarySensorEntity):
    """Cloud connection status reported for this device."""

    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def available(self) -> bool:
        return self.coordinator.last_update_success and self.fan_state is not None

    @property
    def is_on(self) -> bool | None:
        return self.fan_state.online if self.fan_state else None
