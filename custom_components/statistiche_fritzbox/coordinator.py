"""Coordinator di Statistiche FritzBox.

Sulla falsariga di Batterie / Elettrodomestici / Ricarica: un coordinator per
ogni FritzBox legge le entità dell'integrazione ufficiale FRITZ!Box Tools,
calcola i valori (Mbit/s, MB/s, portante...) e PERSISTE su Store sia le
impostazioni regolabili a runtime sia le statistiche (disconnessioni, cambi IP),
così tutto sopravvive ai riavvii.
Le entità sono CoordinatorEntity che leggono da qui e scrivono tramite i setter.

Le notifiche non stanno qui: il coordinator lancia l'evento
`statistiche_fritzbox_evento` con già dentro titolo, messaggi, canali abilitati
e fascia oraria, e un unico blueprint le smista su push/Google/Alexa.
"""

from __future__ import annotations

from datetime import datetime, time, timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_OFF, STATE_ON
from homeassistant.core import (
    CALLBACK_TYPE,
    Event,
    EventStateChangedData,
    HomeAssistant,
    State,
    callback,
)
from homeassistant.helpers.event import (
    async_call_later,
    async_track_state_change_event,
    async_track_time_change,
)
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util, slugify

from .const import (
    CONF_CONNECTION,
    CONF_CONNECTION_UPTIME,
    CONF_FIRMWARE,
    CONF_IP,
    CONF_LAST_REBOOT,
    CONF_LINK_DOWN,
    CONF_LINK_UP,
    CONF_NAME,
    DEFAULT_SETTINGS,
    DOMAIN,
    EVENT_FRITZ,
    EVENT_TYPE_IP,
    EVENT_TYPE_ONLINE,
    KEY_END,
    KEY_NOTIFY_ALEXA,
    KEY_NOTIFY_GOOGLE,
    KEY_NOTIFY_IP,
    KEY_NOTIFY_PUSH,
    KEY_START,
    NOTIFY_DELAY_SECONDS,
    SOURCES,
    STATUS_OFFLINE,
    STATUS_ONLINE,
    STATUS_UNAVAILABLE,
    STORAGE_VERSION,
)
from .util import format_duration, to_float, to_mbit, valid_ip

_LOGGER = logging.getLogger(__name__)

DEFAULT_STATS: dict[str, Any] = {
    "disconnessioni_oggi": 0,
    "disconnessioni_totali": 0,
    "giorno": None,  # "YYYY-MM-DD" a cui si riferisce "oggi"
    "ultima_disconnessione": None,  # ISO
    "ultimo_ripristino": None,  # ISO
    "durata_ultima": None,  # secondi
    "ultimo_stato": None,  # True = online, False = offline
    "ip": None,
    "ip_precedente": None,
    "cambi_ip": 0,
    "ultimo_cambio_ip": None,  # ISO
    "data_reset": None,  # ISO
}


class FritzStatCoordinator(DataUpdateCoordinator[None]):
    """Logica e stato di UN FritzBox."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(
            hass, _LOGGER, config_entry=entry, name=f"{DOMAIN}_{entry.entry_id}"
        )
        self.entry = entry
        self.entry_id = entry.entry_id
        self._store: Store = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}")
        self.settings: dict[str, Any] = dict(DEFAULT_SETTINGS)
        self.stats: dict[str, Any] = dict(DEFAULT_STATS)
        self._online_timer: CALLBACK_TYPE | None = None
        self._ip_timer: CALLBACK_TYPE | None = None
        self._unsubs: list[CALLBACK_TYPE] = []

    # ------------------------------------------------------------------ config
    @property
    def device_name(self) -> str:
        return self.entry.data[CONF_NAME]

    @property
    def slug(self) -> str:
        return slugify(self.device_name)

    def source(self, conf: str) -> str | None:
        """Entity_id sorgente (le opzioni, se presenti, sostituiscono i dati)."""
        data = self.entry.options or self.entry.data
        return data.get(conf) or None

    def has(self, conf: str) -> bool:
        return self.source(conf) is not None

    # ------------------------------------------------------------------ setup
    async def async_setup(self) -> None:
        stored = await self._store.async_load() or {}
        self.settings.update(stored.get("settings", {}))
        self.stats.update(stored.get("stats", {}))
        if self.stats["data_reset"] is None:
            self.stats["data_reset"] = dt_util.now().isoformat()
        self._rollover(dt_util.now())

        sources = [eid for conf in SOURCES if (eid := self.source(conf))]
        self._unsubs.append(
            async_track_state_change_event(self.hass, sources, self._on_source_change)
        )
        self._unsubs.append(
            async_track_time_change(
                self.hass, self._on_midnight, hour=0, minute=0, second=0
            )
        )

        # Allinea lo stato a quello attuale (senza notifiche)
        self._handle_connection(None)
        self._handle_ip(notify=False)
        self._save()

    async def async_shutdown(self) -> None:
        self._cancel_online_timer()
        if self._ip_timer is not None:
            self._ip_timer()
            self._ip_timer = None
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()
        await self._store.async_save(self._data_to_save())
        await super().async_shutdown()

    async def _async_update_data(self) -> None:
        return None

    # ------------------------------------------------------------- persistenza
    def _data_to_save(self) -> dict[str, Any]:
        return {"settings": self.settings, "stats": self.stats}

    @callback
    def _save(self) -> None:
        self._store.async_delay_save(self._data_to_save, 1)

    @callback
    def _publish(self) -> None:
        self._save()
        self.async_update_listeners()

    async def async_set_setting(self, key: str, value: Any) -> None:
        self.settings[key] = value
        self._publish()

    # ------------------------------------------------------------ letture HA
    def _state(self, conf: str) -> State | None:
        entity_id = self.source(conf)
        if entity_id is None:
            return None
        state = self.hass.states.get(entity_id)
        if state is None or state.state in ("unknown", "unavailable"):
            return None
        return state

    @property
    def connected(self) -> bool | None:
        """True online, False offline, None sorgente non disponibile."""
        state = self._state(CONF_CONNECTION)
        if state is None or state.state not in (STATE_ON, STATE_OFF):
            return None
        return state.state == STATE_ON

    @property
    def status(self) -> str:
        connected = self.connected
        if connected is None:
            return STATUS_UNAVAILABLE
        return STATUS_ONLINE if connected else STATUS_OFFLINE

    @property
    def external_ip(self) -> str | None:
        state = self._state(CONF_IP)
        return valid_ip(state.state) if state else None

    def value(self, conf: str) -> float | None:
        """Valore numerico grezzo (rumore, attenuazione)."""
        state = self._state(conf)
        return to_float(state.state) if state else None

    def rate_mbit(self, conf: str) -> float | None:
        """Velocità in Mbit/s (traffico in kB/s, portante in kbit/s)."""
        state = self._state(conf)
        if state is None:
            return None
        default = "kbit/s" if conf in (CONF_LINK_DOWN, CONF_LINK_UP) else "kB/s"
        return to_mbit(state.state, state.attributes.get("unit_of_measurement"), default)

    def rate_mb(self, conf: str) -> float | None:
        """Velocità in MB/s."""
        mbit = self.rate_mbit(conf)
        return None if mbit is None else round(mbit / 8, 2)

    def timestamp(self, conf: str) -> datetime | None:
        state = self._state(conf)
        if state is None:
            return None
        parsed = dt_util.parse_datetime(state.state)
        if parsed is not None and parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=dt_util.DEFAULT_TIME_ZONE)
        return parsed

    @property
    def last_reboot(self) -> datetime | None:
        return self.timestamp(CONF_LAST_REBOOT)

    @property
    def connected_since(self) -> datetime | None:
        return self.timestamp(CONF_CONNECTION_UPTIME)

    def _firmware_attr(self, attr: str) -> str | None:
        state = self._state(CONF_FIRMWARE)
        value = state.attributes.get(attr) if state else None
        return str(value) if value not in (None, "") else None

    @property
    def firmware_installed(self) -> str | None:
        return self._firmware_attr("installed_version")

    @property
    def firmware_latest(self) -> str | None:
        return self._firmware_attr("latest_version")

    @property
    def firmware_update(self) -> bool | None:
        state = self._state(CONF_FIRMWARE)
        return None if state is None else state.state == STATE_ON

    def stat_datetime(self, key: str) -> datetime | None:
        iso = self.stats.get(key)
        return dt_util.parse_datetime(iso) if iso else None

    @property
    def in_time_window(self) -> bool:
        now = dt_util.now().time()
        start = time.fromisoformat(self.settings[KEY_START])
        end = time.fromisoformat(self.settings[KEY_END])
        if start == end:
            return True
        if start < end:
            return start <= now < end
        return now >= start or now < end  # fascia a cavallo della mezzanotte

    # ------------------------------------------------------------ listener
    @callback
    def _on_source_change(self, event: Event[EventStateChangedData]) -> None:
        entity_id = event.data["entity_id"]
        if entity_id == self.source(CONF_CONNECTION):
            self._handle_connection(event.data["old_state"])
        elif entity_id == self.source(CONF_IP):
            self._handle_ip(notify=True)
        self.async_update_listeners()

    @callback
    def _on_midnight(self, now: datetime) -> None:
        self._rollover(now)
        self._publish()

    # ------------------------------------------------------------ logica
    @callback
    def _handle_connection(self, old_state: State | None) -> None:
        new = self.connected
        if new is None:
            return
        last = self.stats.get("ultimo_stato")
        now = dt_util.now()

        if new is False and last is not False:  # online -> offline
            if last is True:
                self._rollover(now)
                self.stats["disconnessioni_oggi"] += 1
                self.stats["disconnessioni_totali"] += 1
            self.stats["ultima_disconnessione"] = now.isoformat()
            self._cancel_online_timer()
        elif new is True and last is False:  # offline -> online
            start = self.stat_datetime("ultima_disconnessione")
            if start is not None:
                self.stats["durata_ultima"] = max(0, int((now - start).total_seconds()))
            self.stats["ultimo_ripristino"] = now.isoformat()
            # Come il pkg: avvisa solo sul passaggio reale off -> on
            # (non su unavailable -> on, es. al riavvio di Home Assistant).
            if old_state is not None and old_state.state == STATE_OFF:
                self._cancel_online_timer()
                self._online_timer = async_call_later(
                    self.hass, NOTIFY_DELAY_SECONDS, self._fire_online
                )

        self.stats["ultimo_stato"] = new
        self._save()

    @callback
    def _handle_ip(self, notify: bool) -> None:
        ip = self.external_ip
        old = self.stats.get("ip")
        if ip is None or ip == old:
            return
        self.stats["ip"] = ip
        if old is not None:
            self.stats["ip_precedente"] = old
            self.stats["cambi_ip"] += 1
            self.stats["ultimo_cambio_ip"] = dt_util.now().isoformat()
            if notify:
                # Attende che la linea sia stabile (vedi NOTIFY_DELAY_SECONDS).
                # Se l'IP cambia di nuovo nel frattempo, parte un solo avviso.
                if self._ip_timer is not None:
                    self._ip_timer()
                self._ip_timer = async_call_later(
                    self.hass, NOTIFY_DELAY_SECONDS, self._fire_ip
                )
        self._save()

    @callback
    def _rollover(self, now: datetime) -> None:
        day = now.date().isoformat()
        if self.stats.get("giorno") != day:
            self.stats["disconnessioni_oggi"] = 0
            self.stats["giorno"] = day

    @callback
    def _cancel_online_timer(self) -> None:
        if self._online_timer is not None:
            self._online_timer()
            self._online_timer = None

    # ------------------------------------------------------------ notifiche
    @callback
    def _fire_ip(self, _now: datetime) -> None:
        self._ip_timer = None
        self._fire(EVENT_TYPE_IP)

    @callback
    def _fire_online(self, _now: datetime) -> None:
        self._online_timer = None
        if self.connected:
            self._fire(EVENT_TYPE_ONLINE)

    @callback
    def _fire(self, kind: str) -> None:
        name = self.device_name
        ip = self.external_ip or self.stats.get("ip")
        down = self.rate_mbit(CONF_LINK_DOWN)
        up = self.rate_mbit(CONF_LINK_UP)
        duration = self.stats.get("durata_ultima")
        title = f"{name} 📡"

        if kind == EVENT_TYPE_ONLINE:
            parts = ["Connessione Ripristinata!"]
            if down is not None or up is not None:
                show = lambda v: "?" if v is None else v  # noqa: E731
                parts.append(f"Portante: 🔽 {show(down)} 🔼 {show(up)} Mbit/s")
            if ip:
                parts.append(f"🌍 {ip}")
            if duration is not None:
                parts.append(f"⏱️ Offline per {format_duration(duration)}")
            message = "\n".join(parts)
            tts = "Connessione internet Ripristinata!"
            push = bool(self.settings[KEY_NOTIFY_PUSH])
            google = bool(self.settings[KEY_NOTIFY_GOOGLE])
            alexa = bool(self.settings[KEY_NOTIFY_ALEXA])
        else:  # cambio IP: solo push, come nel pkg
            message = f"Il tuo nuovo indirizzo IP 🌍 è {ip}"
            tts = "Indirizzo IP pubblico cambiato."
            push = bool(self.settings[KEY_NOTIFY_IP])
            google = alexa = False

        self.hass.bus.async_fire(
            EVENT_FRITZ,
            {
                "entry_id": self.entry_id,
                "dispositivo": name,
                "slug": self.slug,
                "tipo": kind,
                "ip": ip,
                "ip_precedente": self.stats.get("ip_precedente"),
                "portante_download": down,
                "portante_upload": up,
                "durata_disconnessione": format_duration(duration),
                "durata_disconnessione_secondi": duration,
                "titolo": title,
                "messaggio": message,
                "messaggio_vocale": tts,
                "notifica_push": push,
                "notifica_google": google,
                "notifica_alexa": alexa,
                "in_fascia": self.in_time_window,
            },
        )

    # ------------------------------------------------------------ comandi
    async def async_press_source(self, conf: str) -> None:
        """Preme il pulsante dell'integrazione FRITZ! (riconnetti/riavvia/pulizia)."""
        entity_id = self.source(conf)
        if entity_id is None:
            return
        await self.hass.services.async_call(
            "button", "press", {"entity_id": entity_id}, blocking=True
        )

    async def async_reset_stats(self) -> None:
        self.stats["disconnessioni_oggi"] = 0
        self.stats["disconnessioni_totali"] = 0
        self.stats["cambi_ip"] = 0
        self.stats["durata_ultima"] = None
        self.stats["ultima_disconnessione"] = None
        self.stats["ultimo_cambio_ip"] = None
        self.stats["ip_precedente"] = None
        self.stats["data_reset"] = dt_util.now().isoformat()
        self._publish()
