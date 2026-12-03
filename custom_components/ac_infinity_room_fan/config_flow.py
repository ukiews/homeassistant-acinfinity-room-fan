"""Sign-in and reauthentication for AC Infinity."""

import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_EMAIL, CONF_PASSWORD
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .client import CloudError, FanCloud, InvalidAuth
from .const import DOMAIN


class RoomFanConfigFlow(ConfigFlow, domain=DOMAIN):
    """Connect a Wi-Fi fan through its AC Infinity app account."""

    async def async_step_user(self, user_input=None) -> ConfigFlowResult:
        """Validate the credentials and check for a room fan."""
        return await self._sign_in("user", user_input)

    async def async_step_reauth(self, entry_data) -> ConfigFlowResult:
        """Ask for an updated password."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input=None) -> ConfigFlowResult:
        """Validate credentials for the original account."""
        return await self._sign_in("reauth_confirm", user_input)

    async def _sign_in(self, step_id, user_input) -> ConfigFlowResult:
        reauth = self._get_reauth_entry() if step_id == "reauth_confirm" else None
        errors = {}
        if user_input is not None:
            email = (
                reauth.data[CONF_EMAIL] if reauth else user_input[CONF_EMAIL].strip()
            )
            data = {CONF_EMAIL: email, CONF_PASSWORD: user_input[CONF_PASSWORD]}
            cloud = FanCloud(
                async_get_clientsession(self.hass), email, data[CONF_PASSWORD]
            )
            try:
                fans = await cloud.fans()
            except InvalidAuth:
                errors["base"] = "invalid_auth"
            except CloudError:
                errors["base"] = "cannot_connect"
            else:
                if reauth:
                    return self.async_update_reload_and_abort(reauth, data_updates=data)
                if fans:
                    await self.async_set_unique_id(email.casefold())
                    self._abort_if_unique_id_configured()
                    return self.async_create_entry(
                        title="AC Infinity Room Fan", data=data
                    )
                errors["base"] = "no_devices"

        fields = {}
        if not reauth:
            fields[vol.Required(CONF_EMAIL)] = TextSelector(
                TextSelectorConfig(type=TextSelectorType.EMAIL)
            )
        fields[vol.Required(CONF_PASSWORD)] = TextSelector(
            TextSelectorConfig(type=TextSelectorType.PASSWORD)
        )
        return self.async_show_form(
            step_id=step_id, data_schema=vol.Schema(fields), errors=errors
        )
