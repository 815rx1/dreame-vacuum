# Changelog of the fork

This file lists only the changes of this fork. Upstream changes are listed in the
[upstream releases](https://github.com/Tasshack/dreame-vacuum/releases).

## v2.0.5-mova.1

Based on upstream v2.0.5. All fork features are kept.

### Changed
- **Custom cloud server and HTTPDNS**: upstream v2.0.5 resolves the MQTT host through an HTTPDNS service and connects
  to the returned address, which would bypass the custom cloud server. With the cloud host option set, the fork skips
  the HTTPDNS lookup entirely and connects to the custom server as before. Without the option the behaviour is exactly
  upstream v2.0.5 (accounts on the vendor cloud keep using HTTPDNS and connect to the resolved address).
  Tests: `tests/test_httpdns_cloud_host.py`, `tests/test_protocol_cloud_server.py`.
- **Water stain cleaning stays off**: upstream v2.0.5 now supports `water_stain_cleaning` in the device methods
  (it adds `"waterstain": 1` to the cleaning command). The fork keeps accepting the option in the services but never
  forwards it, as a permanent decision (no stain/beta cleaning features). `tests/test_clean_area_args.py` fails if a
  future merge brings the forwarding back.

### Note for self-hosted cloud servers
- Upstream v2.0.5 subscribes to the device status with a wildcard (`/status/<did>/<uid>/<model>/#`) instead of the
  fixed topic. A self-hosted server that pushes values to app clients must route them by topic matching (including
  `#`), not by comparing the subscription strings.

### Tests
- `habluetooth` pinned to 9.0.0 in `requirements_test.txt` (habluetooth 10 removed `util.recover_adapter`, which the
  pinned Home Assistant test plugin patches).

## v2.0.4-mova.3

Based on upstream v2.0.4.

### Fixed
- **Room, zone and spot cleaning failed** on v2.0.4 with "unexpected keyword argument 'water_stain_cleaning'"
  (upstream issue 2010): upstream v2.0.4 forwards the new `water_stain_cleaning` option to device methods that do not
  accept it yet. The fork accepts the option in the services but does not forward it until upstream ships the matching
  device code. A test binds the forwarded arguments to the real device method signatures.

## v2.0.4-mova.2

Based on upstream v2.0.4.

### Fixed
- **Station activity sensor** became unavailable on v2.0.4-mova.1 whenever no earlier phase matched (e.g. an idle
  base station): upstream v2.0.4 renamed the status properties `dust_bag_drying` / `dust_bag_drying_paused` to
  `drying_dust_bag` / `drying_dust_bag_paused`. The sensor now uses the new names, and a test checks that every status
  property it reads exists on the real status class.

## v2.0.4-mova.1

Based on upstream v2.0.4. All fork features are kept (cloud host option, station activity sensor,
`vacuum_set_volume`).

### Changed
- **Room cleaning route**: upstream v2.0.4 now ships its own fix for robots with `cleaning_route_v2` (upstream
  issue 1973) and offers the route select for these robots in every cleaning mode, as the vendor app does. The fork
  takes the upstream rule and drops its own v2.0.3-mova.2 variant. The fork keeps one guard: the select stays
  unavailable while the room reports no route value.

### Fixed
- Room cleaning route on robots without `cleaning_route_v2`: the cleaning mode is now compared by value (`==`)
  instead of identity (`is`), so a room whose mode is stored as an enum member is recognized as mopping.

## v2.0.3-mova.3

Based on upstream v2.0.3.

### Added
- **Service `dreame_vacuum.vacuum_set_volume`** (target: the vacuum entity; fields `volume` 0-100 and optional
  `play_sound`, default `false`). It sets the voice volume **without** the sample sound that the robot plays after a
  change through the volume number entity (`number.<name>_volume`), so automations can change the volume silently,
  e.g. mute the robot at night and restore the volume in the morning. The number entity keeps playing the sample
  sound as before, like the volume slider in the app. If the robot does not accept the volume, the service call
  fails with an error, so an automation trace shows it.
- Tests for the volume setter and the service definition.

### Changed
- `set_volume()` of the device has a keyword-only `play_sound` argument (default `true`). Existing calls with one
  argument behave as before; a second positional argument is still rejected.

## v2.0.3-mova.2

Based on upstream v2.0.3.

### Fixed
- **Room cleaning route** (`select.<name>_room_<id>_cleaning_route`) was always unavailable on robots with the newer
  route handling (`cleaning_route_v2`, e.g. MOVA Z60 Ultra Roller). These robots keep a route per room also when the
  room is swept and mopped, so on them the select is now available for rooms in *mopping*, *sweeping and mopping* and
  *mopping after sweeping* mode. Older robots keep the upstream rule (*mopping* rooms only). Rooms in *sweeping* mode
  or with an unknown mode stay unavailable, and a running task still locks the select as before. On all robots the
  select is now also unavailable for rooms without a route value (upstream showed a fallback value there that could
  not be changed). The route is written with the existing per-room setter, the same path as the other room settings.
  The same problem is reported upstream (Tasshack/dreame-vacuum, issue 1973).

### Added
- Tests for the availability of the room cleaning route select.

## v2.0.3-mova.1

Based on upstream v2.0.3.

### Added
- **Self-hosted cloud server** (Dreame, MOVA and Trouver accounts). New optional field in the login step and in the
  integration options. When set, all connections to the vendor cloud domain (HTTPS API, MQTT and file downloads) go
  to that host instead. The original host names are kept for SNI, Host header, URL paths and MQTT topics.
  Redirected connections are verified against the vendor's private root CA that the integration already uses for
  MQTT (chain only, no fallback to public CAs). Use dummy credentials with a self-hosted server, see the README.
  Changing the server discards the stored refresh token. Without the option nothing changes.
- **Station activity sensor** (`sensor.<name>_station_activity`) for devices with a self-wash or auto-empty base:
  what the base station is doing right now (returning to wash, washing, cleaning and adding water, draining,
  emptying, drying, mop change, water check, ...), independent of the cleaning task. Existing entities are unchanged.
- `raw_error` and `raw_faults` attributes on the error sensor, so codes that the integration does not know yet are
  still visible (they are reported as "no error" otherwise).
- Tests (pytest) and CI workflows for tests and releases.

### Fixed
- `DreameVacuumDeviceInfo.__repr__` raised an exception (wrong number of arguments, non-existing attribute).

### Changed
- Manifest documentation, issue tracker and code owner point to this fork. `cloud_host` is excluded from diagnostics.
