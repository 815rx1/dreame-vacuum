"""Tests for the cloud server option in the Dreame Home cloud protocol."""

import base64
import datetime
import json
import zlib

import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID

from custom_components.dreame_vacuum.dreame import protocol
from custom_components.dreame_vacuum.dreame.protocol import DreameVacuumDreameHomeCloudProtocol, DreameVacuumProtocol

Cloud = DreameVacuumDreameHomeCloudProtocol


class _Recorder:
    """Stand-in for DreameTLSSocket that records its arguments."""

    calls: list = []

    def __init__(self, host, port, server_name, timeout, strings, private_ca=False, strict=False):
        type(self).calls.append(
            {"host": host, "port": port, "sni": server_name, "private_ca": private_ca, "strict": strict}
        )


def _strings(account_type):
    strings = json.loads(zlib.decompress(base64.b64decode(protocol.DREAME_STRINGS), zlib.MAX_WBITS | 32))
    # Same per-account replacement as login() does for the cloud domain
    if account_type == "mova":
        strings[0] = strings[50]
    elif account_type == "trouver":
        strings[0] = strings[52]
    return strings


@pytest.fixture
def recorder(monkeypatch):
    _Recorder.calls = []
    monkeypatch.setattr(Cloud, "DreameTLSSocket", _Recorder)
    return _Recorder.calls


def _cloud(account_type="mova", cloud_host=None):
    cloud = Cloud("user", "password", account_type, "eu", None, "1", cloud_host)
    cloud._strings = _strings(account_type)
    return cloud


def test_default_is_unchanged(recorder):
    """Without the option the socket gets exactly the upstream arguments."""
    cloud = _cloud()
    api_host = cloud.get_api_url().split("//")[1].split(":")[0]
    cloud._tls_socket(api_host, 13267, 6)
    cloud._tls_socket("20000.mt.eu.iot.mova-tech.com", 19974, 15, private_ca=True)
    assert recorder == [
        {"host": api_host, "port": 13267, "sni": api_host, "private_ca": False, "strict": False},
        {
            "host": "20000.mt.eu.iot.mova-tech.com",
            "port": 19974,
            "sni": "20000.mt.eu.iot.mova-tech.com",
            "private_ca": True,
            "strict": False,
        },
    ]


@pytest.mark.parametrize("account_type", ["mova", "dreame", "trouver"])
def test_vendor_hosts_are_redirected(recorder, account_type):
    cloud = _cloud(account_type, "192.168.1.10")
    api_host = cloud.get_api_url().split("//")[1].split(":")[0]
    mqtt_host = "20000.mt.eu" + cloud._strings[0]
    cloud._tls_socket(api_host, 13267, 6)
    cloud._tls_socket(mqtt_host, 19974, 15, private_ca=True)
    assert recorder == [
        {"host": "192.168.1.10", "port": 13267, "sni": api_host, "private_ca": True, "strict": True},
        {"host": "192.168.1.10", "port": 19974, "sni": mqtt_host, "private_ca": True, "strict": True},
    ]


def test_other_hosts_are_not_redirected(recorder):
    cloud = _cloud("mova", "192.168.1.10")
    cloud._tls_socket("oss.example.com", 443, 6)
    cloud._tls_socket("eu.iot.dreame.tech", 13267, 6)
    assert [c["host"] for c in recorder] == ["oss.example.com", "eu.iot.dreame.tech"]
    assert not any(c["strict"] or c["private_ca"] for c in recorder)


def test_custom_host_urls_use_strict_private_trust(recorder):
    """File URLs returned by the custom server point to the server itself."""
    cloud = _cloud("mova", "192.168.1.10")
    cloud._tls_socket("192.168.1.10", 13267, 6)
    assert recorder == [{"host": "192.168.1.10", "port": 13267, "sni": "192.168.1.10", "private_ca": True, "strict": True}]


def test_invalid_cloud_host_is_rejected():
    with pytest.raises(ValueError):
        Cloud("user", "password", "mova", "eu", None, "1", "https://192.168.1.10")


def test_protocol_passes_cloud_host_only_to_dreame_cloud():
    proto = DreameVacuumProtocol(
        username="user", password="password", country="eu", account_type="mova", cloud_host="cloud.lan"
    )
    assert proto.cloud._cloud_host == "cloud.lan"
    proto = DreameVacuumProtocol(username="user", password="password", country="eu", account_type="mova")
    assert proto.cloud._cloud_host is None


def _certificate_body(cert):
    der = cert.public_bytes(serialization.Encoding.DER)
    entry = len(der).to_bytes(3, "big") + der
    return len(entry).to_bytes(3, "big") + entry  # TLS 1.2 Certificate message body


def _self_signed():
    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "client")])
    now = datetime.datetime.now(datetime.timezone.utc)
    return (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(1)
        .not_valid_before(now - datetime.timedelta(days=1))
        .not_valid_after(now + datetime.timedelta(days=1))
        .sign(key, hashes.SHA256())
    )


def test_strict_mode_does_not_fall_back_to_public_cas(monkeypatch):
    """A certificate that does not chain to the private root is rejected without trying public CAs."""
    used_public = []
    monkeypatch.setattr(protocol, "PolicyBuilder", lambda: used_public.append(True))
    body = _certificate_body(_self_signed())

    strict = Cloud.DreameTLSSocket("192.168.1.10", 13267, "eu.iot.mova-tech.com", 5, None, private_ca=True, strict=True)
    with pytest.raises(ConnectionError, match="certificate verify failed"):
        strict._verify_chain(body, False)
    assert used_public == []

    relaxed = Cloud.DreameTLSSocket("eu.iot.mova-tech.com", 19974, "eu.iot.mova-tech.com", 5, None, private_ca=True)
    with pytest.raises(ConnectionError, match="certificate verify failed"):
        relaxed._verify_chain(body, False)
    assert used_public == [True]  # upstream behaviour: falls back to the public CA store


class _Sentinel(Exception):
    """Raised instead of opening a real connection."""


class _NoConnectRecorder(_Recorder):
    def connect(self):
        raise _Sentinel()


@pytest.fixture
def call_site_recorder(monkeypatch):
    _Recorder.calls = []
    monkeypatch.setattr(Cloud, "DreameTLSSocket", _NoConnectRecorder)
    return _Recorder.calls


def _mqtt_client(cloud):
    import paho.mqtt
    import paho.mqtt.client

    if paho.mqtt.__version__[0] > "1":
        return cloud.DreameClient(paho.mqtt.client.CallbackAPIVersion.VERSION1, "k", clean_session=True, userdata=cloud)
    return cloud.DreameClient("k", clean_session=True, userdata=cloud)


@pytest.mark.parametrize("cloud_host", [None, "192.168.1.10"])
def test_mqtt_call_site(call_site_recorder, cloud_host):
    """The real MQTT socket factory goes through the routing."""
    cloud = _cloud("mova", cloud_host)
    client = _mqtt_client(cloud)
    mqtt_host = "20000.mt.eu" + cloud._strings[0]
    client._host = mqtt_host
    client._port = 19974
    with pytest.raises(_Sentinel):
        client._create_socket_connection()
    expected_host = cloud_host or mqtt_host
    assert call_site_recorder == [
        {"host": expected_host, "port": 19974, "sni": mqtt_host, "private_ca": True, "strict": bool(cloud_host)}
    ]


@pytest.mark.parametrize("cloud_host", [None, "192.168.1.10"])
def test_mqtt_call_site_with_httpdns_address(call_site_recorder, cloud_host):
    """v2.0.5: the MQTT socket uses the HTTPDNS address without a custom server, never with one."""
    cloud = _cloud("mova", cloud_host)
    client = _mqtt_client(cloud)
    mqtt_host = "app.mt.eu" + cloud._strings[0]
    client._host = mqtt_host
    client._port = 19974
    client._resolved_ip = "198.51.100.7"  # TEST-NET-2
    with pytest.raises(_Sentinel):
        client._create_socket_connection()
    expected_host = cloud_host or "198.51.100.7"
    assert call_site_recorder == [
        {"host": expected_host, "port": 19974, "sni": mqtt_host, "private_ca": True, "strict": bool(cloud_host)}
    ]


@pytest.mark.parametrize("cloud_host", [None, "192.168.1.10"])
def test_https_call_site(call_site_recorder, cloud_host):
    """The real HTTPS client (API, login, file downloads) goes through the routing."""
    cloud = _cloud("mova", cloud_host)
    api_host = cloud.get_api_url().split("//")[1].split(":")[0]
    with pytest.raises(_Sentinel):
        cloud._http("GET", f"https://{api_host}:13267/x", {}, None, 6)
    expected_host = cloud_host or api_host
    assert call_site_recorder == [
        {"host": expected_host, "port": 13267, "sni": api_host, "private_ca": bool(cloud_host), "strict": bool(cloud_host)}
    ]


def test_device_forwards_cloud_host_positionally():
    """Coordinator -> device -> protocol pass cloud_host as the last positional argument."""
    from custom_components.dreame_vacuum.dreame.device import DreameVacuumDevice

    device = DreameVacuumDevice("n", None, None, None, "user", "password", "eu", True, "mova", "1", None, "cloud.lan")
    try:
        assert device._protocol.cloud._cloud_host == "cloud.lan"
    finally:
        device._protocol.disconnect()


def test_mi_account_ignores_cloud_host():
    proto = DreameVacuumProtocol(
        username="user", password="password", country="de", account_type="mi", cloud_host="cloud.lan"
    )
    assert not isinstance(proto.cloud, Cloud)
    assert not hasattr(proto.cloud, "_cloud_host")
