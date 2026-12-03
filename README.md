# AC Infinity Room Fan

<img src="custom_components/ac_infinity_room_fan/brand/icon.png" alt="Room fan icon" width="96" align="right">

A custom Home Assistant integration for the AC Infinity **AC-TWT6** through-wall fan. Connects to the AC Infinity app account over HTTPS and creates one Home Assistant device for each compatible fan.

## Controls and readings

| Entity | Function |
| --- | --- |
| Fan | Power, ten maximum speed levels, reversible airflow, and operating presets |
| Fan mode | Fixed speed, Temperature trigger, Balance, and Timer on the device page |
| Temperature target | Set the thermostat target while Temperature trigger is active |
| AI temperature differential | Set the threshold in degrees Fahrenheit of difference while Balance is active |
| Timer duration and remaining time | Set a one-shot timer in minutes and see the reported countdown |
| Room 1 and Room 2 temperatures | Independent measurements from each side, with the app's room labels in the sensor attributes |
| Running speed and airflow direction | Actual values reported by the device, including automatic changes in AI mode |
| Display controls | Brightness, backlight, keypress sound, and °F/°C for the physical display |
| Diagnostics | Cloud connection and time of the last device report |

The fan's speed slider sets its **maximum** speed. Use the Running speed sensor to see the actual level. Balance manages the direction automatically. Turn the fan on to change its mode. Temperature target, AI differential, and timer controls become available in their corresponding modes. The integration checks that settings were accepted by the device and refreshes telemetry once per minute.

## Install

Use Home Assistant 2026.11 or later. On **Settings → Marketplace → Custom repositories**, add `https://github.com/ukiews/homeassistant-acinfinity-room-fan` as an Integration, then install its latest release. Or copy the release's `custom_components/ac_infinity_room_fan` folder into your Home Assistant `custom_components` folder and restart Core.

Open **Settings → Devices & services → Add integration → AC Infinity Room Fan** and sign in with the AC Infinity app credentials. The fan must already be paired with the app and connected over Wi-Fi.

This integration uses AC Infinity's cloud. Pairing, firmware updates, and AC Infinity app automations remain in the vendor app.

## Credits

The AC-TWT6 request fields and action codes were adapted from [dalinicus/homeassistant-acinfinity #169](https://github.com/dalinicus/homeassistant-acinfinity/pull/169) by [tmeuze](https://github.com/tmeuze), including the dual-zone mapping in [#155](https://github.com/dalinicus/homeassistant-acinfinity/pull/155). See [LICENSE](LICENSE).
