"""Statistiche FritzBox — DomHouse.it.

Una voce di configurazione per ogni FritzBox: si appoggia alle entità
dell'integrazione ufficiale FRITZ!Box Tools e ci costruisce sopra sensori
calcolati, statistiche, comandi e notifiche.
"""

from __future__ import annotations

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.storage import Store

from .const import DOMAIN, PLATFORMS, SERVICE_RESET, STORAGE_VERSION
from .coordinator import FritzStatCoordinator

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

RESET_SCHEMA = vol.Schema({vol.Optional("config_entry_id"): cv.string})


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Registra il servizio di reset (una volta sola per tutto il dominio)."""
    hass.data.setdefault(DOMAIN, {})

    async def _reset(call: ServiceCall) -> None:
        entry_id = call.data.get("config_entry_id")
        for eid, coordinator in hass.data[DOMAIN].items():
            if entry_id in (None, eid):
                await coordinator.async_reset_stats()

    hass.services.async_register(DOMAIN, SERVICE_RESET, _reset, schema=RESET_SCHEMA)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    coordinator = FritzStatCoordinator(hass, entry)
    await coordinator.async_setup()
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if ok:
        coordinator: FritzStatCoordinator = hass.data[DOMAIN].pop(entry.entry_id)
        await coordinator.async_shutdown()
    return ok


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """FritzBox eliminato: via anche i dati salvati."""
    await Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}").async_remove()


async def _async_reload(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)
