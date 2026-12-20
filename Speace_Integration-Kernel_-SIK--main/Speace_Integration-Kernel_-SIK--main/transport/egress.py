"""Runtime egress allowlist for the whole Python process (charter §4.0; SIK-I0 runtime probe).

The static probe shows that `sik/` has no network code. This guard covers everything else running in
the same process, including a stray `requests.get()` or `urllib` call in a script. While a guard is
active:

- name resolution (`socket.getaddrinfo`) is allowed only for hosts of registered, non-revoked
  endpoints, so an unregistered name is never even looked up;
- every `socket.connect`, `socket.sendto` and `socket.sendmsg` (audit events, PEP 578) must go to
  an address that the guard resolved for such a host, and that host must *still* be registered
  and not revoked at that moment (revocation takes effect on the next packet, audit F5);
- `socket.gethostbyname` is allowed only for those hosts, and `socket.gethostbyaddr` is refused
  (audit F4). Anything else raises `EgressDenied` before a packet leaves.

Behind an HTTP proxy (charter §18): pass `proxy="env"` (reads `HTTPS_PROXY`) or a proxy URL. The
proxy host is then reachable at socket level, so the destination is checked one layer up, for
`http.client` and everything built on it (`urllib`):

- `HTTPConnection.set_tunnel(host, port)` (the CONNECT target) must be a registered, non-revoked
  endpoint or an `extra_urls` terms page;
- a request in absolute form (`GET http://host/...`, plain-HTTP proxying) must name such a host.

Clients that do not use `http.client` (urllib3/requests, aiohttp, raw sockets) are *not* checked
at the tunnel layer when a proxy is configured: a raw socket to the proxy can carry any CONNECT.
Use only `urllib` behind a proxy, or add an allowlist on the proxy itself.

Limits, stated in §4.0: native extensions that open sockets without Python's `socket` module, and
child processes, are outside this guard. They need an OS-level control (container network policy,
firewall rule or proxy) if they are ever used.
"""

from __future__ import annotations

import http.client
import os
import socket
import sys
import threading
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple
from urllib.parse import urlsplit

DEFAULT_PORTS = {"https": 443, "http": 80, "mqtts": 8883, "mqtt": 1883, "wss": 443, "ws": 80, "tls": 443, "coaps": 5684}


class EgressDenied(PermissionError):
    """A connection or lookup outside the registered endpoints."""


_active: Optional["EgressGuard"] = None
_lock = threading.Lock()
_hook_installed = False
_real_getaddrinfo = socket.getaddrinfo
_real_set_tunnel = http.client.HTTPConnection.set_tunnel
_real_putrequest = http.client.HTTPConnection.putrequest


def _host_port(url: str) -> Tuple[str, int]:
    parts = urlsplit(url if "://" in url else "http://" + url)
    if not parts.hostname:
        raise ValueError(f"no host in {url!r}")
    return parts.hostname.lower(), parts.port or DEFAULT_PORTS.get(parts.scheme, 0)


def proxy_from_env() -> Optional[str]:
    """The HTTPS proxy the process would use (`HTTPS_PROXY`, then `https_proxy`), or None."""
    return os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy") or None


def _audit(event: str, args: Tuple[Any, ...]) -> None:
    guard = _active
    if guard is None:
        return
    if event == "socket.connect":
        guard._check_connect(args[1])
    elif event in ("socket.sendto", "socket.sendmsg"):
        if args[1] is not None:  # None: a connected socket, already checked at connect
            guard._check_connect(args[1])
    elif event == "socket.gethostbyname":
        guard._check_name(args[0])
    elif event == "socket.gethostbyaddr":
        guard.contact_log.append({"denied": "reverse-lookup", "ip": str(args[0])})
        raise EgressDenied("SIK-I0: reverse lookups are refused under the egress guard")


def _guarded_getaddrinfo(host, port, *args, **kwargs):
    guard = _active
    if guard is None:
        return _real_getaddrinfo(host, port, *args, **kwargs)
    return guard._resolve(host, port, *args, **kwargs)


def _guarded_set_tunnel(conn, host, port=None, headers=None):
    guard = _active
    if guard is not None:
        name, port_n = conn._get_hostport(host, port)
        guard._check_destination("tunnel", name, port_n)
    return _real_set_tunnel(conn, host, port, headers)


def _guarded_putrequest(conn, method, url, *args, **kwargs):
    guard = _active
    if guard is not None and isinstance(url, str) and "://" in url[:10]:
        name, port_n = _host_port(url)  # absolute form: the request is for a host other than the peer
        guard._check_destination("proxied-request", name, port_n)
    return _real_putrequest(conn, method, url, *args, **kwargs)


class EgressGuard:
    """Context manager. `with EgressGuard(kernel.registry, log): ...` confines the process's egress."""

    def __init__(self, registry, contact_log: Optional[List[Dict[str, Any]]] = None, *,
                 proxy: Optional[str] = None, extra_urls: Iterable[str] = ()):
        """`proxy`: None, a proxy URL, or "env" (`HTTPS_PROXY`). `extra_urls`: terms pages to snapshot
        (charter §18); they are destinations like registered endpoints but carry no node."""
        self.registry = registry
        self.contact_log = contact_log if contact_log is not None else []
        self._resolved: Dict[Tuple[str, int], str] = {}  # (ip, port) -> registered host it was resolved for
        if proxy == "env":
            proxy = proxy_from_env()
        self.proxy: Optional[Tuple[str, int]] = None
        if proxy:
            host, port = _host_port(proxy)
            self.proxy = (host, port or 3128)
        self._extra: Set[Tuple[str, int]] = set()
        for url in extra_urls:
            if not url.startswith("https://"):
                raise ValueError(f"extra URL must be https: {url!r}")
            self._extra.add(_host_port(url))

    # ---------------------------------------------------------------- allowlists
    def allowed_hosts(self) -> Set[Tuple[str, int]]:
        """Destinations: registered, non-revoked endpoints plus the declared terms pages."""
        out = set(self._extra)
        for n in self.registry.nodes():
            if n.status.value == "revoked":
                continue
            parts = urlsplit(n.endpoint)
            if parts.hostname:
                out.add((parts.hostname.lower(), parts.port or DEFAULT_PORTS.get(parts.scheme, 0)))
        return out

    def _socket_hosts(self) -> Set[Tuple[str, int]]:
        """Peers a socket may talk to: the destinations, plus the proxy if one is configured."""
        out = self.allowed_hosts()
        if self.proxy:
            out.add(self.proxy)
        return out

    def _check_destination(self, layer: str, host: str, port: int) -> None:
        if (host.lower(), port) not in self.allowed_hosts():
            self.contact_log.append({"denied": layer, "host": host.lower(), "port": port})
            raise EgressDenied(f"SIK-I0: {layer} to {host}:{port} refused; not a registered endpoint")
        self.contact_log.append({layer: host.lower(), "port": port})

    def _resolve(self, host, port, *args, **kwargs):
        name = (host.decode() if isinstance(host, bytes) else str(host or "")).lower()
        try:
            port_n = int(port) if port is not None else 0
        except (TypeError, ValueError):
            port_n = socket.getservbyname(str(port))
        if (name, port_n) not in self._socket_hosts():
            self.contact_log.append({"denied": "resolve", "host": name, "port": port_n})
            raise EgressDenied(f"SIK-I0: lookup of {name}:{port_n} refused; not a registered endpoint")
        infos = _real_getaddrinfo(host, port, *args, **kwargs)
        for info in infos:
            self._resolved[(info[4][0], port_n)] = name
        return infos

    def _check_name(self, host: Any) -> None:
        name = (host.decode() if isinstance(host, bytes) else str(host or "")).lower()
        if name not in {h for h, _ in self._socket_hosts()}:
            self.contact_log.append({"denied": "resolve", "host": name})
            raise EgressDenied(f"SIK-I0: lookup of {name} refused; not a registered endpoint")

    def _check_connect(self, address: Any) -> None:
        if not isinstance(address, tuple) or len(address) < 2:
            raise EgressDenied(f"SIK-I0: non-IP socket connect refused under the egress guard ({address!r})")
        key = (str(address[0]), int(address[1]))
        host = self._resolved.get(key)
        if host is None or (host, key[1]) not in self._socket_hosts():
            self.contact_log.append({"denied": "connect", "ip": key[0], "port": key[1], "host": host})
            raise EgressDenied(f"SIK-I0: connect to {key[0]}:{key[1]} refused; not resolved from a registered, "
                               "non-revoked endpoint")
        self.contact_log.append({"connect": key[0], "port": key[1], "host": host})

    # ---------------------------------------------------------------- activation
    def __enter__(self) -> "EgressGuard":
        global _active, _hook_installed
        with _lock:
            if _active is not None:
                raise RuntimeError("an egress guard is already active")
            if not _hook_installed:  # audit hooks cannot be removed; it is inert while no guard is active
                sys.addaudithook(_audit)
                _hook_installed = True
            socket.getaddrinfo = _guarded_getaddrinfo
            http.client.HTTPConnection.set_tunnel = _guarded_set_tunnel
            http.client.HTTPConnection.putrequest = _guarded_putrequest
            _active = self
        return self

    def __exit__(self, *exc) -> None:
        global _active
        with _lock:
            _active = None
            socket.getaddrinfo = _real_getaddrinfo
            http.client.HTTPConnection.set_tunnel = _real_set_tunnel
            http.client.HTTPConnection.putrequest = _real_putrequest
