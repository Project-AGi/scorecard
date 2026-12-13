extends CanvasLayer
class_name SSHud
## HUD, menus, pause overlay, settings panel and end screens - all Control-based.

var game: Node
var root: Control
var hud: Control
var menu: Control
var pause: Control
var end_screen: Control
var settings_panel: Control
var _labels: Dictionary = {}

func _ready() -> void:
	layer = 10
	root = Control.new()
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(root)
	_build_hud()
	_build_menu()
	_build_pause()
	_build_end()
	_build_settings()
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE

func _font(size: int) -> Font:
	var f := FontFile.new()
	# System fallback font; Godot ships a default theme font.
	var df := ThemeDB.fallback_font
	if df != null:
		return df
	return f

func _mk_label(parent: Control, text: String, size: int, color: Color) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", color)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(l)
	return l

func _mk_button(parent: Control, text: String, cb: Callable) -> Button:
	var b := Button.new()
	b.text = text
	b.add_theme_font_size_override("font_size", 20)
	b.custom_minimum_size = Vector2(320, 46)
	b.focus_mode = Control.FOCUS_NONE
	b.pressed.connect(cb)
	mouse_enter(b)
	parent.add_child(b)
	return b

func mouse_enter(b: Button) -> void:
	var style := StyleBoxEmpty.new()
	b.add_theme_stylebox_override("hover", style)

func _dim(parent: Control, alpha: float) -> ColorRect:
	var c := ColorRect.new()
	c.color = Color(0.01, 0.01, 0.03, alpha)
	c.set_anchors_preset(Control.PRESET_FULL_RECT)
	parent.add_child(c)
	return c

func _vbox(parent: Control) -> VBoxContainer:
	var v := VBoxContainer.new()
	v.alignment = BoxContainer.ALIGNMENT_CENTER
	v.set_anchors_preset(Control.PRESET_CENTER)
	v.grow_horizontal = Control.GROW_DIRECTION_BOTH
	v.grow_vertical = Control.GROW_DIRECTION_BOTH
	parent.add_child(v)
	return v

func _build_hud() -> void:
	hud = Control.new()
	hud.set_anchors_preset(Control.PRESET_FULL_RECT)
	hud.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(hud)

	var tl := Control.new()
	tl.set_anchors_preset(Control.PRESET_TOP_LEFT)
	tl.position = Vector2(18, 14)
	hud.add_child(tl)
	var v := VBoxContainer.new()
	v.mouse_filter = Control.MOUSE_FILTER_IGNORE
	tl.add_child(v)
	_labels["sector"] = _mk_label(v, "", 20, Color.WHITE)
	_labels["sector"].horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	_labels["fuel"] = _mk_label(v, "", 18, Color.WHITE)
	_labels["fuel"].horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	_labels["combo"] = _mk_label(v, "", 18, Color.WHITE)
	_labels["combo"].horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT

	var tr := Control.new()
	tr.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	tr.position = Vector2(-260, 14)
	tr.size = Vector2(244, 120)
	hud.add_child(tr)
	var v2 := VBoxContainer.new()
	v2.set_anchors_preset(Control.PRESET_FULL_RECT)
	v2.alignment = BoxContainer.ALIGNMENT_END
	tr.add_child(v2)
	_labels["score"] = _mk_label(v2, "", 20, Color.WHITE)
	_labels["hulls"] = _mk_label(v2, "", 20, Color.WHITE)
	_labels["speed"] = _mk_label(v2, "", 16, Color(0.8, 0.85, 0.95))
	_labels["goal"] = _mk_label(v2, "", 16, Color(0.8, 0.85, 0.95))

func _build_menu() -> void:
	menu = Control.new()
	menu.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.add_child(menu)
	_dim(menu, 0.55)
	var v := _vbox(menu)
	var title := _mk_label(v, "SLINGSHOT SALVAGE", 54, Color.WHITE)
	var sub := _mk_label(v, "Momentum is your only weapon.", 20, Color(0.75, 0.8, 0.9))
	v.add_child(Control.new())
	_mk_button(v, "NEW RUN", func(): game.start_run())
	_mk_button(v, "CONTINUE", func(): game.continue_run())
	_mk_button(v, "SETTINGS", func(): show_settings(true))
	_mk_button(v, "QUIT", func(): game.quit_game())
	_labels["menu_hi"] = _mk_label(v, "", 18, Color(0.8, 0.85, 0.95))
	_labels["menu_save"] = _mk_label(v, "", 16, Color(0.7, 0.75, 0.85))
	title.modulate = Color.WHITE

func _build_pause() -> void:
	pause = Control.new()
	pause.set_anchors_preset(Control.PRESET_FULL_RECT)
	pause.visible = false
	root.add_child(pause)
	_dim(pause, 0.6)
	var v := _vbox(pause)
	_mk_label(v, "PAUSED", 44, Color.WHITE)
	v.add_child(Control.new())
	_mk_button(v, "RESUME", func(): game.toggle_pause())
	_mk_button(v, "RESTART LEVEL", func(): game.restart_level())
	_mk_button(v, "SETTINGS", func(): show_settings(true))
	_mk_button(v, "ABANDON RUN", func(): game.abandon_run())

func _build_end() -> void:
	end_screen = Control.new()
	end_screen.set_anchors_preset(Control.PRESET_FULL_RECT)
	end_screen.visible = false
	root.add_child(end_screen)
	_dim(end_screen, 0.68)
	var v := _vbox(end_screen)
	_labels["end_title"] = _mk_label(v, "", 48, Color.WHITE)
	_labels["end_body"] = _mk_label(v, "", 20, Color(0.82, 0.86, 0.94))
	v.add_child(Control.new())
	_mk_button(v, "CONTINUE", func(): game.advance_after_clear())
	_labels["end_button"] = _mk_button(v, "BACK TO TITLE", func(): game.to_title())

func _build_settings() -> void:
	settings_panel = Control.new()
	settings_panel.set_anchors_preset(Control.PRESET_FULL_RECT)
	settings_panel.visible = false
	root.add_child(settings_panel)
	_dim(settings_panel, 0.78)
	var v := _vbox(settings_panel)
	_mk_label(v, "SETTINGS", 40, Color.WHITE)
	v.add_child(Control.new())
	_add_slider(v, "Music Volume", "music_volume")
	_add_slider(v, "SFX Volume", "sfx_volume")
	_add_slider(v, "Difficulty (1-3)", "difficulty", 1.0, 3.0, 1.0)
	_add_toggle(v, "Screen Shake", "shake")
	_add_toggle(v, "Reduced Motion", "reduced_motion")
	_add_toggle(v, "Colorblind Palette", "colorblind")
	_add_toggle(v, "Orbit Prediction", "show_prediction")
	v.add_child(Control.new())
	_mk_button(v, "BACK", func(): show_settings(false))

func _add_slider(parent: Control, label: String, key: String, lo: float = 0.0, hi: float = 1.0, step: float = 0.05) -> void:
	var h := HBoxContainer.new()
	parent.add_child(h)
	var l := _mk_label(h, label + ": ", 18, Color.WHITE)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	var s := HSlider.new()
	s.min_value = lo
	s.max_value = hi
	s.step = step
	s.value = float(game.settings.data[key])
	s.custom_minimum_size = Vector2(240, 24)
	s.focus_mode = Control.FOCUS_NONE
	var val := _mk_label(h, "", 18, Color.WHITE)
	val.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	val.text = str(s.value)
	s.value_changed.connect(func(vv: float) -> void:
		game.settings.set_value(key, vv)
		val.text = "%.2f" % vv
		game.apply_settings()
	)
	h.add_child(s)

func _add_toggle(parent: Control, label: String, key: String) -> void:
	var h := HBoxContainer.new()
	parent.add_child(h)
	var l := _mk_label(h, label, 18, Color.WHITE)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	var b := CheckButton.new()
	b.focus_mode = Control.FOCUS_NONE
	b.button_pressed = bool(game.settings.data[key])
	b.toggled.connect(func(on: bool) -> void:
		game.settings.set_value(key, on)
		game.apply_settings()
	)
	h.add_child(b)

func show_settings(show: bool) -> void:
	settings_panel.visible = show
	game.audio.ui_click()

func show_menu() -> void:
	menu.visible = true
	hud.visible = false
	pause.visible = false
	end_screen.visible = false
	_labels["menu_hi"].text = "High score: %d" % game.settings.high_score
	_labels["menu_save"].text = ("Saved run: sector %d" % (int(game.settings.save_data["sector"]) + 1)) if bool(game.settings.save_data["has_run"]) else "No saved run"

func show_hud() -> void:
	menu.visible = false
	hud.visible = true
	end_screen.visible = false

func show_pause(show: bool) -> void:
	pause.visible = show

func show_end(win: bool, title: String, body: String, show_continue: bool) -> void:
	end_screen.visible = true
	hud.visible = false
	_labels["end_title"].text = title
	_labels["end_body"].text = body
	_labels["end_button"].visible = not show_continue
	var btn := _buttons_in(end_screen)
	if btn.size() > 0:
		btn[0].visible = show_continue

func _buttons_in(c: Control) -> Array:
	var out: Array = []
	for child in c.get_children():
		_collect_buttons(child, out)
	return out

func _collect_buttons(n: Node, out: Array) -> void:
	if n is Button:
		out.append(n)
	for child in n.get_children():
		_collect_buttons(child, out)

func update(level: Dictionary, score: int, hulls: int, fuel: float, fuel_max: float,
			taken: int, need: int, combo: int, speed: float, state_name: String) -> void:
	if not _labels.has("sector"):
		return
	_labels["sector"].text = "%s  -  %s" % [String(level.get("name", "")), state_name]
	_labels["fuel"].text = "FUEL  %d / %d" % [int(fuel), int(fuel_max)]
	_labels["combo"].text = ("CHAIN  x%d" % combo) if combo > 1 else ""
	_labels["score"].text = "SCORE  %d" % score
	_labels["hulls"].text = "HULLS  %d" % hulls
	_labels["speed"].text = "VEL  %d" % int(speed)
	_labels["goal"].text = "SALVAGE  %d / %d  %s" % [taken, need, "GATE OPEN" if taken >= need else ""]
