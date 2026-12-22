extends Node3D

@onready var pedestal: Node3D = $Pedestal
@onready var crystal: Node3D = $Pedestal/Crystal
@onready var camera: Camera3D = $Camera3D
@onready var sun: DirectionalLight3D = $Sun

var t: float = 0.0


func _ready() -> void:
	# Dark ambient background so the cyan glow reads.
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.008, 0.012, 0.02)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.05, 0.07, 0.09)
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)

	sun.rotation_degrees = Vector3(-55, -35, 0)
	sun.light_color = Color(0.75, 0.85, 1.0)
	sun.light_energy = 1.4

	camera.position = Vector3(3.8, 2.4, 3.8)
	camera.look_at(Vector3(0, 1.2, 0))

	if crystal == null:
		crystal = pedestal.find_child("Crystal", true, false)


func _process(delta: float) -> void:
	t += delta
	# Slow rotation of the pedestal + crystal assembly.
	pedestal.rotate_y(0.25 * delta)
	# Gentle hover bob on the crystal.
	if crystal:
		crystal.position.y = 2.0 + sin(t * 1.2) * 0.08