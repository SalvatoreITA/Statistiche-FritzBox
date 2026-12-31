"""Sensori: stato, IP, velocità, portante, linea DSL, firmware, statistiche."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfDataRate, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    CONF_ATT_DOWN,
    CONF_ATT_UP,
    CONF_CONNECTION_UPTIME,
    CONF_DOWNLOAD,
    CONF_FIRMWARE,
    CONF_IP,
    CONF_LAST_REBOOT,
    CONF_LINK_DOWN,
    CONF_LINK_UP,
    CONF_NOISE_DOWN,
    CONF_NOISE_UP,
    CONF_UPLOAD,
    DOMAIN,
    KEY_ATT_DOWN,
    KEY_ATT_UP,
    KEY_CONNECTED_SINCE,
    KEY_DOWNLOAD,
    KEY_DOWNLOAD_MB,
    KEY_DROPS_TODAY,
    KEY_DROPS_TOTAL,
    KEY_FW_INSTALLED,
    KEY_FW_LATEST,
    KEY_IP,
    KEY_IP_CHANGES,
    KEY_LAST_DROP,
    KEY_LAST_DROP_DURATION,
    KEY_LAST_IP_CHANGE,
    KEY_LAST_REBOOT,
    KEY_LINK_DOWN,
    KEY_LINK_UP,
    KEY_NOISE_DOWN,
    KEY_NOISE_UP,
    KEY_RESET_DATE,
    KEY_STATUS,
    KEY_UPLOAD,
    KEY_UPLOAD_MB,
    STATUS_OPTIONS,
)
from .coordinator import FritzStatCoordinator
from .entity import FritzStatEntity
from .util import format_duration

MBIT = UnitOfDataRate.MEGABITS_PER_SECOND
MBYTE = UnitOfDataRate.MEGABYTES_PER_SECOND
MEAS = SensorStateClass.MEASUREMENT


@dataclass(frozen=True, kw_only=True)
class FritzSensorDescription(SensorEntityDescription):
    """Descrizione sensore: da dove legge e (se serve) quale sorgente richiede."""

    value_fn: Callable[[FritzStatCoordinator], Any]
    source: str | None = None  # creato solo se questa sorgente è configurata


def _rate(key: str, source: str, icon: str, megabyte: bool = False) -> FritzSensorDescription:
    return FritzSensorDescription(
        key=key,
        source=source,
        icon=icon,
        device_class=SensorDeviceClass.DATA_RATE,
        native_unit_of_measurement=MBYTE if megabyte else MBIT,
        state_class=MEAS,
        suggested_display_precision=2,
        value_fn=(lambda c: c.rate_mb(source)) if megabyte else (lambda c: c.rate_mbit(source)),
    )


def _db(key: str, source: str, icon: str) -> FritzSensorDescription:
    return FritzSensorDescription(
        key=key,
        source=source,
        icon=icon,
        native_unit_of_measurement="dB",
        state_class=MEAS,
        value_fn=lambda c: c.value(source),
    )


def _timestamp(key: str, icon: str, value_fn, source: str | None = None) -> FritzSensorDescription:
    return FritzSensorDescription(
        key=key,
        source=source,
        icon=icon,
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=value_fn,
    )


SENSORS: tuple[FritzSensorDescription, ...] = (
    FritzSensorDescription(
        key=KEY_IP, source=CONF_IP, icon="mdi:earth", value_fn=lambda c: c.external_ip
    ),
    # --- velocità effettiva
    _rate(KEY_DOWNLOAD, CONF_DOWNLOAD, "mdi:arrow-down-bold"),
    _rate(KEY_UPLOAD, CONF_UPLOAD, "mdi:arrow-up-bold"),
    _rate(KEY_DOWNLOAD_MB, CONF_DOWNLOAD, "mdi:speedometer", megabyte=True),
    _rate(KEY_UPLOAD_MB, CONF_UPLOAD, "mdi:speedometer", megabyte=True),
    # --- portante agganciata
    _rate(KEY_LINK_DOWN, CONF_LINK_DOWN, "mdi:arrow-down-bold-outline"),
    _rate(KEY_LINK_UP, CONF_LINK_UP, "mdi:arrow-up-bold-outline"),
    # --- linea (solo ADSL/VDSL)
    _db(KEY_NOISE_DOWN, CONF_NOISE_DOWN, "mdi:download-network-outline"),
    _db(KEY_NOISE_UP, CONF_NOISE_UP, "mdi:upload-network-outline"),
    _db(KEY_ATT_DOWN, CONF_ATT_DOWN, "mdi:signal-variant"),
    _db(KEY_ATT_UP, CONF_ATT_UP, "mdi:signal-variant"),
    # --- uptime
    _timestamp(KEY_LAST_REBOOT, "mdi:restart", lambda c: c.last_reboot, CONF_LAST_REBOOT),
    _timestamp(
        KEY_CONNECTED_SINCE, "mdi:lan-connect", lambda c: c.connected_since, CONF_CONNECTION_UPTIME
    ),
    # --- firmware
    FritzSensorDescription(
        key=KEY_FW_INSTALLED,
        source=CONF_FIRMWARE,
        icon="mdi:chip",
        value_fn=lambda c: c.firmware_installed,
    ),
    FritzSensorDescription(
        key=KEY_FW_LATEST,
        source=CONF_FIRMWARE,
        icon="mdi:update",
        value_fn=lambda c: c.firmware_latest,
    ),
    # --- statistiche (sempre presenti)
    FritzSensorDescription(
        key=KEY_DROPS_TODAY,
        icon="mdi:lan-disconnect",
        native_unit_of_measurement="disconnessioni",
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda c: c.stats["disconnessioni_oggi"],
    ),
    FritzSensorDescription(
        key=KEY_DROPS_TOTAL,
        icon="mdi:counter",
        native_unit_of_measurement="disconnessioni",
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda c: c.stats["disconnessioni_totali"],
    ),
    _timestamp(
        KEY_LAST_DROP, "mdi:clock-alert-outline", lambda c: c.stat_datetime("ultima_disconnessione")
    ),
    FritzSensorDescription(
        key=KEY_IP_CHANGES,
        icon="mdi:swap-horizontal",
        native_unit_of_measurement="cambi",
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda c: c.stats["cambi_ip"],
    ),
    _timestamp(
        KEY_LAST_IP_CHANGE, "mdi:earth-arrow-right", lambda c: c.stat_datetime("ultimo_cambio_ip")
    ),
    _timestamp(KEY_RESET_DATE, "mdi:calendar-refresh", lambda c: c.stat_datetime("data_reset")),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    c: FritzStatCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities: list[SensorEntity] = [StatusSensor(c), DropDurationSensor(c)]
    entities += [
        FritzSensor(c, desc) for desc in SENSORS if desc.source is None or c.has(desc.source)
    ]
    async_add_entities(entities)


class FritzSensor(FritzStatEntity, SensorEntity):
    """Sensore generico guidato dalla descrizione."""

    entity_description: FritzSensorDescription

    def __init__(self, coordinator: FritzStatCoordinator, desc: FritzSensorDescription) -> None:
        super().__init__(coordinator, desc.key, "sensor")
        self.entity_description = desc

    @property
    def native_value(self) -> Any:
        return self.entity_description.value_fn(self.coordinator)


class StatusSensor(FritzStatEntity, SensorEntity):
    """Stato della connessione + riepilogo completo negli attributi (per la card).

    È l'equivalente del vecchio `sensor.fritzbox` del pkg.
    """

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = STATUS_OPTIONS
    _attr_icon = "mdi:router-wireless"

    def __init__(self, coordinator: FritzStatCoordinator) -> None:
        super().__init__(coordinator, KEY_STATUS, "sensor")

    @property
    def native_value(self) -> str:
        return self.coordinator.status

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        c = self.coordinator
        s = c.stats
        reboot = c.last_reboot
        since = c.connected_since
        return {
            "dispositivo": c.device_name,
            "ip": c.external_ip or s["ip"],
            "ip_precedente": s["ip_precedente"],
            "ultimo_riavvio": reboot.isoformat() if reboot else None,
            "connessione_attiva_dal": since.isoformat() if since else None,
            "firmware_installato": c.firmware_installed,
            "firmware_disponibile": c.firmware_latest,
            "aggiornamento_disponibile": c.firmware_update,
            "download": c.rate_mbit(CONF_DOWNLOAD),
            "upload": c.rate_mbit(CONF_UPLOAD),
            "portante_download": c.rate_mbit(CONF_LINK_DOWN),
            "portante_upload": c.rate_mbit(CONF_LINK_UP),
            "rumore_download": c.value(CONF_NOISE_DOWN),
            "rumore_upload": c.value(CONF_NOISE_UP),
            "attenuazione_download": c.value(CONF_ATT_DOWN),
            "attenuazione_upload": c.value(CONF_ATT_UP),
            "disconnessioni_oggi": s["disconnessioni_oggi"],
            "disconnessioni_totali": s["disconnessioni_totali"],
            "ultima_disconnessione": s["ultima_disconnessione"],
            "durata_ultima_disconnessione": format_duration(s["durata_ultima"]),
            "cambi_ip": s["cambi_ip"],
            "ultimo_cambio_ip": s["ultimo_cambio_ip"],
            "data_reset": s["data_reset"],
        }


class DropDurationSensor(FritzStatEntity, SensorEntity):
    """Quanto è durata l'ultima disconnessione."""

    _attr_device_class = SensorDeviceClass.DURATION
    _attr_native_unit_of_measurement = UnitOfTime.SECONDS
    _attr_icon = "mdi:timer-alert-outline"

    def __init__(self, coordinator: FritzStatCoordinator) -> None:
        super().__init__(coordinator, KEY_LAST_DROP_DURATION, "sensor")

    @property
    def native_value(self) -> int | None:
        return self.coordinator.stats["durata_ultima"]

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"formattato": format_duration(self.coordinator.stats["durata_ultima"])}
