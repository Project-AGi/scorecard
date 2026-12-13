extends RefCounted
class_name SSSettings
## ConfigFile-backed settings and run save/load.

const PATH := "user://slingshot_salvage.cfg"

var data := {
	"music_volume": 0.7,
	"sfx_volume": 0.85,
	"difficulty": 2,
	"shake": true,
	"reduced_motion": false,
	"colorblind": false,
	"show_prediction": true
}

var save_data := {
	"has_run": false,
	"sector": 0,
	"hulls": 3,
	"score": 0
}

var high_score := 0

func _init() -> void:
	load_all()

func load_all() -> void:
	var cfg := ConfigFile.new()
	if cfg.load(PATH) != OK:
		return
	for k in data.keys():
		if cfg.has_section_key("settings", k):
			data[k] = cfg.get_value("settings", k, data[k])
	for k in save_data.keys():
		if cfg.has_section_key("save", k):
			save_data[k] = cfg.get_value("save", k, save_data[k])
	high_score = int(cfg.get_value("meta", "high_score", 0))

func save_all() -> void:
	var cfg := ConfigFile.new()
	for k in data.keys():
		cfg.set_value("settings", k, data[k])
	for k in save_data.keys():
		cfg.set_value("save", k, save_data[k])
	cfg.set_value("meta", "high_score", high_score)
	cfg.save(PATH)

func set_value(key: String, value) -> void:
	data[key] = value
	save_all()

func start_run() -> void:
	save_data = {"has_run": true, "sector": 0, "hulls": 3, "score": 0}
	save_all()

func clear_run() -> void:
	save_data = {"has_run": false, "sector": 0, "hulls": 3, "score": 0}
	save_all()

func commit_score(total: int) -> void:
	if total > high_score:
		high_score = total
		save_all()
