#!/usr/bin/env python3
"""Broadcast controller JSON state as plain-text frames over local TCP.

This is a simple TCP telemetry stream that ordinary terminal/Telnet clients can
read; it does not implement Telnet option negotiation or authentication.
It binds to loopback by default to avoid exposing an unauthenticated service.
"""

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
INTERVAL_SEC = float(os.environ.get("TELEMETRY_INTERVAL", "2.0"))


def load_state() -> dict[str, Any]:
    try:
        with STATE_FILE.open("r", encoding="utf-8") as handle:
            value = json.load(handle)
        return value if isinstance(value, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {"connected": False, "credits": 0, "buttons": {}}


def render_report(state: dict[str, Any]) -> str:
    lines = [
        "=" * 50,
        "CONTROLLER + ARCADE CREDIT TELEMETRY",
        "=" * 50,
        f"Controller Connected : {bool(state.get('connected', False))}",
        f"Device               : {state.get('device') or '(none)'}",
        f"Total Credits        : {int(state.get('credits', 0))}",
        "-" * 50,
        "Button States:",
    ]
    buttons = state.get("buttons") or {}
    if not buttons:
        lines.append("  (no button data)")
    else:
        for name, value in buttons.items():
            lines.append(f"  {str(name):20s} : {'PRESSED' if value else 'released'}")
    events = state.get("credit_events") or []
    if events:
        lines.append("Credit Events        : " + ", ".join(map(str, events)))
    lines.extend(["-" * 50, f"Updated              : {time.strftime('%H:%M:%S')}", ""])
    return "\r\n".join(lines) + "\r\n"


class TelemetryServer:
    def __init__(self, host: str, port: int) -> None:
        self.host = host
        self.port = port
        self.clients: set[socket.socket] = set()
        self.lock = threading.Lock()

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
                print(f"[TELNET] Client connected: {address}")
                with self.lock:
                    self.clients.add(conn)

    def run_broadcast_loop(self) -> None:
        while True:
            self.broadcast(render_report(load_state()))
            time.sleep(INTERVAL_SEC)


def main() -> None:
    server = TelemetryServer(HOST, PORT)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        server.run_broadcast_loop()
    except KeyboardInterrupt:
        print("\n[TELNET] Stopping.")


if __name__ == "__main__":
    main()
