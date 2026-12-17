<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="custom_components/tizen_ambilight/brand/dark_logo@2x.png">
    <source media="(prefers-color-scheme: light)" srcset="custom_components/tizen_ambilight/brand/logo@2x.png">
    <img alt="TizenAmbilight Logo" src="custom_components/tizen_ambilight/brand/logo@2x.png" width="520">
  </picture>
</p>

<h1 align="center">TizenAmbilight for Home Assistant</h1>

<p align="center">
  <a href="https://www.home-assistant.io/integrations/marketplace/"><img src="https://img.shields.io/badge/Home%20Assistant-Marketplace-41BDF5.svg?style=for-the-badge" alt="Home Assistant Marketplace"></a>
  <a href="https://github.com/vitals5/ha-tizen-ambilight/actions/workflows/hassfest.yml"><img src="https://img.shields.io/github/actions/workflow/status/vitals5/ha-tizen-ambilight/hassfest.yml?branch=main&label=hassfest&style=for-the-badge" alt="hassfest"></a>
  <a href="https://github.com/vitals5/ha-tizen-ambilight/actions/workflows/validate.yml"><img src="https://img.shields.io/github/actions/workflow/status/vitals5/ha-tizen-ambilight/validate.yml?branch=main&label=HACS%20Validate&style=for-the-badge" alt="HACS Validate"></a>
  <a href="https://github.com/vitals5/ha-tizen-ambilight/blob/main/LICENSE"><img src="https://img.shields.io/github/license/vitals5/ha-tizen-ambilight?style=for-the-badge" alt="License"></a>
</p>

<p align="center">
  Native Home Assistant integration to configure, tune, and control <strong><a href="https://github.com/vitals5/TizenAmbilight">TizenAmbilight</a></strong> directly on Samsung Tizen Smart TVs — without any capture cards, HDMI splitters, or external helper scripts.
</p>

---

> [!NOTE]
> **Full Implementation Ready:** This integration implements the complete Home Assistant 2026.3+ specification defined in **[LASTENHEFT.md](LASTENHEFT.md)** with full entity coverage, services, diagnostics, English & German translations, and automated tests.

## Prerequisites

* A Samsung Tizen Smart TV running **[vitals5/TizenAmbilight](https://github.com/vitals5/TizenAmbilight)** (build **v16** or newer) with the embedded HTTP REST API enabled (default port **`8765`**).
* A **WLED** controller on the same local network.
* **Home Assistant `2026.3.0`** or newer (with built-in **Marketplace** starting in **`2026.11`**).

---

## Features

* **Zero external scripts:** Communicates directly with `http://<tv-ip>:8765` over your LAN (`local_polling`).
* **Full WLED & LED geometry control:**
  * Configure `wledIp`, `wledPort`, `wledTimeout`, and master `outputEnabled` switch.
  * Set **exact per-side LED counts** (`ledsTop`, `ledsRight`, `ledsBottom`, `ledsLeft`), active edges, `mapOffset`, and `mapReverse`.
  * Interactive **4-edge test pattern** (`testPattern`) to verify corner alignment.
* **Pixel border width & black-bar cropping:**
  * Configure `bandPx` (sampling depth in video-plane pixels) and `bars` / `barRows` so letterbox & pillarbox black bars are automatically skipped and active picture edges are sampled accurately.
* **Live image, HDR & smoothing tuning:**
  * Adjust `hdr` (`SDR BT.709` / `HDR PQ` / `Auto`), `range`, `peak` nits, `saturation`, `gamma`, `adaptiveGamma`, `alpha`, `spatial`, `black`, `floor`, `targetFps`, and more — persisted directly in the TV app's `settings.json`.
* **Diagnostics & Automations:**
  * Live sensors for FPS, capture status, active zone layout, detected black bars, and WLED packet counters.
  * Services (`tizen_ambilight.set_config`, `tizen_ambilight.send_action`) for movie/gaming presets.

---

## Installation

### Option 1: Home Assistant Marketplace (Custom Repository)

[![Open your Home Assistant instance and open a repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=vitals5&repository=ha-tizen-ambilight&category=integration)

1. Go to **Settings → Marketplace** in Home Assistant (connect your GitHub account if prompted).
2. In the upper-right corner, select **Add from link**.
3. Under **GitHub link**, enter `https://github.com/vitals5/ha-tizen-ambilight` (or `vitals5/ha-tizen-ambilight`) and select **Add** (if prompted for **Type**, select **Integration**).
4. Select **TizenAmbilight** in the Marketplace list, install it, and restart Home Assistant if prompted.

> [!NOTE]
> Running **Home Assistant `2026.3`–`2026.10`**? Add `https://github.com/vitals5/ha-tizen-ambilight` as a custom **Integration** repository in legacy **HACS**.

### Option 2: Manual Installation

1. Copy the `custom_components/tizen_ambilight` directory into your Home Assistant `<config>/custom_components/` folder.
2. Restart Home Assistant.

---

## Configuration

1. Go to **Settings → Devices & Services → Add Integration**.
2. Search for **TizenAmbilight**.
3. Enter your Samsung TV's IP address (e.g. `192.168.178.48`) and API port (`8765`).
4. Adjust all WLED, LED geometry, border width (`bandPx`), black-bar, and color parameters directly via the device's entities in Home Assistant.

---

## Specification & Development

The complete functional and technical specification for implementing all platforms, coordinator logic, config/options flows, services, translations, and tests is documented in **[LASTENHEFT.md](LASTENHEFT.md)**.

## Credits & License

* Built for **[vitals5/TizenAmbilight](https://github.com/vitals5/TizenAmbilight)** (fork of [RitwickVerma/TizenAmbilight](https://github.com/RitwickVerma/TizenAmbilight)).
* Licensed under the [MIT License](LICENSE).
