# Changelog of the fork

This file lists only the changes of this fork. Upstream changes are listed in the
[upstream releases](https://github.com/Tasshack/dreame-vacuum/releases).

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
