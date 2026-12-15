extends Control
class_name ArcadeGameController

signal game_started(remaining_credits: int)
signal credit_spent(new_total: int)
signal start_denied_no_credits()

@export var credit_listener: CreditBridgeListener
@export var credit_label: Label
@export var status_label: Label
@export var game_world: Node
@export_range(1, 99, 1) var credits_per_start: int = 1

var round_active: bool = false
var _standalone_credits: int = 0


func _ready() -> void:
    if credit_listener == null:
        credit_listener = get_node_or_null("/root/CreditBridge") as CreditBridgeListener
    if credit_listener == null:
        credit_listener = get_node_or_null("/root/CreditBridgeListener") as CreditBridgeListener
    if credit_listener == null:
        credit_listener = get_node_or_null("CreditBridgeListener") as CreditBridgeListener

    if credit_listener != null:
        if not credit_listener.credit_inserted.is_connected(_on_credit_inserted):
            credit_listener.credit_inserted.connect(_on_credit_inserted)
        if not credit_listener.state_updated.is_connected(_on_state_updated):
            credit_listener.state_updated.connect(_on_state_updated)
    else:
        push_warning("[ARCADE_UI] CreditBridgeListener not assigned; standalone credits will be zero.")

    _set_gameplay_active(false)
    _refresh_ui("INSERT COIN TO START")


func _process(_delta: float) -> void:
    if InputMap.has_action("start_player_1") and Input.is_action_just_pressed("start_player_1"):
        _try_start_game()


func _get_credits() -> int:
    return credit_listener.local_credits if credit_listener != null else _standalone_credits


func _set_credits(value: int) -> void:
    var safe_value: int = maxi(0, value)
    if credit_listener != null:
        credit_listener.local_credits = safe_value
    else:
        _standalone_credits = safe_value


func _on_credit_inserted(_total_credits: int, source: String, _raw_state: Dictionary) -> void:
    var message := "CREDIT ADDED (%s) - PRESS START" % source
    if round_active:
        message = "CREDIT ADDED (%s) - ROUND IN PROGRESS" % source
    _refresh_ui(message)


func _on_state_updated(_state: Dictionary) -> void:
    _refresh_ui()


func _try_start_game() -> void:
    if round_active:
        _refresh_ui("ROUND ALREADY ACTIVE")
        return

    var required: int = maxi(1, credits_per_start)
    var current: int = _get_credits()
    if current < required:
        start_denied_no_credits.emit()
        _refresh_ui("INSUFFICIENT CREDITS - INSERT COIN")
        return

    var remaining: int = current - required
    _set_credits(remaining)
    round_active = true
    _set_gameplay_active(true)
    credit_spent.emit(remaining)
    game_started.emit(remaining)
    _refresh_ui("PLAYER 1 READY - ROUND ACTIVE")


func end_round(reason: String = "GAME OVER") -> void:
    round_active = false
    _set_gameplay_active(false)
    var prompt := "%s - PRESS START" % reason
    if _get_credits() < maxi(1, credits_per_start):
        prompt = "%s - INSERT COIN" % reason
    _refresh_ui(prompt)


func _set_gameplay_active(active: bool) -> void:
    if game_world == null:
        return
    if game_world is CanvasItem:
        (game_world as CanvasItem).visible = active
    game_world.process_mode = Node.PROCESS_MODE_INHERIT if active else Node.PROCESS_MODE_DISABLED


func _refresh_ui(status_text: String = "") -> void:
    if credit_label != null:
        credit_label.text = "CREDITS: %02d" % _get_credits()
    if status_label != null and not status_text.is_empty():
        status_label.text = status_text
