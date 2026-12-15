<center>
<div align="center">

<hr>
<a href="https://dreame-vacuum.tasshack.com/"><img alt="Dreame Vacuum" src="https://dreame-vacuum.tasshack.com/logo.svg" width=400></a>
<hr>

<a href="https://dreame-vacuum.tasshack.com/"><img alt="Dreame Vacuum" src="https://dreame-vacuum.tasshack.com/dvc.png" width=480 /></a>

Complete app replacement with **Home Assistant** for **Dreame** robot vacuums.

[![Version](https://img.shields.io/github/manifest-json/v/815rx1/dreame-vacuum/mova?filename=custom_components%2Fdreame_vacuum%2Fmanifest.json&color=18bcf2&label=Version&style=for-the-badge)](https://github.com/815rx1/dreame-vacuum/releases)
[![HACS](https://img.shields.io/badge/HACS-Custom-orange.svg?logo=HomeAssistantCommunityStore&color=18bcf2&logoColor=white&style=for-the-badge)](https://github.com/hacs/integration)
[![Community Forum](https://img.shields.io/static/v1.svg?label=Community&message=Forum&color=18bcf2&logo=HomeAssistant&logoColor=white&style=for-the-badge)](https://community.home-assistant.io/t/custom-component-dreame-vacuum/473026)

</div>
</center>

<hr>

## About this fork

This is a fork of [Tasshack/dreame-vacuum](https://github.com/Tasshack/dreame-vacuum). It is not affiliated with
Tasshack, Dreame, MOVA or Trouver. It follows the upstream releases and adds a few things on top, mainly for running
a robot against a **self-hosted replacement of the vendor cloud** in the local network.

| | |
|---|---|
| Base | upstream `v2.0.3` |
| Fork version | `v2.0.3-mova.3` (scheme `v<upstream>-mova.<n>`) |
| Tested with | MOVA Z60 Ultra Roller Complete (`mova.vacuum.r9540h`) |
| Changes | [CHANGELOG_FORK.md](CHANGELOG_FORK.md) |

### What is different from upstream

- **Self-hosted cloud server** (optional, Dreame / MOVA / Trouver accounts): connections that would go to the vendor
  cloud are sent to a host of your choice. Without the option the integration behaves exactly like upstream.
- **Station activity sensor**: what the base station is doing right now (washing, adding water, draining, emptying,
  drying, ...). The vacuum entity keeps reporting `cleaning` during a mid-task mop wash, as upstream does.
- **Raw error codes** as attributes of the error sensor (`raw_error`, `raw_faults`).
- **Room cleaning route** per room also on robots with the newer route handling (e.g. MOVA Z60 Ultra Roller),
  including rooms that are swept and mopped; upstream leaves this select unavailable there.
- **Silent volume service** `dreame_vacuum.vacuum_set_volume`: sets the voice volume without the sample sound the
  robot plays after a change of the volume slider (for automations such as a night mute).

### Installation

HACS: *HACS → Integrations → ⋮ → Custom repositories*, add `https://github.com/815rx1/dreame-vacuum` as
*Integration*, then download **Dreame Vacuum (self-hosted cloud fork)** and restart Home Assistant.

Switching from upstream: remove the upstream repository in HACS (keep the integration and its configuration), add
this repository, download it and restart. The integration domain (`dreame_vacuum`) and all unique IDs are unchanged,
so the existing config entries, entities and dashboards keep working.

Manual: download `dreame_vacuum.zip` from the [latest release](https://github.com/815rx1/dreame-vacuum/releases),
create `<config>/custom_components/dreame_vacuum/` (remove an older copy first) and unpack the zip into it. The zip
holds the integration files at its root. Or use the `install` script.

### Self-hosted cloud server

Set **Self-hosted cloud server** in the login step or later under *Settings → Devices & services → Dreame Vacuum →
Configure*. Enter only a host name or an IP address (no `https://`, no port). Leave it empty to use the official cloud.

When it is set:
- Every connection to the vendor cloud domain of the account (e.g. `*.mova-tech.com` for MOVA) is opened to that host
  instead, on the same port (HTTPS API `13267`, MQTT port from the device's `bindDomain`). File URLs returned by the
  server must point to the same host name or IP address that is configured here, or to the vendor cloud domain.
- The original host names are kept for TLS SNI, the HTTP `Host` header, URL paths and MQTT topics.
- The server certificate must chain to the vendor's private device root CA that the integration already bundles for
  MQTT (chain only, no host name check, no fallback to public CAs). The robot only accepts a server that presents this
  chain, and in practice that is the shared device certificate whose private key ships in the vendor apps. So this
  check only proves that the server has that publicly known key, not that it is *your* server.
- **Use dummy credentials** (e.g. user `local`, password `local`) when you set up an entry against your own server, never
  your real vendor account: username, password hash and tokens are sent to whatever answers at the configured host.
  Anyone who can intercept or spoof traffic to that host in your network could read them. Prefer an IP address on a
  trusted network segment, run the server yourself and never expose it to the internet.
- Changing the server in the options discards the stored refresh token, so a token of one server is never sent to the
  other one; the next login uses the username and password of the entry.

The server itself is not part of this repository.

### Development

```
pip install -r requirements_test.txt
pytest
```

Branches: `master` mirrors upstream, `mova` (default) carries the fork. Upstream releases are merged into `mova`
(no rebase), then the manifest version is bumped to `v<upstream>-mova.1` and tagged; fork-only changes raise the
counter (`-mova.2`, ...). The release workflow builds `dreame_vacuum.zip` from the tag.

License: MIT, see [LICENSE](LICENSE). Original work © Tasshack.

<hr>

## Features

- Wide range of Dreame, MOVA, Mijia and Trouver robot vacuums and mops, configurable with a DreameHome, MovaHome, Xiaomi Home account or fully locally without the cloud
- Almost every setting and state exposed dynamically as auto generated entities
- Live and multi-floor map support with zone, spot and room cleaning
- Per-room suction, water volume and cleaning order for customized cleaning
- Persistent notifications and events for automations
- Cleaning/cruising history, obstacle photos, map backup & recovery and saved WiFi maps
- Backend translations for 40 languages
- Complete interactive map editor via embedded [Dreame Vacuum Card](https://dreame-vacuum-card.tasshack.com/)
<hr>

## [Documentation](https://dreame-vacuum.tasshack.com/)

- [Installation](https://dreame-vacuum.tasshack.com/installation) - Minimum Home Assistant version and hardware requirements, with [Marketplace](https://dreame-vacuum.tasshack.com/installation/marketplace) and [manual](https://dreame-vacuum.tasshack.com/installation/manually) setup steps
- [Configuration](https://dreame-vacuum.tasshack.com/configuration) - Adding the device with a [Dreamehome](https://dreame-vacuum.tasshack.com/configuration/dreamehome), [Xiaomi Home](https://dreame-vacuum.tasshack.com/configuration/xiaomihome), [MOVAhome](https://dreame-vacuum.tasshack.com/configuration/movahome) or [TROUVER](https://dreame-vacuum.tasshack.com/configuration/trouver) account, or [locally](https://dreame-vacuum.tasshack.com/configuration/local) over the LAN
- [Configuration Options](https://dreame-vacuum.tasshack.com/configuration-options) - Per device settings offered during setup and from the Configure button
- [Supported Devices](https://dreame-vacuum.tasshack.com/guide/more/supported-devices) - Model codes of every tested [Dreame](https://dreame-vacuum.tasshack.com/guide/more/supported-devices#dreame), [MOVA](https://dreame-vacuum.tasshack.com/guide/more/supported-devices#mova), [Mijia](https://dreame-vacuum.tasshack.com/guide/more/supported-devices#mijia) and [TROUVER](https://dreame-vacuum.tasshack.com/guide/more/supported-devices#trouver) robot with the features it exposes
- [How to Use](https://dreame-vacuum.tasshack.com/guide) - How entities, services and events come together on a dashboard
- [Dashboard](https://dreame-vacuum.tasshack.com/guide/dashboard) - Setup examples and YAML templates for every supported Lovelace card, including the built-in **[Dreame Vacuum Card](https://dvc.tasshack.com/)**
- [Entities](https://dreame-vacuum.tasshack.com/guide/entities) - What gets generated for a device, with [map](https://dreame-vacuum.tasshack.com/guide/entities/map-entities), [room](https://dreame-vacuum.tasshack.com/guide/entities/room-entities) and [consumable](https://dreame-vacuum.tasshack.com/guide/entities/consumable-entities) entities covered separately
- [Map Support](https://dreame-vacuum.tasshack.com/guide/map-support) - How map data is decoded and rendered, with [history](https://dreame-vacuum.tasshack.com/guide/map-support/history), [recovery](https://dreame-vacuum.tasshack.com/guide/map-support/recovery), [obstacle photos](https://dreame-vacuum.tasshack.com/guide/map-support/obstacles) and [WiFi maps](https://dreame-vacuum.tasshack.com/guide/map-support/wifi-map)
- [Services](https://dreame-vacuum.tasshack.com/guide/services) - Parameters and automation examples for [device](https://dreame-vacuum.tasshack.com/guide/services/vacuum-services) and [map](https://dreame-vacuum.tasshack.com/guide/services/map-services) control
- [Notifications](https://dreame-vacuum.tasshack.com/guide/notifications) - Which device events raise a persistent notification and how to turn them off
- [Events](https://dreame-vacuum.tasshack.com/guide/events) - Event types fired on the bus and the payloads they carry
- [FAQ](https://dreame-vacuum.tasshack.com/guide/more/faq) - Recurring questions from the issue tracker and their actual causes

<hr>

## Thanks To

 - [xiaomi_vacuum](https://github.com/pooyashahidi/xiaomi_vacuum) by [@pooyashahidi](https://github.com/pooyashahidi)
 - [Xiaomi MIoT for Home Assistant](https://github.com/ha0y/xiaomi_miot_raw) by [@ha0y](https://github.com/ha0y)
 - [Xiaomi Cloud Map Extractor](https://github.com/PiotrMachowski/Home-Assistant-custom-components-Xiaomi-Cloud-Map-Extractor) by [@PiotrMachowski](https://github.com/PiotrMachowski)
 - Dreame cloud authentication by [@kuudori](https://github.com/kuudori)
 - Mova cloud support by [@r1si](https://github.com/r1si)
