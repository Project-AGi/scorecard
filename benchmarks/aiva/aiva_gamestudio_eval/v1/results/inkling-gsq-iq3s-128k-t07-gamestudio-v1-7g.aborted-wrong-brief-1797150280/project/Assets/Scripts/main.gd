extends Node2D

# Ashen Hollow - main game controller.
# Procedural dungeon, real-time combat, depth progression, save/load.

const TILE := 32
const MAX_DEPTH := 5

var state := "title"  # title, playing, paused, gameover, victory, settings, descend
var settings := {"volume": 0.7, "difficulty": 1, "shake": true}
var best_depth := 0
var total_runs := 0
var total_shards := 0

var depth := 1
var score := 0
var shards := 0
var ember := 100
var max_ember := 100
var weapon_tier := 1
var weapon_damage := 12
var weapon_cost := 8

var dungeon := {}
var grid := []
var grid_w := 0
var grid_h := 0
var tilemap := null
var player := null
var player_sprite := null
var player_pos := Vector2.ZERO
var player_vel := Vector2.ZERO
var player_speed := 150.0
var player_facing := Vector2(1, 0)
var dash_cooldown := 0.0
var dash_time := 0.0
var dash_dir := Vector2.ZERO
var attack_cooldown := 0.0
var attack_time := 0.0
var attack_dir := Vector2(1, 0)
var hurt_cooldown := 0.0
var invuln := 0.0

var enemies := []
var pickups := []
var projectiles := []
var particles := []

var camera := null
var hud := {}
var title_screen := null
var pause_screen := null
var gameover_screen := null
var victory_screen := null
var settings_screen := null
var descend_screen := null
var flash_overlay := null

var shake_time := 0.0
var shake_intensity := 0.0
var time_left := 0.0

var audio_player := null
var music_stream := null
var sfx_stream := null

func _ready() -> void:
	scene_builder.build(self)
	_load_settings()
	_build_world_container()
	_connect_buttons()
	_setup_audio()
	_show_screen("title")
	_update_hud()

func _build_world_container() -> void:
	var world := get_node("World")
	camera = world.get_node("Camera")
	# HUD refs
	var hud_root := get_node("HUD/HUDRoot")
	hud["ember_bar"] = hud_root.get_node("TopBar/EmberPanel/EmberBar")
	hud["ember_label"] = hud_root.get_node("TopBar/EmberPanel/EmberLabel")
	hud["stats_label"] = hud_root.get_node("TopBar/StatsPanel/StatsLabel")
	hud["center_msg"] = hud_root.get_node("CenterMsg")
	title_screen = hud_root.get_node("TitleScreen")
	pause_screen = hud_root.get_node("PauseScreen")
	gameover_screen = hud_root.get_node("GameOverScreen")
	victory_screen = hud_root.get_node("VictoryScreen")
	settings_screen = hud_root.get_node("SettingsScreen")
	flash_overlay = hud_root.get_node("FlashOverlay")
	# descend screen (built procedurally here)
	descend_screen = _build_descend_screen(hud_root)

func _build_descend_screen(hud_root: Control) -> Panel:
	var panel := Panel.new()
	panel.name = "DescendScreen"
	panel.set_anchors_preset(Control.PRESET_FULL_RECT)
	panel.visible = false
	hud_root.add_child(panel)
	var vbox := VBoxContainer.new()
	vbox.set_anchors_preset(Control.PRESET_CENTER)
	vbox.offset_left = -280
	vbox.offset_right = 280
	vbox.offset_top = -200
	vbox.offset_bottom = 200
	vbox.alignment = BoxContainer.ALIGNMENT_CENTER
	vbox.add_theme_constant_override("separation", 14)
	panel.add_child(vbox)
	var label := Label.new()
	label.text = "DESCEND TO DEPTH " + str(depth + 1)
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.add_theme_color_override("font_color", Color(1.0, 0.85, 0.55))
	label.add_theme_font_size_override("font_size", 30)
	vbox.add_child(label)
	var desc_btn := Button.new()
	desc_btn.name = "DescendButton"
	desc_btn.text = "DESCEND"
	desc_btn.custom_minimum_size = Vector2(260, 46)
	vbox.add_child(desc_btn)
	var upg_btn := Button.new()
	upg_btn.name = "UpgradeButton"
	upg_btn.text = "UPGRADE WEAPON (" + str(weapon_cost) + " SHARDS)"
	upg_btn.custom_minimum_size = Vector2(260, 46)
	vbox.add_child(upg_btn)
	var stay_btn := Button.new()
	stay_btn.name = "StayButton"
	stay_btn.text = "STAY (KEEP SHARDS)"
	stay_btn.custom_minimum_size = Vector2(260, 40)
	vbox.add_child(stay_btn)
	return panel

func _connect_buttons() -> void:
	var hud_root := get_node("HUD/HUDRoot")
	hud["ember_bar"].value = 100
	# Title
	var start_btn := hud_root.get_node("TitleScreen/TitleVBox/StartButton")
	start_btn.pressed.connect(_on_start)
	var settings_btn := hud_root.get_node("TitleScreen/TitleVBox/SettingsButton")
	settings_btn.pressed.connect(_on_settings_open)
	# Pause
	var resume_btn := hud_root.get_node("PauseScreen/PauseVBox/ResumeButton")
	resume_btn.pressed.connect(_on_resume)
	var restart_btn := hud_root.get_node("PauseScreen/PauseVBox/RestartButton")
	restart_btn.pressed.connect(_on_restart)
	var quit_btn := hud_root.get_node("PauseScreen/PauseVBox/QuitButton")
	quit_btn.pressed.connect(_on_quit_to_title)
	# Game over
	var retry_btn := hud_root.get_node("GameOverScreen/GameOverVBox/RetryButton")
	retry_btn.pressed.connect(_on_start)
	var title_btn := hud_root.get_node("GameOverScreen/GameOverVBox/TitleButton")
	title_btn.pressed.connect(_on_quit_to_title)
	# Victory
	var v_retry := hud_root.get_node("VictoryScreen/VictoryVBox/VictoryRetry")
	v_retry.pressed.connect(_on_start)
	var v_title := hud_root.get_node("VictoryScreen/VictoryVBox/VictoryTitle")
	v_title.pressed.connect(_on_quit_to_title)
	# Settings
	var back_btn := hud_root.get_node("SettingsScreen/SettingsVBox/SettingsBack")
	back_btn.pressed.connect(_on_settings_back)
	var vol_slider := hud_root.get_node("SettingsScreen/SettingsVBox/VolumeRow/VolumeSlider")
	vol_slider.value_changed.connect(_on_volume_changed)
	var diff_option := hud_root.get_node("SettingsScreen/SettingsVBox/DifficultyRow/DifficultyOption")
	diff_option.item_selected.connect(_on_difficulty_changed)
	var shake_check := hud_root.get_node("SettingsScreen/SettingsVBox/ShakeRow/ShakeCheck")
	shake_check.toggled.connect(_on_shake_changed)
	# Descend
	var desc_btn := descend_screen.get_node("DescendScreen/DescendButton") if false else descend_screen.get_node("DescendButton")
	desc_btn.pressed.connect(_on_descend)
	var upg_btn := descend_screen.get_node("UpgradeButton")
	upg_btn.pressed.connect(_on_upgrade)
	var stay_btn := descend_screen.get_node("StayButton")
	stay_btn.pressed.connect(_on_stay)

func _setup_audio() -> void:
	# Music loop via AudioStreamGenerator
	var stream := AudioStreamGenerator.new()
	stream.set_sample_rate(22050)
	stream.set_buffer_length(22050 * 8)
	var data := stream.get_data()
	var rng := RandomNumberGenerator.new()
	rng.seed = 1234
	# simple chiptune loop: bass + arpeggio + pad
	var notes := [110.0, 130.81, 146.83, 98.0, 110.0, 164.81, 146.83, 130.81]
	for i in range(data.size()):
		var t := float(i) / 22050.0
		var beat := fmod(t, 0.5)
		var note_idx := int(t / 0.5) % notes.size()
		var freq := notes[note_idx]
		var bass := sin(2.0 * PI * freq * t) * 0.35
		var arp := sin(2.0 * PI * freq * 4.0 * t) * 0.12
		var pad := sin(2.0 * PI * freq * 0.5 * t) * 0.10
		var noise := (rng.randf() - 0.5) * 0.02
		var env := 1.0 - beat * 1.6
		if env < 0.0:
			env = 0.0
		data[i] = (bass + arp * env + pad + noise) * 0.5
	music_stream = stream
	var music_player := AudioStreamPlayer.new()
	music_player.name = "MusicPlayer"
	music_player.stream = music_stream
	music_player.volume_db = -8.0
	add_child(music_player)
	music_player.play()
	# SFX stream (short)
	var sfx := AudioStreamGenerator.new()
	sfx.set_sample_rate(22050)
	sfx.set_buffer_length(22050 * 0.3)
	sfx_stream = sfx

func _play_sfx(kind: String) -> void:
	var stream := AudioStreamGenerator.new()
	stream.set_sample_rate(22050)
	stream.set_buffer_length(22050 * 0.25)
	var data := stream.get_data()
	for i in range(data.size()):
		var t := float(i) / 22050.0
		var env := 1.0 - t / 0.25
		var v := 0.0
		if kind == "hit":
			v = sin(2.0 * PI * 220.0 * t) * env
		elif kind == "pickup":
			v = sin(2.0 * PI * 660.0 * t) * env + sin(2.0 * PI * 880.0 * t) * env * 0.5
		elif kind == "dash":
			v = sin(2.0 * PI * 330.0 * t) * env * 0.8
		elif kind == "hurt":
			v = sin(2.0 * PI * 140.0 * t) * env
		elif kind == "descend":
			v = sin(2.0 * PI * (110.0 + t * 400.0) * t) * env
		elif kind == "death":
			v = sin(2.0 * PI * (220.0 - t * 300.0) * t) * env
		elif kind == "victory":
			v = sin(2.0 * PI * 440.0 * t) * env + sin(2.0 * PI * 660.0 * t) * env * 0.5
		data[i] = v * 0.6
	var player := AudioStreamPlayer.new()
	player.stream = stream
	player.volume_db = -6.0
	add_child(player)
	player.play()
	player.finished.connect(func(): player.queue_free())

func _show_screen(name: String) -> void:
	title_screen.visible = (name == "title")
	pause_screen.visible = (name == "paused")
	gameover_screen.visible = (name == "gameover")
	victory_screen.visible = (name == "victory")
	settings_screen.visible = (name == "settings")
	descend_screen.visible = (name == "descend")

func _update_hud() -> void:
	hud["ember_bar"].max_value = max_ember
	hud["ember_bar"].value = ember
	hud["ember_label"].text = "EMBER  " + str(int(ember)) + " / " + str(max_ember)
	hud["stats_label"].text = "Depth " + str(depth) + "  |  Score " + str(score) + "  |  Shards " + str(shards) + "  |  Weapon T" + str(weapon_tier)

func _start_run() -> void:
	depth = 1
	score = 0
	shards = 0
	max_ember = 100
	max_ember = 100 + settings["difficulty"] * 0
	ember = max_ember
	weapon_tier = 1
	weapon_damage = 12
	weapon_cost = 8
	total_runs += 1
	_generate_dungeon()
	_spawn_player()
	_spawn_enemies()
	_spawn_pickups()
	_show_screen("playing")
	state = "playing"
	_update_hud()

func _generate_dungeon() -> void:
	var seed := int(Time.get_ticks_msec() % 2147483647)
	dungeon = dungeon.generate(depth, seed)
	grid = dungeon["grid"]
	grid_w = dungeon["w"]
	grid_h = dungeon["h"]
	_render_dungeon()

func _render_dungeon() -> void:
	var world := get_node("World")
	if tilemap != null and is_instance_valid(tilemap):
		tilemap.queue_free()
	var tileset := TileSet.new()
	tileset.tile_size = Vector2i(TILE, TILE)
	var tex_floor := textures.floor_tile(11)
	var tex_wall := textures.wall_tile(23)
	var tex_void := textures.void_tile()
	tileset.add_tile(0, 0, tex_void)
	tileset.add_tile(0, 1, tex_floor)
	tileset.add_tile(0, 2, tex_wall)
	tilemap = TileMap.new()
	tilemap.name = "TileMap"
	tilemap.tile_set = tileset
	world.add_child(tilemap)
	for y in range(grid_h):
		for x in range(grid_w):
			var v := grid[y][x]
			if v == 0:
				tilemap.set_cell(Vector2i(x, y), 0, Vector2i(0, 0))
			elif v == 1:
				tilemap.set_cell(Vector2i(x, y), 0, Vector2i(0, 1))
			elif v == 2:
				tilemap.set_cell(Vector2i(x, y), 0, Vector2i(0, 2))
	# exit portal marker
	var exit_pos := dungeon["exit"]
	var portal := Sprite2D.new()
	portal.name = "ExitPortal"
	portal.texture = textures.shard_sprite()
	portal.position = Vector2((exit_pos.x + 0.5) * TILE, (exit_pos.y + 0.5) * TILE)
	portal.scale = Vector2(1.6, 1.6)
	world.add_child(portal)
	# store portal ref
	dungeon["portal"] = portal

func _spawn_player() -> void:
	var world := get_node("World")
	if player != null and is_instance_valid(player):
		player.queue_free()
	player = Node2D.new()
	player.name = "Player"
	world.add_child(player)
	player_sprite = Sprite2D.new()
	player_sprite.texture = textures.player_sprite()
	player_sprite.scale = Vector2(1.4, 1.4)
	player.add_child(player_sprite)
	var spawn := dungeon["spawn"]
	player_pos = Vector2((spawn.x + 0.5) * TILE, (spawn.y + 0.5) * TILE)
	player.position = player_pos
	player_vel = Vector2.ZERO
	player_facing = Vector2(1, 0)
	dash_cooldown = 0.0
	dash_time = 0.0
	attack_cooldown = 0.0
	attack_time = 0.0
	invuln = 0.0

func _spawn_enemies() -> void:
	var world := get_node("World")
	var enemies_node := world.get_node("Enemies")
	for e in enemies:
		if is_instance_valid(e.node):
			e.node.queue_free()
	enemies.clear()
	var diff_mult := 1.0 + (settings["difficulty"] - 1) * 0.35
	for s in dungeon["enemies"]:
		var type := s.type
		var hp := 20
		var speed := 60.0
		var dmg := 10
		var radius := 12.0
		var tex := textures.enemy_crawler()
		if type == "spitter":
			hp = 14
			speed = 45.0
			dmg = 8
			radius = 11.0
			tex = textures.enemy_spitter()
		elif type == "brute":
			hp = 45
			speed = 35.0
			dmg = 16
			radius = 16.0
			tex = textures.enemy_brute()
		var scale := 1.0 + depth * 0.12
		hp = int(hp * scale * diff_mult)
		speed = speed * (1.0 + depth * 0.06) * diff_mult
		dmg = int(dmg * diff_mult)
		var node := Node2D.new()
		node.name = "Enemy_" + type
		var spr := Sprite2D.new()
		spr.texture = tex
		spr.scale = Vector2(1.3, 1.3)
		node.add_child(spr)
		node.position = Vector2((s.x + 0.5) * TILE, (s.y + 0.5) * TILE)
		enemies_node.add_child(node)
		enemies.append({
			"node": node,
			"spr": spr,
			"type": type,
			"hp": hp,
			"max_hp": hp,
			"speed": speed,
			"dmg": dmg,
			"radius": radius,
			"pos": node.position,
			"attack_cooldown": 0.0,
			"shoot_cooldown": 1.5,
			"alive": true
		})
	# boss at max depth
	if depth == MAX_DEPTH:
		var exit_pos := dungeon["exit"]
		var boss_node := Node2D.new()
		boss_node.name = "Boss"
		var boss_spr := Sprite2D.new()
		boss_spr.texture = textures.boss_sprite()
		boss_spr.scale = Vector2(1.6, 1.6)
		boss_node.add_child(boss_spr)
		boss_node.position = Vector2((exit_pos.x + 0.5) * TILE, (exit_pos.y + 0.5) * TILE)
		enemies_node.add_child(boss_node)
		var boss_hp := 120 + depth * 40
		enemies.append({
			"node": boss_node,
			"spr": boss_spr,
			"type": "boss",
			"hp": boss_hp,
			"max_hp": boss_hp,
			"speed": 40.0,
			"dmg": 20,
			"radius": 20.0,
			"pos": boss_node.position,
			"attack_cooldown": 0.0,
			"shoot_cooldown": 2.0,
			"alive": true
		})

func _spawn_pickups() -> void:
	var world := get_node("World")
	var pickups_node := world.get_node("Pickups")
	for p in pickups:
		if is_instance_valid(p.node):
			p.node.queue_free()
	pickups.clear()
	var rng := RandomNumberGenerator.new()
	rng.seed = int(Time.get_ticks_msec() % 2147483647)
	var count := 4 + depth * 2
	var tries := 0
	var spawned := 0
	while spawned < count and tries < 200:
		tries += 1
		var x := rng.randi_range(1, grid_w - 2)
		var y := rng.randi_range(1, grid_h - 2)
		if grid[y][x] != 1:
			continue
		var is_spawn := abs(x - dungeon["spawn"].x) < 2 and abs(y - dungeon["spawn"].y) < 2
		if is_spawn:
			continue
		var kind := "shard"
		if rng.randf() < 0.3:
			kind = "potion"
		var node := Node2D.new()
		node.name = "Pickup_" + kind
		var spr := Sprite2D.new()
		spr.texture = textures.shard_sprite() if kind == "shard" else textures.potion_sprite()
		spr.scale = Vector2(1.2, 1.2)
		node.add_child(spr)
		node.position = Vector2((x + 0.5) * TILE, (y + 0.5) * TILE)
		pickups_node.add_child(node)
		pickups.append({"node": node, "spr": spr, "kind": kind, "pos": node.position, "alive": true})
		spawned += 1

func _on_start() -> void:
	_start_run()

func _on_restart() -> void:
	_start_run()

func _on_quit_to_title() -> void:
	_clear_run()
	state = "title"
	_show_screen("title")
	_update_hud()

func _on_resume() -> void:
	state = "playing"
	_show_screen("playing")

func _on_settings_open() -> void:
	state = "settings"
	_show_screen("settings")

func _on_settings_back() -> void:
	state = "title"
	_show_screen("title")

func _on_volume_changed(v: float) -> void:
	settings["volume"] = v
	_apply_volume()
	_save_settings()

func _on_difficulty_changed(idx: int) -> void:
	settings["difficulty"] = idx + 1
	_save_settings()

func _on_shake_changed(v: bool) -> void:
	settings["shake"] = v
	_save_settings()

func _apply_volume() -> void:
	var vol := settings["volume"]
	var db := linear_to_db(vol) if vol > 0.0 else -40.0
	var music := get_node_or_null("MusicPlayer")
	if music != null:
		music.volume_db = db - 8.0

func _on_descend() -> void:
	depth += 1
	if depth > MAX_DEPTH:
		_victory()
		return
	_generate_dungeon()
	_spawn_player()
	_spawn_enemies()
	_spawn_pickups()
	state = "playing"
	_show_screen("playing")
	_play_sfx("descend")
	_update_hud()

func _on_upgrade() -> void:
	if shards >= weapon_cost:
		shards -= weapon_cost
		weapon_tier += 1
		weapon_damage += 6
		weapon_cost = int(weapon_cost * 1.6)
		_play_sfx("pickup")
		_update_hud()
		_show_descend_screen()
	else:
		_play_sfx("hurt")

func _on_stay() -> void:
	state = "playing"
	_show_screen("playing")

func _show_descend_screen() -> void:
	var upg_btn := descend_screen.get_node("UpgradeButton")
	upg_btn.text = "UPGRADE WEAPON (" + str(weapon_cost) + " SHARDS)"
	upg_btn.disabled = shards < weapon_cost
	var label := descend_screen.get_node("DescendScreen/DescendButton") # placeholder
	state = "descend"
	_show_screen("descend")

func _on_upgrade_check() -> void:
	pass

func _clear_run() -> void:
	for e in enemies:
		if is_instance_valid(e.node):
			e.node.queue_free()
	enemies.clear()
	for p in pickups:
		if is_instance_valid(p.node):
			p.node.queue_free()
	pickups.clear()
	for pr in projectiles:
		if is_instance_valid(pr.node):
			pr.node.queue_free()
	projectiles.clear()
	for pt in particles:
		if is_instance_valid(pt.node):
			pt.node.queue_free()
	particles.clear()
	if player != null and is_instance_valid(player):
		player.queue_free()
	player = null
	player_sprite = null
	var world := get_node("World")
	if tilemap != null and is_instance_valid(tilemap):
		tilemap.queue_free()
	tilemap = null
	for child in world.get_children():
		if child.name == "ExitPortal":
			child.queue_free()

func _victory() -> void:
	state = "victory"
	total_shards += shards
	best_depth = MAX_DEPTH
	_save_progress()
	_play_sfx("victory")
	var v_stats := get_node("HUD/HUDRoot/VictoryScreen/VictoryVBox/VictoryStats")
	v_stats.text = "Run complete! Depth " + str(MAX_DEPTH) + "  |  Score " + str(score) + "  |  Shards " + str(shards)
	_show_screen("victory")
	_update_hud()

func _game_over() -> void:
	state = "gameover"
	total_shards += shards
	if depth > best_depth:
		best_depth = depth
	_save_progress()
	_play_sfx("death")
	var go_stats := get_node("HUD/HUDRoot/GameOverScreen/GameOverVBox/GameOverStats")
	go_stats.text = "Depth " + str(depth) + "  |  Score " + str(score) + "  |  Shards " + str(shards) + "  |  Weapon T" + str(weapon_tier)
	_show_screen("gameover")
	_update_hud()

func _save_settings() -> void:
	var data := {"volume": settings["volume"], "difficulty": settings["difficulty"], "shake": settings["shake"], "best_depth": best_depth, "total_runs": total_runs, "total_shards": total_shards}
	var f := FileAccess.open("user://ashen_hollow_save.json", FileAccess.WRITE)
	if f != null:
		f.store_string(JSON.stringify(data))

func _load_settings() -> void:
	var path := "user://ashen_hollow_save.json"
	if FileAccess.file_exists(path):
		var f := FileAccess.open(path, FileAccess.READ)
		if f != null:
			var text := f.get_as_text()
			var parsed := JSON.parse_string(text)
			if parsed is Dictionary:
				if parsed.has("volume"):
					settings["volume"] = parsed["volume"]
				if parsed.has("difficulty"):
					settings["difficulty"] = parsed["difficulty"]
				if parsed.has("shake"):
					settings["shake"] = parsed["shake"]
				if parsed.has("best_depth"):
					best_depth = parsed["best_depth"]
				if parsed.has("total_runs"):
					total_runs = parsed["total_runs"]
				if parsed.has("total_shards"):
					total_shards = parsed["total_shards"]
	_apply_volume()

func _save_progress() -> void:
	_save_settings()

func _apply_volume_to_sfx() -> void:
	pass

func _input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		if event.keycode == KEY_ESCAPE:
			if state == "playing":
				state = "paused"
				_show_screen("paused")
			elif state == "paused":
				state = "playing"
				_show_screen("playing")
			elif state == "settings":
				state = "title"
				_show_screen("title")
		if event.keycode == KEY_SPACE and state == "playing":
				_player_attack()
		if event.keycode == KEY_SHIFT and state == "playing":
				_player_dash()
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		if state == "playing":
			_player_attack()

func _process(delta: float) -> void:
	if state != "playing":
		return
	_update_player(delta)
	_update_enemies(delta)
	_update_projectiles(delta)
	_update_pickups(delta)
	_update_particles(delta)
	_update_camera(delta)
	_update_shake(delta)
	_check_exit()
	_update_hud()

func _update_player(delta: float) -> void:
	if player == null or not is_instance_valid(player):
		return
	attack_cooldown = max(0.0, attack_cooldown - delta)
	dash_cooldown = max(0.0, dash_cooldown - delta)
	invuln = max(0.0, invuln - delta)
	attack_time = max(0.0, attack_time - delta)
	var move := Vector2.ZERO
	if Input.is_action_pressed("move_up") or Input.is_key_pressed(KEY_W) or Input.is_key_pressed(KEY_UP):
		move.y -= 1
	if Input.is_action_pressed("move_down") or Input.is_key_pressed(KEY_S) or Input.is_key_pressed(KEY_DOWN):
		move.y += 1
	if Input.is_action_pressed("move_left") or Input.is_key_pressed(KEY_A) or Input.is_key_pressed(KEY_LEFT):
		move.x -= 1
	if Input.is_action_pressed("move_right") or Input.is_key_pressed(KEY_D) or Input.is_key_pressed(KEY_RIGHT):
		move.x += 1
	if move.length() > 0.0:
		move = move.normalized()
	# dash
	if dash_time > 0.0:
		dash_time -= delta
		player_vel = dash_dir * 420.0
	else:
		player_vel = move * player_speed
	# aim
	var mouse_pos := get_global_mouse_position()
	var dir := mouse_pos - player_pos
	if dir.length() > 0.0:
		player_facing = dir.normalized()
	# move with collision
	var new_pos := player_pos + player_vel * delta
	new_pos = _collide_player(new_pos)
	player_pos = new_pos
	player.position = player_pos
	# face mouse
	if player_sprite != null:
		player_sprite.rotation = player_facing.angle() + PI / 2.0
	# attack visual
	if attack_time > 0.0:
		_spawn_slash_particles()

func _collide_player(pos: Vector2) -> Vector2:
	var r := 10.0
	var half := r
	var min_x := int((pos.x - half) / TILE)
	var max_x := int((pos.x + half) / TILE)
	var min_y := int((pos.y - half) / TILE)
	var max_y := int((pos.y + half) / TILE)
	for y in range(min_y, max_y + 1):
		for x in range(min_x, max_x + 1):
			if x < 0 or y < 0 or x >= grid_w or y >= grid_h:
				continue
			if grid[y][x] == 0 or grid[y][x] == 2:
				# tile bounds
				var tx := x * TILE
				var ty := y * TILE
				var closest := Vector2(clamp(pos.x, tx, tx + TILE), clamp(pos.y, ty, ty + TILE))
				var d := pos - closest
				if d.length() < r:
					# push out
					if d.length() > 0.0:
						pos = closest + d.normalized() * r
					else:
						# inside tile: push toward nearest edge
						var dx_left := pos.x - tx
						var dx_right := tx + TILE - pos.x
						var dy_top := pos.y - ty
						var dy_bottom := ty + TILE - pos.y
						var m := min(dx_left, dx_right, dy_top, dy_bottom)
						if m == dx_left:
							pos.x = tx - r
						elif m == dx_right:
							pos.x = tx + TILE + r
						elif m == dy_top:
							pos.y = ty - r
						else:
							pos.y = ty + TILE + r
	return pos

func _player_attack() -> void:
	if attack_cooldown > 0.0:
		return
	attack_cooldown = 0.35
	attack_time = 0.18
	var dir := player_facing
	_play_sfx("hit")
	var range := 46.0
	var dmg := weapon_damage
	var hit_any := false
	for e in enemies:
		if not e.alive:
			continue
		var d := e.pos - player_pos
		if d.length() <= range + e.radius:
			var dot := d.normalized().dot(dir)
			if dot > 0.2:
				e.hp -= dmg
				hit_any = true
				_spawn_hit_particles(e.pos, Color(1.0, 0.6, 0.3))
				_shake(0.12, 3.0)
				if e.hp <= 0:
					_kill_enemy(e)
	if hit_any:
			score += 5
		_update_hud()

func _player_dash() -> void:
	if dash_cooldown > 0.0:
		return
	dash_cooldown = 1.2
	dash_time = 0.16
	var dir := player_facing
	if dir.length() == 0.0:
		dir = Vector2(1, 0)
	dash_dir = dir
	_play_sfx("dash")
	_spawn_dash_particles()

func _kill_enemy(e: Dictionary) -> void:
	e.alive = false
	var score_val := 10
	if e.type == "brute":
		score_val = 25
	elif e.type == "spitter":
		score_val = 15
	elif e.type == "boss":
		score_val = 100
	score += score_val
	_spawn_hit_particles(e.pos, Color(0.9, 0.4, 0.3))
	_play_sfx("pickup")
	if is_instance_valid(e.node):
		e.node.queue_free()
	# drop shard sometimes
	if RandomNumberGenerator.new().randf() < 0.5:
		var node := Node2D.new()
		var spr := Sprite2D.new()
		spr.texture = textures.shard_sprite()
		spr.scale = Vector2(1.0, 1.0)
		node.add_child(spr)
		node.position = e.pos
		var pickups_node := get_node("World/Pickups")
		pickups_node.add_child(node)
		pickups.append({"node": node, "spr": spr, "kind": "shard", "pos": node.position, "alive": true})
	if e.type == "boss":
		_victory()

func _update_enemies(delta: float) -> void:
	for e in enemies:
		if not e.alive:
			continue
		var d := player_pos - e.pos
		var dist := d.length()
		var dir := d.normalized() if dist > 0.0 else Vector2(0, 0)
		if e.type == "spitter":
			e.shoot_cooldown -= delta
			if dist > 140.0:
				e.pos += dir * e.speed * delta
			elif dist < 90.0:
				e.pos -= dir * e.speed * 0.6 * delta
			if e.shoot_cooldown <= 0.0 and dist < 260.0:
				e.shoot_cooldown = 2.2
				_spawn_projectile(e.pos, dir, Color(0.5, 1.0, 0.6), 12.0)
		elif e.type == "boss":
			e.shoot_cooldown -= delta
			if dist > 120.0:
				e.pos += dir * e.speed * delta
			if e.shoot_cooldown <= 0.0 and dist < 300.0:
				e.shoot_cooldown = 1.8
				_spawn_projectile(e.pos, dir, Color(1.0, 0.5, 0.2), 14.0)
		else:
			if dist > 8.0:
				e.pos += dir * e.speed * delta
		# clamp to grid
		e.pos = _collide_enemy(e.pos, e.radius)
		if is_instance_valid(e.node):
			e.node.position = e.pos
		# contact damage
		if dist < e.radius + 12.0 and invuln <= 0.0:
			_damage_player(e.dmg)
			invuln = 0.6
		# remove dead
		if e.hp <= 0 and e.alive:
			_kill_enemy(e)

func _collide_enemy(pos: Vector2, radius: float) -> Vector2:
	var min_x := int((pos.x - radius) / TILE)
	var max_x := int((pos.x + radius) / TILE)
	var min_y := int((pos.y - radius) / TILE)
	var max_y := int((pos.y + radius) / TILE)
	for y in range(min_y, max_y + 1):
		for x in range(min_x, max_x + 1):
			if x < 0 or y < 0 or x >= grid_w or y >= grid_h:
				continue
			if grid[y][x] == 0 or grid[y][x] == 2:
				var tx := x * TILE
				var ty := y * TILE
				var closest := Vector2(clamp(pos.x, tx, tx + TILE), clamp(pos.y, ty, ty + TILE))
				var d := pos - closest
				if d.length() < radius:
					if d.length() > 0.0:
						pos = closest + d.normalized() * radius
					else:
						pos.x = tx + TILE / 2.0
						pos.y = ty + TILE / 2.0
	return pos

func _spawn_projectile(pos: Vector2, dir: Vector2, color: Color, dmg: float) -> void:
	var node := Node2D.new()
	node.name = "Projectile"
	var spr := Sprite2D.new()
	var img := Image.create(10, 10, false, Image.FORMAT_RGBA8)
	for y in range(10):
		for x in range(10):
			var d := Vector2(x - 5, y - 5).length()
			if d < 5.0:
				img.set_pixel(x, y, Color(color.r, color.g, color.b, 1.0 - d / 5.0))
		var tex := ImageTexture.create_from_image(img)
		spr.texture = tex
		node.add_child(spr)
		node.position = pos
		var proj_node := get_node("World/Projectiles")
		proj_node.add_child(node)
		projectiles.append({"node": node, "spr": spr, "pos": pos, "vel": dir * 160.0, "dmg": dmg, "color": color, "alive": true})

func _update_projectiles(delta: float) -> void:
	for p in projectiles:
		if not p.alive:
			continue
		p.pos += p.vel * delta
		if is_instance_valid(p.node):
			p.node.position = p.pos
		# hit player
		var d := p.pos - player_pos
		if d.length() < 12.0 and invuln <= 0.0:
			_damage_player(p.dmg)
			invuln = 0.6
			p.alive = false
			if is_instance_valid(p.node):
				p.node.queue_free()
			continue
		# out of bounds or wall
		var tx := int(p.pos.x / TILE)
		var ty := int(p.pos.y / TILE)
		if tx < 0 or ty < 0 or tx >= grid_w or ty >= grid_h or grid[ty][tx] == 0 or grid[ty][tx] == 2:
			p.alive = false
			if is_instance_valid(p.node):
				p.node.queue_free()
	projectiles = projectiles.filter(func(p): return p.alive)

func _update_pickups(delta: float) -> void:
	for p in pickups:
		if not p.alive:
			continue
		var d := p.pos - player_pos
		if d.length() < 22.0:
			p.alive = false
			if is_instance_valid(p.node):
				p.node.queue_free()
			if p.kind == "shard":
				shards += 1
				score += 10
				_play_sfx("pickup")
			elif p.kind == "potion":
				ember = min(max_ember, ember + 30)
				_play_sfx("pickup")
			_update_hud()
	pickups = pickups.filter(func(p): return p.alive)

func _update_particles(delta: float) -> void:
	for pt in particles:
		if not pt.alive:
			continue
		pt.life -= delta
		if pt.life <= 0.0:
			pt.alive = false
			if is_instance_valid(pt.node):
				pt.node.queue_free()
			continue
		pt.pos += pt.vel * delta
		pt.vel *= 0.92
		if is_instance_valid(pt.node):
			pt.node.position = pt.pos
	particles = particles.filter(func(pt): return pt.alive)

func _spawn_hit_particles(pos: Vector2, color: Color) -> void:
	var world := get_node("World/Particles")
	for i in range(6):
		var node := Node2D.new()
		var spr := Sprite2D.new()
		var img := Image.create(6, 6, false, Image.FORMAT_RGBA8)
		for y in range(6):
			for x in range(6):
				img.set_pixel(x, y, color)
		var tex := ImageTexture.create_from_image(img)
		spr.texture = tex
		node.add_child(spr)
		node.position = pos
		var ang := randf() * TAU
		var speed := 60.0 + randf() * 80.0
		world.add_child(node)
		particles.append({"node": node, "spr": spr, "pos": pos, "vel": Vector2(cos(ang), sin(ang)) * speed, "life": 0.35, "alive": true})

func _spawn_slash_particles() -> void:
	var world := get_node("World/Particles")
	var dir := player_facing
	for i in range(3):
		var node := Node2D.new()
		var spr := Sprite2D.new()
		var img := Image.create(8, 8, false, Image.FORMAT_RGBA8)
		for y in range(8):
			for x in range(8):
				img.set_pixel(x, y, Color(1.0, 0.9, 0.6, 0.9))
		var tex := ImageTexture.create_from_image(img)
		spr.texture = tex
		node.add_child(spr)
		var offset := dir * (20.0 + i * 10.0) + Vector2(-dir.y, dir.x) * (i - 1) * 8.0
		node.position = player_pos + offset
		world.add_child(node)
		particles.append({"node": node, "spr": spr, "pos": node.position, "vel": dir * 120.0, "life": 0.15, "alive": true})

func _spawn_dash_particles() -> void:
	var world := get_node("World/Particles")
	for i in range(4):
		var node := Node2D.new()
		var spr := Sprite2D.new()
		var img := Image.create(5, 5, false, Image.FORMAT_RGBA8)
		for y in range(5):
			for x in range(5):
				img.set_pixel(x, y, Color(0.7, 0.85, 1.0, 0.7))
		var tex := ImageTexture.create_from_image(img)
		spr.texture = tex
		node.add_child(spr)
		node.position = player_pos
		world.add_child(node)
		var ang := randf() * TAU
		particles.append({"node": node, "spr": spr, "pos": player_pos, "vel": Vector2(cos(ang), sin(ang)) * 40.0, "life": 0.3, "alive": true})

func _damage_player(amount: float) -> void:
	if invuln > 0.0:
		return
	ember -= amount
	_play_sfx("hurt")
	_shake(0.18, 5.0)
	_flash_screen()
	if ember <= 0.0:
		ember = 0.0
		_game_over()

func _flash_screen() -> void:
	if flash_overlay != null:
		var tween := create_tween()
		tween.tween_property(flash_overlay, "color", Color(1.0, 0.3, 0.2, 0.45), 0.05)
		tween.tween_property(flash_overlay, "color", Color(1.0, 0.3, 0.2, 0.0), 0.35)

func _shake(time: float, intensity: float) -> void:
	if not settings["shake"]:
		return
	shake_time = time
	shake_intensity = intensity

func _update_shake(delta: float) -> void:
	if shake_time > 0.0:
		shake_time -= delta
		var offset := Vector2(randf() - 0.5, randf() - 0.5) * shake_intensity
		if camera != null:
			camera.offset = offset
	else:
		if camera != null:
			camera.offset = Vector2.ZERO

func _update_camera(delta: float) -> void:
	if camera == null or player == null:
		return
	var target := player_pos
	camera.position = camera.position.lerp(target, 0.15)

func _check_exit() -> void:
	var portal := dungeon.get("portal", null)
	if portal == null or not is_instance_valid(portal):
		return
	var d := portal.position - player_pos
	if d.length() < 26.0:
		if state == "playing":
			_open_descend_screen()

func _open_descend_screen() -> void:
	state = "descend"
	var label := descend_screen.get_node("DescendButton") # placeholder
	var vbox_label := descend_screen.get_node("DescendScreen") # not used
	# update label text
	for child in descend_screen.get_children():
		if child is VBoxContainer:
			for c in child.get_children():
				if c is Label:
					c.text = "DESCEND TO DEPTH " + str(depth + 1)
					break
				if c is Button and c.name == "UpgradeButton":
					c.text = "UPGRADE WEAPON (" + str(weapon_cost) + " SHARDS)"
					c.disabled = shards < weapon_cost
	_show_screen("descend")

func _update_hud_stats() -> void:
	pass

func _on_settings_open_from_pause() -> void:
	pass

func _exit_to_title() -> void:
	pass
