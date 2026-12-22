extends Node3D
## Crystal Pedestal Showcase
## Loads crystal_pedestal.glb, builds a dark sci-fi studio environment with
## glow/bloom, frames a camera on the pedestal, and animates the crystal
## (smooth spin + bob) to showcase the model.

const GLB_PATH := "res://crystal_pedestal.glb"

const CAM_POS := Vector3(0.0, 2.15, 5.2)
const CAM_TARGET := Vector3(0.0, 1.6, 0.0)
const CAM_FOV := 42.0

const SPIN_SPEED := 0.9          # rad/s around Y
const BOB_AMP := 0.12            # meters
const BOB_SPEED := 1.6           # rad/s
const LIGHT_PULSE_SPEED := 2.1   # rad/s
const LIGHT_BASE_ENERGY := 12.0

var _crystal: MeshInstance3D = null
var _crystal_base_pos := Vector3.ZERO
var _crystal_light: OmniLight3D = null
var _time := 0.0


func _ready() -> void:
	_setup_environment()
	_setup_lights()
	_setup_camera()
	_load_model()


func _setup_environment() -> void:
	var we := WorldEnvironment.new()
	var env := Environment.new()

	# Dark studio backdrop
	env.background_mode = 1  # BackgroundMode: 0=Clear, 1=Color
	env.background_color = Color(0.006, 0.009, 0.016)

	# Subtle cool ambient fill so shadow sides don't crush to black
	env.ambient_light_source = 2  # AmbientSource: 0=Background, 1=Disabled, 2=Color
	env.ambient_light_color = Color(0.05, 0.07, 0.12)
	env.ambient_light_energy = 0.4

	# Cinematic tone mapping
	env.tonemap_mode = 3  # ToneMapper: 0=Linear, 1=Reinhard, 2=Filmic, 3=ACES
	env.tonemap_exposure = 1.0

	# Glow / bloom so the crystal and emissive ring bleed light
	env.glow_enabled = true
	env.glow_blend_mode = 0  # GlowBlendMode: 0=Additive, 1=Screen, 2=Soft Light
	env.glow_intensity = 0.8
	env.glow_strength = 1.0
	env.glow_hdr_threshold = 0.85
	env.glow_hdr_scale = 2.0

	we.environment = env
	add_child(we)


func _setup_camera() -> void:
	var cam := $Camera as Camera3D
	cam.position = CAM_POS
	cam.look_at(CAM_TARGET, Vector3.UP)
	cam.fov = CAM_FOV


func _setup_lights() -> void:
	var key := $KeyLight as DirectionalLight3D
	key.position = Vector3(3.5, 5.5, 3.0)
	key.look_at(Vector3.ZERO, Vector3.UP)
	key.light_color = Color(0.78, 0.85, 1.0)
	key.light_energy = 1.8

	var spot := $PedestalSpot as SpotLight3D
	spot.position = Vector3(0.0, 4.8, 1.6)
	spot.look_at(Vector3(0.0, 1.2, 0.0), Vector3.UP)
	spot.light_color = Color(0.9, 0.95, 1.0)
	spot.light_energy = 70.0
	spot.spot_angle = 0.55

	_crystal_light = $CrystalLight as OmniLight3D
	_crystal_light.light_color = Color(0.2, 0.9, 1.0)
	_crystal_light.light_energy = LIGHT_BASE_ENERGY


func _load_model() -> void:
	var packed := load(GLB_PATH) as PackedScene
	if packed == null:
		push_error("Could not load " + GLB_PATH)
		return
	var inst := packed.instantiate()
	add_child(inst)
	_crystal = _find_mesh_named(inst, "crystal")
	if _crystal == null:
		push_warning("No 'Crystal' mesh found in " + GLB_PATH)
		return
	_crystal_base_pos = _crystal.position
	# Attach the cyan accent light to the crystal so it rides the bob and
	# orbits slowly as the crystal spins.
	_crystal_light.reparent(_crystal)
	_crystal_light.position = Vector3(0.0, 0.35, 0.75)


func _find_mesh_named(root: Node, substr: String) -> MeshInstance3D:
	for c in root.get_children():
		if c is MeshInstance3D and substr in c.name.to_lower():
			return c
		var found := _find_mesh_named(c, substr)
		if found != null:
			return found
	return null


func _process(delta: float) -> void:
	_time += delta
	if _crystal != null:
		_crystal.rotation.y += SPIN_SPEED * delta
		_crystal.position.y = _crystal_base_pos.y + sin(_time * BOB_SPEED) * BOB_AMP
	if _crystal_light != null:
		_crystal_light.light_energy = LIGHT_BASE_ENERGY + 4.0 * sin(_time * LIGHT_PULSE_SPEED)
