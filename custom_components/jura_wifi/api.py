"""Blocking read access to the machine (runs in the executor).

Deliberately read-only commands: @TF (pushed status), @TG:43, @TG:C0, @TR:32.
No brewing, no maintenance programs, no settings.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from jura_connect.client import JuraClient, MachineStatus
from jura_connect.profile import MachineProfile, load_profile

from .const import CONNECT_TIMEOUT, HANDSHAKE_TIMEOUT, PAIR_TIMEOUT, READ_TIMEOUT


class JuraAuthLost(Exception):
    """The machine no longer knows this pairing (@hp5:01)."""


class JuraBusy(Exception):
    """Machine/dongle currently unavailable (app open, @hp5:02, reset ...)."""


@dataclass
class JuraSnapshot:
    percent: dict[str, int]
    counters: dict[str, int]
    products: dict[str, int]
    total_brews: int
    errors: list[str]
    info: list[str]
    process: list[str]
    status_hex: str
    new_hash: str | None = None
    extra: dict[str, Any] = field(default_factory=dict)


def get_profile(machine_type: str | None) -> MachineProfile | None:
    if not machine_type:
        return None
    try:
        return load_profile(machine_type)
    except KeyError:
        return None


def _client(host: str, conn_id: str, auth_hash: str, profile) -> JuraClient:
    return JuraClient(
        host,
        conn_id=conn_id,
        auth_hash=auth_hash,
        connect_timeout=CONNECT_TIMEOUT,
        read_timeout=READ_TIMEOUT,
        profile=profile,
    )


def fetch(
    host: str, conn_id: str, auth_hash: str, profile: MachineProfile | None
) -> JuraSnapshot:
    """Connect briefly, read everything readable, disconnect cleanly."""
    client = _client(host, conn_id, auth_hash, profile)
    try:
        try:
            hs = client.connect(timeout=HANDSHAKE_TIMEOUT)
        except Exception as exc:  # noqa: BLE001 - everything counts as "busy", never a traceback
            raise JuraBusy(f"connect/handshake: {exc!r}") from exc
        if hs.state == "WRONG_HASH":
            raise JuraAuthLost(hs.code)
        if hs.state != "CORRECT":
            raise JuraBusy(f"handshake {hs.code} ({hs.state})")
        try:
            percent = client.read_maintenance_percent(timeout=READ_TIMEOUT)
            counters = client.read_maintenance_counter(timeout=READ_TIMEOUT)
            products = client.read_product_counters(timeout_per_page=READ_TIMEOUT)
            # Status is only pushed: use an @TF frame already received, else wait.
            pushed = [f for f in client.status_history if f.startswith("@TF:")]
            if pushed:
                status = MachineStatus.parse(pushed[-1], profile=profile)
            else:
                status = client.read_status(timeout=READ_TIMEOUT)
        except Exception as exc:  # noqa: BLE001
            raise JuraBusy(f"read: {exc!r}") from exc
        return JuraSnapshot(
            percent=dict(percent.percent),
            counters=dict(counters.counters),
            products=dict(products.by_name),
            total_brews=products.total,
            errors=list(status.errors),
            info=list(status.info),
            process=list(status.process),
            status_hex=status.raw.hex().upper(),
            new_hash=hs.new_hash,
        )
    finally:
        _safe_close(client)


def _safe_close(client: JuraClient) -> None:
    """Send an empty frame like the J.O.E. app does; ignore errors on close."""
    try:
        client.close()
    except Exception:  # noqa: BLE001
        pass


def pair(
    host: str, profile: MachineProfile | None, conn_id: str | None = None
) -> tuple[str, str]:
    """Pair anew: the display shows "Connect", the user confirms with OK.

    Returns (conn_id, auth_hash).
    """
    conn_id = conn_id or JuraClient.random_conn_id()
    client = _client(host, conn_id, "", profile)
    try:
        try:
            hs = client.pair(timeout=PAIR_TIMEOUT)
        except Exception as exc:  # noqa: BLE001
            raise JuraBusy(f"pairing: {exc!r}") from exc
        if hs.state != "CORRECT" or not client.auth_hash:
            raise JuraBusy(f"pairing rejected: {hs.code} ({hs.state})")
        return conn_id, client.auth_hash
    finally:
        _safe_close(client)
