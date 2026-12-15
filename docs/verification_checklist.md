# Verification Checklist

## Software tests

- [ ] `python -m compileall -q bridge telemetry tests`
- [ ] `python -m unittest discover -s tests -v`
- [ ] Confirm bridge writes JSON atomically.
- [ ] Confirm telemetry binds to loopback by default.

## Controller calibration

- [ ] Record OS, Python, Pygame, and SDL versions.
- [ ] Confirm the controller name and actual button count.
- [ ] Verify physical START/CROSS button indices; do not assume sample indices are correct.
- [ ] Set `CREDIT_START_BUTTON` and `CREDIT_CROSS_BUTTON`.
- [ ] Verify one credit per qualified press and no repeat while held.
- [ ] Verify sub-20 ms glitches are ignored.
- [ ] Verify the global 250 ms cooldown and rejected-bounce counter.
- [ ] Verify disconnect/reconnect behavior.

## Godot 4

- [ ] Import the `godot/` project settings into the target project.
- [ ] Register `CreditBridgeListener.gd` as an Autoload named `CreditBridgeListener`, or attach it to a scene.
- [ ] Attach `ArcadeGameController.gd` and assign Label/gameplay references.
- [ ] Verify initial bridge credits establish a baseline without emitting historical credits.
- [ ] Verify each new bridge credit emits `credit_inserted` once.
- [ ] Verify keyboard fallback actions work when the bridge is offline.
- [ ] Do not bind the same physical gamepad button in Godot and Python simultaneously.
- [ ] Verify start denies insufficient credits, consumes the configured amount, and toggles gameplay.
- [ ] Run Godot headless/editor validation on the target Godot 4 release.

## CRYENGINE

- [ ] Validate the XML profile schema and action names against the exact CRYENGINE version.
- [ ] Confirm platform-specific PS3 input names on the target build.
- [ ] Verify each action in-engine with controller logs.

## Telemetry

- [ ] Connect using `telnet 127.0.0.1 2323` or `nc 127.0.0.1 2323`.
- [ ] Confirm credits, rejected bounces, cooldown, and button states update.
- [ ] Do not expose unauthenticated plain TCP telemetry to untrusted networks.

## Acceptance record

- OS/version:
- Python/Pygame/SDL versions:
- Controller model/connection:
- Verified button indices:
- Godot version and result:
- CRYENGINE version and result:
- Telemetry result:
- Test command output / log location:

**Status:** This is a verification plan. No physical controller or engine runtime acceptance is claimed by these source files.
