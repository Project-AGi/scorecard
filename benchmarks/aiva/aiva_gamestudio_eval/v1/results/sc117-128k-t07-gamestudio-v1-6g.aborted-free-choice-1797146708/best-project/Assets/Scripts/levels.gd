extends RefCounted
class_name SSLevels
## Seeded level generation with a solvability heuristic and biome palettes.

const SECTOR_NAMES := [
	"EMBER REACH", "CINDER BELT", "HOLLOW TIDE",
	"UMBRAL DEEP", "LAST LIGHT"
]

static func palette_for(sector: int, colorblind: bool) -> Dictionary:
	var base := [
		{"bg": Color("0a0612"), "a": Color("ff7a3c"), "b": Color("ffd27a"), "c": Color("7de3ff")},
		{"bg": Color("0d0a08"), "a": Color("e0563a"), "b": Color("f2b23c"), "c": Color("9ef0c8")},
		{"bg": Color("050a12"), "a": Color("3fa8d8"), "b": Color("bfe9ff"), "c": Color("ffd166")},
		{"bg": Color("08040f"), "a": Color("8a5cf0"), "b": Color("e0b3ff"), "c": Color("5ef2c0")},
		{"bg": Color("02030a"), "a": Color("f0f4ff"), "b": Color("9fb6ff"), "c": Color("ff9ad5")}
	]
	var p: Dictionary = base[clampi(sector, 0, base.size() - 1)]
	if colorblind:
		p["a"] = Color("ffb000")
		p["b"] = Color("fff3c4")
		p["c"] = Color("39d7ff")
	return p

static func difficulty_scale(difficulty: int) -> Dictionary:
	match difficulty:
		1:
			return {"wells": 2, "fuel": 130.0, "salvage": 3, "need": 2, "hazard": 0.0, "speed": 0.0}
		3:
			return {"wells": 5, "fuel": 80.0, "salvage": 6, "need": 5, "hazard": 1.0, "speed": 1.0}
	return {"wells": 3, "fuel": 105.0, "salvage": 4, "need": 3, "hazard": 0.5, "speed": 0.5}

## Builds a level dictionary. sector 0..4, difficulty 1..3, seed any int.
static func generate(sector: int, difficulty: int, seed: int) -> Dictionary:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed * 7919 + sector * 104729 + difficulty * 13
	var scale := difficulty_scale(difficulty)
	var well_count := int(scale["wells"]) + clampi(sector / 2, 0, 2)
	var bounds := 1400.0
	var level := {
		"sector": sector,
		"name": SECTOR_NAMES[clampi(sector, 0, SECTOR_NAMES.size() - 1)],
		"bounds": bounds,
		"wells": [],
		"salvage": [],
		"gate": {"pos": Vector2.ZERO, "radius": 58.0, "open": false},
		"start": Vector2.ZERO,
		"start_vel": Vector2.ZERO,
		"fuel": float(scale["fuel"]) + float(sector) * 6.0,
		"need": int(scale["need"]),
		"wind": Vector2.ZERO,
		"wind_strength": 0.0
	}

	# Start on the left, gate on the right-ish, always separated.
	level["start"] = Vector2(-bounds * 0.72, rng.randf_range(-0.25, 0.25) * bounds)
	level["start_vel"] = Vector2(rng.randf_range(40.0, 90.0), rng.randf_range(-30.0, 30.0))
	var gate_angle := rng.randf_range(-0.7, 0.7)
	level["gate"]["pos"] = Vector2(cos(gate_angle), sin(gate_angle)).rotated(0.0) * 0.0
	level["gate"]["pos"] = Vector2(bounds * 0.74, sin(gate_angle) * bounds * 0.55)

	# Wells: keep spacing, keep away from start and gate.
	var attempts := 0
	while level["wells"].size() < well_count and attempts < 400:
		attempts += 1
		var p := Vector2(rng.randf_range(-0.62, 0.62) * bounds, rng.randf_range(-0.62, 0.62) * bounds)
		if p.distance_to(level["start"]) < 260.0:
			continue
		if p.distance_to(Vector2(level["gate"]["pos"])) < 220.0:
			continue
		var ok := true
		for w in level["wells"]:
			if p.distance_to(Vector2(w["pos"])) < float(w["radius"]) + 170.0:
				ok = false
				break
		if not ok:
			continue
		var big := rng.randf() < 0.34
		var radius := rng.randf_range(46.0, 74.0) if big else rng.randf_range(26.0, 44.0)
		var is_hole := (sector >= 2 or rng.randf() < float(scale["hazard"])) and rng.randf() < 0.3
		var mass := (radius * radius) * (3.4 if big else 1.7) * (2.6 if is_hole else 1.0)
		var orbit := rng.randf_range(0.0, TAU_LOCAL)
		var orbit_r := rng.randf_range(60.0, 190.0) * float(scale["speed"])
		var orbit_speed := rng.randf_range(0.15, 0.55) * float(scale["speed"])
		level["wells"].append({
			"origin": p,
			"pos": p,
			"radius": radius,
			"mass": mass,
			"hole": is_hole,
			"orbit_r": orbit_r,
			"orbit_a": orbit,
			"orbit_speed": orbit_speed,
			"soft": 900.0,
			"dead": false,
			"spin": rng.randf_range(-1.2, 1.2)
		})

	# Solar wind in later sectors.
	if sector >= 3:
		level["wind_strength"] = rng.randf_range(9.0, 26.0)
		level["wind"] = Vector2(rng.randf_range(-1.0, 1.0), rng.randf_range(-1.0, 1.0)).normalized() * level["wind_strength"]

	# Salvage scattered in reachable rings around wells.
	var salvage_count := int(scale["salvage"]) + clampi(sector - 1, 0, 3)
	var tries := 0
	while level["salvage"].size() < salvage_count and tries < 500:
		tries += 1
		var anchor: Vector2
		if level["wells"].size() > 0 and rng.randf() < 0.75:
			var w: Dictionary = level["wells"][rng.randi() % level["wells"].size()]
			anchor = Vector2(w["pos"])
		else:
			anchor = Vector2(rng.randf_range(-0.6, 0.6) * bounds, rng.randf_range(-0.6, 0.6) * bounds)
		var ang := rng.randf() * TAU_LOCAL
		var dist := rng.randf_range(float(anchor.length()) * 0.0 + 90.0, 260.0)
		var p := anchor + Vector2(cos(ang), sin(ang)) * dist
		if p.length() > bounds * 0.86:
			continue
		var clash := false
		for w in level["wells"]:
			if p.distance_to(Vector2(w["pos"])) < float(w["radius"]) + 34.0:
				clash = true
				break
		if clash or p.distance_to(level["start"]) < 120.0:
			continue
		level["salvage"].append({"pos": p, "taken": false, "phase": rng.randf() * TAU_LOCAL, "value": 100})

	level["palette"] = palette_for(sector, false)
	return level

const TAU_LOCAL := 6.283185307179586

## Solvability heuristic: greedy forward simulation that steers toward the nearest
## untaken salvage, then the gate, using thrust only when fuel remains. Returns the
## best chain length achieved. Used by the generator to reject dead levels.
static func solvability(level: Dictionary, samples: int) -> int:
	var wells: Array = []
	for w in level["wells"]:
		var c: Dictionary = w.duplicate()
		wells.append(c)
	var state := {"pos": Vector2(level["start"]), "vel": Vector2(level["start_vel"])}
	var fuel := float(level["fuel"])
	var best := 0
	var dt := 1.0 / 60.0
	for i in samples:
		for w in wells:
			w["pos"] = Vector2(w["origin"]) + Vector2(cos(float(w["orbit_a"])), sin(float(w["orbit_a"]))) * float(w["orbit_r"])
			w["orbit_a"] = float(w["orbit_a"]) + float(w["orbit_speed"]) * dt
		var target := Vector2(level["gate"])
		var best_d := 1e9
		for s in level["salvage"]:
			if bool(s["taken"]):
				continue
			var d := Vector2(s["pos"]).distance_to(Vector2(state["pos"]))
			if d < best_d:
				best_d = d
				target = Vector2(s["pos"])
		var dir := (Vector2(target) - Vector2(state["pos"])).normalized()
		var vel_n := Vector2(state["vel"]).normalized()
		var align := vel_n.dot(dir)
		var thrust := 0.0
		if fuel > 0.0 and align < 0.86:
			thrust = 1.0
			fuel -= dt * 22.0
		var res := SSPhysics.step(state, wells, dir, thrust, dt, float(level["bounds"]))
		if bool(res["crash"]) or bool(res["out_of_bounds"]):
			break
		for s in level["salvage"]:
			if bool(s["taken"]):
				continue
			if Vector2(s["pos"]).distance_to(Vector2(state["pos"])) < 30.0:
				s["taken"] = true
				best += 1
	return best
