#!/usr/bin/env python3
"""Poll a joystick and publish debounced credit events as atomic JSON state."""

from __future__ import annotations

import json
import os
import tempfile
import time
from pathlib import Path
from typing import Optional, Any

STATE_FILE = Path(os.environ.get("CONTROLLER_STATE_FILE", "/tmp/ps3_credit_state.json"))
POLL_INTERVAL_SEC = 0.01
DEBOUNCE_SEC = 0.25
MIN_HOLD_SEC = 0.02
START_INDEX = os.environ.get("CREDIT_START_BUTTON", "9")
CROSS_INDEX = os.environ.get("CREDIT_CROSS_BUTTON", "0")


def parse_index(value: str) -> Optional[int]:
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


class CreditDebouncer:
    """One credit per qualified press, with a global inter-credit cooldown."""

    def __init__(self, debounce_sec: float = DEBOUNCE_SEC,
                 min_hold_sec: float = MIN_HOLD_SEC) -> None:
        if debounce_sec < 0 or min_hold_sec < 0:
            raise ValueError("timing values must be non-negative")
        self.debounce_sec = debounce_sec
        self.min_hold_sec = min_hold_sec
        self.credits = 0
        self.rejected_bounces = 0
        self.last_accepted_at: Optional[float] = None
        self.last_source = "none"
        self.last_credit_at = "never"
        self._press_started: dict[str, Optional[float]] = {"start": None, "cross": None}
        self._triggered: dict[str, bool] = {"start": False, "cross": False}

    def update(self, name: str, pressed: bool, now: float) -> str:
        if name not in self._press_started:
            raise KeyError(name)
        started = self._press_started[name]
        if not pressed:
            self._press_started[name] = None
            self._triggered[name] = False
            return "idle"
        if started is None:
            self._press_started[name] = now
            self._triggered[name] = False
            return "holding"
        if self._triggered[name] or now - started < self.min_hold_sec:
            return "holding"

        self._triggered[name] = True
        if (self.last_accepted_at is not None
                and now - self.last_accepted_at < self.debounce_sec):
            self.rejected_bounces += 1
            return "debounced"

        self.credits += 1
        self.last_accepted_at = now
        self.last_source = name
        self.last_credit_at = time.strftime("%Y-%m-%d %H:%M:%S")
        return "accepted"

    def cooldown_remaining_ms(self, now: float) -> int:
        if self.last_accepted_at is None:
            return 0
        return max(0, int(round(
            (self.debounce_sec - (now - self.last_accepted_at)) * 1000
        )))


def main() -> None:
    try:
        import pygame
    except ImportError as exc:
        raise SystemExit("Pygame is required: python -m pip install pygame") from exc

    start_index = parse_index(START_INDEX)
    cross_index = parse_index(CROSS_INDEX)
    pygame.init()
    pygame.joystick.init()
    joystick = None
    debouncer = CreditDebouncer()
    event_sequence = 0

    print(f"[BRIDGE] State file: {STATE_FILE}")
    print(f"[BRIDGE] Poll={POLL_INTERVAL_SEC}s debounce={DEBOUNCE_SEC}s min_hold={MIN_HOLD_SEC}s")
    print(f"[BRIDGE] Button indices: start={start_index}, cross={cross_index}")

    try:
        while True:
            now = time.monotonic()
            pygame.event.pump()

            if joystick is None and pygame.joystick.get_count() > 0:
                joystick = pygame.joystick.Joystick(0)
                joystick.init()
                print(f"[BRIDGE] Connected: {joystick.get_name()} "
                      f"(buttons={joystick.get_numbuttons()})")

            if joystick is not None:
                try:
                    if not joystick.get_init():
                        joystick = None
                except pygame.error:
                    joystick = None

            raw = {"start": False, "cross": False}
            connected = joystick is not None
            if joystick is not None:
                try:
                    count = joystick.get_numbuttons()

                    def read_button(index: Optional[int]) -> bool:
                        return bool(index is not None and 0 <= index < count
                                    and joystick.get_button(index))

                    raw = {"start": read_button(start_index),
                           "cross": read_button(cross_index)}
                except pygame.error as exc:
                    print(f"[BRIDGE] Controller read error; disconnecting: {exc}")
                    try:
                        joystick.quit()
                    except Exception:
                        pass
                    joystick = None
                    connected = False
                    raw = {"start": False, "cross": False}

            accepted_events = []
            for name, pressed in raw.items():
                result = debouncer.update(name, pressed, now)
                if result == "accepted":
                    event_sequence += 1
                    accepted_events.append(name)
                    print(f"[BRIDGE] CREDIT_ACCEPTED source={name} total={debouncer.credits}")
                elif result == "debounced":
                    print(f"[BRIDGE] CREDIT_REJECTED source={name} "
                          f"rejected={debouncer.rejected_bounces}")

            state = {
                "connected": connected,
                "device": joystick.get_name() if joystick is not None else None,
                "credits": debouncer.credits,
                "credit_event_sequence": event_sequence,
                "credit_events": accepted_events,
                "rejected_bounces": debouncer.rejected_bounces,
                "debounce_ms": int(DEBOUNCE_SEC * 1000),
                "min_hold_ms": int(MIN_HOLD_SEC * 1000),
                "cooldown_remaining_ms": debouncer.cooldown_remaining_ms(now),
                "last_credit_source": debouncer.last_source,
                "last_credit_at": debouncer.last_credit_at,
                "buttons": {
                    "start (credit)": raw["start"],
                    "cross (credit_alt)": raw["cross"],
                },
                "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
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
