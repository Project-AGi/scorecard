extends Node
## Entry point for Slingshot Salvage.
## The seeded main scene attaches this script; _ready() asks the scene builder to
## construct the entire game procedurally.

const SceneBuilder := preload("res://Assets/Scripts/scene_builder.gd")

func _ready() -> void:
	randomize()
	var root := SceneBuilder.build()
	add_child(root)
	root.call_deferred("start")
