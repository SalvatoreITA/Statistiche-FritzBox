"""Config flow: una voce per ogni FritzBox.

Passo 1: nome + FritzBox (voce dell'integrazione ufficiale FRITZ!Box Tools).
Passo 2: entità sorgente, già compilate in automatico e modificabili.
Niente più "sostituisci 7590 con il tuo modello".
"""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers import entity_registry as er, selector
from homeassistant.util import slugify

from .const import CONF_CONNECTION, CONF_FRITZ_ENTRY, CONF_NAME, DOMAIN, SOURCES

DEFAULT_NAME = "FritzBox"


@callback
def detect_entities(hass: HomeAssistant, fritz_entry_id: str | None) -> dict[str, str]:
    """Trova le entità del FritzBox scelto guardando lo unique_id."""
    if not fritz_entry_id:
        return {}
    registry = er.async_get(hass)
    found: dict[str, str] = {}
    for ent in er.async_entries_for_config_entry(registry, fritz_entry_id):
        if ent.disabled:
            continue
        unique_id = str(ent.unique_id)
        for conf, (domain, key) in SOURCES.items():
            if conf in found or ent.domain != domain:
                continue
            if key is None or unique_id.endswith(f"-{key}") or ent.translation_key == key:
                found[conf] = ent.entity_id
    return found


def _entities_schema(suggested: dict[str, Any]) -> vol.Schema:
    fields: dict = {}
    for conf, (domain, _key) in SOURCES.items():
        marker = vol.Required if conf == CONF_CONNECTION else vol.Optional
        description = (
            {"suggested_value": suggested[conf]} if suggested.get(conf) else None
        )
        fields[marker(conf, description=description)] = selector.EntitySelector(
            selector.EntitySelectorConfig(domain=domain)
        )
    return vol.Schema(fields)


class FritzStatConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Aggiunge un FritzBox."""

    VERSION = 1

    def __init__(self) -> None:
        self._name: str = DEFAULT_NAME
        self._fritz_entry: str | None = None

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            name = user_input[CONF_NAME].strip()
            if not name:
                errors[CONF_NAME] = "nome_vuoto"
            else:
                await self.async_set_unique_id(slugify(name))
                self._abort_if_unique_id_configured()
                self._name = name
                self._fritz_entry = user_input.get(CONF_FRITZ_ENTRY)
                return await self.async_step_entita()

        schema = vol.Schema(
            {
                vol.Required(
                    CONF_NAME, default=(user_input or {}).get(CONF_NAME, DEFAULT_NAME)
                ): selector.TextSelector(),
                vol.Optional(CONF_FRITZ_ENTRY): selector.ConfigEntrySelector(
                    selector.ConfigEntrySelectorConfig(integration="fritz")
                ),
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    async def async_step_entita(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        if user_input is not None:
            data = {CONF_NAME: self._name, **user_input}
            if self._fritz_entry:
                data[CONF_FRITZ_ENTRY] = self._fritz_entry
            return self.async_create_entry(title=self._name, data=data)

        suggested = detect_entities(self.hass, self._fritz_entry)
        return self.async_show_form(
            step_id="entita", data_schema=_entities_schema(suggested)
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> FritzStatOptionsFlow:
        return FritzStatOptionsFlow(config_entry)


class FritzStatOptionsFlow(config_entries.OptionsFlow):
    """Cambia le entità sorgente di un FritzBox esistente."""

    def __init__(self, config_entry: ConfigEntry) -> None:
        self._entry = config_entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        current = self._entry.options or self._entry.data
        return self.async_show_form(
            step_id="init", data_schema=_entities_schema(dict(current))
        )
