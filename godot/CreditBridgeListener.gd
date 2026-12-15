extends Node
class_name CreditBridgeListener

## Reads the shared Python bridge state and emits one signal per newly observed credit.
## Keep the local InputMap actions keyboard-only while the Python bridge owns the gamepad;
## binding the same physical gamepad in both paths can double-count one press.

signal credit_inserted(total_credits: int, source: String, raw_state: Dictionary)
signal state_updated(state: Dictionary)

@export var state_file_path: String = "/tmp/ps3_credit_state.json"
@export_range(0.01, 2.0, 0.01) var poll_interval_sec: float = 0.05
@export var enable_local_input_fallback: bool = true

var local_credits: int = 0
var latest_state: Dictionary = {}

var _poll_elapsed: float = 0.0
var _last_seen_bridge_credits: int = 0
var _initialized_from_bridge: bool = false


func _ready() -> void:
    _poll_state_file()


func _process(delta: float) -> void:
    if enable_local_input_fallback:
        if InputMap.has_action("insert_coin") and Input.is_action_just_pressed("insert_coin"):
            _apply_local_credit("godot_input:insert_coin")
        if InputMap.has_action("insert_coin_alt") and Input.is_action_just_pressed("insert_coin_alt"):
            _apply_local_credit("godot_input:insert_coin_alt")

    _poll_elapsed += delta
    if _poll_elapsed >= maxf(poll_interval_sec, 0.01):
        _poll_elapsed = 0.0
        _poll_state_file()


func _apply_local_credit(source: String) -> void:
    local_credits += 1
    var synthetic_state: Dictionary = latest_state.duplicate(true)
    synthetic_state["credits"] = local_credits
    synthetic_state["last_credit_source"] = source
    credit_inserted.emit(local_credits, source, synthetic_state)


func _poll_state_file() -> void:
    if not FileAccess.file_exists(state_file_path):
        return

    var file := FileAccess.open(state_file_path, FileAccess.READ)
    if file == null:
        return

    var raw_text: String = file.get_as_text()
    file.close()
    if raw_text.strip_edges().is_empty():
        return

    var parsed: Variant = JSON.parse_string(raw_text)
    if typeof(parsed) != TYPE_DICTIONARY:
        return

    var state: Dictionary = parsed
    latest_state = state
    state_updated.emit(state)

    var bridge_credits: int = maxi(0, int(state.get("credits", 0)))
    var source: String = str(state.get("last_credit_source", "bridge"))

    # Establish a baseline without replaying credits that existed before this
    # Godot process started. This prevents stale credits being awarded twice.
    if not _initialized_from_bridge:
        _last_seen_bridge_credits = bridge_credits
        local_credits = maxi(local_credits, bridge_credits)
        _initialized_from_bridge = true
        return

    if bridge_credits < _last_seen_bridge_credits:
        # The Python bridge restarted/reset. Re-baseline without subtracting
        # credits already held by the running game.
        _last_seen_bridge_credits = bridge_credits
        return

    var delta_credits: int = bridge_credits - _last_seen_bridge_credits
    if delta_credits <= 0:
        return

    _last_seen_bridge_credits = bridge_credits
    for _credit_index in range(delta_credits):
        local_credits += 1
        credit_inserted.emit(local_credits, source, state)
