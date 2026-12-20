"""Minimal MQTT 3.1.1 client (QoS 0, standard library only) that connects only through SIK.

Network code lives here, outside `sik/`, so the kernel itself never touches the network
(probe in tests/test_sik.py). Every connection first calls `registry.check_endpoint`, which
refuses any address that is not a registered, non-revoked node (SIK-I0).

`LoopbackBroker` has the same interface and delivers in memory; it is used for dry runs.
"""

from __future__ import annotations

import socket
import ssl
import time
from typing import Callable, List, Optional, Tuple
from urllib.parse import urlsplit

PUBLISH, CONNACK, SUBACK = 3, 2, 9


# ---------------------------------------------------------------------- codec
def encode_varint(n: int) -> bytes:
    if n < 0 or n > 268_435_455:
        raise ValueError("remaining length out of range")
    out = bytearray()
    while True:
        byte, n = n % 128, n // 128
        out.append(byte | (0x80 if n else 0))
        if not n:
            return bytes(out)


def decode_varint(read_byte: Callable[[], int]) -> int:
    value, mult = 0, 1
    for _ in range(4):
        b = read_byte()
        value += (b & 0x7F) * mult
        if not b & 0x80:
            return value
        mult *= 128
    raise ValueError("malformed remaining length")


def _str(s: str) -> bytes:
    b = s.encode("utf-8")
    return len(b).to_bytes(2, "big") + b


def _packet(first: int, body: bytes) -> bytes:
    return bytes([first]) + encode_varint(len(body)) + body


def connect_packet(client_id: str, keepalive: int = 120) -> bytes:
    return _packet(0x10, _str("MQTT") + bytes([4, 0x02]) + keepalive.to_bytes(2, "big") + _str(client_id))


def subscribe_packet(packet_id: int, topic_filter: str) -> bytes:
    return _packet(0x82, packet_id.to_bytes(2, "big") + _str(topic_filter) + b"\x00")


def publish_packet(topic: str, payload: bytes) -> bytes:
    return _packet(0x30, _str(topic) + payload)


DISCONNECT = b"\xe0\x00"
PINGREQ = b"\xc0\x00"


def split_packet(data: bytes) -> Tuple[int, int, bytes, bytes]:
    """Parse one packet from the front of `data`. Returns (type, flags, body, rest)."""
    pos = 1

    def rb() -> int:
        nonlocal pos
        b = data[pos]
        pos += 1
        return b

    length = decode_varint(rb)
    body = data[pos:pos + length]
    if len(body) != length:
        raise ValueError("truncated packet")
    return data[0] >> 4, data[0] & 0x0F, body, data[pos + length:]


def parse_publish(flags: int, body: bytes) -> Tuple[str, bytes]:
    tlen = int.from_bytes(body[:2], "big")
    topic = body[2:2 + tlen].decode("utf-8")
    pos = 2 + tlen + (2 if (flags >> 1) & 0x03 else 0)
    return topic, body[pos:]


def topic_matches(topic_filter: str, topic: str) -> bool:
    f, t = topic_filter.split("/"), topic.split("/")
    for i, part in enumerate(f):
        if part == "#":
            return True
        if i >= len(t) or (part != "+" and part != t[i]):
            return False
    return len(f) == len(t)


# ---------------------------------------------------------------------- clients
class _Base:
    def __init__(self, registry, endpoint: str, contact_log: Optional[List[dict]] = None):
        self.registry = registry
        self.endpoint = endpoint
        self.contact_log = contact_log if contact_log is not None else []

    def _check(self) -> Tuple[str, int, bool]:
        self.registry.check_endpoint(self.endpoint)  # raises RegistryError if not legitimate
        u = urlsplit(self.endpoint)
        if u.scheme not in ("mqtt", "mqtts"):
            raise ValueError(f"unsupported scheme {u.scheme}")
        if u.scheme == "mqtt" and (u.hostname or "") not in ("localhost", "127.0.0.1", "::1"):
            raise ValueError("plain mqtt:// is allowed only on loopback; use mqtts:// (audit F11)")
        tls = u.scheme == "mqtts"
        return u.hostname, u.port or (8883 if tls else 1883), tls


class MqttClient(_Base):
    def __init__(self, registry, endpoint: str, client_id: str, contact_log=None, timeout: float = 10.0):
        super().__init__(registry, endpoint, contact_log)
        self.client_id = client_id
        self.timeout = timeout
        self._sock = None
        self._buf = b""

    def connect(self) -> None:
        host, port, tls = self._check()
        raw = socket.create_connection((host, port), timeout=self.timeout)
        self._sock = ssl.create_default_context().wrap_socket(raw, server_hostname=host) if tls else raw
        self.contact_log.append({"endpoint": self.endpoint, "host": host, "port": port, "tls": tls, "ts": time.time()})
        self._sock.sendall(connect_packet(self.client_id))
        ptype, _, body = self._read_packet(time.time() + self.timeout)
        if ptype != CONNACK or len(body) < 2 or body[1] != 0:
            raise ConnectionError(f"CONNACK refused: type={ptype} body={body!r}")

    def _live(self) -> None:
        """Re-check the registry before every operation: a revoked endpoint is dropped at once (audit F5)."""
        try:
            self.registry.check_endpoint(self.endpoint)
        except Exception:
            self.close()
            raise

    def subscribe(self, topic_filter: str) -> None:
        self._live()
        self._sock.sendall(subscribe_packet(1, topic_filter))
        deadline = time.time() + self.timeout
        while True:
            ptype, _, body = self._read_packet(deadline)
            if ptype == SUBACK:
                if body[-1] == 0x80:
                    raise ConnectionError("SUBACK failure")
                return

    def publish(self, topic: str, payload: bytes) -> None:
        self._live()
        self._sock.sendall(publish_packet(topic, payload))

    def receive(self, window_s: float, stop_after: Optional[int] = None) -> List[Tuple[str, bytes]]:
        out: List[Tuple[str, bytes]] = []
        deadline = time.time() + window_s
        while time.time() < deadline and (stop_after is None or len(out) < stop_after):
            self._live()
            try:
                ptype, flags, body = self._read_packet(deadline)
            except TimeoutError:
                break
            if ptype == PUBLISH:
                out.append(parse_publish(flags, body))
        return out

    def close(self) -> None:
        if self._sock:
            try:
                self._sock.sendall(DISCONNECT)
            except OSError:
                pass
            finally:
                self._sock.close()
                self._sock = None

    def _read_packet(self, deadline: float) -> Tuple[int, int, bytes]:
        while True:
            if len(self._buf) >= 2:
                try:
                    ptype, flags, body, rest = split_packet(self._buf)
                    self._buf = rest
                    return ptype, flags, body
                except (ValueError, IndexError):
                    pass
            remaining = deadline - time.time()
            if remaining <= 0:
                raise TimeoutError
            self._sock.settimeout(min(remaining, self.timeout))
            try:
                chunk = self._sock.recv(65536)
            except socket.timeout:
                raise TimeoutError
            if not chunk:
                raise ConnectionError("connection closed by broker")
            self._buf += chunk


class LoopbackBroker(_Base):
    """In-memory stand-in with the same interface: no network, same SIK endpoint check."""

    def __init__(self, registry, endpoint: str, client_id: str = "loopback", contact_log=None):
        super().__init__(registry, endpoint, contact_log)
        self._filters: List[str] = []
        self._queue: List[Tuple[str, bytes]] = []

    def connect(self) -> None:
        host, port, tls = self._check()
        self.contact_log.append({"endpoint": self.endpoint, "host": host, "port": port, "tls": tls, "loopback": True})

    def subscribe(self, topic_filter: str) -> None:
        self.registry.check_endpoint(self.endpoint)
        self._filters.append(topic_filter)

    def publish(self, topic: str, payload: bytes) -> None:
        self.registry.check_endpoint(self.endpoint)
        if any(topic_matches(f, topic) for f in self._filters):
            self._queue.append((topic, bytes(payload)))

    def receive(self, window_s: float, stop_after: Optional[int] = None) -> List[Tuple[str, bytes]]:
        self.registry.check_endpoint(self.endpoint)
        out, self._queue = self._queue, []
        return out

    def close(self) -> None:
        pass
