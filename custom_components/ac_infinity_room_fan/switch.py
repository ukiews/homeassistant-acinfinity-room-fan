"""Switches for the room fan display and its button tones."""

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import FanCoordinator, FanEntry
from .entity import RoomFanEntity, add_fan_entities

SWITCHES = (
    ("backlight", "backlightSwitch", "mdi:monitor-shimmer"),
    ("keypress_sound", "keytoneSwitch", "mdi:volume-medium"),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: FanEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add panel switches for each room fan."""
    add_fan_entities(
        entry,
        async_add_entities,
        lambda c, fan_id: [FanSwitch(c, fan_id, *row) for row in SWITCHES],
    )


class FanSwitch(RoomFanEntity, SwitchEntity):
    """A display setting on the fan."""

    _attr_entity_category = EntityCategory.CONFIG

    def __init__(
        self,
        coordinator: FanCoordinator,
        fan_id: str,
        key: str,
        api_key: str,
        icon: str,
    ) -> None:
        super().__init__(coordinator, fan_id, key)
        self.api_key = api_key
        self._attr_icon = icon

    @property
    def is_on(self) -> bool | None:
        value = self.controls.get(self.api_key)
        return None if value is None else value == 1

    @property
    def available(self) -> bool:
        return super().available and self.is_on is not None

    async def async_turn_on(self, **kwargs) -> None:
        await self.coordinator.change(self.fan_id, {self.api_key: 1})

    async def async_turn_off(self, **kwargs) -> None:
        await self.coordinator.change(self.fan_id, {self.api_key: 0})
