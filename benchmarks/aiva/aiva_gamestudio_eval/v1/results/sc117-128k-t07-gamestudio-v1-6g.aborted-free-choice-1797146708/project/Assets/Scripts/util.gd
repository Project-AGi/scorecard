extends RefCounted
class_name SSUtil
## Small deterministic helpers: RNG wrappers, palettes, easing, noise textures.

const TAU := 2.0 * PI

static func ease_out_cubic(t: float) -> float:
	var u := 1.0 - clampf(t, 0.0, 1.0)
	return 1.0 - u * u * u

static func ease_in_out(t: float) -> float:
	var x := clampf(t, 0.0, 1.0)
	return x * x * (3.0 - 2.0 * x)

static func lerp_angle(a: float, b: float, t: float) -> float:
	var d := fmod(b - a + PI, TAU)
	if d < 0.0:
		d += TAU
	return a + d - TAU * clampf(t, 0.0, 1.0)

static func hex(c: Color) -> String:
	return "%02X%02X%02X" % [int(c.r * 255.0), int(c.g * 255.0), int(c.b * 255.0)]

## Builds a small radial-gradient + noise texture used for planet bodies.
static func make_body_texture(size: int, base: Color, accent: Color, seed: int) -> ImageTexture:
	var img := Image.create(size, size, false, Image.FORMAT_RGBA8)
	var noise := FastNoiseLite.new()
	noise.seed = seed
	noise.frequency = 0.035
	noise.fractal_octaves = 4
	var center := float(size) * 0.5
	for y in size:
		for x in size:
			var dx := float(x) - center
			var dy := float(y) - center
			var d := sqrt(dx * dx + dy * dy) / center
			if d > 1.0:
				img.set_pixel(x, y, Color(0, 0, 0, 0))
				continue
			var n := noise.get_noise_2d(float(x), float(y)) * 0.5 + 0.5
			var limb := 1.0 - ease_in_out(clampf(d, 0.0, 1.0)) * 0.55
			var col := base.lerp(accent, clampf(n * 0.85, 0.0, 1.0))
			col = Color(col.r * limb, col.g * limb, col.b * limb, 1.0)
			img.set_pixel(x, y, col)
	var tex := ImageTexture.create_from_image(img)
	return tex

static func make_glow_texture(size: int, color: Color) -> ImageTexture:
	var img := Image.create(size, size, false, Image.FORMAT_RGBA8)
	var center := float(size) * 0.5
	for y in size:
		for x in size:
			var dx := (float(x) - center) / center
			var dy := (float(y) - center) / center
			var d := sqrt(dx * dx + dy * dy)
			var a := clampf(1.0 - d, 0.0, 1.0)
			a = a * a * a
			img.set_pixel(x, y, Color(color.r, color.g, color.b, a))
	return ImageTexture.create_from_image(img)
