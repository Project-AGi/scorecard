extends RefCounted

# Procedural dungeon generation for Ashen Hollow.
# Rooms + corridors on a tile grid. Returns a Dictionary with the grid,
# rooms, spawn point, exit point, and enemy spawn list.

static func generate(depth: int, seed: int) -> Dictionary:
	var w := 44 + depth * 4
	var h := 32 + depth * 3
	var grid := []
	for y in range(h):
		var row := []
		for x in range(w):
			row.append(0)
		grid.append(row)
	var rng := RandomNumberGenerator.new()
	rng.seed = seed
	var rooms := []
	var attempts := 0
	var target := 9 + depth * 2
	while rooms.size() < target and attempts < 300:
		attempts += 1
		var rw := rng.randi_range(4, 8)
		var rh := rng.randi_range(4, 7)
		var rx := rng.randi_range(1, w - rw - 2)
		var ry := rng.randi_range(1, h - rh - 2)
		var rect := Rect2i(rx, ry, rw, rh)
		var ok := true
		for r in rooms:
			var rr := Rect2i(r.x, r.y, r.w, r.h).grow(1)
			if rect.intersects(rr):
				ok = false
				break
		if not ok:
			continue
		rooms.append({"x": rx, "y": ry, "w": rw, "h": rh})
		for y in range(ry, ry + rh):
			for x in range(rx, rx + rw):
				grid[y][x] = 1
	# corridors between consecutive rooms
	for i in range(1, rooms.size()):
		var a := rooms[i - 1]
		var b := rooms[i]
		var ax := a.x + a.w / 2
		var ay := a.y + a.h / 2
		var bx := b.x + b.w / 2
		var by := b.y + b.h / 2
		var x := ax
		var y := ay
		var horizontal_first := rng.randf() < 0.5
		if horizontal_first:
			while x != bx:
				x += 1 if bx > x else -1
				grid[y][x] = 1
			while y != by:
				y += 1 if by > y else -1
				grid[y][x] = 1
		else:
			while y != by:
				y += 1 if by > y else -1
				grid[y][x] = 1
			while x != bx:
				x += 1 if bx > x else -1
				grid[y][x] = 1
	# walls around floor
	for y in range(h):
		for x in range(w):
			if grid[y][x] == 1:
				for dy in range(-1, 2):
					for dx in range(-1, 2):
						var nx := x + dx
						var ny := y + dy
						if nx >= 0 and ny >= 0 and nx < w and ny < h and grid[ny][nx] == 0:
							grid[ny][nx] = 2
	# spawn in first room, exit in last room
	var spawn := {"x": rooms[0].x + rooms[0].w / 2, "y": rooms[0].y + rooms[0].h / 2}
	var exit_room := rooms[rooms.size() - 1]
	var exit_pos := {"x": exit_room.x + exit_room.w / 2, "y": exit_room.y + exit_room.h / 2}
	# enemy spawns: random floor tiles not in spawn room
	var enemy_spawns := []
	var enemy_count := 6 + depth * 3
	var tries := 0
	while enemy_spawns.size() < enemy_count and tries < 400:
		tries += 1
		var rx := rng.randi_range(1, w - 2)
		var ry := rng.randi_range(1, h - 2)
		if grid[ry][rx] != 1:
			continue
		var in_spawn := rx >= rooms[0].x - 1 and rx < rooms[0].x + rooms[0].w + 1 and ry >= rooms[0].y - 1 and ry < rooms[0].y + rooms[0].h + 1
		if in_spawn:
			continue
		var too_close := false
		for s in enemy_spawns:
			if abs(s.x - rx) + abs(s.y - ry) < 3:
				too_close = true
				break
		if too_close:
			continue
		var roll := rng.randf()
		var type := "crawler"
		if depth >= 2 and roll < 0.3:
			type = "spitter"
		if depth >= 3 and roll > 0.82:
			type = "brute"
		enemy_spawns.append({"x": rx, "y": ry, "type": type})
	return {
		"grid": grid,
		"w": w,
		"h": h,
		"rooms": rooms,
		"spawn": spawn,
		"exit": exit_pos,
		"enemies": enemy_spawns,
		"seed": seed,
		"depth": depth,
	}
