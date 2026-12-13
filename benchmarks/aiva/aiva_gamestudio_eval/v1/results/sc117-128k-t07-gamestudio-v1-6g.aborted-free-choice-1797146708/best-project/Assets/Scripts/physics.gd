extends RefCounted
class_name SSPhysics
## N-body gravity, semi-implicit Euler integration, collisions and orbit prediction.

const G := 26000.0
const THRUST_ACCEL := 210.0
const SUBSTEPS := 4

static func accel_at(pos: Vector2, wells: Array) -> Vector2:
	var acc := Vector2.ZERO
	for w in wells:
		if w.get("dead", false):
			continue
		var d: Vector2 = Vector2(w["pos"]) - pos
		var dist2 := d.length_squared() + float(w.get("soft", 400.0))
		var inv := 1.0 / sqrt(dist2)
		var m := float(w["mass"]) * inv * inv * inv
		acc += d * (G * m)
	return acc

## Advances one frame. Returns an event dict:
## { "crash": bool, "crash_kind": String, "out_of_bounds": bool, "pos": Vector2 }
static func step(state: Dictionary, wells: Array, thrust_dir: Vector2, thrust: float, dt: float, bounds: float) -> Dictionary:
	var pos: Vector2 = state["pos"]
	var vel: Vector2 = state["vel"]
	var h := dt / float(SUBSTEPS)
	var out := {"crash": false, "crash_kind": "", "out_of_bounds": false, "pos": pos, "vel": vel}
	for i in SUBSTEPS:
		var acc := accel_at(pos, wells)
		if thrust != 0.0:
			acc += thrust_dir * THRUST_ACCEL * thrust
		vel = vel + acc * h
		pos = pos + vel * h
		for w in wells:
			if w.get("dead", false):
				continue
			var wpos: Vector2 = Vector2(w["pos"])
			var rad := float(w["radius"])
			var d := pos - wpos
			var dist := d.length()
			if dist <= rad:
				out["crash"] = true
				out["crash_kind"] = "hole" if bool(w.get("hole", false)) else "impact"
				pos = wpos + d.normalized() * (rad + 0.5)
				vel = vel * 0.2
				break
		if out["crash"]:
			break
		if pos.length() > bounds:
			out["out_of_bounds"] = true
			break
	state["pos"] = pos
	state["vel"] = vel
	out["pos"] = pos
	out["vel"] = vel
	return out

## Predicts a path by copying the state and integrating forward with no thrust.
static func predict(state: Dictionary, wells: Array, steps: int, dt: float, bounds: float) -> Array:
	var sim := {"pos": Vector2(state["pos"]), "vel": Vector2(state["vel"])}
	var pts: Array = [Vector2(sim["pos"])]
	for i in steps:
		var res := step(sim, wells, Vector2.ZERO, 0.0, dt, bounds)
		points_append(pts, Vector2(res["pos"]))
		if res["crash"] or res["out_of_bounds"]:
			break
	return pts

static func points_append(arr: Array, p: Vector2) -> void:
	if arr.is_empty() or (Vector2(arr[arr.size() - 1]) - p).length_squared() > 4.0:
		arr.append(p)
