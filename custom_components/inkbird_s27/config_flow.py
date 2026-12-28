"""Discover or choose an Inkbird S27 before listening."""

import voluptuous as vol

from homeassistant.components import bluetooth
from homeassistant.config_entries import ConfigFlow, OptionsFlow
from homeassistant.const import CONF_ADDRESS
from homeassistant.core import callback
from homeassistant.helpers.selector import NumberSelector, NumberSelectorConfig, NumberSelectorMode

from . import CONF_REFRESH, DEFAULT_REFRESH, DOMAIN
from .decoder import decode, is_candidate, normalize_address

MANUAL = "manual"


def _label(info) -> str:
    """Use only a single raw packet for the optional temperature preview."""
    parts = ["S27", info.address]
    if info.rssi is not None and info.rssi != 127:
        parts.append(f"{info.rssi} dBm")
    values = decode(info.raw)
    if values is not None and values.pit is not None:
        parts.append(f"Pit {values.pit:.1f} °C")
    return " · ".join(parts)


class InkbirdFlow(ConfigFlow, domain=DOMAIN):
    """One entry per controller, including those seen only by listening proxies."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return InkbirdOptions()

    async def async_step_bluetooth(self, discovery_info):
        """Require an explicit confirmation even for automatic discovery."""
        address = normalize_address(discovery_info.address)
        if not address or not is_candidate(discovery_info):
            return self.async_abort(reason="not_supported")
        await self.async_set_unique_id(address)
        self._abort_if_unique_id_configured()
        self.context["title_placeholders"] = {"name": f"Inkbird S27 {address}"}
        self._label = _label(discovery_info)
        return await self.async_step_bluetooth_confirm()

    async def async_step_bluetooth_confirm(self, user_input=None):
        if user_input is None:
            return self.async_show_form(
                step_id="bluetooth_confirm", description_placeholders={"device": self._label}
            )
        return self._create()

    async def async_step_user(self, user_input=None):
        """Let users pick an advertised MAC or enter an offline one."""
        if user_input is not None:
            selected = user_input[CONF_ADDRESS]
            if selected == MANUAL:
                return await self.async_step_manual()
            return await self._select(selected)
        configured = self._async_current_ids(include_ignore=False)
        choices = {}
        for info in bluetooth.async_discovered_service_info(self.hass, False):
            address = normalize_address(info.address)
            if address and address not in configured and is_candidate(info):
                choices[address] = _label(info)
        if not choices:
            return await self.async_step_manual()
        choices[MANUAL] = "Enter a Bluetooth address manually"
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({vol.Required(CONF_ADDRESS): vol.In(choices)}),
        )

    async def async_step_manual(self, user_input=None):
        errors = {}
        if user_input is not None:
            address = normalize_address(user_input[CONF_ADDRESS])
            if address:
                return await self._select(address)
            errors[CONF_ADDRESS] = "invalid_address"
        return self.async_show_form(
            step_id="manual", errors=errors,
            data_schema=vol.Schema({vol.Required(CONF_ADDRESS): str}),
        )

    async def _select(self, address):
        await self.async_set_unique_id(address, raise_on_progress=False)
        self._abort_if_unique_id_configured()
        return self._create()

    @callback
    def _create(self):
        address = self.unique_id
        return self.async_create_entry(
            title=f"Inkbird S27 {address[-5:]}", data={CONF_ADDRESS: address}
        )


class InkbirdOptions(OptionsFlow):
    """Adjust repeat sampling without disconnecting the BLE listener."""

    async def async_step_init(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(title="", data={
                **self.config_entry.options, CONF_REFRESH: int(user_input[CONF_REFRESH])
            })
        current = self.config_entry.options.get(CONF_REFRESH, DEFAULT_REFRESH)
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema({
                vol.Required(CONF_REFRESH, default=current): NumberSelector(
                    NumberSelectorConfig(
                        min=0, max=3600, step=1, unit_of_measurement="s",
                        mode=NumberSelectorMode.BOX,
                    )
                )
            }),
        )
