extends RefCounted

# Procedural scene construction for Ashen Hollow.
# Builds the whole game scene from primitives/nodes (no hand-authored tscn).

static func build(root: Node) -> void:
	root.name = "Main"
	# World root
	var world := Node2D.new()
	world.name = "World"
	root.add_child(world)
	# Camera
	var cam := Camera2D.new()
	cam.name = "Camera"
	cam.zoom = Vector2(1.4, 1.4)
	world.add_child(cam)
	# Player container
	var player_node := Node2D.new()
	player_node.name = "Player"
	world.add_child(player_node)
	# Enemies container
	var enemies := Node2D.new()
	enemies.name = "Enemies"
	world.add_child(enemies)
	# Pickups container
	var pickups := Node2D.new()
	pickups.name = "Pickups"
	world.add_child(pickups)
	# Projectiles container
	var projectiles := Node2D.new()
	projectiles.name = "Projectiles"
	world.add_child(projectiles)
	# Particles container
	var particles := Node2D.new()
	particles.name = "Particles"
	world.add_child(particles)
	# HUD (canvas layer)
	var hud := CanvasLayer.new()
	hud.name = "HUD"
	root.add_child(hud)
	var hud_root := Control.new()
	hud_root.name = "HUDRoot"
	hud_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	hud.add_child(hud_root)
	# Top bar: ember bar, depth, score, shards
	var top_bar := HBoxContainer.new()
	top_bar.name = "TopBar"
	top_bar.set_anchors_preset(Control.PRESET_TOP_WIDE)
	top_bar.offset_left = 12
	top_bar.offset_right = -12
	top_bar.offset_top = 10
	top_bar.offset_bottom = 54
	hud_root.add_child(top_bar)
	var ember_panel := Panel.new()
	ember_panel.name = "EmberPanel"
	ember_panel.custom_minimum_size = Vector2(260, 34)
	top_bar.add_child(ember_panel)
	var ember_label := Label.new()
	ember_label.name = "EmberLabel"
	ember_label.text = "EMBER"
	ember_label.add_theme_color_override("font_color", Color(1.0, 0.85, 0.5))
	ember_label.add_theme_font_size_override("font_size", 13)
	ember_panel.add_child(ember_label)
	var ember_bar := ProgressBar.new()
	ember_bar.name = "EmberBar"
	ember_bar.max_value = 100
	ember_bar.value = 100
	ember_bar.show_percentage = false
	ember_bar.custom_minimum_size = Vector2(240, 14)
	ember_bar.position = Vector2(8, 18)
	ember_panel.add_child(ember_bar)
	var stats_panel := Panel.new()
	stats_panel.name = "StatsPanel"
	stats_panel.custom_minimum_size = Vector2(260, 34)
	top_bar.add_child(stats_panel)
	var stats_label := Label.new()
	stats_label.name = "StatsLabel"
	stats_label.text = "Depth 1  |  Score 0  |  Shards 0"
	stats_label.add_theme_color_override("font_color", Color(0.92, 0.88, 0.82))
	stats_label.add_theme_font_size_override("font_size", 13)
	stats_panel.add_child(stats_label)
	# Center messages
	var msg := Label.new()
	msg.name = "CenterMsg"
	msg.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	msg.set_anchors_preset(Control.PRESET_CENTER)
	msg.offset_left = -260
	msg.offset_right = 260
	msg.offset_top = -60
	msg.offset_bottom = 60
	msg.add_theme_color_override("font_color", Color(1.0, 0.95, 0.85))
	msg.add_theme_font_size_override("font_size", 22)
	msg.visible = false
	hud_root.add_child(msg)
	# Title screen
	var title := Panel.new()
	title.name = "TitleScreen"
	title.set_anchors_preset(Control.PRESET_FULL_RECT)
	title.visible = true
	hud_root.add_child(title)
	var title_vbox := VBoxContainer.new()
	title_vbox.name = "TitleVBox"
	title_vbox.set_anchors_preset(Control.PRESET_CENTER)
	title_vbox.offset_left = -320
	title_vbox.offset_right = 320
	title_vbox.offset_top = -220
	title_vbox.offset_bottom = 220
	title_vbox.alignment = BoxContainer.ALIGNMENT_CENTER
	title_vbox.add_theme_constant_override("separation", 18)
	title.add_child(title_vbox)
	var title_label := Label.new()
	title_label.name = "TitleLabel"
	title_label.text = "ASHEN HOLLOW"
	title_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title_label.add_theme_color_override("font_color", Color(1.0, 0.78, 0.42))
	title_label.add_theme_font_size_override("font_size", 54)
	title_vbox.add_child(title_label)
	var subtitle := Label.new()
	subtitle.name = "Subtitle"
	subtitle.text = "A cursed cavern. One ember. One run."
	subtitle.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	subtitle.add_theme_color_override("font_color", Color(0.85, 0.8, 0.75))
	subtitle.add_theme_font_size_override("font_size", 16)
	title_vbox.add_child(subtitle)
	var start_btn := Button.new()
	start_btn.name = "StartButton"
	start_btn.text = "BEGIN THE DESCENT"
	start_btn.custom_minimum_size = Vector2(320, 48)
	title_vbox.add_child(start_btn)
	var settings_btn := Button.new()
	settings_btn.name = "SettingsButton"
	settings_btn.text = "SETTINGS"
	settings_btn.custom_minimum_size = Vector2(320, 40)
	title_vbox.add_child(settings_btn)
	var controls_label := Label.new()
	controls_label.name = "ControlsLabel"
	controls_label.text = "WASD / Arrows: move   |   Mouse: aim   |   Click / Space: slash   |   Shift: dash   |   Esc: pause"
	controls_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	controls_label.add_theme_color_override("font_color", Color(0.6, 0.58, 0.62))
	controls_label.add_theme_font_size_override("font_size", 12)
	title_vbox.add_child(controls_label)
	# Pause screen
	var pause := Panel.new()
	pause.name = "PauseScreen"
	pause.set_anchors_preset(Control.PRESET_FULL_RECT)
	pause.visible = false
	hud_root.add_child(pause)
	var pause_vbox := VBoxContainer.new()
	pause_vbox.name = "PauseVBox"
	pause_vbox.set_anchors_preset(Control.PRESET_CENTER)
	pause_vbox.offset_left = -220
	pause_vbox.offset_right = 220
	pause_vbox.offset_top = -140
	pause_vbox.offset_bottom = 140
	pause_vbox.alignment = BoxContainer.ALIGNMENT_CENTER
	pause_vbox.add_theme_constant_override("separation", 14)
	pause.add_child(pause_vbox)
	var pause_label := Label.new()
	pause_label.name = "PauseLabel"
	pause_label.text = "PAUSED"
	pause_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	pause_label.add_theme_color_override("font_color", Color(1.0, 0.85, 0.55))
	pause_label.add_theme_font_size_override("font_size", 40)
	pause_vbox.add_child(pause_label)
	var resume_btn := Button.new()
	resume_btn.name = "ResumeButton"
	resume_btn.text = "RESUME"
	resume_btn.custom_minimum_size = Vector2(260, 44)
	pause_vbox.add_child(resume_btn)
	var restart_btn := Button.new()
	restart_btn.name = "RestartButton"
	restart_btn.text = "RESTART RUN"
	restart_btn.custom_minimum_size = Vector2(260, 44)
	pause_vbox.add_child(restart_btn)
	var quit_btn := Button.new()
	quit_btn.name = "QuitButton"
	quit_btn.text = "QUIT TO TITLE"
	quit_btn.custom_minimum_size = Vector2(260, 44)
	pause_vbox.add_child(quit_btn)
	# Game over screen
	var game_over := Panel.new()
	game_over.name = "GameOverScreen"
	game_over.set_anchors_preset(Control.PRESET_FULL_RECT)
	game_over.visible = false
	hud_root.add_child(game_over)
	var go_vbox := VBoxContainer.new()
	go_vbox.name = "GameOverVBox"
	go_vbox.set_anchors_preset(Control.PRESET_CENTER)
	go_vbox.offset_left = -300
	go_vbox.offset_right = 300
	go_vbox.offset_top = -180
	go_vbox.offset_bottom = 180
	go_vbox.alignment = BoxContainer.ALIGNMENT_CENTER
	go_vbox.add_theme_constant_override("separation", 14)
	game_over.add_child(go_vbox)
	var go_label := Label.new()
	go_label.name = "GameOverLabel"
	go_label.text = "THE EMBER FADES"
	go_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	go_label.add_theme_color_override("font_color", Color(0.95, 0.55, 0.45))
	go_label.add_theme_font_size_override("font_size", 38)
	go_vbox.add_child(go_label)
	var go_stats := Label.new()
	go_stats.name = "GameOverStats"
	go_stats.text = ""
	go_stats.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	go_stats.add_theme_color_override("font_color", Color(0.85, 0.8, 0.75))
	go_stats.add_theme_font_size_override("font_size", 15)
	go_vbox.add_child(go_stats)
	var retry_btn := Button.new()
	retry_btn.name = "RetryButton"
	retry_btn.text = "TRY AGAIN"
	retry_btn.custom_minimum_size = Vector2(260, 46)
	go_vbox.add_child(retry_btn)
	var title_btn := Button.new()
	title_btn.name = "TitleButton"
	title_btn.text = "TITLE SCREEN"
	title_btn.custom_minimum_size = Vector2(260, 40)
	go_vbox.add_child(title_btn)
	# Victory screen
	var victory := Panel.new()
	victory.name = "VictoryScreen"
	victory.set_anchors_preset(Control.PRESET_FULL_RECT)
	victory.visible = false
	hud_root.add_child(victory)
	var v_vbox := VBoxContainer.new()
	v_vbox.name = "VictoryVBox"
	v_vbox.set_anchors_preset(Control.PRESET_CENTER)
	v_vbox.offset_left = -300
	v_vbox.offset_right = 300
	v_vbox.offset_top = -180
	v_vbox.offset_bottom = 180
	v_vbox.alignment = BoxContainer.ALIGNMENT_CENTER
	v_vbox.add_theme_constant_override("separation", 14)
	victory.add_child(v_vbox)
	var v_label := Label.new()
	v_label.name = "VictoryLabel"
	v_label.text = "THE HOLLOW IS SILENCED"
	v_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v_label.add_theme_color_override("font_color", Color(1.0, 0.9, 0.55))
	v_label.add_theme_font_size_override("font_size", 36)
	v_vbox.add_child(v_label)
	var v_stats := Label.new()
	v_stats.name = "VictoryStats"
	v_stats.text = ""
	v_stats.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v_stats.add_theme_color_override("font_color", Color(0.85, 0.8, 0.75))
	v_stats.add_theme_font_size_override("font_size", 15)
	v_vbox.add_child(v_stats)
	var v_retry := Button.new()
	v_retry.name = "VictoryRetry"
	v_retry.text = "NEW RUN"
	v_retry.custom_minimum_size = Vector2(260, 46)
	v_vbox.add_child(v_retry)
	var v_title := Button.new()
	v_title.name = "VictoryTitle"
	v_title.text = "TITLE SCREEN"
	v_title.custom_minimum_size = Vector2(260, 40)
	v_vbox.add_child(v_title)
	# Settings screen
	var settings := Panel.new()
	settings.name = "SettingsScreen"
	settings.set_anchors_preset(Control.PRESET_FULL_RECT)
	settings.visible = false
	hud_root.add_child(settings)
	var s_vbox := VBoxContainer.new()
	s_vbox.name = "SettingsVBox"
	s_vbox.set_anchors_preset(Control.PRESET_CENTER)
	s_vbox.offset_left = -280
	s_vbox.offset_right = 280
	s_vbox.offset_top = -220
	s_vbox.offset_bottom = 220
	s_vbox.alignment = BoxContainer.ALIGNMENT_CENTER
	s_vbox.add_theme_constant_override("separation", 12)
	settings.add_child(s_vbox)
	var s_label := Label.new()
	s_label.name = "SettingsLabel"
	s_label.text = "SETTINGS"
	s_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	s_label.add_theme_color_override("font_color", Color(1.0, 0.85, 0.55))
	s_label.add_theme_font_size_override("font_size", 34)
	s_vbox.add_child(s_label)
	var vol_row := HBoxContainer.new()
	vol_row.name = "VolumeRow"
	s_vbox.add_child(vol_row)
	var vol_label := Label.new()
	vol_label.text = "Volume"
	vol_label.add_theme_color_override("font_color", Color(0.85, 0.8, 0.75))
	vol_row.add_child(vol_label)
	var vol_slider := HSlider.new()
	vol_slider.name = "VolumeSlider"
	vol_slider.min_value = 0.0
	vol_slider.max_value = 1.0
	vol_slider.step = 0.05
	vol_slider.value = 0.7
	vol_slider.custom_minimum_size = Vector2(180, 20)
	vol_row.add_child(vol_slider)
	var diff_row := HBoxContainer.new()
	diff_row.name = "DifficultyRow"
	s_vbox.add_child(diff_row)
	var diff_label := Label.new()
	diff_label.text = "Difficulty"
	diff_label.add_theme_color_override("font_color", Color(0.85, 0.8, 0.75))
	diff_row.add_child(diff_label)
	var diff_option := OptionButton.new()
	diff_option.name = "DifficultyOption"
	diff_option.add_item("Easy")
	diff_option.add_item("Normal")
	diff_option.add_item("Hard")
	diff_option.selected = 1
	diff_row.add_child(diff_option)
	var shake_row := HBoxContainer.new()
	shake_row.name = "ShakeRow"
	s_vbox.add_child(shake_row)
	var shake_check := CheckBox.new()
	shake_check.name = "ShakeCheck"
	shake_check.text = "Screen shake"
	shake_check.button_pressed = true
	shake_row.add_child(shake_check)
	var back_btn := Button.new()
	back_btn.name = "SettingsBack"
	back_btn.text = "BACK"
	back_btn.custom_minimum_size = Vector2(220, 42)
	s_vbox.add_child(back_btn)
	# Damage flash overlay
	var flash := ColorRect.new()
	flash.name = "FlashOverlay"
	flash.set_anchors_preset(Control.PRESET_FULL_RECT)
	flash.color = Color(1.0, 0.3, 0.2, 0.0)
	flash.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hud_root.add_child(flash)
	# Apply theme
	var theme := _build_theme()
	root.add_theme_style_override("panel", _panel_style())
	root.add_theme_style_override("button", _button_style())
	root.add_theme_style_override("panel", _panel_style())
	# Wrap everything in a root container
	var root_container := Control.new()
	root_container.name = "RootContainer"
	root_container.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.add_child(root_container)
	# Move world & hud into root container (they are already children of root; reparent)
	root.remove_child(world)
	root.remove_child(hud)
	root_container.add_child(world)
	root_container.add_child(hud)

static func _build_theme() -> Theme:
	var theme := Theme.new()
	return theme

static func _panel_style() -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = Color(0.10, 0.08, 0.12, 0.85)
	s.border_color = Color(0.45, 0.32, 0.24, 0.9)
	s.border_width = 2
	s.set_corner_radius(8)
	s.content_margin_left = 10
	s.content_margin_right = 10
	s.content_margin_top = 8
	s.content_margin_bottom = 8
	return s

static func _button_style() -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = Color(0.30, 0.18, 0.16, 0.95)
	s.border_color = Color(0.85, 0.55, 0.30, 0.9)
	s.border_width = 2
	s.set_corner_radius(6)
	s.content_margin_left = 12
	s.content_margin_right = 12
	s.content_margin_top = 8
	s.content_margin_bottom = 8
	return s
