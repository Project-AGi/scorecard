extends RefCounted

# Procedural pixel-art textures for Ashen Hollow.
# Everything is drawn in code (no external assets).

const TILE := 32

static func _img(w: int, h: int) -> Image:
	return Image.create(w, h, false, Image.FORMAT_RGBA8)

static func _px(img: Image, x: int, y: int, c: Color) -> void:
	if x >= 0 and y >= 0 and x < img.get_width() and y < img.get_height():
		img.set_pixel(x, y, c)

static func _rect(img: Image, x: int, y: int, w: int, h: int, c: Color) -> void:
	for dy in range(h):
		for dx in range(w):
			_px(img, x + dx, y + dy, c)

static func _noise_fill(img: Image, base: Color, variance: float, seed: int) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed
	for y in range(img.get_height()):
		for x in range(img.get_width()):
			var v := (rng.randf() - 0.5) * variance
			_px(img, x, y, Color(base.r + v, base.g + v, base.b + v, base.a))

static func _texture(img: Image) -> Texture2D:
	var t := ImageTexture.create_from_image(img)
	t.set_filter_nearest()
	t.set_mipmap_filter(Texture2D.MIPMAP_FILTER_NEAREST)
	return t

static func floor_tile(seed: int) -> Texture2D:
	var img := _img(TILE, TILE)
	_noise_fill(img, Color(0.13, 0.11, 0.16), 0.05, seed)
	# faint grout lines
	_rect(img, 0, 0, TILE, 1, Color(0.07, 0.06, 0.09))
	_rect(img, 0, 0, 1, TILE, Color(0.07, 0.06, 0.09))
	# speckles
	var rng := RandomNumberGenerator.new()
	rng.seed = seed + 7
	for i in range(6):
		_px(img, rng.randi_range(2, TILE - 3), rng.randi_range(2, TILE - 3), Color(0.22, 0.19, 0.26))
	return _texture(img)

static func wall_tile(seed: int) -> Texture2D:
	var img := _img(TILE, TILE)
	_noise_fill(img, Color(0.24, 0.20, 0.28), 0.06, seed)
	_rect(img, 0, 0, TILE, 3, Color(0.34, 0.29, 0.40))
	_rect(img, 0, 0, 3, TILE, Color(0.30, 0.25, 0.35))
	_rect(img, 0, TILE - 3, TILE, 3, Color(0.10, 0.08, 0.12))
	_rect(img, TILE - 3, 0, 3, TILE, Color(0.10, 0.08, 0.12))
	return _texture(img)

static func void_tile() -> Texture2D:
	var img := _img(TILE, TILE)
	_noise_fill(img, Color(0.045, 0.04, 0.06), 0.02, 99)
	return _texture(img)

static func player_sprite() -> Texture2D:
	# ember-bearer: hooded figure with glowing ember
	var s := 32
	var img := _img(s, s)
	# hood
	_rect(img, 8, 2, 16, 10, Color(0.32, 0.20, 0.24))
	_rect(img, 10, 4, 12, 6, Color(0.20, 0.12, 0.16))
	# face shadow
	_rect(img, 11, 6, 10, 6, Color(0.08, 0.06, 0.09))
	# ember eyes
	_px(img, 13, 8, Color(1.0, 0.72, 0.25))
	_px(img, 18, 8, Color(1.0, 0.72, 0.25))
	# body robe
	_rect(img, 7, 12, 18, 14, Color(0.38, 0.22, 0.26))
	_rect(img, 7, 12, 18, 2, Color(0.46, 0.28, 0.31))
	# belt
	_rect(img, 7, 20, 18, 2, Color(0.16, 0.11, 0.14))
	# ember core
	_rect(img, 13, 15, 6, 5, Color(1.0, 0.55, 0.18))
	_px(img, 15, 16, Color(1.0, 0.9, 0.55))
	# feet
	_rect(img, 9, 26, 5, 3, Color(0.14, 0.10, 0.12))
	_rect(img, 18, 26, 5, 3, Color(0.14, 0.10, 0.12))
	return _texture(img)

static func enemy_crawler() -> Texture2D:
	var s := 28
	var img := _img(s, s)
	_rect(img, 6, 8, 16, 12, Color(0.45, 0.18, 0.22))
	_rect(img, 9, 4, 10, 6, Color(0.55, 0.22, 0.26))
	_px(img, 10, 10, Color(1.0, 0.75, 0.3))
	_px(img, 17, 10, Color(1.0, 0.75, 0.3))
	_rect(img, 4, 12, 4, 3, Color(0.36, 0.14, 0.18))
	_rect(img, 20, 12, 4, 3, Color(0.36, 0.14, 0.18))
	_rect(img, 8, 20, 3, 4, Color(0.30, 0.12, 0.15))
	_rect(img, 17, 20, 3, 4, Color(0.30, 0.12, 0.15))
	return _texture(img)

static func enemy_spitter() -> Texture2D:
	var s := 28
	var img := _img(s, s)
	_rect(img, 8, 6, 12, 14, Color(0.22, 0.38, 0.30))
	_rect(img, 10, 2, 8, 6, Color(0.30, 0.48, 0.36))
	_px(img, 11, 9, Color(0.6, 1.0, 0.7))
	_px(img, 16, 9, Color(0.6, 1.0, 0.7))
	_rect(img, 6, 18, 4, 6, Color(0.16, 0.28, 0.22))
	_rect(img, 18, 18, 4, 6, Color(0.16, 0.28, 0.22))
	return _texture(img)

static func enemy_brute() -> Texture2D:
	var s := 36
	var img := _img(s, s)
	_rect(img, 6, 8, 24, 20, Color(0.34, 0.26, 0.38))
	_rect(img, 10, 2, 16, 8, Color(0.44, 0.32, 0.48))
	_px(img, 12, 11, Color(1.0, 0.5, 0.3))
	_px(img, 22, 11, Color(1.0, 0.5, 0.3))
	_rect(img, 2, 12, 6, 10, Color(0.26, 0.20, 0.30))
	_rect(img, 28, 12, 6, 10, Color(0.26, 0.20, 0.30))
	_rect(img, 8, 28, 6, 6, Color(0.22, 0.17, 0.26))
	_rect(img, 22, 28, 6, 6, Color(0.22, 0.17, 0.26))
	return _texture(img)

static func shard_sprite() -> Texture2D:
	var s := 20
	var img := _img(s, s)
	_rect(img, 7, 2, 6, 4, Color(1.0, 0.85, 0.4))
	_rect(img, 5, 6, 10, 6, Color(1.0, 0.62, 0.2))
	_rect(img, 8, 12, 4, 4, Color(0.9, 0.4, 0.12))
	_px(img, 9, 7, Color(1.0, 0.95, 0.7))
	return _texture(img)

static func potion_sprite() -> Texture2D:
	var s := 20
	var img := _img(s, s)
	_rect(img, 8, 1, 4, 4, Color(0.55, 0.45, 0.4))
	_rect(img, 6, 5, 8, 12, Color(0.75, 0.2, 0.28))
	_rect(img, 7, 6, 6, 3, Color(0.95, 0.45, 0.5))
	_px(img, 9, 10, Color(1.0, 0.8, 0.8))
	return _texture(img)

static func weapon_sprite() -> Texture2D:
	var s := 24
	var img := _img(s, s)
	_rect(img, 10, 2, 4, 14, Color(0.75, 0.78, 0.85))
	_rect(img, 8, 14, 8, 3, Color(0.45, 0.35, 0.25))
	_rect(img, 11, 17, 2, 5, Color(0.3, 0.22, 0.15))
	_px(img, 12, 4, Color(1.0, 0.9, 0.6))
	return _texture(img)

static func boss_sprite() -> Texture2D:
	var s := 48
	var img := _img(s, s)
	_rect(img, 10, 12, 28, 26, Color(0.42, 0.16, 0.30))
	_rect(img, 14, 4, 20, 12, Color(0.55, 0.22, 0.38))
	_rect(img, 8, 18, 6, 14, Color(0.32, 0.12, 0.24))
	_rect(img, 34, 18, 6, 14, Color(0.32, 0.12, 0.24))
	_px(img, 18, 16, Color(1.0, 0.6, 0.25))
	_px(img, 29, 16, Color(1.0, 0.6, 0.25))
	_rect(img, 20, 30, 8, 6, Color(1.0, 0.5, 0.15))
	return _texture(img)

static func ember_icon() -> Texture2D:
	var s := 24
	var img := _img(s, s)
	_rect(img, 8, 4, 8, 6, Color(1.0, 0.85, 0.3))
	_rect(img, 6, 10, 12, 8, Color(1.0, 0.5, 0.15))
	_rect(img, 9, 18, 6, 4, Color(0.85, 0.3, 0.1))
	_px(img, 11, 9, Color(1.0, 0.95, 0.6))
	return _texture(img)

static func shard_icon() -> Texture2D:
	return shard_sprite()

static func sword_icon() -> Texture2D:
	return weapon_sprite()

static func all() -> Dictionary:
	return {
		"floor": floor_tile(11),
		"wall": wall_tile(23),
		"void": void_tile(),
		"player": player_sprite(),
		"crawler": enemy_crawler(),
		"spitter": enemy_spitter(),
		"brute": enemy_brute(),
		"boss": boss_sprite(),
		"shard": shard_sprite(),
		"potion": potion_sprite(),
		"weapon": weapon_sprite(),
		"ember": ember_icon(),
		"sword": weapon_sprite(),
	}
