# 📡 Statistiche FritzBox

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://github.com/hacs/integration)
[![version](https://img.shields.io/badge/version-v2.0.1-blue.svg)](https://github.com/SalvatoreITA/Statistiche-FritzBox/releases)
[![license](https://img.shields.io/badge/license-MIT-yellow.svg)](LICENSE)
[![maintainer](https://img.shields.io/badge/maintainer-Salvatore_Lentini_--_DomHouse.it-green.svg)](https://www.domhouse.it)

## 📖 Descrizione

Custom component per Home Assistant che tiene d'occhio la linea internet del tuo **FRITZ!Box**: velocità, portante, rumore e attenuazione, disconnessioni, cambi di IP e firmware, con avvisi su telefono, Google e Alexa.

Si appoggia all'integrazione ufficiale **FRITZ!Box Tools** e ci costruisce sopra sensori già pronti e statistiche che sopravvivono ai riavvii. Si configura tutto dall'interfaccia: scegli il FritzBox e le entità vengono trovate da sole, qualunque sia il modello.

**Indice:** [Caratteristiche](#caratteristiche) · [Requisiti](#requisiti) · [Installazione](#installazione) · [Configurazione](#configurazione) · [Entità](#entita) · [Notifiche](#notifiche) · [Card](#card) · [Dal package YAML](#package) · [Problemi comuni](#problemi)

<a id="caratteristiche"></a>

## ✨ Caratteristiche

- **Rilevamento automatico** delle entità del FritzBox, modificabili una per una.
- **Più FritzBox**: aggiungi l'integrazione una volta per ogni router.
- **Velocità effettiva** in Mbit/s e MB/s e **portante agganciata** in Mbit/s.
- **Rumore e attenuazione** della linea (solo ADSL/VDSL: se non ci sono, i sensori non vengono creati).
- **Statistiche**: disconnessioni di oggi e totali, data e durata dell'ultima, cambi di IP.
- **Pulsanti** Riconnetti, Riavvia, Pulizia e Reset statistiche.
- **Notifiche** push, Google e Alexa con un solo blueprint, con fascia oraria per gli avvisi vocali.
- **Tutto in locale**: legge solo le entità che hai già in Home Assistant.

<a id="requisiti"></a>

## 📋 Requisiti

- Home Assistant **2024.11** o successivo.
- L'integrazione ufficiale **[FRITZ!Box Tools](https://www.home-assistant.io/integrations/fritz/)** già configurata.
- *(Facoltativi, per le notifiche)*: l'app Home Assistant per il push, un motore TTS per Google, [Alexa Media Player](https://github.com/alandtse/alexa_media_player) per Alexa.

<a id="installazione"></a>

## 📦 Installazione

### Opzione A — HACS (consigliata)

1. In HACS apri il menu **⋮ → Repository personalizzati**.
2. Incolla `https://github.com/SalvatoreITA/Statistiche-FritzBox`, tipo **Integrazione**, poi **Aggiungi**.
3. Cerca **Statistiche FritzBox**, installalo e **riavvia** Home Assistant.

### Opzione B — Manuale

1. Copia la cartella `custom_components/statistiche_fritzbox/` dentro `config/custom_components/`.
2. **Riavvia** Home Assistant.

<a id="configurazione"></a>

## ⚙️ Configurazione

Vai in **Impostazioni → Dispositivi e servizi → Aggiungi integrazione** e cerca **Statistiche FritzBox**.

1. Scegli il **nome** (es. `FritzBox`: diventa parte degli entity_id) e il **FritzBox** da monitorare.
2. Controlla le **entità**: arrivano già compilate. È obbligatoria solo la *Connessione*; i campi vuoti non creano i relativi sensori.

Per cambiarle in un secondo momento usa **Configura**.

> ℹ️ Se un campo resta vuoto, l'entità corrispondente è probabilmente disabilitata in FRITZ!Box Tools: abilitala lì e poi selezionala da **Configura**.

<a id="entita"></a>

## 📊 Entità create

Esempio con nome `FritzBox`:

| Entità | Cosa indica |
| ----- | ----- |
| `sensor.statistiche_fritzbox_stato` | `Online` / `Offline`, con il riepilogo completo negli attributi. |
| `binary_sensor.statistiche_fritzbox_connessione` | Connessione internet. |
| `sensor.statistiche_fritzbox_ip_esterno` | IP pubblico. |
| `sensor.statistiche_fritzbox_download` / `_upload` | Velocità effettiva (Mbit/s). |
| `sensor.statistiche_fritzbox_download_mb` / `_upload_mb` | Velocità effettiva (MB/s). |
| `sensor.statistiche_fritzbox_portante_download` / `_upload` | Portante agganciata (Mbit/s). |
| `sensor.statistiche_fritzbox_rumore_download` / `_upload` | Margine di rumore (dB). |
| `sensor.statistiche_fritzbox_attenuazione_download` / `_upload` | Attenuazione (dB). |
| `sensor.statistiche_fritzbox_ultimo_riavvio` | Data e ora dell'ultimo riavvio. |
| `sensor.statistiche_fritzbox_connessione_attiva_dal` | Da quando la connessione è attiva. |
| `sensor.statistiche_fritzbox_firmware_installato` / `_disponibile` | Versioni di FRITZ!OS. |
| `binary_sensor.statistiche_fritzbox_aggiornamento_firmware` | Aggiornamento disponibile. |
| `sensor.statistiche_fritzbox_disconnessioni_oggi` / `_totali` | Cadute della linea. |
| `sensor.statistiche_fritzbox_ultima_disconnessione` | Quando è caduta l'ultima volta. |
| `sensor.statistiche_fritzbox_durata_ultima_disconnessione` | Quanto è durata (leggibile nell'attributo `formattato`). |
| `sensor.statistiche_fritzbox_cambi_ip` / `_ultimo_cambio_ip` | Quante volte e quando è cambiato l'IP pubblico. |
| `sensor.statistiche_fritzbox_data_reset` | Data dell'ultimo reset delle statistiche. |

**Comandi e impostazioni:**

| Entità | Cosa fa |
| ----- | ----- |
| `button.statistiche_fritzbox_riconnetti` / `_riavvia` / `_pulizia` | Comandi del FritzBox. |
| `button.statistiche_fritzbox_reset_statistiche` | Azzera le statistiche. |
| `switch.statistiche_fritzbox_notifica_push` / `_google` / `_alexa` | Canali per l'avviso "connessione ripristinata". |
| `switch.statistiche_fritzbox_notifica_cambio_ip` | Push quando cambia l'IP. |
| `time.statistiche_fritzbox_orario_inizio_notifiche` / `_fine_notifiche` | Fascia oraria degli avvisi vocali. |

Le statistiche si azzerano anche con un'azione:

```yaml
action: statistiche_fritzbox.reset_statistiche
data:
  config_entry_id: abc123   # facoltativo: senza, azzera tutti i FritzBox
```

<a id="notifiche"></a>

## 🔔 Notifiche (blueprint)

[![Importa blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FSalvatoreITA%2FStatistiche-FritzBox%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fdomhouse%2Fstatistiche_fritzbox_notifiche.yaml)

Importa il blueprint e crea **una sola automazione**, che vale per tutti i FritzBox:

- **Dispositivi notifica push**: scegli dalla tendina i telefoni con l'app Home Assistant.
- **Altri servizi notifica push** *(facoltativo)*: per Telegram, gruppi notify e simili.
- **Google**: motore TTS e media player.
- **Alexa**: media player di Alexa Media Player.

| Evento | Push | Voce |
| ----- | ----- | ----- |
| Connessione ripristinata | *Connessione Ripristinata!* con portante, IP e durata del disservizio | *Connessione internet Ripristinata!* |
| Cambio IP | *Il tuo nuovo indirizzo IP 🌍 è 1.2.3.4* | – |

> ℹ️ Gli avvisi partono **60 secondi** dopo il ritorno della linea: prima Home Assistant potrebbe non riuscire ancora a raggiungere il server delle notifiche.
>
> ℹ️ Gli avvisi vocali rispettano la fascia oraria, il push arriva sempre.

Per le tue automazioni puoi ascoltare l'evento `statistiche_fritzbox_evento`: il campo `tipo` vale `connessione_ripristinata` o `cambio_ip`, e trovi anche `dispositivo`, `ip`, `ip_precedente`, `portante_download`, `portante_upload`, `durata_disconnessione`, `titolo` e `messaggio`.

<a id="card"></a>

## 🎨 Card Lovelace dedicata

Per vedere tutto in plancia c'è la **[DomHouse FritzBox Card](https://github.com/SalvatoreITA/domhouse-fritzbox-card)**: scegli il FritzBox e trova da sola tutte le entità. Si installa da HACS come repository personalizzato di tipo **Dashboard**.

[![Anteprima della DomHouse FritzBox Card](https://raw.githubusercontent.com/SalvatoreITA/domhouse-fritzbox-card/main/images/preview.png)](https://github.com/SalvatoreITA/domhouse-fritzbox-card)

<a id="package"></a>

## 🔁 Passaggio dal package YAML

Se usi il package **Statistiche FritzBox** di DomHouse.it, rimuovi il file da `packages/`, riavvia, installa l'integrazione e importa il blueprint. Le statistiche ripartono da zero.

<details>
<summary>Corrispondenza tra vecchie e nuove entità</summary>

| Package | Custom component |
| ----- | ----- |
| `sensor.fritzbox` | `sensor.statistiche_fritzbox_stato` |
| `sensor.download_mbps` / `sensor.upload_mbps` | `sensor.statistiche_fritzbox_download` / `_upload` |
| `sensor.download_mbs` / `sensor.upload_mbs` | `sensor.statistiche_fritzbox_download_mb` / `_upload_mb` |
| `sensor.portante_download_agganciata` / `_upload_` | `sensor.statistiche_fritzbox_portante_download` / `_upload` |
| `sensor.ultimo_riavvio_fritz` | `sensor.statistiche_fritzbox_ultimo_riavvio` |
| `script.fritz_box_riconnetti` / `_reboot` / `_clean` | `button.statistiche_fritzbox_riconnetti` / `_riavvia` / `_pulizia` |
| `input_boolean.notify_push_fritz` / `_alexa_` / `_google_` | `switch.statistiche_fritzbox_notifica_push` / `_alexa` / `_google` |
| `input_boolean.notify_ip_push` | `switch.statistiche_fritzbox_notifica_cambio_ip` |
| `input_datetime.orario_inizio_notifiche_fritz` / `_fine_` | `time.statistiche_fritzbox_orario_inizio_notifiche` / `_fine_notifiche` |

</details>

<a id="problemi"></a>

## 🔧 Problemi comuni

- **Mancano rumore e attenuazione**: esistono solo su ADSL/VDSL. Con la fibra FTTH è normale che non ci siano.
- **Manca un sensore o un pulsante**: controlla che l'entità di FRITZ!Box Tools sia abilitata e selezionata in **Configura**.
- **Il push non arriva**: se hai rinominato il telefono in Home Assistant, il nome del servizio può essere diverso. Scrivilo a mano in *Altri servizi notifica push*.
- **Il push arriva in ritardo su Android**: togli le restrizioni della batteria all'app Home Assistant.

> ℹ️ Progetto indipendente, non affiliato ad AVM/FRITZ!. FRITZ!Box e FRITZ!OS sono marchi dei rispettivi proprietari.

## ☕ Supporta il Progetto

Ogni piccolo supporto fa un'enorme differenza: mi aiuta a mantenere vivo l'entusiasmo e mi stimola a creare e condividere nuove soluzioni per la community. Grazie di cuore per il tuo aiuto! 🚀

[![ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/salvatore_dh)

## 📄 Licenza

Distribuito con licenza [MIT](LICENSE).

## ❤️ Crediti
Sviluppato da [Salvatore Lentini - DomHouse.it](https://www.domhouse.it)
