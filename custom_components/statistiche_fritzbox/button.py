"""Button: riconnetti, riavvia, pulizia (erano gli script del pkg) e reset statistiche."""

from __future__ import annotations

from homeassistant.components.button import ButtonDeviceClass, ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    CONF_BTN_CLEANUP,
    CONF_BTN_REBOOT,
    CONF_BTN_RECONNECT,
    DOMAIN,
    KEY_BTN_CLEANUP,
    KEY_BTN_REBOOT,
    KEY_BTN_RECONNECT,
    KEY_BTN_RESET,
)
from .entity import FritzStatEntity

# chiave entità -> (sorgente, icona, device_class)
_COMMANDS = {
    KEY_BTN_RECONNECT: (CONF_BTN_RECONNECT, "mdi:connection", None),
    KEY_BTN_REBOOT: (CONF_BTN_REBOOT, "mdi:restart", ButtonDeviceClass.RESTART),
    KEY_BTN_CLEANUP: (CONF_BTN_CLEANUP, "mdi:broom", None),
}


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    c = hass.data[DOMAIN][entry.entry_id]
    entities: list[ButtonEntity] = [ResetButton(c)]
    entities += [
        CommandButton(c, key, *spec) for key, spec in _COMMANDS.items() if c.has(spec[0])
    ]
    async_add_entities(entities)


class CommandButton(FritzStatEntity, ButtonEntity):
    """Inoltra la pressione al pulsante dell'integrazione FRITZ!."""

    def __init__(self, coordinator, key: str, source: str, icon: str, device_class) -> None:
        super().__init__(coordinator, key, "button")
        self._source = source
        self._attr_icon = icon
        self._attr_device_class = device_class

    async def async_press(self) -> None:
        await self.coordinator.async_press_source(self._source)


class ResetButton(FritzStatEntity, ButtonEntity):
    _attr_icon = "mdi:restore"
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, KEY_BTN_RESET, "button")

    async def async_press(self) -> None:
        await self.coordinator.async_reset_stats()
