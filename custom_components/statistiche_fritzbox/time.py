"""Time: fascia oraria per gli avvisi vocali (erano gli input_datetime del pkg)."""

from __future__ import annotations

from datetime import time

from homeassistant.components.time import TimeEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, KEY_END, KEY_START
from .entity import FritzStatEntity

_ICONS = {KEY_START: "mdi:clock-start", KEY_END: "mdi:clock-end"}


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    c = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(NotifyTime(c, key) for key in _ICONS)


class NotifyTime(FritzStatEntity, TimeEntity):
    def __init__(self, coordinator, key: str) -> None:
        super().__init__(coordinator, key, "time")
        self._attr_icon = _ICONS[key]

    @property
    def native_value(self) -> time:
        return time.fromisoformat(self.coordinator.settings[self._key])

    async def async_set_value(self, value: time) -> None:
        await self.coordinator.async_set_setting(
            self._key, value.replace(microsecond=0).isoformat()
        )
