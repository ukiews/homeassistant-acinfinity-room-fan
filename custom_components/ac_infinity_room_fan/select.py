"""Temperature units shown on the fan's own display."""

from homeassistant.components.select import SelectEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import FanEntry
from .entity import RoomFanEntity, add_fan_entities

DISPLAY_UNITS = {0: "fahrenheit", 1: "celsius"}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: FanEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add a unit selector to each fan's panel settings."""
    add_fan_entities(
        entry,
        async_add_entities,
        lambda c, fan_id: [DisplayUnit(c, fan_id, "display_unit")],
    )


class DisplayUnit(RoomFanEntity, SelectEntity):
    """Display the temperature on the physical panel in °F or °C."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:thermometer"

    @property
    def options(self) -> list[str]:
        return list(DISPLAY_UNITS.values())

    @property
    def current_option(self) -> str | None:
        return DISPLAY_UNITS.get(self.controls.get("devCompany"))

    @property
    def available(self) -> bool:
        return super().available and self.current_option is not None

    async def async_select_option(self, option: str) -> None:
        value = next(code for code, unit in DISPLAY_UNITS.items() if unit == option)
        await self.coordinator.change(self.fan_id, {"devCompany": value})
