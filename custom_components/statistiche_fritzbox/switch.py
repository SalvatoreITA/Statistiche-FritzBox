"""Switch: canali di notifica (erano gli input_boolean del pkg)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    DOMAIN,
    KEY_NOTIFY_ALEXA,
    KEY_NOTIFY_GOOGLE,
    KEY_NOTIFY_IP,
    KEY_NOTIFY_PUSH,
)
from .entity import FritzStatEntity

_ICONS = {
    KEY_NOTIFY_PUSH: "mdi:cellphone-message",
    KEY_NOTIFY_GOOGLE: "mdi:google-assistant",
    KEY_NOTIFY_ALEXA: "mdi:account-voice",
    KEY_NOTIFY_IP: "mdi:earth-arrow-right",
}


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    c = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(SettingSwitch(c, key) for key in _ICONS)


class SettingSwitch(FritzStatEntity, SwitchEntity):
    """Impostazioni on/off persistenti."""

    def __init__(self, coordinator, key: str) -> None:
        super().__init__(coordinator, key, "switch")
        self._attr_icon = _ICONS[key]

    @property
    def is_on(self) -> bool:
        return bool(self.coordinator.settings[self._key])

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_setting(self._key, True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_setting(self._key, False)
