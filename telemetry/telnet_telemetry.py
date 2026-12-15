#!/usr/bin/env python3
"""Read-only plain-TCP telemetry for the controller input bridge."""

from __future__ import annotations

import json
import os
import socket
import threading
import time
from pathlib import Path
from typing import Any

STATE_FILE = Path(os.environ.get("CONTROLLER_STATE_FILE", "/tmp/ps3_credit_state.json"))
HOST = os.environ.get("TELEMETRY_HOST", "127.0.0.1")
PORT = int(os.environ.get("TELEMETRY_PORT", "2323"))
INTERVAL_SEC = float(os.environ.get("TELEMETRY_INTERVAL", "1.0"))


def load_state() -> dict[str, Any]:
    try:
        with STATE_FILE.open("r", encoding="utf-8") as handle:
            value = json.load(handle)
        return value if isinstance(value, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def render_report(state: dict[str, Any]) -> str:
    lines = [
        "=" * 54,
        "PS3 CONTROLLER + ARCADE CREDIT TELEMETRY",
        "=" * 54,
        f"Controller Connected   : {bool(state.get('connected', False))}",
        f"Device                 : {state.get('device') or '(none)'}",
        f"Total Credits          : {int(state.get('credits', 0))}",
        f"Rejected Bounces       : {int(state.get('rejected_bounces', 0))}",
        f"Debounce Window        : {int(state.get('debounce_ms', 250))} ms",
        f"Minimum Hold           : {int(state.get('min_hold_ms', 20))} ms",
        f"Cooldown Remaining     : {int(state.get('cooldown_remaining_ms', 0))} ms",
        f"Last Credit Source     : {state.get('last_credit_source', 'none')}",
        f"Last Credit At         : {state.get('last_credit_at', 'never')}",
        "-" * 54,
        "Button States:",
    ]
    buttons = state.get("buttons") or {}
    if buttons:
        lines.extend(
            f"  {str(name):24s} : {'PRESSED' if pressed else 'released'}"
            for name, pressed in buttons.items()
        )
    else:
        lines.append("  (no button data)")
    events = state.get("credit_events") or []
    if events:
        lines.append("Credit Events          : " + ", ".join(map(str, events)))
    lines.extend(["-" * 54, f"Broadcast Time         : {time.strftime('%H:%M:%S')}", ""])
    return "\r\n".join(lines) + "\r\n"


class TelemetryServer:
    def __init__(self, host: str = HOST, port: int = PORT) -> None:
        self.host = host
        self.port = port
        self.clients: set[socket.socket] = set()
        self.lock = threading.Lock()

    def _client_loop(self, conn: socket.socket, address: Any) -> None:
        with self.lock:
            self.clients.add(conn)
        try:
            conn.sendall(b"Connected to local read-only controller telemetry.\r\n")
            while conn.recv(1024):
                # Ignore client input; recv detects peer disconnects.
                pass
        except OSError:
            pass
        finally:
            with self.lock:
                self.clients.discard(conn)
            try:
                conn.close()
            except OSError:
                pass
            print(f"[TELNET] Client disconnected: {address}")

    def broadcast(self, message: str) -> None:
        encoded = message.encode("utf-8", errors="replace")
        with self.lock:
            stale = []
            for client in self.clients:
                try:
                    client.sendall(encoded)
                except OSError:
                    stale.append(client)
            for client in stale:
                self.clients.discard(client)
                try:
                    client.close()
                except OSError:
                    pass

    def serve_forever(self) -> None:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
            server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server.bind((self.host, self.port))
            server.listen(8)
            print(f"[TELNET] Plain TCP telemetry listening on {self.host}:{self.port}")
            while True:
                conn, address = server.accept()
                threading.Thread(target=self._client_loop, args=(conn, address),
                                 daemon=True).start()


def main() -> None:
    server = TelemetryServer()
    threading.Thread(target=server.serve_forever, daemon=True).start()
    print(f"[TELEMETRY] Broadcasting every {INTERVAL_SEC}s from {STATE_FILE}")
    try:
        while True:
            server.broadcast(render_report(load_state()))
            time.sleep(INTERVAL_SEC)
    except KeyboardInterrupt:
        print("\n[TELNET] Stopping.")


if __name__ == "__main__":
    main()
