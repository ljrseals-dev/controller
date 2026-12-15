# Controller Input Integration

Software-only starter kit for PS3-compatible gamepads and arcade credit inputs.

## Scope and status

This repository provides a configurable SDL/Pygame input bridge, a local TCP telemetry service, example mappings, and a verification checklist. It does not modify hardware and does not claim compatibility with a particular game engine until tested against that engine's actual input API.

The CRYENGINE XML is an illustrative adapter example, not a verified patch for every CRYENGINE version. Confirm the exact action-map schema and key names for the target engine/version before deploying it. Likewise, the SDL GUID and button indices in the example mapping are placeholders: obtain the real GUID and verify button indices on the target controller.

## Layout

- `config/DefaultProfile.xml` — illustrative CRYENGINE-style action bindings.
- `config/sdl_ps3_mapping.txt` — SDL game-controller mapping example.
- `bridge/input_bridge.py` — polls a selected Pygame joystick and writes atomic JSON state.
- `telemetry/telnet_telemetry.py` — broadcasts state over a loopback-only TCP stream.
- `docs/verification_checklist.md` — hardware-free software verification steps.

## Requirements

- Python 3.10+
- Pygame 2.x for controller polling

Install Pygame in a virtual environment:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install pygame
```

## Run

Terminal 1:

```sh
python bridge/input_bridge.py
```

Terminal 2:

```sh
python telemetry/telnet_telemetry.py
```

Terminal 3:

```sh
telnet 127.0.0.1 2323
```

The telemetry listener binds to `127.0.0.1` by default. It is an unauthenticated plain-text TCP stream, not a secure remote management channel and not a full Telnet protocol implementation. Do not expose it to an untrusted network. For remote access, use an authenticated encrypted tunnel and change the bind address deliberately.

## Configure button indices

Pygame's joystick button indices are device/driver-specific and are not guaranteed to match SDL Gamepad semantic names. Set the indices after inspecting the actual device:

```sh
CREDIT_START_BUTTON=9 CREDIT_CROSS_BUTTON=0 python bridge/input_bridge.py
```

If either action is not used, set its index to an empty string. The bridge reports the selected device and configured indices at startup.

## Engine integration

The bridge reports rising-edge events and a cumulative credit count. Your engine adapter must consume the state/event interface and trigger its own credit action. The bridge does not inject actions into an engine by itself.

## Safety and limitations

- No hardware modification is required or performed.
- No controller button layout is assumed universal.
- No remote listener is enabled by default.
- State files are written atomically under the system temporary directory.
- This is an integration starter, not a tested engine plugin. Run the checklist on the target OS, controller, SDL version, and engine before relying on it.
