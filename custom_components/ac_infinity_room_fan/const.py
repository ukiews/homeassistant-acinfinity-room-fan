"""Constants for the AC Infinity room fan."""

DOMAIN = "ac_infinity_room_fan"

MODES = {1: "manual", 2: "temperature_target", 4: "ai_differential", 3: "timer"}
MODE_IDS = {name: value for value, name in MODES.items()}
DIRECTIONS = {0: "forward", 1: "reverse"}
