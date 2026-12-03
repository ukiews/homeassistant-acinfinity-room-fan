"""Test the standalone fan API without a live account or fan."""

import asyncio
from unittest.mock import AsyncMock

import pytest

from custom_components.ac_infinity_room_fan.client import (
    LOGIN,
    SETTINGS,
    FanCloud,
    SessionExpired,
    SettingsPending,
    payload,
)
from custom_components.ac_infinity_room_fan.coordinator import FanState
from custom_components.ac_infinity_room_fan.sensor import SENSORS

DEVICE = {
    "devName": "Test Fan",
    "online": 1,
    "deviceInfo": {
        "insideRoomName": "First zone",
        "outsideRoomName": "Second zone",
        "temperature": 1860,
        "insideTemp": 2692,
        "outsideTemp": 2522,
    },
}
SETTINGS_FIXTURE = {
    "devSetting": {"powerState": 1, "toward": 1, "keytoneSwitch": 1, "devLight": 3},
    "atType": 2,
    "onSpead": 4,
    "devHt": 21,
    "devHtf": 70,
    "portParamData": {"not_sent": True},
}


@pytest.mark.parametrize(
    ("changes", "action"),
    [
        ({"powerState": 0}, "[22]"),
        ({"toward": 0}, "[17]"),
        ({"onSpead": 6}, "[18]"),
        ({"atType": 1}, "[16]"),
        ({"devHt": 24, "devHtf": 75}, "[16,19]"),
        ({"atType": 3}, "[16,21]"),
        ({"atType": 4}, "[16,20]"),
    ],
)
def test_control_payload_preserves_related_settings(changes, action):
    result = payload("test-device", DEVICE, SETTINGS_FIXTURE, changes)
    assert result["modeAndSettingIdStr"] == action
    assert result["devId"] == "test-device"
    assert result["port"] == 0
    assert all(result[key] == value for key, value in changes.items())
    assert result["onSpead"] == changes.get("onSpead", SETTINGS_FIXTURE["onSpead"])
    assert "portParamData" not in result


def test_panel_payload_includes_names_and_omits_mode_fields():
    result = payload("test-device", DEVICE, SETTINGS_FIXTURE, {"keytoneSwitch": 0})
    assert result["modeAndSettingIdStr"] == "[32,33,37]"
    assert result["keytoneSwitch"] == 0
    assert result["devLight"] == 3
    assert result["devName"] == "Test Fan"
    assert result["insideRoomName"] == "First zone"
    assert result["outsideRoomName"] == "Second zone"
    assert "devHtf" not in result


def test_two_real_temperature_channels_ignore_unused_generic_temperature():
    state = FanState(DEVICE, SETTINGS_FIXTURE)
    sensors = {sensor.key: sensor for sensor in SENSORS}
    assert sensors["room_1_temperature"].value(state.info) == 26.92
    assert sensors["room_2_temperature"].value(state.info) == 25.22


def test_expired_session_reauthenticates_and_refreshes():
    async def run():
        cloud = FanCloud(AsyncMock(), "test@example.invalid", "password")
        cloud._request = AsyncMock(
            side_effect=[
                {"appId": "old"},
                SessionExpired(),
                {"appId": "new"},
                SETTINGS_FIXTURE,
            ]
        )
        assert await cloud.settings("test-device") == SETTINGS_FIXTURE
        calls = cloud._request.await_args_list
        assert [call.args[0] for call in calls] == [LOGIN, SETTINGS, LOGIN, SETTINGS]
        assert calls[-1].args[2] == "new"

    asyncio.run(run())


def test_settings_read_retries_pending_state_without_writing(monkeypatch):
    async def run():
        cloud = FanCloud(AsyncMock(), "test@example.invalid", "password")
        cloud._call = AsyncMock(
            side_effect=[SettingsPending, SettingsPending, SETTINGS_FIXTURE]
        )
        sleeper = AsyncMock()
        monkeypatch.setattr(
            "custom_components.ac_infinity_room_fan.client.asyncio.sleep", sleeper
        )
        assert await cloud.settings("test-device") == SETTINGS_FIXTURE
        assert [call.args for call in sleeper.await_args_list] == [(1,), (2,)]
        assert all(call.args[0] == SETTINGS for call in cloud._call.await_args_list)

    asyncio.run(run())


def test_translation_leaves_are_strings():
    """Home Assistant runs Python format-string validation on each translated leaf."""
    import json
    import string
    from pathlib import Path

    def leaves(value):
        for child in value.values():
            if isinstance(child, dict):
                yield from leaves(child)
            else:
                yield child

    root = Path(__file__).resolve().parents[1] / "custom_components/ac_infinity_room_fan"
    for path in (root / "strings.json", *sorted((root / "translations").glob("*.json"))):
        for translation in leaves(json.loads(path.read_text())):
            list(string.Formatter().parse(translation))
