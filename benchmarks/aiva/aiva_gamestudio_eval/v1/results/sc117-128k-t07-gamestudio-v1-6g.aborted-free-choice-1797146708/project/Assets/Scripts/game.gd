extends Node
## Slingshot Salvage - core game controller.
## States: TITLE, PLAY, PAUSED, CLEAR, OVER, WIN. Owns levels, physics, scoring,
## save/load, camera and the render/HUD/audio wiring.

const SSUtil := preload("res://Assets/Scripts/util.gd")
const SSPhysics := preload("res://Assets/Scripts/physics.gd")
const SSLevels := preload("res://Assets/Scripts/levels.gd")
const SSRender := preload("res://Assets/Scripts/render.gd")
const SSHud := preload("res://Assets/Scripts/hud.gd")
const SSAudio := preload("res://Assets/Scripts/audio.gd")
const SSSettings := preload("res://Assets/Scripts/settings.gd")

const STATE_TITLE := 0
const STATE_PLAY := 1
const STATE_PAUSED := 2
const STATE_CLEAR := 3
const STATE_OVER := 4
const STATE_WIN := 5

const COMBO_WINDOW := 3.2
const MAX_COMBO := 8
const TOTAL_SECTORS := 5

var state := STATE_TITLE
var settings: SSSettings
var audio: SSAudio
var render: SSRender
var hud: SSHud

var level: Dictionary = {}
var wells: Array = []
var salvage: Array = []
var probe := {"pos": Vector2.ZERO, "vel": Vector2.ZERO, "angle": 0.0, "thrust": 0.0, "fuel": 0.0}
var fuel_max := 100.0
var trail: Array = []
var prediction: Array = []

var sector := 0
var hulls := 3
var score := 0
var level_score := 0
var taken := 0
var combo := 0
var combo_timer := 0.0
var combo_window := COMBO_WINDOW
var run_seed := 0
var clear_stars := 0

camera_pos := Vector2.ZERO
var camera_offset := Vector2.ZERO
var _pred_timer := 0.0
var _hit_stop := 0.0

func build() -> void:
	settings = SSSettings.new()
	audio = SSAudio.new()
	add_child(audio)
	render = SSRender.new()
	render.game = self
	add_child(render)
	hud = SSHud.new()
	hud.game = self
	add_child(hud)
	render.z_index = 0
	apply_settings()

func start() -> void:
	build()
	goto_title()

func apply_settings() -> void:
	audio.music_volume = float(settings.data["music_volume"])
	audio.sfx_volume = float(settings.data["sfx_volume"])
	if render:
		render.queue_redraw()

func quit_game() -> void:
	get_tree().quit()

func goto_title() -> void:
	state = STATE_TITLE
	level = {}
	trail.clear()
	prediction.clear()
	audio.stop_engine()
	hud.show_menu()

func start_run() -> void:
	settings.start_run()
	sector = 0
	hulls = 3
	score = 0
	run_seed = randi()
	begin_level()

func continue_run() -> void:
	if not bool(settings.save_data["has_run"]):
		start_run()
		return
	sector = clampi(int(settings.save_data["sector"]), 0, TOTAL_SECTORS - 1)
	hulls = clampi(int(settings.save_data["hulls"]), 1, 3)
	score = int(settings.save_data["score"])
	run_seed = randi()
	begin_level()

func abandon_run() -> void:
	settings.commit_score(score)
	settings.clear_run()
	goto_title()

func to_title() -> void:
	goto_title()

func begin_level() -> void:
	level = SSLevels.generate(sector, int(settings.data["difficulty"]), run_seed + sector)
	# Reject unsolvable layouts with the heuristic, retry with a new seed.
	var attempts := 0
	while attempts < 6:
		var best := SSLevels.solvability(level, 420)
		if best >= int(level["need"]):
			break
		level = SSLevels.generate(sector, int(settings.data["difficulty"]), run_seed + sector * 31 + attempts * 977 + 13)
		attempts += 1

	wells = []
	for w in level["wells"]:
		wells.append(w)
	salvage = level["salvage"]
	taken = 0
	combo = 0
	combo_timer = 0.0
	level_score = 0
	fuel_max = float(level["fuel"])
	probe = {
		"pos": Vector2(level["start"]),
		"vel": Vector2(level["start_vel"]),
		"angle": Vector2(level["start_vel"]).angle(),
		"thrust": 0.0,
		"fuel": fuel_max
	}
	trail.clear()
	trail.append(Vector2(probe["pos"]))
	prediction.clear()
	level["gate"]["open"] = false
	camera_pos = Vector2(probe["pos"])
	render.setup(level, bool(settings.data["colorblind"]))
	state = STATE_PLAY
	hud.show_hud()
	audio.start_engine()

func restart_level() -> void:
	begin_level()

func toggle_pause() -> void:
	if state == STATE_PLAY:
		state = STATE_PAUSED
		hud.show_pause(true)
		audio.set_engine_level(0.0)
	audio.ui_click()
	elif state == STATE_PAUSED:
		state = STATE_PLAY
		hud.show_pause(false)
		audio.start_engine()

func _unhandled_input(event: InputEvent) -> void:
	if not (event is InputEventKey or event is InputEventMouseButton):
		return
	var pressed := bool(event.pressed) and not bool(event.echo)
	if event is InputEventKey and pressed and not event.echo:
		var code := int((event as InputEventKey). keycode) if false else int(event.keycode)
		match code:
			KEY_ESCAPE, KEY_P:
				if state == STATE_PLAY or state == STATE_PAUSED:
					toggle_pause()
					get_viewport().set_input_as_handled()
				return
			KEY_R:
				if state == STATE_PLAY or state == STATE_PAUSED:
					if state == STATE_PAUSED:
						hud.show_pause(false)
					restart_level()
					get_viewport().set_input_as_handled()
				return
			KEY_M:
				var cur := float(settings.data["sfx_volume"])
				settings.set_value("sfx_volume", 0.0 if cur > 0.0 else 0.85)
				apply_settings()
				return
			KEY_TAB:
				if state == STATE_PLAY:
					settings.set_value("show_prediction", not bool(settings.data["show_prediction"]))
					apply_settings()
					get_viewport().set_input_as_handled()
				return

func _physics_process(delta: float) -> void:
	if state != STATE_PLAY:
		return
	if _hit_stop > 0.0:
		_hit_stop -= delta
		return
	var dt := minf(delta, 1.0 / 30.0)

	# Move orbiting wells.
	for w in wells:
		w["orbit_a"] = float(w["orbit_a"]) + float(w["orbit_speed"]) * dt
		w["pos"] = Vector2(w["origin"]) + Vector2(cos(float(w["orbit_a"])), sin(float(w["orbit_a"]))) * float(w["orbit_r"])

	# Input -> rotation and thrust.
	var rot := 0.0
	if Input.is_key_pressed(KEY_A) or Input.is_key_pressed(KEY_LEFT):
		rot -= 1.0
	if Input.is_key_pressed(KEY_D) or Input.is_key_pressed(KEY_RIGHT):
		rot += 1.0
	probe["angle"] = float(probe["angle"]) + rot * 2.4 * dt

	var thrust := 0.0
	var dir := Vector2.RIGHT.rotated(float(probe["angle"]))
	var thrust_key := Input.is_key_pressed(KEY_W) or Input.is_key_pressed(KEY_UP) or Input.is_key_pressed(KEY_SPACE)
	var brake_key := Input.is_key_pressed(KEY_S) or Input.is_key_pressed(KEY_DOWN)
	if float(probe["fuel"]) > 0.0:
		if thrust_key:
			thrust = 1.0
			probe["fuel"] = maxf(0.0, float(probe["fuel"]) - 22.0 * dt)
		elif brake_key:
			thrust = -0.75
			probe["fuel"] = maxf(0.0, float(probe["fuel"]) - 26.0 * dt)
	probe["thrust"] = thrust
	audio.set_engine_level(0.18 if thrust != 0.0 else 0.05)

	# Wind applies as a constant acceleration.
	var wind: Vector2 = level.get("wind", Vector2.ZERO)
	var wind_wells: Array = wells
	var state_copy := {"pos": Vector2(probe["pos"]), "vel": Vector2(probe["vel"])}
	if wind.length_squared() > 0.0:
		var fake := {"pos": Vector2(probe["pos"]) - wind * 6.0, "mass": 1.0, "radius": 1.0, "soft": 900.0, "hole": false, "dead": false}
		# Simpler: add wind directly to acceleration by nudging velocity.
		state_copy["vel"] = Vector2(state_copy["vel"]) + wind * dt * 0.35

	var res := SSPhysics.step(state_copy, wind_wells, dir, thrust, dt, float(level["bounds"]))
	probe["pos"] = Vector2(res["pos"])
	probe["vel"] = Vector2(res["vel"])

	# Trail.
	if trail.is_empty() or Vector2(trail[trail.size() - 1]).distance_squared_to(Vector2(probe["pos"])) > 25.0:
		trail.append(Vector2(probe["pos"]))
		if trail.size() > 90:
		trail.remove_at(0)

	# Combo decay.
	if combo_timer > 0.0:
		combo_timer -= dt
		if combo_timer <= 0.0:
			combo = 0

	# Salvage capture.
	for s in salvage:
		if bool(s["taken"]):
			continue
		if Vector2(s["pos"]).distance_squared_to(Vector2(probe["pos"])) < 34.0 * 34.0:
			s["taken"] = true
			taken += 1
			combo = mini(combo + 1, MAX_COMBO)
			combo_timer = combo_window
			var gain := int(s["value"]) * maxi(combo, 1)
			level_score += gain
			score += gain
			audio.pickup_blip(combo)
			render.add_flash(Color(0.6, 0.95, 1.0), 0.25)
			if bool(settings.data["shake"]):
				render.add_shake(5.0)
			_hit_stop = 0.045
			if taken >= int(level["need"]):
				level["gate"]["open"] = true

	# Gate.
	var gp: Vector2 = level["gate"]["pos"]
	if bool(level["gate"]["open"]) and Vector2(gp).distance_squared_to(Vector2(probe["pos"])) < float(level["gate"]["radius"]) * float(level["gate"]["radius"]):
		level_cleared()
		return

	# Fail states.
	if bool(res["crash"]):
		crash(String(res["crash_kind"]))
		return
	if bool(res["out_of_bounds"]):
		crash("drift")
		return

	# Prediction assist (throttled).
	_pred_timer -= dt
	if bool(settings.data["show_prediction"]) and _pred_timer <= 0.0:
		_pred_timer = 0.12
		prediction = SSPhysics.predict({"pos": Vector2(probe["pos"]), "vel": Vector2(probe["vel"])}, wells, 150, 1.0 / 60.0, float(level["bounds"]))

	# Camera.
	var target := Vector2(probe["pos"]) + Vector2(probe["vel"]) * 0.28
	camera_pos = camera_pos.lerp(target, 1.0 - pow(0.0016, dt))
	var shake_off := Vector2.ZERO
	if render.shake > 0.0 and bool(settings.data["shake"]):
		shake_off = Vector2(randf_range(-1, 1), randf_range(-1, 1)) * render.shake
	camera_offset = camera_pos + shake_off
	render.position = -camera_offset
	hud.update(level, score, hulls, float(probe["fuel"]), fuel_max, taken, int(level["need"]), combo,
		Vector2(probe["vel"]).length(), "IN FLIGHT")

func level_cleared() -> void:
	state = STATE_CLEAR
	audio.stop_engine()
	audio.gate_chord()
	var fuel_bonus := int(float(probe["fuel"]) * 10.0)
	level_score += 500 + fuel_bonus
	score += 500 + fuel_bonus
	clear_stars = 1
	var threshold := 900 + int(level["need"]) * 260
	if level_score >= threshold:
		clear_stars = 2
	if level_score >= threshold + 700 and taken >= salvage.size():
		clear_stars = 3
	settings.save_data["sector"] = mini(sector + 1, TOTAL_SECTORS - 1)
	settings.save_data["score"] = score
	settings.save_data["hulls"] = hulls
	settings.save_all()
	if sector + 1 >= TOTAL_SECTORS:
		settings.commit_score(score)
		settings.clear_run()
		state = STATE_WIN
		hud.show_end(true, "SYSTEM SALVAGED",
			"All five sectors cleared.\nFinal score: %d\nHigh score: %d" % [score, maxi(score, settings.high_score)], false)
	else:
		hud.show_end(true, "SECTOR %d CLEARED" % (sector + 1),
			"%s\nSalvage %d/%d   Chain bonus banked\nFuel bonus +%d\nLevel score %d   %d stars"
			% [String(level["name"]), taken, salvage.size(), fuel_bonus, level_score, clear_stars], true)

func advance_after_clear() -> void:
	if state == STATE_WIN:
		goto_title()
		return
	sector = mini(sector + 1, TOTAL_SECTORS - 1)
	begin_level()

func crash(kind: String) -> void:
	hulls -= 1
	combo = 0
	combo_timer = 0.0
	audio.crash_sound()
	audio.stop_engine()
	render.add_flash(Color(1.0, 0.45, 0.3), 0.7)
	if bool(settings.data["shake"]):
		render.add_shake(22.0)
	settings.save_data["hulls"] = hulls
	settings.save_data["score"] = score
	settings.save_all()
	if hulls <= 0:
		state = STATE_OVER
		settings.commit_score(score)
		settings.clear_run()
		hud.show_end(false, "PROBE LOST",
			"Hull integrity exhausted in %s.\nRun score: %d\nHigh score: %d"
			% [String(level.get("name", "")), score, settings.high_score], false)
	else:
		# Instant retry of the same sector.
		begin_level()
