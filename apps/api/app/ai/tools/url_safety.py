from __future__ import annotations

import ipaddress
from urllib.parse import urlsplit


_BLOCKED_HOSTS = {"localhost", "localhost.localdomain", "metadata.google.internal", "host.docker.internal"}


def validate_public_http_url(url: str) -> str:
    """Reject obvious SSRF destinations before a fetch adapter is allowed to run.

    DNS resolution and redirect re-validation must also be enforced by the HTTP fetcher;
    this helper is a first-layer guard, not a complete network isolation boundary.
    """
    parsed = urlsplit(url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise ValueError("Only absolute HTTP(S) URLs are permitted")
    host = parsed.hostname.rstrip(".").lower()
    if host in _BLOCKED_HOSTS or host.endswith((".local", ".internal", ".localhost")):
        raise ValueError("Local and internal hostnames are blocked")
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        address = None
    if address and (not address.is_global or address.is_private or address.is_loopback or address.is_link_local or address.is_reserved):
        raise ValueError("Non-public IP destinations are blocked")
    if parsed.username or parsed.password:
        raise ValueError("URLs with embedded credentials are blocked")
    return url
