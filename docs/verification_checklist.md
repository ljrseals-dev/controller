# Verification Checklist

## Environment and device discovery

- [ ] Record OS, Python, Pygame, and SDL versions.
- [ ] Connect the controller over its existing supported USB/Bluetooth interface.
- [ ] Confirm Pygame reports the expected device name and button count.
- [ ] Determine actual physical button indices; do not assume the sample indices apply.
- [ ] Set `CREDIT_START_BUTTON` and `CREDIT_CROSS_BUTTON` accordingly.

## Input bridge

- [ ] Start `python bridge/input_bridge.py`.
- [ ] Confirm the state file is created at `/tmp/ps3_credit_state.json` (or configured path).
- [ ] Confirm `connected` becomes true and the device name is populated.
- [ ] Press and hold each configured credit button; each press produces exactly one rising-edge event.
- [ ] Release and press again; the count increments once more.
- [ ] Disconnect/reconnect the controller and verify connection state recovers.

## Telemetry

- [ ] Start `python telemetry/telnet_telemetry.py` in a second terminal.
- [ ] Connect with `telnet 127.0.0.1 2323` or `nc 127.0.0.1 2323`.
- [ ] Confirm state frames arrive at the configured interval.
- [ ] Press a credit button and confirm the button state and credit count update.
- [ ] Confirm the listener is bound to loopback by default.

## Engine adapter

- [ ] Verify the exact target engine version's input API and action-map schema.
- [ ] Verify controller semantic mapping against the physical device.
- [ ] Bind the engine's credit action to the selected input event.
- [ ] Confirm engine logs show one credit action per rising edge.
- [ ] Record exact engine version, configuration path, test result, and log evidence.

## Acceptance record

- OS / version:
- Controller model / connection:
- Pygame / SDL versions:
- Engine / version:
- Verified button indices:
- Telemetry test result:
- Engine action test result:
- Evidence / log location:

**Status:** This checklist is a test plan. No hardware, engine, or runtime test is claimed by this repository change.
