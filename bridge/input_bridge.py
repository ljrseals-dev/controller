#!/usr/bin/env python3
"""Poll a joystick with Pygame and atomically publish credit/button state.

Button indices are device-specific. Configure them with environment variables
after inspecting the connected controller. This bridge does not inject input
into a game engine; an engine adapter must consume the JSON/event interface.
"""

from __future__ import annotations

import json
import os
import tempfile
import time
from pathlib import Path
from typing import Any

STATE_FILE = Path(os.environ.get("CONTROLLER_STATE_FILE", "/tmp/ps3_credit_state.json"))
POLL_INTERVAL_SEC = float(os.environ.get("CONTROLLER_POLL_INTERVAL", "0.05"))
START_INDEX = os.environ.get("CREDIT_START_BUTTON", "9")
CROSS_INDEX = os.environ.get("CREDIT_CROSS_BUTTON", "0")


def parse_index(value: str) -> int | None:
    value = value.strip()
    return int(value) if value else None


def write_state_atomic(payload: dict[str, Any]) -> None:
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=".controller-state-", dir=STATE_FILE.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, separators=(",", ":"))
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, STATE_FILE)
    except Exception:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass
        raise


def main() -> None:
    try:
        import pygame
    except ImportError as exc:
        raise SystemExit("Pygame is required. Install with: python -m pip install pygame") from exc

    start_index = parse_index(START_INDEX)
    cross_index = parse_index(CROSS_INDEX)
    pygame.init()
    pygame.joystick.init()
    joystick = None
    previous = {"start": False, "cross": False}
    credits = 0

    print(f"[BRIDGE] State file: {STATE_FILE}")
    print(f"[BRIDGE] Credit button indices: start={start_index}, cross={cross_index}")

    try:
        while True:
            pygame.event.pump()

            # Detect initial connection and hot-plug additions.
            if joystick is None and pygame.joystick.get_count() > 0:
                joystick = pygame.joystick.Joystick(0)
                joystick.init()
                print(
                    f"[BRIDGE] Connected: {joystick.get_name()} "
                    f"(buttons={joystick.get_numbuttons()}, axes={joystick.get_numaxes()})"
                )
                previous = {"start": False, "cross": False}

            # Detect removal; re-open the first available device next iteration.
            if joystick is not None:
                try:
                    if not joystick.get_init():
                        joystick = None
                except pygame.error:
                    joystick = None

            buttons: dict[str, bool] = {}
            triggered: list[str] = []
            connected = joystick is not None

            if joystick is not None:
                count = joystick.get_numbuttons()

                def pressed(index: int | None) -> bool:
                    return bool(index is not None and 0 <= index < count and joystick.get_button(index))

                current = {
                    "start": pressed(start_index),
                    "cross": pressed(cross_index),
                }
                buttons = {
                    "start (credit)": current["start"],
                    "cross (credit_alt)": current["cross"],
                }

                for name in ("start", "cross"):
                    if current[name] and not previous[name]:
                        credits += 1
                        triggered.append(name)
                        print(f"[BRIDGE] CREDIT_TRIGGERED source={name} total={credits}")
                previous = current
            else:
                previous = {"start": False, "cross": False}

            state = {
                "connected": connected,
                "device": joystick.get_name() if joystick is not None else None,
                "credits": credits,
                "buttons": buttons,
                "credit_events": triggered,
                "updated_at_unix": time.time(),
            }
            write_state_atomic(state)
            time.sleep(POLL_INTERVAL_SEC)
    except KeyboardInterrupt:
        print("\n[BRIDGE] Stopping.")
    finally:
        if joystick is not None:
            joystick.quit()
        pygame.quit()


if __name__ == "__main__":
    main()
