"""Check that the device-page control and native fan stay in sync."""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

from custom_components.ac_infinity_room_fan.coordinator import FanState
from custom_components.ac_infinity_room_fan.fan import AcInfinityFan
from custom_components.ac_infinity_room_fan.select import FanMode


def test_fan_mode_selector_shares_presets_and_confirmed_state():
    async def run():
        fan_state = FanState(
            {"devName": "Test Fan", "online": 1},
            {"devSetting": {"powerState": 1}, "atType": 2},
        )
        coordinator = SimpleNamespace(
            data={"test-device": fan_state},
            last_update_success=True,
            change=AsyncMock(),
        )
        mode = FanMode(coordinator, "test-device", "fan_mode")
        fan = AcInfinityFan(coordinator, "test-device")
        assert mode.available
        assert (
            mode.options
            == fan.preset_modes
            == ["manual", "temperature_target", "ai_differential", "timer"]
        )
        assert mode.current_option == fan.preset_mode == "temperature_target"
        await mode.async_select_option("ai_differential")
        coordinator.change.assert_awaited_once_with(
            "test-device", {"atType": 4}, needs_power=True
        )
        assert mode.current_option == "temperature_target"
        fan_state.settings["atType"] = 4
        assert mode.current_option == fan.preset_mode == "ai_differential"

        fan_state.settings["devSetting"]["powerState"] = 0
        assert not mode.available

    asyncio.run(run())
