# Lastenheft: Home Assistant Integration `TizenAmbilight` (`tizen_ambilight`)

> **Zielgruppe dieses Dokuments:** Dieses Lastenheft dient als vollständige, eindeutige Implementierungsvorgabe für einen KI-Agenten (z. B. in Antigravity), der auf Basis des bereits angelegten HACS-Grundgerüsts (`hacs.json`, `manifest.json`, `.github/workflows/`, `brand/`) die produktive Home-Assistant-Integration entwickelt, testet und verifiziert.

---

## 1. Projektziel & Abgrenzung

### 1.1 Ziel
Entwicklung einer vollwertigen, **HACS-kompatiblen Home-Assistant-Integration** (`domain: tizen_ambilight`) zur vollständigen Konfiguration, Überwachung und Live-Steuerung der auf einem Samsung-Tizen-TV laufenden App **[vitals5/TizenAmbilight](https://github.com/vitals5/TizenAmbilight)** (ab Build **v16**, speziell Tizen v5.5 / 2020er Samsung-Modelle wie `GQ65Q95TCTXZG`).

### 1.2 Zentrale Anforderungen
1. **Keine externen PC-Skripte oder Zusatzserver:** Die Integration kommuniziert ausschließlich direkt über HTTP REST (Standardport `8765`) mit dem Samsung-TV im lokalen Netzwerk (`iot_class: local_polling`).
2. **Vollständige Konfigurierbarkeit aus Home Assistant:** Sämtliche WLED-, LED-Geometrie-, Randbreiten- (`bandPx`), Schwarzbalken- (`bars`/`barRows`), HDR-/Farb- und Glättungseinstellungen müssen über native Home-Assistant-Entities, den Options-Flow und/oder Services einstellbar sein und vom TV dauerhaft in dessen `settings.json` gespeichert werden.
3. **Robuster Alltagsbetrieb:** Wenn der Samsung-TV ausgeschaltet bzw. stromlos ist, darf die Integration Home Assistant nicht mit Fehlern fluten; Entities werden sauber `unavailable` und erholen sich automatisch, sobald der TV wieder erreichbar ist.
4. **Produktionsreife Qualität:** Vollständige Typannotationen (`from __future__ import annotations`), asynchrones I/O über `aiohttp` (`async_get_clientsession`), umfassende `pytest`-Testabdeckung, sauberes `ruff`-Linting sowie grüne `hassfest`- und `hacs/action`-Workflows.

### 1.3 Bereits vorhandenes Repository-Gerüst
Folgende Dateien existieren bereits und sollen beibehalten bzw. erweitert werden:
* `hacs.json` (`homeassistant: "2026.3.0"`)
* `.github/workflows/validate.yml` (`hacs/action@main`) & `.github/workflows/hassfest.yml` (`home-assistant/actions/hassfest@master`)
* `custom_components/tizen_ambilight/manifest.json` (`domain: tizen_ambilight`, `config_flow: true`, `integration_type: device`, `iot_class: local_polling`)
* `custom_components/tizen_ambilight/brand/` (`icon.png`, `icon@2x.png`, `dark_icon.png`, `dark_icon@2x.png`, `logo.png`, `logo@2x.png`, `dark_logo.png`, `dark_logo@2x.png` gemäß Home Assistant 2026.3+ Brand-Standard)
* Stubs für `__init__.py`, `const.py`, `config_flow.py`, `strings.json`, `translations/en.json`, `translations/de.json`.

---

## 2. Exakte Schnittstellen-Spezifikation der TV-App (`v16`)

Die TV-App stellt in [`TizenAmbilight/src/HttpApi.cs`](https://github.com/vitals5/TizenAmbilight/blob/master/TizenAmbilight/src/HttpApi.cs) einen eingebetteten HTTP/1.1-JSON-Server auf `0.0.0.0:8765` (konfigurierbar über `apiPort`) bereit.

### 2.1 Transport- & Protokollregeln
* **Base URL:** `http://<host>:<port>` (Default-Port: `8765`)
* **Content-Type:** `application/json; charset=utf-8` (`Connection: close`, CORS-Header gesetzt)
* **Maximaler Request-Body:** `65536` Bytes (64 KiB; darüber Antwort `413 Payload Too Large`)
* **WICHTIG – Flaches JSON im Request-Body:** Der JSON-Parser auf dem TV (`ConfigFile.Parse`) akzeptiert **ausschließlich ein flaches JSON-Objekt** (`{"key": value, ...}`) mit Primitiven (`string`, `number`, `boolean`). Verschachtelte Objekte oder Arrays im Request-Body werden mit `400 Bad Request` (`"nested objects and arrays are not supported"`) abgewiesen!
* **Empfohlener HTTP-Timeout:** `5` Sekunden (Connect + Read).

### 2.2 Endpunkte

#### `GET /api/health` (auch `GET /`)
Leichtgewichtiger Erreichbarkeits- und Identifikations-Check (ideal für Config Flow & Reconfigure).
```json
{
  "ok": true,
  "app": "dev.ritwickverma.TizenAmbilight",
  "version": "v16",
  "model": "GQ65Q95TCTXZG",
  "api_port": 8765
}
```

#### `GET /api/status`
Liefert Live-Telemetrie, Capture-Metriken, Layout, erkannte Schwarzbalken und aktuelle Zonen-Farben:
```json
{
  "app": "dev.ritwickverma.TizenAmbilight",
  "version": "v16",
  "model": "GQ65Q95TCTXZG",
  "uptime_s": 43.8758,
  "power_state": "on",
  "paused": false,
  "test_pattern": false,
  "output_enabled": true,
  "capture_ok": 630,
  "capture_fail": 0,
  "consecutive_fail": 0,
  "loop_exceptions": 0,
  "window_fps": 14.8273,
  "achieved_fps": 14.3587,
  "mean_capture_ms": 65.793,
  "last_status": "ok 720x540 YUV planes in memory (43,6 ms)",
  "last_dims": "720x540",
  "backend_active": "video_plane",
  "wled_ip": "192.168.178.50",
  "wled_port": 21324,
  "wled_sent_ok": 620,
  "wled_sent_fail": 0,
  "zone_count": 252,
  "led_count": 252,
  "band_px": 40,
  "band_frac": 0.08,
  "api_port": 8765,
  "settings_path": "/opt/usr/home/owner/apps_rw/dev.ritwickverma.TizenAmbilight/data/settings.json",
  "config_source": "/opt/usr/apps/dev.ritwickverma.TizenAmbilight/res/config.json",
  "signal": "pq/full (from config/config, hdr=1 range=0 det=pq/full) p995=0,639 switches=2",
  "adaptive": "enabled=True gammaEff=1,271",
  "tone": "black=12 gamma=1,271 gain=1",
  "zone_layout": "252 zones in clockwise edge order (All): top 85 (L->R), right 41 (T->B), bottom 85 (R->L), left 41 (B->T); border band 40x40 px (fixed 40 px, inward from the edge)",
  "band_x": 40,
  "band_y": 40,
  "edges": { "top": 85, "right": 41, "bottom": 85, "left": 41 },
  "bars": {
    "enabled": true,
    "row_test": true,
    "top": 0,
    "bottom": 540,
    "left": 0,
    "right": 720,
    "adopted": 2
  },
  "zone_sample_hex": ["top[0]=#0038b4", "..."],
  "output_note": "sending DRGB to 192.168.178.50:21324"
}
```
*Hinweis zu Dezimalformaten in Strings:* Einzelne Info-Strings (wie `signal`, `adaptive`, `tone`) können je nach TV-Locale Komma statt Punkt enthalten; numerische Felder im JSON selbst verwenden immer InvariantCulture (`.`).

#### `GET /api/config`
Liefert die vollständige aktuelle Laufzeitkonfiguration als flaches JSON-Objekt (alle 56 persistenten Schlüssel plus die 2 flüchtigen Flags `testPattern` und `paused`).

#### `POST /api/config` (auch `PUT` und `PATCH`)
Akzeptiert ein **flaches JSON-Objekt** mit beliebig vielen Teil-Updates (Partial Patch).
* Alle gültigen Felder werden sofort auf die laufende Instanz angewendet, Wertebereiche serverseitig geclampt und persistente Keys atomar in `<StateDir>/settings.json` gespeichert.
* **Seiteneffekte auf dem TV:**
  * Ändern sich `ledsTop`, `ledsRight`, `ledsBottom`, `ledsLeft`, `ledCount`, `edgeTop`/`Right`/`Bottom`/`Left`, `bandPx` oder `bandFrac`, wird automatisch `_configRevision` erhöht und `ZoneLayout` im nächsten Frame live neu aufgebaut.
  * Wird `outputEnabled` von `true` auf `false` gesetzt oder `wledIp` geändert/geleert, sendet der TV sofort ein Blackout-DRGB-Paket an die vorherige WLED-Adresse.
* **Antwort (`200 OK`):**
```json
{
  "ok": true,
  "applied": ["bandPx", "bars", "barRows"],
  "config": { "...": "vollständiges aktualisiertes Config-Objekt" }
}
```
* Fehlerhafte Payloads liefern `400 Bad Request` mit `{"ok": false, "error": "..."}`.

#### `POST /api/action`
Führt benannte Aktionen aus. Request-Body: `{"action": "<name>"}` (flaches JSON).
Gültige Werte für `action`:
* `"pause"` – Pausiert den Video-Capture-Loop sicher (setzt `_pausedByApi = true`, läuft nicht ins 120s-Control-Orphan-Timeout).
* `"run"` – Setzt den Video-Capture-Loop fort.
* `"test_on"` – Aktiviert das 4-Kanten-Testmuster (Oben=Rot, Rechts=Grün, Unten=Blau, Links=Gelb).
* `"test_off"` – Beendet das Testmuster.
* `"blackout"` – Sendet sofort ein Blackout-Paket an WLED.
* `"reset_config"` – Löscht `settings.json` und stellt die Defaults aus der gebündelten `config.json` wieder her.

**Antwort (`200 OK`):** `{"ok": true, "action": "<name>", "config": {...}}`  
Unbekannte/fehlende Actions liefern `400 Bad Request`.

---

### 2.3 Vollständige Parametertabelle (`/api/config`)

Alle 58 Felder, die `GET /api/config` liefert und `POST /api/config` akzeptiert:

| Key | Typ | Bereich / Werte | Default | Persistent | Beschreibung |
|---|---|---|---|---|---|
| `wledIp` | `string` | IPv4 / leer | `""` | Ja | Ziel-IP des WLED-Controllers (leer = kein UDP-Versand) |
| `wledPort` | `int` | `1..65535` | `21324` | Ja | WLED DRGB UDP-Port |
| `wledTimeout` | `int` | `1..255` | `1` | Ja | DRGB-Timeout in Sekunden im Paket-Header |
| `outputEnabled` | `bool` | `true`/`false` | `true` | Ja | Hauptschalter für UDP-Ausgabe (AUS sendet Blackout) |
| `ledCount` | `int` | `0..490` | `0` | Ja | Gesamt-LED-Anzahl (`0` = 73 oder Summe aus `leds*`; `> zoneCount` lässt Rest-LEDs schwarz) |
| `ledsTop` | `int` | `0..490` | `0` | Ja | Exakte LEDs oben (`>0` aktiviert expliziten Seiten-Modus) |
| `ledsRight` | `int` | `0..490` | `0` | Ja | Exakte LEDs rechts |
| `ledsBottom` | `int` | `0..490` | `0` | Ja | Exakte LEDs unten |
| `ledsLeft` | `int` | `0..490` | `0` | Ja | Exakte LEDs links |
| `edgeTop` | `bool` | `true`/`false` | `true` | Ja | Obere Kante aktiviert |
| `edgeRight` | `bool` | `true`/`false` | `true` | Ja | Rechte Kante aktiviert |
| `edgeBottom` | `bool` | `true`/`false` | `true` | Ja | Untere Kante aktiviert |
| `edgeLeft` | `bool` | `true`/`false` | `true` | Ja | Linke Kante aktiviert |
| `mapOffset` | `int` | `-4096..4096` (mod `zoneCount`) | `0` | Ja | Start-LED-Offset im Uhrzeigersinn ab oben links (von vorne gesehen) |
| `mapReverse` | `int`/`bool` | `0`/`1` | `0` | Ja | `1` = Laufrichtung gegen den Uhrzeigersinn |
| `bandPx` | `int` | `0..300` | `0` | Ja | **Randtiefe in Pixeln der Video-Plane** (`0` = Automatik über `bandFrac`). Bei Schwarzbalken wird diese Breite **innerhalb des aktiven Bildes** gemessen! |
| `bandFrac` | `float` | `0.01..0.5` | `0.08` | Ja | Relative Randtiefe (nur aktiv wenn `bandPx == 0`) |
| `hdr` | `int` | `0`, `1`, `2` | `1` | Ja | `0` = SDR BT.709, `1` = HDR PQ, `2` = Auto SDR/HDR |
| `range` | `int` | `0`, `1`, `2` | `0` | Ja | `0` = Auto, `1` = Full (0–255), `2` = Limited (16–235) |
| `peak` | `float` | `100..4000` | `203.0` | Ja | HDR Referenzweiß in Nits |
| `hdrLinear` | `bool` | `true`/`false` | `true` | Ja | Linear-Light HDR-Pipeline aktiv |
| `gamut` | `bool` | `true`/`false` | `true` | Ja | BT.2020 → BT.709 Farbraum-Mapping |
| `gamma` | `float` | `1.0..4.0` | `1.5` | Ja | Manuelles Gamma (bzw. Fallback wenn `adaptiveGamma=0`) |
| `adaptiveGamma` | `int`/`bool` | `0`/`1` | `1` | Ja | Szenen-adaptives Gamma aktiv |
| `gammaMin` | `float` | `0.5..3.0` | `1.15` | Ja | Untergrenze adaptives Gamma |
| `gammaMax` | `float` | `gammaMin..4.0` | `1.6` | Ja | Obergrenze adaptives Gamma |
| `adaptTau` | `float` | `0.2..60.0` | `2.0` | Ja | Zeitkonstante (Sekunden) der adaptiven Gammakurve |
| `saturation` | `float` | `0.0..4.0` | `1.0` | Ja | Chroma-Sättigungsfaktor |
| `gain` | `float` | `0.1..8.0` | `1.0` | Ja | Ausgangs-Multiplikator |
| `black` | `float` | `0.0..200.0` | `12.0` | Ja | Schwarz-Schwelle (Werte `<= black` → `0`) |
| `floor` | `float` | `0.0..255.0` | `0.0` | Ja | Mindest-Grundhelligkeit (`0` = echtes Schwarz) |
| `chromaFadeLo` | `float` | `0.0..255.0` | `18.0` | Ja | Untergrenze Shadow-Chroma-Fade (Luma) |
| `chromaFadeHi` | `float` | `0.0..255.0` | `40.0` | Ja | Obergrenze Shadow-Chroma-Fade (`<= chromaFadeLo` = aus) |
| `alpha` | `float` | `0.02..1.0` | `0.25` | Ja | Zeitliche EMA-Glättung (kleiner = weicher) |
| `alphaFast` | `float` | `alpha..1.0` | `0.75` | Ja | Schnelle EMA bei Szenenschnitten |
| `alphaCut` | `float` | `0.0..200.0` | `18.0` | Ja | Delta-Schwelle für Szenenschnitt-Erkennung |
| `spatial` | `float` | `0.0..1.0` | `0.5` | Ja | Räumliche Nachbar-Überblendung entlang der Kante |
| `punch` | `float` | `0.0..1.0` | `0.15` | Ja | Kurzer Helligkeits-Punch bei Szenenwechsel |
| `punchFrames` | `int` | `0..60` | `5` | Ja | Abklingdauer des Punch in Frames |
| `bars` | `int`/`bool` | `0`/`1` | `1` *(Seed)* | Ja | Schwarze-Balken-Erkennung (Pillarbox + Master) |
| `barRows` | `int`/`bool` | `0`/`1` | `1` *(Seed)* | Ja | Auch horizontale Letterbox-Balken (oben/unten) erkennen |
| `barThresh` | `int` | `17..80` | `18` | Ja | Luma-Schwelle für Balkenerkennung |
| `barHold` | `int` | `1..90` | `8` | Ja | Frame-Hysterese bis neue Balken übernommen werden |
| `staleMs` | `float` | `>= 0` | `6000.0` | Ja | Ausblendzeit bei Standbild (ms, `0` = nie) |
| `staleLevel` | `float` | `0.0..1.0` | `0.0` | Ja | Zielhelligkeit nach Standbild-Fade (`0` = schwarz) |
| `targetFps` | `int` | `0..120` | `25` | Ja | Capture-FPS-Limit (`0` = unbegrenzt) |
| `zoneSample` | `int` | `1..8` | `3` | Ja | Pixel-Stride innerhalb einer Zone (`1` = jedes Pixel) |
| `whiteR` | `float` | `0.1..4.0` | `1.0` | Ja | Weißabgleich Rot-Faktor |
| `whiteG` | `float` | `0.1..4.0` | `1.0` | Ja | Weißabgleich Grün-Faktor |
| `whiteB` | `float` | `0.1..4.0` | `1.0` | Ja | Weißabgleich Blau-Faktor |
| `ppiZones` | `int` | `4..73` | `24` | Ja | Messpunkte im DRM-Hardware-Fallback (`libvideoenhance`) |
| `ppiSettleMs` | `int` | `-1..200` | `-1` | Ja | Wartezeit DRM-Fallback in ms (`-1` = TV-Vorgabe) |
| `captureBackend` | `string` | `"video_plane"`, `"file"`, `"ppi"` | `"video_plane"` | Ja | Aktiver Capture-Backend-Modus |
| `controlUrl` | `string` | URL / leer | `""` | Ja | Optionale Legacy-Control-URL |
| `probeEndpoint` | `string` | URL / leer | `""` | Ja | Optionaler externer Telemetrie-Collector |
| `statsIntervalSec` | `int` | `>= 1` | `5` | Ja | Intervall für optionalen `probeEndpoint` |
| `apiPort` | `int` | `0` oder `1024..65535` | `8765` | Ja | Port dieser REST-API (wirkt nach App-Neustart; in HA UI vor unbeabsichtigtem Verstellen schützen!) |
| `testPattern` | `bool` | `true`/`false` | `false` | **Nein** | 4-Kanten-Testmuster aktiv |
| `paused` | `bool` | `true`/`false` | `false` | **Nein** | Capture pausiert |

---

## 3. Architektur der Home-Assistant-Integration

### 3.1 Ziel-Dateistruktur
```text
custom_components/tizen_ambilight/
├── __init__.py          # Entry-Setup, RuntimeData (TizenAmbilightRuntimeData), Services, Unload
├── api.py               # Async aiohttp Client + Exceptions
├── binary_sensor.py     # Konnektivität, Capture-Paused, Balken aktiv
├── button.py            # Blackout, Reset auf Defaults
├── config_flow.py       # ConfigFlow, ReconfigureFlow, OptionsFlow
├── const.py             # Konstanten, Domains, Defaults, Enums
├── coordinator.py       # TizenAmbilightCoordinator (DataUpdateCoordinator)
├── diagnostics.py       # Debug-Dump (ohne sensible Daten)
├── entity.py            # Gemeinsame TizenAmbilightEntity-Basisklasse + DeviceInfo
├── manifest.json
├── number.py            # Numerische Parameter (bandPx, ledsTop..Left, gamma, sat, alpha, ...)
├── select.py            # Modi (hdr, range, captureBackend, mapReverse)
├── sensor.py            # FPS, Capture OK/Fail, Status, Zonen-Layout, erkannte Balken, Bandbreite
├── services.yaml        # Bulk-Config-Service & Action-Service
├── strings.json
├── switch.py            # outputEnabled, testPattern, paused, bars, barRows, edgeTop..Left, adaptiveGamma, ...
├── text.py              # wledIp
├── translations/
│   ├── de.json
│   └── en.json
└── brand/               # Bereits vorhanden (icon/logo + @2x + dark_*)
```

### 3.2 `TizenAmbilightApiClient` (`api.py`)
* Verwendet `aiohttp.ClientSession` via `homeassistant.helpers.aiohttp_client.async_get_clientsession(hass)`.
* Eigene Exceptions:
  * `TizenAmbilightError(Exception)` (Basis)
  * `TizenAmbilightConnectionError(TizenAmbilightError)` (Timeout, `ClientConnectorError`, DNS/Network unreachable)
  * `TizenAmbilightApiError(TizenAmbilightError)` (HTTP != 200, ungültiges JSON, `ok == false`)
* Methoden:
  * `async_health() -> dict[str, Any]` (`GET /api/health`)
  * `async_get_status() -> dict[str, Any]` (`GET /api/status`)
  * `async_get_config() -> dict[str, Any]` (`GET /api/config`)
  * `async_set_config(patch: dict[str, Any]) -> dict[str, Any]` (`POST /api/config`)
  * `async_action(action: str) -> dict[str, Any]` (`POST /api/action`)
* Wichtig: Bei `async_set_config` sicherstellen, dass ausschließlich flache Primitivwerte (`str`, `int`, `float`, `bool`) gesendet werden.

### 3.3 `TizenAmbilightCoordinator` (`coordinator.py`)
* Erbt von `DataUpdateCoordinator[TizenAmbilightData]`, wobei `TizenAmbilightData` ein `dataclass` mit `status: dict[str, Any]` und `config: dict[str, Any]` ist.
* `_async_update_data`: Ruft `async_get_status()` und `async_get_config()` parallel via `asyncio.gather(...)` ab.
* Fehlerbehandlung:
  * `TizenAmbilightConnectionError` und `TizenAmbilightApiError` werden in `UpdateFailed(...)` umgewandelt. Home Assistant protokolliert dadurch automatisch nur einmal beim Übergang `available -> unavailable` statt bei jedem Poll-Intervall!
* Nach jeder erfolgreichen Mutation (`async_set_config` oder `async_action`):
  * Wenn die API-Antwort das aktualisierte `config`-Objekt zurückliefert, sofort in `self.data.config` übernehmen (`async_set_updated_data`) **und** anschließend `await self.async_request_refresh()` auslösen, damit abgeleitete Statuswerte (`zone_layout`, `band_x`, `band_y`, `edges`) ohne Verzögerung im UI sichtbar sind.
* `Entry.runtime_data`: Nutzung von `TizenAmbilightRuntimeData` (moderner HA-Standard mit `ConfigEntry[TizenAmbilightRuntimeData]`, kein `hass.data[DOMAIN]` nötig).

### 3.4 DeviceInfo (`entity.py`)
* `identifiers = {(DOMAIN, f"{host}:{port}")}` (oder besser `entry.unique_id` / `entry.entry_id`, falls der TV später eine neue IP bekommt und per Reconfigure aktualisiert wird → **`(DOMAIN, entry.entry_id)`** garantiert persistente Entity-IDs auch bei IP-Wechsel!)
* `manufacturer = "Samsung / TizenAmbilight"`
* `model = status.get("model") or health.get("model") or "Samsung Tizen TV"`
* `name = entry.title` (z. B. `"TizenAmbilight GQ65Q95TCTXZG"`)
* `sw_version = status.get("version") or health.get("version")`
* `configuration_url = f"http://{host}:{port}/api/status"`
* Alle Entities setzen `_attr_has_entity_name = True`.

---

## 4. Config Flow, Reconfigure Flow & Options Flow (`config_flow.py`)

### 4.1 Ersteinrichtung (`async_step_user`)
* Felder:
  * `host` (`str`, erforderlich)
  * `port` (`int`, Default `8765`, Bereich `1024..65535`)
  * `scan_interval` (`int`, Default `5`, Bereich `2..60` Sekunden)
* Validierung: Aufruf von `async_health()`. Prüfen, dass `ok is True` und `"TizenAmbilight"` in `app`.
* `unique_id`: `f"{host.lower()}:{port}"` (bzw. bei IP-Wechsel via Reconfigure aktualisieren), `self._abort_if_unique_id_configured()`.
* Titel: `f"TizenAmbilight ({model})"` falls `model` vorhanden, sonst `f"TizenAmbilight ({host})"`.
* Fehlerbehandlung: `cannot_connect`, `invalid_response`, `unknown`.

### 4.2 Reconfigure Flow (`async_step_reconfigure`)
* Ermöglicht das Ändern von `host`, `port` und `scan_interval` im laufenden Betrieb über die HA-UI („Neu konfigurieren“) inklusive erneutem `async_health()`-Check und `async_update_reload_and_abort(...)`.

### 4.3 Options Flow (`OptionsFlowWithReload` oder `OptionsFlow`)
* Dient zum schnellen Einstellen von `scan_interval` sowie optionalen Basis-Parametern direkt über „Konfigurieren“ auf der Integrationskarte (wobei die eigentliche Live-Konfiguration komfortabel über die HA-Entities der Integration erfolgt):
  * `scan_interval` (`2..60` s)

---

## 5. Vollständige Entity-Spezifikation

### 5.1 Switches (`switch.py`)

| `key` / `translation_key` | API-Feld / Action | `EntityCategory` | Default aktiv | Icon | Bemerkung |
|---|---|---|---|---|---|
| `output_enabled` | `config.outputEnabled` | *(Control)* | Ja | `mdi:led-strip-variant` | Hauptschalter Ambilight-Ausgabe; `false` schaltet LEDs sofort aus |
| `test_pattern` | `action: test_on/test_off` (oder `config.testPattern`) | `CONFIG` | Ja | `mdi:palette` | 4-Kanten-Testmuster (Oben Rot, Rechts Grün, Unten Blau, Links Gelb) |
| `paused` | `action: pause/run` (oder `config.paused`) | `CONFIG` | Ja | `mdi:pause-circle-outline` | Capture-Pause |
| `bars` | `config.bars` (`0`/`1`) | `CONFIG` | Ja | `mdi:crop-free` | Schwarze-Balken-Erkennung (Pillarbox + Master) |
| `bar_rows` | `config.barRows` (`0`/`1`) | `CONFIG` | Ja | `mdi:arrow-expand-vertical` | Horizontale Letterbox-Balken erkennen |
| `edge_top` | `config.edgeTop` | `CONFIG` | Ja | `mdi:border-top` | Kante Oben aktiv |
| `edge_right` | `config.edgeRight` | `CONFIG` | Ja | `mdi:border-right` | Kante Rechts aktiv |
| `edge_bottom` | `config.edgeBottom` | `CONFIG` | Ja | `mdi:border-bottom` | Kante Unten aktiv |
| `edge_left` | `config.edgeLeft` | `CONFIG` | Ja | `mdi:border-left` | Kante Links aktiv |
| `adaptive_gamma` | `config.adaptiveGamma` (`0`/`1`) | `CONFIG` | Ja | `mdi:brightness-auto` | Szenen-adaptives Gamma |
| `hdr_linear` | `config.hdrLinear` | `CONFIG` | Nein *(advanced)* | `mdi:hdr` | Linear-Light HDR-Pipeline |
| `gamut` | `config.gamut` | `CONFIG` | Nein *(advanced)* | `mdi:palette-advanced` | BT.2020 → BT.709 Mapping |

### 5.2 Numbers (`number.py`)

| `key` / `translation_key` | API-Feld | Min / Max / Step | Einheit | Mode | `EntityCategory` | Default aktiv | Icon |
|---|---|---|---|---|---|---|---|
| `band_px` | `bandPx` | `0` / `300` / `1` | `px` | `BOX` | `CONFIG` | Ja | `mdi:border-outside` |
| `band_frac` | `bandFrac` | `0.01` / `0.50` / `0.01` | — | `SLIDER` | `CONFIG` | Nein *(nur wenn bandPx=0)* | `mdi:percent` |
| `led_count` | `ledCount` | `0` / `490` / `1` | `LEDs` | `BOX` | `CONFIG` | Ja | `mdi:led-outline` |
| `leds_top` | `ledsTop` | `0` / `490` / `1` | `LEDs` | `BOX` | `CONFIG` | Ja | `mdi:dock-top` |
| `leds_right` | `ledsRight` | `0` / `490` / `1` | `LEDs` | `BOX` | `CONFIG` | Ja | `mdi:dock-right` |
| `leds_bottom` | `ledsBottom` | `0` / `490` / `1` | `LEDs` | `BOX` | `CONFIG` | Ja | `mdi:dock-bottom` |
| `leds_left` | `ledsLeft` | `0` / `490` / `1` | `LEDs` | `BOX` | `CONFIG` | Ja | `mdi:dock-left` |
| `map_offset` | `mapOffset` | `-490` / `490` / `1` | `LEDs` | `BOX` | `CONFIG` | Ja | `mdi:rotate-right` |
| `wled_port` | `wledPort` | `1` / `65535` / `1` | — | `BOX` | `CONFIG` | Nein | `mdi:ethernet` |
| `wled_timeout` | `wledTimeout` | `1` / `255` / `1` | `s` | `BOX` | `CONFIG` | Nein | `mdi:timer-outline` |
| `saturation` | `saturation` | `0.0` / `4.0` / `0.05` | — | `SLIDER` | `CONFIG` | Ja | `mdi:invert-colors` |
| `gamma` | `gamma` | `1.0` / `4.0` / `0.05` | — | `SLIDER` | `CONFIG` | Ja | `mdi:gamma` |
| `gamma_min` | `gammaMin` | `0.5` / `3.0` / `0.05` | — | `SLIDER` | `CONFIG` | Nein | `mdi:arrow-collapse-down` |
| `gamma_max` | `gammaMax` | `0.5` / `4.0` / `0.05` | — | `SLIDER` | `CONFIG` | Nein | `mdi:arrow-collapse-up` |
| `adapt_tau` | `adaptTau` | `0.2` / `60.0` / `0.2` | `s` | `BOX` | `CONFIG` | Nein | `mdi:sine-wave` |
| `gain` | `gain` | `0.1` / `8.0` / `0.05` | — | `SLIDER` | `CONFIG` | Ja | `mdi:brightness-6` |
| `black` | `black` | `0` / `200` / `1` | — | `SLIDER` | `CONFIG` | Ja | `mdi:contrast-box` |
| `floor` | `floor` | `0` / `255` / `1` | — | `SLIDER` | `CONFIG` | Ja | `mdi:brightness-4` |
| `alpha` | `alpha` | `0.02` / `1.0` / `0.02` | — | `SLIDER` | `CONFIG` | Ja | `mdi:blur` |
| `alpha_fast` | `alphaFast` | `0.02` / `1.0` / `0.02` | — | `SLIDER` | `CONFIG` | Nein | `mdi:flash` |
| `alpha_cut` | `alphaCut` | `0` / `200` / `1` | — | `BOX` | `CONFIG` | Nein | `mdi:content-cut` |
| `spatial` | `spatial` | `0.0` / `1.0` / `0.05` | — | `SLIDER` | `CONFIG` | Ja | `mdi:gradient-horizontal` |
| `punch` | `punch` | `0.0` / `1.0` / `0.05` | — | `SLIDER` | `CONFIG` | Nein | `mdi:flare` |
| `punch_frames` | `punchFrames` | `0` / `60` / `1` | `frames` | `BOX` | `CONFIG` | Nein | `mdi:animation-play` |
| `peak` | `peak` | `100` / `4000` / `10` | `nits` | `BOX` | `CONFIG` | Ja | `mdi:white-balance-sunny` |
| `chroma_fade_lo` | `chromaFadeLo` | `0` / `255` / `1` | — | `BOX` | `CONFIG` | Nein | `mdi:eye-minus` |
| `chroma_fade_hi` | `chromaFadeHi` | `0` / `255` / `1` | — | `BOX` | `CONFIG` | Nein | `mdi:eye-plus` |
| `bar_thresh` | `barThresh` | `17` / `80` / `1` | — | `BOX` | `CONFIG` | Ja | `mdi:tune-variant` |
| `bar_hold` | `barHold` | `1` / `90` / `1` | `frames` | `BOX` | `CONFIG` | Nein | `mdi:timer-sand` |
| `stale_ms` | `staleMs` | `0` / `600000` / `500` | `ms` | `BOX` | `CONFIG` | Nein | `mdi:sleep` |
| `stale_level` | `staleLevel` | `0.0` / `1.0` / `0.05` | — | `SLIDER` | `CONFIG` | Nein | `mdi:brightness-3` |
| `target_fps` | `targetFps` | `0` / `120` / `1` | `fps` | `BOX` | `CONFIG` | Ja | `mdi:speedometer` |
| `zone_sample` | `zoneSample` | `1` / `8` / `1` | `px` | `BOX` | `CONFIG` | Nein | `mdi:grid` |
| `white_r` | `whiteR` | `0.1` / `4.0` / `0.02` | — | `SLIDER` | `CONFIG` | Nein | `mdi:circle` |
| `white_g` | `whiteG` | `0.1` / `4.0` / `0.02` | — | `SLIDER` | `CONFIG` | Nein | `mdi:circle` |
| `white_b` | `whiteB` | `0.1` / `4.0` / `0.02` | — | `SLIDER` | `CONFIG` | Nein | `mdi:circle` |
| `ppi_zones` | `ppiZones` | `4` / `73` / `1` | — | `BOX` | `CONFIG` | Nein | `mdi:dots-square` |
| `ppi_settle_ms` | `ppiSettleMs` | `-1` / `200` / `1` | `ms` | `BOX` | `CONFIG` | Nein | `mdi:clock-outline` |

### 5.3 Selects (`select.py`)

| `key` / `translation_key` | API-Feld | Optionen (Mapping HA ↔ API) | `EntityCategory` | Default aktiv | Icon |
|---|---|---|---|---|---|
| `map_reverse` | `mapReverse` | `clockwise` (`0`), `counter_clockwise` (`1`) | `CONFIG` | Ja | `mdi:swap-horizontal` |
| `hdr_mode` | `hdr` | `sdr_bt709` (`0`), `hdr_pq` (`1`), `auto` (`2`) | `CONFIG` | Ja | `mdi:hdr` |
| `signal_range` | `range` | `auto` (`0`), `full` (`1`), `limited` (`2`) | `CONFIG` | Ja | `mdi:contrast` |
| `capture_backend` | `captureBackend` | `video_plane`, `ppi`, `file` | `CONFIG` | Nein | `mdi:video-input-component` |

### 5.4 Text (`text.py`)

| `key` / `translation_key` | API-Feld | Pattern / Validierung | `EntityCategory` | Default aktiv | Icon |
|---|---|---|---|---|---|
| `wled_ip` | `wledIp` | IPv4-Regex oder leer (Trim vor Send) | `CONFIG` | Ja | `mdi:ip-network` |

### 5.5 Buttons (`button.py`)

| `key` / `translation_key` | API-Action | `EntityCategory` | Default aktiv | Icon |
|---|---|---|---|---|
| `blackout` | `POST /api/action {"action": "blackout"}` | `CONFIG` | Ja | `mdi:led-off` |
| `reset_config` | `POST /api/action {"action": "reset_config"}` | `CONFIG` | Nein *(Schutz vor Fehlbedienung)* | `mdi:restore` |

### 5.6 Sensors (`sensor.py`)

| `key` / `translation_key` | Quelle (`status`) | Einheit / DeviceClass / StateClass | `EntityCategory` | Default aktiv |
|---|---|---|---|---|
| `window_fps` | `window_fps` (auf 1 Nachkommastelle runden) | `fps` / `MEASUREMENT` | `DIAGNOSTIC` | Ja |
| `capture_ok` | `capture_ok` | `frames` / `TOTAL_INCREASING` | `DIAGNOSTIC` | Ja |
| `capture_fail` | `capture_fail` | `frames` / `TOTAL_INCREASING` | `DIAGNOSTIC` | Ja |
| `consecutive_fail` | `consecutive_fail` | `frames` / `MEASUREMENT` | `DIAGNOSTIC` | Nein |
| `mean_capture_ms` | `mean_capture_ms` | `ms` / `DURATION` / `MEASUREMENT` | `DIAGNOSTIC` | Ja |
| `wled_sent_ok` | `wled_sent_ok` | `packets` / `TOTAL_INCREASING` | `DIAGNOSTIC` | Nein |
| `wled_sent_fail` | `wled_sent_fail` | `packets` / `TOTAL_INCREASING` | `DIAGNOSTIC` | Ja |
| `zone_count` | `zone_count` | `zones` / `MEASUREMENT` | `DIAGNOSTIC` | Ja |
| `active_band_px` | `f"{band_x}x{band_y}"` (oder `band_x`) | `px` / `MEASUREMENT` | `DIAGNOSTIC` | Ja |
| `zone_layout` | `zone_layout` | — | `DIAGNOSTIC` | Nein |
| `backend_active` | `backend_active` | — | `DIAGNOSTIC` | Ja |
| `signal_info` | `signal` | — | `DIAGNOSTIC` | Ja |
| `power_state` | `power_state` | — | `DIAGNOSTIC` | Ja |
| `last_status` | `last_status` | — | `DIAGNOSTIC` | Nein |
| `active_bars` | z. B. `f"{bars.left},{bars.top}..{bars.right},{bars.bottom}"` | — (Extra-Attribute: `top`, `bottom`, `left`, `right`, `adopted`) | `DIAGNOSTIC` | Ja |
| `uptime` | `uptime_s` (umgerechnet oder `DURATION` in `s`) | `s` / `DURATION` | `DIAGNOSTIC` | Nein |

### 5.7 Binary Sensors (`binary_sensor.py`)

| `key` / `translation_key` | Quelle (`status`) | DeviceClass | `EntityCategory` | Default aktiv |
|---|---|---|---|---|
| `bars_detected` | `(bars.top > 0 or bars.left > 0 or (bars.bottom > 0 and ...) )` – genauer: `bars.enabled and (bars.top > 0 or bars.left > 0 or (last_dims -> height/width Vergleich))` bzw. Extra-Attribute | `None` | `DIAGNOSTIC` | Ja |
| `capture_healthy` | `consecutive_fail == 0 and capture_ok > 0` (sofern nicht `paused` / `standby`) | `RUNNING` | `DIAGNOSTIC` | Ja |

---

## 6. Home Assistant Services (`services.yaml`)

Zusätzlich zu den Entities sollen zwei Services registriert werden (in `__init__.py` über `async_setup`, mit `SupportsResponse.OPTIONAL` oder ohne Response):

1. **`tizen_ambilight.set_config`**
   * **Zweck:** Atomares Setzen mehrerer Parameter auf einmal (ideal für Film-/Gaming-Presets in Automationen, z. B. `bandPx: 30, bars: 1, barRows: 1, gamma: 1.4, saturation: 1.3`).
   * **Parameter:**
     * `entry_id` (optional oder `target` über Device/Entity, falls mehrere TVs vorhanden; wenn weggelassen und 1 Entry aktiv ist, diesen verwenden)
     * `settings` (`dict[str, Any]` – beliebige flache Konfigurationspaare gemäß Abschnitt 2.3)
2. **`tizen_ambilight.send_action`**
   * **Zweck:** Auslösen einer Aktion (`pause`, `run`, `test_on`, `test_off`, `blackout`, `reset_config`).
   * **Parameter:** `action` (Select mit den 6 erlaubten Werten)

---

## 7. Diagnostics, Übersetzungen & UX

1. **`diagnostics.py`:** Implementiert `async_get_config_entry_diagnostics`, gibt `entry.data`, `entry.options` (IP/Host unkritisch, ggf. `host` belassen oder Standard-Redaction falls gewünscht) sowie den kompletten letzten `status` + `config`-Snapshot aus dem Coordinator zurück.
2. **Übersetzungen (`strings.json`, `translations/en.json`, `translations/de.json`):**
   * Alle Config-Flow-Schritte, Reconfigure-Schritte, Options-Flow, Exceptions, Service-Beschreibungen sowie sämtliche `entity.<platform>.<translation_key>.name` (und `state`-Übersetzungen für `select`-Optionen) müssen vollständig in **Deutsch (`de.json`)** und **Englisch (`en.json`)** gepflegt werden.
   * `strings.json` und `translations/en.json` müssen strikt synchron gehalten werden (`hassfest` prüft dies!).
3. **Brand Assets:** Bereits unter `custom_components/tizen_ambilight/brand/` vorhanden – nicht überschreiben oder löschen.

---

## 8. Qualitäts-, Test- & Abnahmekriterien

Der umsetzende KI-Agent muss vor Abschluss folgende Prüfungen lokal bzw. per CI sicherstellen:
1. **Python & HA Kompatibilität:**
   * Python `>= 3.12`, Home Assistant `>= 2026.3.0`.
   * Strikte Typisierung, keine synchronen I/O-Calls im Event-Loop.
2. **Automatisierte Tests (`tests/`):**
   * Anlegen einer `pytest`-Suite mit `pytest-homeassistant-custom-component` (Mocking von `aiohttp` / `TizenAmbilightApiClient`), mindestens abdeckend:
     * `test_config_flow.py`: User-Flow (Erfolg, `cannot_connect`, `invalid_response`, `already_configured`), Reconfigure-Flow, Options-Flow.
     * `test_init.py`: Setup, Unload, Graceful Handling bei offline/nicht erreichbarem TV (`UpdateFailed`).
     * `test_entities.py`: Korrektes Lesen und Schreiben auf `switch`, `number` (inkl. `band_px`, `leds_top..left`), `select` (`hdr_mode`, `signal_range`), `text` (`wled_ip`), `button`, `sensor`, `binary_sensor`.
     * `test_services.py`: `set_config` und `send_action`.
3. **Linting & Validierung:**
   * `ruff check .` und `ruff format --check .` fehlerfrei.
   * `hassfest`- und `hacs/action`-Prüfungen in GitHub Actions grün (`main`).
4. **Live-Abnahme (falls im lokalen Netzwerk erreichbar):**
   * Testverbindung gegen den laufenden TV `http://192.168.178.48:8765/api/health`, `/api/status` und `/api/config` verifizieren.
