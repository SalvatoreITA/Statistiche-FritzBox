"""Costanti per l'integrazione Statistiche FritzBox (DomHouse.it)."""

from __future__ import annotations

from homeassistant.const import Platform

DOMAIN = "statistiche_fritzbox"
VERSION = "2.0.1"
MANUFACTURER = "DomHouse.it"
MODEL = "Statistiche FritzBox"

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.SENSOR,
    Platform.SWITCH,
    Platform.TIME,
]

# Prefisso entity_id: es. sensor.statistiche_fritzbox_download
ENTITY_PREFIX = "statistiche"

# Evento lanciato verso il blueprint delle notifiche
EVENT_FRITZ = f"{DOMAIN}_evento"
EVENT_TYPE_ONLINE = "connessione_ripristinata"
EVENT_TYPE_IP = "cambio_ip"

# Servizio di reset statistiche
SERVICE_RESET = "reset_statistiche"

# Attesa prima degli avvisi "connessione ripristinata" e "cambio IP".
# Il cambio IP avviene proprio mentre la linea si riaggancia: se il push parte
# subito, Home Assistant non riesce ancora a raggiungere il server delle
# notifiche e il messaggio va perso. 60 s lasciano stabilizzare la connessione
# (e all'integrazione FRITZ! il tempo di aggiornare IP e portante).
NOTIFY_DELAY_SECONDS = 60

# ---- Chiavi di configurazione (config entry data/options) ----
CONF_NAME = "nome"
CONF_FRITZ_ENTRY = "fritzbox"

# Entità sorgente (integrazione ufficiale FRITZ!Box Tools)
CONF_CONNECTION = "connessione"
CONF_IP = "ip_esterno"
CONF_LAST_REBOOT = "ultimo_riavvio"
CONF_CONNECTION_UPTIME = "uptime_connessione"
CONF_FIRMWARE = "firmware"
CONF_DOWNLOAD = "download"
CONF_UPLOAD = "upload"
CONF_LINK_DOWN = "portante_download"
CONF_LINK_UP = "portante_upload"
CONF_NOISE_DOWN = "rumore_download"
CONF_NOISE_UP = "rumore_upload"
CONF_ATT_DOWN = "attenuazione_download"
CONF_ATT_UP = "attenuazione_upload"
CONF_BTN_RECONNECT = "pulsante_riconnetti"
CONF_BTN_REBOOT = "pulsante_riavvia"
CONF_BTN_CLEANUP = "pulsante_pulizia"

# conf -> (dominio, chiave dell'entità nell'integrazione "fritz")
# La chiave è il suffisso dello unique_id (es. "<seriale>-external_ip").
# None = qualunque entità di quel dominio (c'è un solo update per FritzBox).
SOURCES: dict[str, tuple[str, str | None]] = {
    CONF_CONNECTION: ("binary_sensor", "is_connected"),
    CONF_IP: ("sensor", "external_ip"),
    CONF_LAST_REBOOT: ("sensor", "device_uptime"),
    CONF_CONNECTION_UPTIME: ("sensor", "connection_uptime"),
    CONF_FIRMWARE: ("update", None),
    CONF_DOWNLOAD: ("sensor", "kb_s_received"),
    CONF_UPLOAD: ("sensor", "kb_s_sent"),
    CONF_LINK_DOWN: ("sensor", "max_kb_s_received"),
    CONF_LINK_UP: ("sensor", "max_kb_s_sent"),
    CONF_NOISE_DOWN: ("sensor", "link_noise_margin_received"),
    CONF_NOISE_UP: ("sensor", "link_noise_margin_sent"),
    CONF_ATT_DOWN: ("sensor", "link_attenuation_received"),
    CONF_ATT_UP: ("sensor", "link_attenuation_sent"),
    CONF_BTN_RECONNECT: ("button", "reconnect"),
    CONF_BTN_REBOOT: ("button", "reboot"),
    CONF_BTN_CLEANUP: ("button", "cleanup"),
}

# ---- Storage ----
STORAGE_VERSION = 1

# ---- Impostazioni regolabili a runtime (persistenti) ----
KEY_NOTIFY_PUSH = "notifica_push"
KEY_NOTIFY_GOOGLE = "notifica_google"
KEY_NOTIFY_ALEXA = "notifica_alexa"
KEY_NOTIFY_IP = "notifica_cambio_ip"
KEY_START = "orario_inizio_notifiche"
KEY_END = "orario_fine_notifiche"

DEFAULT_SETTINGS: dict = {
    KEY_NOTIFY_PUSH: True,
    KEY_NOTIFY_GOOGLE: False,
    KEY_NOTIFY_ALEXA: False,
    KEY_NOTIFY_IP: True,
    KEY_START: "09:00:00",
    KEY_END: "21:00:00",
}

# ---- Chiavi entità ----
KEY_STATUS = "stato"
KEY_CONNECTION = "connessione"
KEY_FW_UPDATE = "aggiornamento_firmware"
KEY_IP = "ip_esterno"
KEY_DOWNLOAD = "download"
KEY_UPLOAD = "upload"
KEY_DOWNLOAD_MB = "download_mb"
KEY_UPLOAD_MB = "upload_mb"
KEY_LINK_DOWN = "portante_download"
KEY_LINK_UP = "portante_upload"
KEY_NOISE_DOWN = "rumore_download"
KEY_NOISE_UP = "rumore_upload"
KEY_ATT_DOWN = "attenuazione_download"
KEY_ATT_UP = "attenuazione_upload"
KEY_LAST_REBOOT = "ultimo_riavvio"
KEY_CONNECTED_SINCE = "connessione_attiva_dal"
KEY_FW_INSTALLED = "firmware_installato"
KEY_FW_LATEST = "firmware_disponibile"
KEY_DROPS_TODAY = "disconnessioni_oggi"
KEY_DROPS_TOTAL = "disconnessioni_totali"
KEY_LAST_DROP = "ultima_disconnessione"
KEY_LAST_DROP_DURATION = "durata_ultima_disconnessione"
KEY_IP_CHANGES = "cambi_ip"
KEY_LAST_IP_CHANGE = "ultimo_cambio_ip"
KEY_RESET_DATE = "data_reset"
KEY_BTN_RECONNECT = "riconnetti"
KEY_BTN_REBOOT = "riavvia"
KEY_BTN_CLEANUP = "pulizia"
KEY_BTN_RESET = "reset_statistiche"

# ---- Stati del sensore "Stato" ----
STATUS_ONLINE = "online"
STATUS_OFFLINE = "offline"
STATUS_UNAVAILABLE = "non_disponibile"
STATUS_OPTIONS = [STATUS_ONLINE, STATUS_OFFLINE, STATUS_UNAVAILABLE]
