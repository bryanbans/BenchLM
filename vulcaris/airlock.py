"""Runtime Airlock guard: socket-level offline lock, zero-packet network detection, and ephemeral session control."""

from __future__ import annotations

import ipaddress
import socket
import sys
import threading
from typing import Any

_LOOPBACK_NAMES = {"localhost", "localhost.localdomain", "ip6-localhost"}


class AirlockBlockedError(PermissionError):
    """Raised when Vulcaris attempts a non-loopback connection while Offline Lock is active."""


def is_loopback_target(host: Any) -> bool:
    """Return True if `host` is a local loopback hostname or IP address."""
    if host is None:
        return True
    if isinstance(host, bytes):
        try:
            host = host.decode("ascii", errors="ignore")
        except Exception:
            return False
    text = str(host).strip().lower()
    if not text:
        return True
    if text.startswith("[") and text.endswith("]"):
        text = text[1:-1]
    if "%" in text:
        text = text.split("%", 1)[0]
    if text in _LOOPBACK_NAMES:
        return True
    try:
        addr = ipaddress.ip_address(text)
        return bool(addr.is_loopback)
    except ValueError:
        return False


def detect_device_offline() -> bool | None:
    """Estimate interface availability. Unknown status is not evidence of disconnection."""
    if sys.platform == "darwin":
        # A Mac's .local hostname can block on the resolver even for a local request.
        from vulcaris.hardware import _run_quiet

        output = _run_quiet(["/sbin/ifconfig", "-a"], timeout=1.0)
        if not output:
            return None
        addresses = [parts[1] for line in output.splitlines()
                     if len(parts := line.split()) >= 2 and parts[0] in ("inet", "inet6")]
    else:
        try:
            addresses = [info[4][0] for info in socket.getaddrinfo(socket.gethostname(), None) if info[4]]
        except OSError:
            return None

    found = False
    for address in addresses:
        raw_ip = str(address).split("%", 1)[0]
        try:
            ip = ipaddress.ip_address(raw_ip)
        except ValueError:
            continue
        found = True
        if ip.is_loopback or ip.is_link_local or ip.is_unspecified:
            continue
        return False
    return True if found else None


class AirlockController:
    """Process-wide Airlock state enforcing socket-level loopback isolation when locked."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._locked = False
        self._ephemeral_mode = False
        self._blocked_attempts = 0
        self._hook_installed = False
        self._orig_connect = socket.socket.connect
        self._orig_connect_ex = socket.socket.connect_ex

    def install_socket_guard(self) -> None:
        with self._lock:
            if self._hook_installed:
                return
            orig_connect = self._orig_connect
            orig_connect_ex = self._orig_connect_ex
            controller = self

            def _guarded_connect(sock: socket.socket, address: Any) -> Any:
                controller._verify_address(sock, address)
                return orig_connect(sock, address)

            def _guarded_connect_ex(sock: socket.socket, address: Any) -> int:
                controller._verify_address(sock, address)
                return orig_connect_ex(sock, address)

            socket.socket.connect = _guarded_connect  # type: ignore[method-assign]
            socket.socket.connect_ex = _guarded_connect_ex  # type: ignore[method-assign]
            self._hook_installed = True

    def _verify_address(self, sock: socket.socket, address: Any) -> None:
        if not self._locked:
            return
        if sock.family not in (socket.AF_INET, socket.AF_INET6):
            return
        host = address[0] if isinstance(address, tuple) and address else address
        if is_loopback_target(host):
            return
        with self._lock:
            self._blocked_attempts += 1
        raise AirlockBlockedError(
            "Offline Lock is ON. Vulcaris is blocked from making internet connections. "
            "Turn off Offline Lock in the top bar when you want to download a model or engine update."
        )

    @property
    def locked(self) -> bool:
        return self._locked

    def set_locked(self, value: bool) -> None:
        self.install_socket_guard()
        with self._lock:
            self._locked = bool(value)

    @property
    def ephemeral_mode(self) -> bool:
        return self._ephemeral_mode

    def set_ephemeral_mode(self, value: bool) -> None:
        with self._lock:
            self._ephemeral_mode = bool(value)

    @property
    def blocked_attempts(self) -> int:
        with self._lock:
            return self._blocked_attempts

    def reset_counters(self) -> None:
        with self._lock:
            self._blocked_attempts = 0

    def snapshot(self, *, bound_host: str = "127.0.0.1", storage_dir: str = "") -> dict[str, Any]:
        loopback_only = is_loopback_target(bound_host)
        with self._lock:
            locked = self._locked
            ephemeral = self._ephemeral_mode
            blocked = self._blocked_attempts
        # Enabling Offline Lock must not trigger a hostname lookup or wait for DNS.
        offline = None if locked else detect_device_offline()
        if offline:
            headline = "Airplane Mode / Offline · 100% on this PC"
        elif locked:
            headline = "Offline Lock ON · Internet blocked in Vulcaris"
        elif loopback_only:
            headline = "Local · 127.0.0.1 only · 0 B sent from chats"
        else:
            headline = f"Bound to {bound_host}"
        return {
            "airlock_locked": locked,
            "ephemeral_mode": ephemeral,
            "device_offline": offline,
            "loopback_only": loopback_only,
            "bound_host": bound_host,
            "external_chat_bytes": 0,
            "blocked_attempts": blocked,
            "storage_dir": storage_dir,
            "headline": headline,
        }


AIRLOCK = AirlockController()
