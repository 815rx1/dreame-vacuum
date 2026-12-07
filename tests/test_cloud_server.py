"""Tests for the self-hosted cloud server helpers."""

import pytest

from custom_components.dreame_vacuum.dreame.cloud_server import cloud_domain, normalize_cloud_host, route


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (None, None),
        ("", None),
        ("   ", None),
        ("192.168.1.10", "192.168.1.10"),
        (" 192.168.1.10 ", "192.168.1.10"),
        ("cloud.LAN", "cloud.lan"),
        ("cloud.lan.", "cloud.lan"),
        ("mova-cloud", "mova-cloud"),
        ("fd00::10", "fd00::10"),
        ("[fd00::10]", "fd00::10"),
    ],
)
def test_normalize_cloud_host_valid(value, expected):
    assert normalize_cloud_host(value) == expected


@pytest.mark.parametrize(
    "value",
    [
        "https://192.168.1.10",
        "192.168.1.10:13267",
        "cloud.lan/path",
        "user@cloud.lan",
        "cloud lan",
        "-cloud.lan",
        "cloud-.lan",
        "192.168.1",
        "1.2.3.456",
        "a" * 64 + ".lan",
        ".",
    ],
)
def test_normalize_cloud_host_invalid(value):
    with pytest.raises(ValueError):
        normalize_cloud_host(value)


@pytest.mark.parametrize(
    ("suffix", "expected"),
    [
        (".iot.mova-tech.com", ".mova-tech.com"),
        (".iot.dreame.tech", ".dreame.tech"),
        (".iot.trouver-tech.com", ".trouver-tech.com"),
        (None, None),
        ("", None),
        ("localhost", None),
    ],
)
def test_cloud_domain(suffix, expected):
    assert cloud_domain(suffix) == expected


MOVA = ".iot.mova-tech.com"


@pytest.mark.parametrize(
    ("host", "cloud_host", "expected"),
    [
        # Option not set: never redirected
        ("eu.iot.mova-tech.com", None, ("eu.iot.mova-tech.com", False)),
        ("eu.iot.mova-tech.com", "", ("eu.iot.mova-tech.com", False)),
        # API and MQTT hosts of the vendor cloud are redirected
        ("eu.iot.mova-tech.com", "192.168.1.10", ("192.168.1.10", True)),
        ("20000.mt.eu.iot.mova-tech.com", "192.168.1.10", ("192.168.1.10", True)),
        ("EU.IOT.MOVA-TECH.COM.", "192.168.1.10", ("192.168.1.10", True)),
        ("mova-tech.com", "192.168.1.10", ("192.168.1.10", True)),
        # URLs that already point to the custom server keep strict private trust
        ("192.168.1.10", "192.168.1.10", ("192.168.1.10", True)),
        ("cloud.lan", "cloud.lan", ("cloud.lan", True)),
        # Anything else is untouched
        ("oss.example.com", "192.168.1.10", ("oss.example.com", False)),
        ("evilmova-tech.com", "192.168.1.10", ("evilmova-tech.com", False)),
        ("eu.iot.dreame.tech", "192.168.1.10", ("eu.iot.dreame.tech", False)),
        ("192.168.1.11", "192.168.1.10", ("192.168.1.11", False)),
        (None, "192.168.1.10", (None, False)),
    ],
)
def test_route(host, cloud_host, expected):
    assert route(host, cloud_host, MOVA) == expected


def test_route_without_strings():
    """Before login the string table is not decoded: only the exact custom host is redirected."""
    assert route("eu.iot.mova-tech.com", "192.168.1.10", None) == ("eu.iot.mova-tech.com", False)
    assert route("192.168.1.10", "192.168.1.10", None) == ("192.168.1.10", True)
