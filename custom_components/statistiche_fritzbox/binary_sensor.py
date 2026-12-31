"""Binary sensor: connessione internet e aggiornamento firmware."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import CONF_FIRMWARE, DOMAIN, KEY_CONNECTION, KEY_FW_UPDATE
from .entity import FritzStatEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    c = hass.data[DOMAIN][entry.entry_id]
    entities: list[BinarySensorEntity] = [ConnectionSensor(c)]
    if c.has(CONF_FIRMWARE):
        entities.append(FirmwareUpdateSensor(c))
    async_add_entities(entities)


class ConnectionSensor(FritzStatEntity, BinarySensorEntity):
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, KEY_CONNECTION, "binary_sensor")

    @property
    def available(self) -> bool:
        return self.coordinator.connected is not None

    @property
    def is_on(self) -> bool:
        return bool(self.coordinator.connected)


class FirmwareUpdateSensor(FritzStatEntity, BinarySensorEntity):
    _attr_device_class = BinarySensorDeviceClass.UPDATE

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, KEY_FW_UPDATE, "binary_sensor")

    @property
    def available(self) -> bool:
        return self.coordinator.firmware_update is not None

    @property
    def is_on(self) -> bool:
        return bool(self.coordinator.firmware_update)
