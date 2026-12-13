extends Node
class_name SSAudio
## All audio is synthesized at runtime: an engine rumble stream plus one-shot blips,
## chords and an ambient drone mixed into AudioStreamPlayers.

var engine_player: AudioStreamPlayer
var drone_player: AudioStreamPlayer
var sfx_pool: Array = []

var _engine_gen: AudioStreamGenerator
var _engine_buffer: PackedFloat32Array
var _engine_write := 0.0
var _engine_phase := 0.0
var _engine_level := 0.0

var music_volume := 0.7
var sfx_volume := 0.85

const SR := 22050

func _ready() -> void:
	engine_player = AudioStreamPlayer.new()
	engine_player.bus = "Master"
	add_child(engine_player)
	_engine_gen = AudioStreamGenerator.new()
	_engine_gen.mix_rate = float(SR)
	_engine_gen.buffer_length = 0.25
	engine_player.stream = _engine_gen

	drone_player = AudioStreamPlayer.new()
	drone_player.stream = _make_drone(6.0)
	drone_player.volume_db = -14.0
	add_child(drone_player)

	for i in 8:
		var p := AudioStreamPlayer.new()
		add_child(p)
		sfx_pool.append(p)

func start_engine() -> void:
	if not engine_player.playing:
		engine_player.play()
	_engine_write = 0.0

func stop_engine() -> void:
	if engine_player.playing:
		engine_player.stop()

func set_engine_level(level: float) -> void:
	_engine_level = clampf(level, 0.0, 1.0)

func _process(_delta: float) -> void:
	if not engine_player.playing or _engine_gen == null:
		return
	var playback := engine_player.get_stream_playback() as AudioStreamGeneratorPlayback
	if playback == null:
		return
	var need := int(playback.get_frames_available())
	if need <= 0:
		return
	var frames := mini(need, 512)
	var buf := PackedFloat32Array()
	buf.resize(frames)
	for i in frames:
		_engine_phase += 2.0 * PI * (58.0 + _engine_level * 120.0) / float(SR)
		var s := sin(_engine_phase) * 0.35 + sin(_engine_phase * 2.03) * 0.18
		s += (randf() * 2.0 - 1.0) * 0.10
		buf[i] = s * _engine_level * 0.5
	playback.push_buffer(buf)

func _make_drone(seconds: float) -> AudioStreamWAV:
	var n := int(seconds * float(SR))
	var data := PackedFloat32Array()
	data.resize(n)
	for i in n:
		var t := float(i) / float(SR)
		var s := sin(2.0 * PI * 55.0 * t) * 0.3 + sin(2.0 * PI * 82.5 * t + sin(t * 0.7)) * 0.22
		s += sin(2.0 * PI * 110.0 * t) * 0.12
		var fade := minf(t / 1.5, 1.0) * minf((seconds - t) / 1.5, 1.0)
		data[i] = s * clampf(fade, 0.0, 1.0) * 0.5
	var wav := AudioStreamWAV.new()
	wav.format = AudioStreamWAV.FORMAT_16_BITS
	wav.mix_rate = SR
	wav.stereo = false
	var bytes := PackedByteArray()
	bytes.resize(n * 2)
	for i in n:
		var v := clampi(int(data[i] * 32767.0), -32768, 32767)
		bytes[i * 2] = v & 0xFF
		bytes[i * 2 + 1] = (v >> 8) & 0xFF
	wav.data = bytes
	return wav

func _pick_player() -> AudioStreamPlayer:
	for p in sfx_pool:
		if not p.playing:
			return p
	return sfx_pool[0]

func blip(freq: float, duration: float, kind: int) -> void:
	var n := maxi(int(duration * float(SR)), 32)
	var data := PackedFloat32Array()
	data.resize(n)
	var bytes := PackedByteArray()
	bytes.resize(n * 2)
	for i in n:
		var t := float(i) / float(SR)
		var env := exp(-t * (7.0 if kind == 0 else 3.0))
		var s := 0.0
		if kind == 0:
			s = sin(2.0 * PI * freq * t) * 0.6 + sin(2.0 * PI * freq * 2.0 * t) * 0.2
		elif kind == 1:
			s = sin(2.0 * PI * freq * t + sin(2.0 * PI * freq * 0.5 * t) * 1.4) * 0.5
		else:
			s = (randf() * 2.0 - 1.0) * 0.5 + sin(2.0 * PI * freq * t) * 0.3
		data[i] = s * env * sfx_volume
	for i in n:
		var v := clampi(int(data[i] * 32767.0), -32768, 32767)
		bytes[i * 2] = v & 0xFF
		bytes[i * 2 + 1] = (v >> 8) & 0xFF
	var wav := AudioStreamWAV.new()
	wav.format = AudioStreamWAV.FORMAT_16_BITS
	wav.mix_rate = SR
	wav.stereo = false
	wav.data = bytes
	var p := _pick_player()
	p.stream = wav
	p.volume_db = -6.0
	p.play()

func pickup_blip(combo: int) -> void:
	var base := 520.0 * pow(1.0595, float(clampi(combo, 0, 8) * 2))
	blip(base, 0.22, 0)

func gate_chord() -> void:
	for f in [261.6, 329.6, 392.0, 523.3]:
		blip(f, 1.4, 1)

func crash_sound() -> void:
	blip(90.0, 0.5, 2)
	blip(150.0, 0.35, 2)

func ui_click() -> void:
	blip(880.0, 0.09, 0)
