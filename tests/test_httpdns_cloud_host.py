"""v2.0.5: upstream resolves the MQTT host via HTTPDNS (Alibaba). With a custom cloud server the lookup must be skipped
and the connection must go to the custom server; without one the behaviour must be exactly upstream v2.0.5."""

import base64
import json
import zlib

import pytest

from custom_components.dreame_vacuum.dreame import protocol
from custom_components.dreame_vacuum.dreame.protocol import DreameVacuumDreameHomeCloudProtocol

Cloud = DreameVacuumDreameHomeCloudProtocol
MQTT_HOST = "app.mt.eu.iot.mova-tech.com"
HTTPDNS_IP = "198.51.100.7"          # TEST-NET-2, never a real server
CLOUD_HOST = "192.0.2.10"            # TEST-NET-1


class _Recorder:
    calls: list = []

    def __init__(self, host, port, server_name, timeout, strings, private_ca=False, strict=False):
        type(self).calls.append({"host": host, "port": port, "sni": server_name, "private_ca": private_ca,
                                 "strict": strict})

    def connect(self):
        return self


def _strings():
    strings = json.loads(zlib.decompress(base64.b64decode(protocol.DREAME_STRINGS), zlib.MAX_WBITS | 32))
    strings[0] = strings[50]          # MOVA account: same replacement as login()
    return strings


def _cloud(cloud_host=None):
    cloud = Cloud("user", "password", "mova", "eu", None, "1", cloud_host)
    cloud._strings = _strings()
    return cloud


@pytest.fixture
def recorder(monkeypatch):
    _Recorder.calls = []
    monkeypatch.setattr(Cloud, "DreameTLSSocket", _Recorder)
    return _Recorder.calls


def test_httpdns_address_used_without_cloud_host(recorder):
    _cloud()._tls_socket(MQTT_HOST, 19974, 10, private_ca=True, address=HTTPDNS_IP)
    assert recorder == [{"host": HTTPDNS_IP, "port": 19974, "sni": MQTT_HOST, "private_ca": True, "strict": False}]


def test_no_address_means_host_without_cloud_host(recorder):
    _cloud()._tls_socket(MQTT_HOST, 19974, 10, private_ca=True)
    assert recorder[0]["host"] == MQTT_HOST


def test_cloud_host_ignores_httpdns_address(recorder):
    _cloud(CLOUD_HOST)._tls_socket(MQTT_HOST, 19974, 10, private_ca=True, address=HTTPDNS_IP)
    assert recorder == [{"host": CLOUD_HOST, "port": 19974, "sni": MQTT_HOST, "private_ca": True, "strict": True}]


class _Response:
    status_code = 500

    def json(self):
        return {}


def _connect(cloud, monkeypatch):
    """Drive connect() up to the MQTT connect call without network."""
    http_calls, mqtt_calls = [], []
    monkeypatch.setattr(protocol.requests, "get", lambda *a, **k: http_calls.append((a, k)) or _Response())
    monkeypatch.setattr(Cloud.DreameClient, "connect", lambda self, host, port=1883, keepalive=60, *a, **k:
                        mqtt_calls.append((host, port, getattr(self, "_resolved_ip", "unset"))))
    monkeypatch.setattr(Cloud.DreameClient, "loop_start", lambda self: None)
    monkeypatch.setattr(cloud, "_set_client_key", lambda: True)
    monkeypatch.setattr(cloud, "_client_task", lambda: None)
    cloud._logged_in = True
    cloud._did = "123456"
    cloud._host = "20000.mt.eu.iot.mova-tech.com:19974"
    monkeypatch.setattr(cloud, "get_device_info", lambda: {"did": "123456"})
    cloud.connect(message_callback=lambda data: None)
    return http_calls, mqtt_calls


def test_connect_skips_httpdns_with_cloud_host(monkeypatch):
    http_calls, mqtt_calls = _connect(_cloud(CLOUD_HOST), monkeypatch)
    assert http_calls == []                                   # no request to the HTTPDNS service at all
    assert mqtt_calls == [(MQTT_HOST, 19974, None)]           # no resolved IP -> _tls_socket redirects to CLOUD_HOST


def test_connect_uses_httpdns_without_cloud_host(monkeypatch):
    http_calls, mqtt_calls = _connect(_cloud(), monkeypatch)
    assert len(http_calls) == 1                               # upstream behaviour kept (e.g. the L10s entry)
    assert mqtt_calls == [(MQTT_HOST, 19974, None)]           # HTTPDNS failed (500) -> system DNS fallback


class _Answer:
    status_code = 200

    def json(self):
        return {_strings()[102]: [{"type": 1, "data": HTTPDNS_IP}]}


def test_connect_resolved_address_without_cloud_host(monkeypatch):
    """HTTPDNS answers -> the MQTT client gets the resolved address (upstream v2.0.5 behaviour)."""
    cloud = _cloud()
    monkeypatch.setattr(protocol.requests, "get", lambda *a, **k: _Answer())
    mqtt_calls = []
    monkeypatch.setattr(Cloud.DreameClient, "connect", lambda self, host, port=1883, keepalive=60, *a, **k:
                        mqtt_calls.append((host, port, getattr(self, "_resolved_ip", "unset"))))
    monkeypatch.setattr(Cloud.DreameClient, "loop_start", lambda self: None)
    monkeypatch.setattr(cloud, "_set_client_key", lambda: True)
    monkeypatch.setattr(cloud, "_client_task", lambda: None)
    cloud._logged_in = True
    cloud._did = "123456"
    cloud._host = "20000.mt.eu.iot.mova-tech.com:19974"
    monkeypatch.setattr(cloud, "get_device_info", lambda: {"did": "123456"})
    cloud.connect(message_callback=lambda data: None)
    assert mqtt_calls == [(MQTT_HOST, 19974, HTTPDNS_IP)]


def test_connect_ignores_httpdns_answer_with_cloud_host(monkeypatch):
    """Even a working HTTPDNS service is never asked when a custom cloud server is set."""
    asked = []
    monkeypatch.setattr(protocol.requests, "get", lambda *a, **k: asked.append(a) or _Answer())
    http_calls, mqtt_calls = _connect(_cloud(CLOUD_HOST), monkeypatch)
    assert asked == [] and http_calls == []
    assert mqtt_calls == [(MQTT_HOST, 19974, None)]
