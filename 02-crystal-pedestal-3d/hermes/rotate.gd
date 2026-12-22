extends Node3D
## Slowly rotates the crystal pedestal showcase and makes the crystal bob.

@export var assembly_spin: float = 0.35		# rad/s, whole pedestal + crystal
@export var crystal_spin: float = 0.9		# rad/s, crystal's own spin
@export var bob_height: float = 0.12		# metres
@export var bob_speed: float = 1.3			# rad/s

var _t: float = 0.0
var _crystal: Node3D = null
var _crystal_base_y: float = 0.0

func _ready() -> void:
	var cam := get_node_or_null("Camera3D") as Camera3D
	if cam:
		cam.look_at(Vector3(0.0, 1.55, 0.0), Vector3.UP)
	var sun := get_node_or_null("Sun") as DirectionalLight3D
	if sun:
		sun.position = Vector3(4.0, 6.0, 3.0)
		sun.look_at(Vector3.ZERO, Vector3.UP)
	var ped := get_node_or_null("CrystalPedestal")
	if ped:
		_crystal = _find_descendant_containing(ped, "Crystal")
		if _crystal:
			_crystal_base_y = _crystal.position.y

func _find_descendant_containing(root: Node, part: String) -> Node3D:
	for child in root.get_children():
		if part.to_lower() in child.name.to_lower():
			return child
		var found := _find_descendant_containing(child, part)
		if found != null:
			return found
	return null

func _process(delta: float) -> void:
	_t += delta
	var ped := get_node_or_null("CrystalPedestal")
	if ped:
		ped.rotate_y(assembly_spin * delta)
	if _crystal != null:
		_crystal.rotate_y(crystal_spin * delta)
		_crystal.position.y = _crystal_base_y + sin(_t * bob_speed) * bob_height