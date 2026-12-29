"""Add candles: one at a time when they are discovered, or all together."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.components.bluetooth import (
    BluetoothServiceInfoBleak,
    async_discovered_service_info,
)
from homeassistant.config_entries import SOURCE_IMPORT, ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_ADDRESS
import homeassistant.helpers.config_validation as cv

from .protocol import DOMAIN, name, parse

CONF_CANDLES = "candles"


class TealightConfigFlow(ConfigFlow, domain=DOMAIN):
    """Add candles."""

    VERSION = 1

    async def async_step_bluetooth(
        self, discovery_info: BluetoothServiceInfoBleak
    ) -> ConfigFlowResult:
        """A new candle was heard."""
        await self.async_set_unique_id(discovery_info.address)
        self._abort_if_unique_id_configured()
        if parse(discovery_info.service_data) is None:
            return self.async_abort(reason="not_supported")
        self.context["title_placeholders"] = {"name": name(discovery_info.address)}
        return await self.async_step_bluetooth_confirm()

    async def async_step_bluetooth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask whether to add it."""
        assert self.unique_id
        if user_input is not None:
            return self._create(self.unique_id)
        self._set_confirm_only()
        return self.async_show_form(
            step_id="bluetooth_confirm",
            description_placeholders={"name": name(self.unique_id)},
        )

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show all new candles, to add them in one go."""
        errors = {}
        if user_input is not None:
            if addresses := user_input[CONF_CANDLES]:
                for address in addresses[1:]:  # a flow can add only one itself
                    self.hass.async_create_task(
                        self.hass.config_entries.flow.async_init(
                            DOMAIN,
                            context={"source": SOURCE_IMPORT},
                            data={CONF_ADDRESS: address},
                        )
                    )
                return await self.async_step_import({CONF_ADDRESS: addresses[0]})
            errors["base"] = "nothing_chosen"

        known = self._async_current_ids(include_ignore=False)
        found = {
            info.address: f"{name(info.address)} ({info.address})"
            for info in async_discovered_service_info(self.hass)
            if info.address not in known and parse(info.service_data)
        }
        if not found:
            return self.async_abort(reason="no_devices_found")
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_CANDLES, default=list(found)): cv.multi_select(
                        dict(sorted(found.items(), key=lambda item: item[1]))
                    )
                }
            ),
            errors=errors,
        )

    async def async_step_import(self, import_data: dict[str, Any]) -> ConfigFlowResult:
        """Add a candle that was chosen in the list."""
        address = import_data[CONF_ADDRESS]
        await self.async_set_unique_id(address, raise_on_progress=False)
        self._abort_if_unique_id_configured()
        return self._create(address)

    def _create(self, address: str) -> ConfigFlowResult:
        return self.async_create_entry(title=name(address), data={CONF_ADDRESS: address})
