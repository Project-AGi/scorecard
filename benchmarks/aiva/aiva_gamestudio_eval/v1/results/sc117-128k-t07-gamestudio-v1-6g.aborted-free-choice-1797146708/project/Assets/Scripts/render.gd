extends Node2D
class_name SSRender
## Draws the entire game: starfield, wells, salvage, gate, probe, trails, glow,
## prediction ghost line, screen shake and hit feedback. Pure primitives + shaders.

var game: Node
var shake := 0.0
var shake_seed := 0.0
var flash := 0.0
var flash_color := Color.WHITE
var _star_cache: Array = []
var _glow_tex: ImageTexture
var _shader: ShaderMaterial

const BG_SHADER := """
shader_type canvas_item;
uniform vec3 bg_color;
uniform vec3 accent;
uniform float time;
void fragment() {
	vec2 uv = UV * 2.0 - 1.0;
	float r = length(uv);
	vec3 col = bg_color;
	col += accent * 0.10 * smoothstep(1.4, 0.0, r);
	float band = sin((uv.y + uv.x * 0.35) * 3.0 + time * 0.15) * 0.5 + 0.5;
	col += accent * band * 0.045;
	col += accent * 0.05 * smoothstep(0.9, 0.2, abs(uv.y));
	float vign = smoothstep(1.75, 0.55, r);
	COL = vec4(col * vign, 1.0);
}
"""

func _ready() -> void:
	z_index = 0
	_glow_tex = SSUtil.make_glow_texture(96, Color.WHITE)
	var sh := Shader.new()
	sh.code = BG_SHADER
	_shader = ShaderMaterial.new()
	_shader.shader = sh
	_shader.set_shader_parameter("bg_color", Color("0a0612"))
	_shader.set_shader_parameter("accent", Color("ff7a3c"))

func setup(level: Dictionary, colorblind: bool) -> void:
	var pal: Dictionary = SSLevels.palette_for(int(level["sector"]), colorblind)
	level["palette"] = pal
	if _shader:
		_shader.set_shader_parameter("bg_color", pal["bg"])
		_shader.set_shader_parameter("accent", pal["a"])
	_star_cache.clear()
	var rng := RandomNumberGenerator.new()
	rng.seed = 1234 + int(level["sector"])
	for i in 220:
		_star_cache.append({
			"p": Vector2(rng.randf_range(-1.0, 1.0), rng.randf_range(-1.0, 1.0)),
			"s": rng.randf_range(0.6, 2.2),
			"t": rng.randf()
		})
	queue_redraw()

func add_shake(amount: float) -> void:
	shake = minf(shake + amount, 26.0)

func add_flash(color: Color, amount: float) -> void:
	flash = minf(flash + amount, 1.0)
	flash_color = color

func _process(delta: float) -> void:
	shake = maxf(0.0, shake - delta * 42.0)
	flash = maxf(0.0, flash - delta * 2.6)
	if _shader:
		_shader.set_shader_parameter("time", float(Time.get_ticks_msec()) / 1000.0)
	queue_redraw()

func _draw() -> void:
	if game == null:
		return
	var level: Dictionary = game.level
	if level.is_empty():
		return
	var pal: Dictionary = level["palette"]
	var size := float(level["bounds"]) * 2.0
	var rect := Rect2(Vector2(-level["bounds"], -level["bounds"]), Vector2(size, size))
	draw_rect(rect, pal["bg"], true)
	if _shader:
		draw_rect(rect, _shader, false)

	var t := float(Time.get_ticks_msec()) / 1000.0
	var reduced: bool = game.settings.data["reduced_motion"]

	# Starfield (parallax with camera).
	var cam_off := -game.camera_offset * 0.25
	for s in _star_cache:
		var p: Vector2 = Vector2(s["p"]) * float(level["bounds"]) + cam_off
		var tw := 0.55 + 0.45 * sin(t * 1.4 + float(s["t"]) * 8.0)
		draw_circle(p, float(s["s"]), Color(1, 1, 1, 0.35 * tw))

	# Survey boundary.
	for i in 4:
		var b := float(level["bounds"])
		var a := Vector2(-b, -b) + Vector2(i % 2, int(i / 2)) * Vector2(b * 2.0, b * 2.0)
		draw_arc(Rect2(a - Vector2(60, 60), Vector2(120, 120)), 0.0, PI * 0.5, pal["c"], 2.0, 24)

	# Solar wind streaks.
	if float(level["wind_strength"]) > 0.0:
		var w: Vector2 = level["wind"]
		for i in 40:
			var ph := float(i) / 40.0
			var base := Vector2(
				fmod(ph * size + t * w.x * 6.0, size) - float(level["bounds"]),
				fmod(ph * size * 1.7 + t * w.y * 6.0, size) - float(level["bounds"])
			)
			draw_line(base, base + w * 1.6, Color(pal["c"].r, pal["c"].g, pal["c"].b, 0.10), 1.5)

	# Gravity wells.
	for w in game.wells:
		var wp: Vector2 = w["pos"]
		var rad := float(w["radius"])
		if bool(w["hole"]):
			draw_circle(wp, rad * 2.4, Color(0.02, 0.0, 0.05, 0.5))
			draw_circle(wp, rad * 1.5, Color(pal["a"].r, pal["a"].g, pal["a"].b, 0.22))
			draw_circle(wp, rad, Color(0.01, 0.0, 0.02, 1.0))
			draw_arc(Rect2(wp - Vector2(rad * 1.18, rad * 1.18), Vector2(rad * 2.36, rad * 2.36)),
					t * float(w["spin"]), t * float(w["spin"]) + PI * 1.4, pal["b"], 2.5, 30)
		else:
			draw_circle(wp, rad * 1.9, Color(pal["a"].r, pal["a"].g, pal["a"].b, 0.10))
			draw_circle(wp, rad * 1.25, Color(pal["b"].r, pal["b"].g, pal["b"].b, 0.16))
			draw_circle(wp, rad, Color(pal["a"].r * 0.85, pal["a"].g * 0.85, pal["a"].b * 0.85, 1.0))
			draw_circle(wp + Vector2(-rad * 0.3, -rad * 0.3), rad * 0.42, Color(pal["b"].r, pal["b"].g, pal["b"].b, 0.35))
			draw_arc(Rect2(wp - Vector2(rad + 12.0, rad + 12.0), Vector2((rad + 12.0) * 2.0, (rad + 12.0) * 2.0)),
					0.0, TAU, Color(pal["c"].r, pal["c"].g, pal["c"].b, 0.18), 1.5, 34)

	# Salvage.
	for s in game.salvage:
		if bool(s["taken"]):
			continue
		var sp: Vector2 = s["pos"]
		var pulse := 1.0 + (0.0 if reduced else 0.18 * sin(t * 3.0 + float(s["phase"])))
		var r := 11.0 * pulse
		draw_circle(sp, r * 2.6, Color(pal["c"].r, pal["c"].g, pal["c"].b, 0.12))
		var pts := PackedVector2Array()
		for k in 6:
			var a := TAU * float(k) / 6.0 + t * 0.6
			pts.append(sp + Vector2(cos(a), sin(a)) * r)
		draw_polygon(pts, Color(pal["c"].r, pal["c"].g, pal["c"].b, 0.9))
		draw_polygon(pts, Color(1, 1, 1, 0.5), true)

	# Gate.
	var gp: Vector2 = game.level["gate"]["pos"]
	var gr := float(game.level["gate"]["radius"])
	var open: bool = bool(game.level["gate"]["open"])
	var gcol: Color = pal["c"] if open else Color(pal["a"].r * 0.6, pal["a"].g * 0.6, pal["a"].b * 0.6, 0.75)
	draw_circle(gp, gr * 2.2, Color(gcol.r, gcol.g, gcol.b, 0.10))
	for k in 3:
		var off := (t * 0.6 + float(k) / 3.0) * (TAU)
		var rr := gr * (0.55 + 0.45 * float(k) / 3.0)
		draw_arc(Rect2(gp - Vector2(rr, rr), Vector2(rr * 2.0, rr * 2.0)), off, off + PI * 1.2, gcol, 3.0, 30)
	draw_arc(Rect2(gp - Vector2(gr, gr), Vector2(gr * 2.0, gr * 2.0)), 0.0, TAU, gcol, 2.0, 40)

	# Prediction ghost line.
	if game.settings.data["show_prediction"] and game.state == game.STATE_PLAY and not game.prediction.is_empty():
		var pts: PackedVector2Array = PackedVector2Array()
		for p in game.prediction:
			pts.append(Vector2(p))
		if pts.size() > 1:
			for i in pts.size() - 1:
				var a := 0.42 * (1.0 - float(i) / float(pts.size()))
				draw_line(pts[i], pts[i + 1], Color(1, 1, 1, a), 2.0)

	# Probe trail.
	var trail: Array = game.trail
	if trail.size() > 1:
		for i in trail.size() - 1:
			var a := 0.55 * (float(i) / float(trail.size()))
			draw_line(Vector2(trail[i]), Vector2(trail[i + 1]), Color(pal["b"].r, pal["b"].g, pal["b"].b, a), 2.5)

	# Probe.
	var pp: Vector2 = game.probe["pos"]
	var ang := float(game.probe["angle"])
	var body := PackedVector2Array([
		Vector2(16, 0), Vector2(-10, 9), Vector2(-5, 0), Vector2(-10, -9)
	])
	var rot := Transform2D(ang, Vector2.ZERO)
	var world_body := PackedVector2Array()
	for v in body:
		world_body.append(pp + rot * v)
	draw_circle(pp, 22.0, Color(pal["b"].r, pal["b"].g, pal["b"].b, 0.14))
	draw_polygon(world_body, Color(0.95, 0.97, 1.0, 1.0))
	draw_polygon(world_body, Color(pal["a"].r, pal["a"].g, pal["a"].b, 0.85), true)
	draw_circle(pp + rot * Vector2(7, 0), 4.0, pal["c"])

	# Thruster flame.
	if float(game.probe["thrust"]) > 0.0 and game.probe["fuel"] > 0.0:
		var f := float(game.probe["thrust"])
		var tip := pp + rot * Vector2(-10.0, 0.0)
		var end := tip + rot.rotated(PI) * Vector2(0.0, 0.0) + rot * Vector2(-26.0 * f, 0.0)
		var flame := PackedVector2Array([tip + rot * Vector2(0, 5), end, tip + rot * Vector2(0, -5)])
		draw_polygon(flame, Color(pal["b"].r, pal["b"].g, pal["b"].b, 0.85))
		var flame2 := PackedVector2Array([tip + rot * Vector2(0, 3), tip + rot * Vector2(-14.0 * f, 0), tip + rot * Vector2(0, -3)])
		draw_polygon(flame2, Color(1, 1, 1, 0.9))

	# Combo popup ring.
	if game.combo_timer > 0.0 and game.combo > 1:
		var rr := 30.0 + (1.0 - game.combo_timer / game.combo_window) * 40.0
		var a := clampf(game.combo_timer / game.combo_window, 0.0, 1.0) * 0.5
		draw_arc(Rect2(pp - Vector2(rr, rr), Vector2(rr * 2.0, rr * 2.0)), 0.0, TAU,
			Color(pal["c"].r, pal["c"].g, pal["c"].b, a), 3.0, 28)

	if flash > 0.0:
		draw_rect(Rect2(game.camera_pos - Vector2(2000, 2000), Vector2(4000, 4000)),
			Color(flash_color.r, flash_color.g, flash_color.b, flash * 0.35), true)
