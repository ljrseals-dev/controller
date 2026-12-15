# Controller Input Integration

Software starter kit for PS3-compatible gamepads and arcade credit inputs, with a shared Python bridge and separate CRYENGINE/Godot adapters.

## Components

- `bridge/input_bridge.py` — 100 Hz Pygame polling, rising-edge detection, 20 ms minimum hold, 250 ms global cooldown, rejection tracking, atomic JSON state.
- `telemetry/telnet_telemetry.py` — read-only plain-TCP telemetry, loopback-only by default.
- `config/DefaultProfile.xml` — illustrative CRYENGINE action-map example; validate against the exact engine version.
- `config/sdl_ps3_mapping.txt` — SDL mapping example; replace the sample GUID and verify all physical bindings.
- `godot/CreditBridgeListener.gd` — Godot 4 bridge listener with credit-delta signals and local InputMap fallback.
- `godot/ArcadeGameController.gd` — credit HUD, start action, credit consumption, and gameplay activation.
- `godot/project.godot` — Godot 4 project settings and `CreditBridge` Autoload.
- `tests/test_input_bridge.py` — hardware-independent debounce tests.

## Requirements and run

Python 3.10+ and Pygame 2.x:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install pygame
python bridge/input_bridge.py
```

In a second terminal:

```sh
python telemetry/telnet_telemetry.py
telnet 127.0.0.1 2323
```

Run software tests:

```sh
python -m unittest discover -s tests -v
python -m compileall -q bridge telemetry tests
```

## Godot 4 setup

1. Open the `godot/` directory as a Godot 4 project (or copy its scripts/settings into your existing project).
2. The sample `project.godot` registers `CreditBridgeListener.gd` as an Autoload named `CreditBridge`. The Autoload name deliberately differs from the script's `class_name`.
3. Attach `ArcadeGameController.gd` to the HUD/root Control.
4. Assign the credit label, optional status label, and optional gameplay node in the Inspector.
5. Keep `insert_coin` and `insert_coin_alt` keyboard actions as configured when the Python bridge owns the physical gamepad. Do not bind the same gamepad button in both paths or one press may be counted twice.
6. Set the listener's file path to match `CONTROLLER_STATE_FILE` if using a non-default path.

The listener establishes an initial bridge-credit baseline without replaying historical credits. It emits once for each newly observed credit in the cumulative bridge counter. A bridge counter reset is treated as a new baseline; already-spent game credits are not subtracted.

## Input calibration

Pygame joystick indices are device/driver-specific. Set them after inspecting the actual controller:

```sh
CREDIT_START_BUTTON=9 CREDIT_CROSS_BUTTON=0 python bridge/input_bridge.py
```

The sample SDL GUID and mappings are placeholders, not verified hardware facts. CRYENGINE XML is illustrative and must be checked against the exact engine build and platform input names.

## Telemetry security

The telemetry service is unauthenticated plain TCP, not a secure remote management protocol. It binds to `127.0.0.1` by default. Do not expose it to untrusted networks; use an authenticated encrypted tunnel for remote access.

## Verification status

The included tests exercise debounce logic without physical hardware. They do not prove controller compatibility, Godot runtime behavior, CRYENGINE compatibility, or live network behavior. Record actual engine/OS/controller versions and test logs before accepting the integration.
