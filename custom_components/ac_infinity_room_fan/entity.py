"""Shared Home Assistant entity setup and confirmed device state."""

from collections.abc import Callable

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import FanCoordinator, FanEntry, FanState


def add_fan_entities(
    entry: FanEntry, add_entities: AddConfigEntryEntitiesCallback, factory: Callable
) -> None:
    """Add entities for devices as they first appear in the account."""
    coordinator = entry.runtime_data
    known: set[str] = set()

    def discover() -> None:
        new_ids = coordinator.data.keys() - known
        if new_ids:
            known.update(new_ids)
            add_entities(
                entity
                for fan_id in sorted(new_ids)
                for entity in factory(coordinator, fan_id)
            )

    entry.async_on_unload(coordinator.async_add_listener(discover))
    discover()


class RoomFanEntity(CoordinatorEntity[FanCoordinator]):
    """One entity on the standalone through-wall fan."""

    _attr_has_entity_name = True
    _require_controls = True

    def __init__(self, coordinator: FanCoordinator, fan_id: str, key: str) -> None:
        super().__init__(coordinator, context=fan_id)
        self.fan_id = fan_id
        self._attr_unique_id = f"{fan_id}_{key}"
        self._attr_translation_key = key
        state = coordinator.data[fan_id]
        device = state.device
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, fan_id)},
            manufacturer="AC Infinity",
            model="Through-wall fan",
            name=device.get("devName") or "AC Infinity Room Fan",
            sw_version=device.get("firmwareVersion")
            or state.info.get("firmwareVersion"),
            hw_version=device.get("hardwareVersion")
            or state.info.get("hardwareVersion"),
        )

    @property
    def fan_state(self) -> FanState | None:
        """Return fresh coordinator data, if the account still lists this fan."""
        return self.coordinator.data.get(self.fan_id)

    @property
    def readings(self):
        return self.fan_state.info if self.fan_state else {}

    @property
    def controls(self):
        return self.fan_state.controls if self.fan_state else {}

    @property
    def available(self) -> bool:
        state = self.fan_state
        return bool(
            super().available
            and state
            and state.online
            and (not self._require_controls or state.settings)
        )
