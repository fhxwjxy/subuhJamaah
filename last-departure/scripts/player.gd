extends CharacterBody3D
## Pemain: WASD, lari, jongkok, senter, kamera orang ketiga, RayCast3D interaksi.

signal suara(posisi: Vector3, radius: float)

const JALAN := 3.2
const LARI := 5.4
const JONGKOK := 1.7
const JARAK_INTERAKSI := 2.6
const SENSITIF := 0.0028

var dunia: Node3D
var aktif := true
var jongkok := false
var stamina := 1.0
var boost := 0.0               # sisa detik Adrenaline
var bidik: Interactable = null
var yaw: Node3D
var pitch: Node3D
var senter: SpotLight3D
var _ray: RayCast3D
var _kamera: Camera3D
var _model: Node3D
var _kaki: Array[Node3D] = []
var _bentuk: CollisionShape3D
var _jarak_langkah := 0.0


func _ready() -> void:
	collision_layer = 16
	collision_mask = 1
	_bentuk = CollisionShape3D.new()
	var kapsul := CapsuleShape3D.new()
	kapsul.radius = 0.35
	kapsul.height = 1.7
	_bentuk.shape = kapsul
	_bentuk.position.y = 0.85
	add_child(_bentuk)
	_buat_model()

	yaw = Node3D.new()
	yaw.position.y = 1.65
	add_child(yaw)
	pitch = Node3D.new()
	pitch.rotation.x = -0.25
	yaw.add_child(pitch)
	var lengan := SpringArm3D.new()
	lengan.spring_length = 2.8
	lengan.collision_mask = 3
	lengan.margin = 0.2
	lengan.position.x = 0.45
	var bola := SphereShape3D.new()
	bola.radius = 0.2
	lengan.shape = bola
	pitch.add_child(lengan)
	_kamera = Camera3D.new()
	_kamera.fov = 70.0
	lengan.add_child(_kamera)
	_kamera.make_current()

	_ray = RayCast3D.new()
	_ray.target_position = Vector3(0, 0, -7.0)
	_ray.collision_mask = 1 | 4
	_kamera.add_child(_ray)

	senter = SpotLight3D.new()
	senter.position = Vector3(0.2, 1.4, -0.35)
	senter.spot_range = 18.0
	senter.spot_angle = 30.0
	senter.light_energy = 3.0
	senter.shadow_enabled = true
	_model.add_child(senter)


func _buat_model() -> void:
	_model = Node3D.new()
	add_child(_model)
	var jaket: StandardMaterial3D = dunia.warna(Color(0.75, 0.45, 0.12))
	var celana: StandardMaterial3D = dunia.warna(Color(0.12, 0.16, 0.26))
	var kulit: StandardMaterial3D = dunia.warna(Color(0.75, 0.55, 0.42))
	dunia.balok(_model, Vector3(0.48, 0.65, 0.28), Vector3(0, 1.12, 0), jaket, 0)
	dunia.balok(_model, Vector3(0.28, 0.28, 0.28), Vector3(0, 1.62, 0), kulit, 0)
	dunia.balok(_model, Vector3(0.36, 0.45, 0.18), Vector3(0, 1.15, 0.22), celana, 0)  # ransel
	for x in [-0.32, 0.32]:
		dunia.balok(_model, Vector3(0.12, 0.6, 0.14), Vector3(x, 1.12, 0), jaket, 0)
	for x in [-0.13, 0.13]:
		var pangkal := Node3D.new()
		pangkal.position = Vector3(x, 0.8, 0)
		_model.add_child(pangkal)
		dunia.balok(pangkal, Vector3(0.18, 0.8, 0.2), Vector3(0, -0.4, 0), celana, 0)
		_kaki.append(pangkal)


func _unhandled_input(e: InputEvent) -> void:
	if not aktif:
		return
	if e is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		_putar(-e.relative.x * SENSITIF, -e.relative.y * SENSITIF)
	if e.is_action_pressed("senter"):
		senter.visible = not senter.visible
		Sfx.main("klik", -8.0)


func _putar(dx: float, dy: float) -> void:
	yaw.rotation.y += dx
	pitch.rotation.x = clampf(pitch.rotation.x + dy, -1.1, 0.6)


func _physics_process(delta: float) -> void:
	boost = maxf(boost - delta, 0.0)
	var arah := Vector2.ZERO
	if aktif:
		_putar(Input.get_axis("lihat_kanan", "lihat_kiri") * 2.2 * delta,
			Input.get_axis("lihat_bawah", "lihat_atas") * 1.5 * delta)
		arah = Input.get_vector("kiri", "kanan", "maju", "mundur")
	jongkok = aktif and Input.is_action_pressed("jongkok")
	var lari := aktif and Input.is_action_pressed("lari") and not jongkok \
		and arah != Vector2.ZERO and (stamina > 0.05 or boost > 0.0)

	if lari and boost <= 0.0:
		stamina = maxf(stamina - delta / 6.0, 0.0)
	elif not lari:
		stamina = minf(stamina + delta / 8.0, 1.0)

	var laju := JONGKOK if jongkok else (LARI if lari else JALAN)
	if boost > 0.0:
		laju *= 1.3
	var gerak := Basis(Vector3.UP, yaw.rotation.y) * Vector3(arah.x, 0, arah.y)
	velocity.x = gerak.x * laju
	velocity.z = gerak.z * laju
	velocity.y = 0.0 if is_on_floor() else velocity.y - 9.8 * delta
	move_and_slide()

	_model.scale.y = lerpf(_model.scale.y, 0.65 if jongkok else 1.0, 10.0 * delta)
	var gerak_datar := Vector2(velocity.x, velocity.z).length()
	if gerak_datar > 0.3:
		_model.rotation.y = lerp_angle(_model.rotation.y, atan2(-gerak.x, -gerak.z), 12.0 * delta)
	elif aktif and senter.visible:
		_model.rotation.y = lerp_angle(_model.rotation.y, yaw.rotation.y, 8.0 * delta)

	var ayun := sin(_jarak_langkah * 3.4) * 0.6 if gerak_datar > 0.3 else 0.0
	_kaki[0].rotation.x = ayun
	_kaki[1].rotation.x = -ayun

	var sebelum := int(_jarak_langkah / 0.95)
	_jarak_langkah += gerak_datar * delta
	if int(_jarak_langkah / 0.95) != sebelum:
		_langkah(lari)
	_cari_bidikan()


func _langkah(lari: bool) -> void:
	var jenis: String = dunia.permukaan_di(global_position)
	var db := -18.0 if jongkok else (-2.0 if lari else -9.0)
	Sfx.main("langkah_" + jenis, db)
	# radius suara yang bisa didengar makhluk
	var radius := 1.5 if jongkok else (13.0 if lari else 5.0)
	if jenis == "besi":
		radius *= 1.4
	suara.emit(global_position, radius)


## Utama: RayCast3D dari kamera. Cadangan: objek terdekat di depan pemain.
func _cari_bidikan() -> void:
	bidik = null
	_ray.force_raycast_update()
	var kena := _ray.get_collider()
	if kena is Interactable and global_position.distance_to(_ray.get_collision_point()) <= JARAK_INTERAKSI + 0.8:
		bidik = kena
		return
	var depan := -Basis(Vector3.UP, yaw.rotation.y).z
	var terdekat := JARAK_INTERAKSI
	for n in get_tree().get_nodes_in_group("interaksi"):
		var selisih: Vector3 = n.global_position - global_position
		selisih.y = 0.0
		if selisih.length() < terdekat and depan.dot(selisih.normalized()) > 0.5 and _terlihat(n):
			terdekat = selisih.length()
			bidik = n


func _terlihat(n: Node3D) -> bool:
	var q := PhysicsRayQueryParameters3D.create(global_position + Vector3(0, 1.4, 0), n.global_position, 1 | 4)
	var hasil := get_world_3d().direct_space_state.intersect_ray(q)
	return hasil.is_empty() or hasil.collider == n
