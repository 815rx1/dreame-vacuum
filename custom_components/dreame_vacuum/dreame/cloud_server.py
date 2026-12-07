"""Optional self-hosted cloud server support (fork addition).

A user may run a local replacement of the Dreame/MOVA/Trouver cloud (HTTPS API and MQTT/TLS). When a
custom cloud host is configured, every connection that would go to the vendor's cloud domain is sent to
that host instead. The original hostname is still used for SNI, the HTTP Host header, URL paths and MQTT
topics, so the requests look exactly like the ones sent to the vendor cloud.

Redirected connections are verified strictly against the vendor's private root CA that the integration
already uses for MQTT (chain only, no hostname check, no fallback to public CAs).

Without a configured host nothing in this module changes the behaviour of the integration.
"""

from __future__ import annotations

import ipaddress
import re

_HOSTNAME_LABEL = re.compile(r"^(?!-)[a-z0-9-]{1,63}(?<!-)$")


def normalize_cloud_host(value: str | None) -> str | None:
    """Return the normalized host name or IP address, None for an empty value.

    Raises ValueError for anything that is not a bare host name or IP address
    (no scheme, port, path, user info or whitespace).
    """
    if value is None:
        return None
    host = str(value).strip().lower()
    if not host:
        return None
    if host.startswith("[") and host.endswith("]"):
        host = host[1:-1]
    try:
        return str(ipaddress.ip_address(host))
    except ValueError:
        pass
    host = host.rstrip(".")
    if not host or len(host) > 253:
        raise ValueError("invalid host")
    labels = host.split(".")
    if not all(_HOSTNAME_LABEL.match(label) for label in labels):
        raise ValueError("invalid host")
    if labels[-1].isdigit():
        # Looks like a (broken) IPv4 address, e.g. "192.168.1" or "1.2.3.456"
        raise ValueError("invalid host")
    return host


def cloud_domain(api_domain_suffix: str | None) -> str | None:
    """Return the registrable cloud domain (".mova-tech.com") from the API domain suffix (".iot.mova-tech.com")."""
    if not api_domain_suffix:
        return None
    labels = [label for label in str(api_domain_suffix).lower().strip(".").split(".") if label]
    if len(labels) < 2:
        return None
    return "." + ".".join(labels[-2:])


def route(host: str | None, cloud_host: str | None, api_domain_suffix: str | None) -> tuple[str | None, bool]:
    """Return (address to connect to, redirected) for an outgoing connection to host."""
    if not cloud_host or not host:
        return host, False
    name = str(host).lower().rstrip(".")
    if name.startswith("[") and name.endswith("]"):
        name = name[1:-1]
    if name == cloud_host:
        return cloud_host, True
    domain = cloud_domain(api_domain_suffix)
    if domain and (name.endswith(domain) or name == domain[1:]):
        return cloud_host, True
    return host, False
