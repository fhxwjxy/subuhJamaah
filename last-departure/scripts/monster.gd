extends CharacterBody3D
## Makhluk: IDLE -> PATROL -> SUSPICIOUS -> CHASE -> ATTACK (sesuai GDD).

signal menangkap

enum Status { IDLE, PATROL, SUSPICIOUS, CHASE, ATTACK }

# Angka di bawah boleh diubah saat uji main.
const LAJU_PATROL := 1.7
const LAJU_CURIGA := 2.6
const LAJU_KEJAR := 4.3        # pemain lari 5.4, jalan 3.2
const JARAK_LIHAT := 12.0
const SUDUT_LIHAT := 65.0      # setengah sudut pandang, derajat
const JARAK_TANGKAP := 1.2

var pemain: CharacterBody3D
var titik_patrol: Array[Vector3] = []
var status := Status.IDLE
var kewaspadaan := 0.0         # 0..1, penuh = mengejar
var masa_aman := 8.0           # detik di awal level
var _tujuan := Vector3.ZERO
var _waktu := 2.0
var _hilang := 0.0
var _indeks := 0
var _diam := 0.0
var _geram := 3.0
var _agen: NavigationAgent3D
var _model: Node3D


func _ready() -> void:
	collision_layer = 8
	collision_mask = 1
	var bentuk := CollisionShape3D.new()
	var kapsul := CapsuleShape3D.new()
	kapsul.radius = 0.45
	kapsul.height = 2.1
	bentuk.shape = kapsul
	bentuk.position.y = 1.05
	add_child(bentuk)
	_model = Node3D.new()
	add_child(_model)
	var aset := AssetLib.buat("monster")   # A-05
	aset.scale = Vector3.ONE * 0.75
	_model.add_child(aset)
	var mata := OmniLight3D.new()
	mata.light_color = Color(1.0, 0.15, 0.1)
	mata.light_energy = 1.2
	mata.omni_range = 3.5
	mata.position = Vector3(0, 1.9, -0.6)
	_model.add_child(mata)
	_agen = NavigationAgent3D.new()
	_agen.path_desired_distance = 0.6
	_agen.target_desired_distance = 0.8
	add_child(_agen)


## Dipanggil setiap ada bunyi. Dinding meredam bunyi.
func dengar(posisi: Vector3, radius: float) -> void:
	if status == Status.CHASE or status == Status.ATTACK or masa_aman > 0.0:
		return
	var jangkauan := radius if _garis_pandang(posisi) else radius * 0.6
	if global_position.distance_to(posisi) <= jangkauan:
		status = Status.SUSPICIOUS
		_tujuan = posisi
		_waktu = 4.0


func _garis_pandang(titik: Vector3) -> bool:
	var q := PhysicsRayQueryParameters3D.create(global_position + Vector3(0, 1.8, 0), titik + Vector3(0, 0.9, 0), 1)
	return get_world_3d().direct_space_state.intersect_ray(q).is_empty()


func _melihat_pemain() -> bool:
	var selisih := pemain.global_position - global_position
	selisih.y = 0.0
	var jarak := JARAK_LIHAT
	if pemain.jongkok:
		jarak *= 0.6
	if pemain.senter.visible:
		jarak *= 1.25
	if selisih.length() > jarak:
		return false
	var depan := -_model.global_basis.z
	if selisih.length() > 2.0 and rad_to_deg(depan.angle_to(selisih)) > SUDUT_LIHAT:
		return false
	return _garis_pandang(pemain.global_position)


func _physics_process(delta: float) -> void:
	if status == Status.ATTACK:
		return
	masa_aman = maxf(masa_aman - delta, 0.0)
	var lihat: bool = masa_aman <= 0.0 and pemain.aktif and _melihat_pemain()
	var dekat := global_position.distance_to(pemain.global_position)
	if lihat:
		kewaspadaan = minf(kewaspadaan + delta * (3.0 if dekat < 5.0 else 1.2), 1.0)
		_hilang = 0.0
		if kewaspadaan >= 1.0 and status != Status.CHASE:
			status = Status.CHASE
			Sfx.main_3d(self, "teriak", 4.0, false, 45.0)
	else:
		kewaspadaan = maxf(kewaspadaan - delta * 0.4, 0.0)

	var laju := 0.0
	match status:
		Status.IDLE:
			_waktu -= delta
			if _waktu <= 0.0 and not titik_patrol.is_empty():
				status = Status.PATROL
				_indeks = (_indeks + 1) % titik_patrol.size()
				_tujuan = titik_patrol[_indeks]
		Status.PATROL:
			laju = LAJU_PATROL
			if _sampai():
				status = Status.IDLE
				_waktu = 1.5
		Status.SUSPICIOUS:
			laju = LAJU_CURIGA
			if _sampai():
				laju = 0.0
				_waktu -= delta
				_model.rotation.y += delta * 1.6       # menoleh mencari
				if _waktu <= 0.0:
					status = Status.PATROL
		Status.CHASE:
			laju = LAJU_KEJAR
			_tujuan = pemain.global_position
			if not lihat:
				_hilang += delta
				if _hilang > 3.5:
					status = Status.SUSPICIOUS
					_waktu = 4.0

	if lihat and status != Status.CHASE:
		# sedang curiga karena melihat sesuatu: berhenti dan menoleh
		_tujuan = pemain.global_position
		status = Status.SUSPICIOUS
		_waktu = 4.0
		laju = 0.8

	if dekat < JARAK_TANGKAP and masa_aman <= 0.0 and pemain.aktif and _garis_pandang(pemain.global_position):
		status = Status.ATTACK
		menangkap.emit()
		return
	_bergerak(laju, delta)

	_geram -= delta
	if _geram <= 0.0:
		_geram = 2.0 if status == Status.CHASE else 5.0
		Sfx.main_3d(self, "geram", 2.0, false, 28.0)


func _sampai() -> bool:
	var s := _tujuan - global_position
	s.y = 0.0
	return s.length() < 1.0 or _diam > 1.5


func _bergerak(laju: float, delta: float) -> void:
	velocity = Vector3.ZERO
	if laju > 0.0 and NavigationServer3D.map_get_iteration_id(_agen.get_navigation_map()) > 0:
		_agen.target_position = _tujuan
		var berikut := _agen.get_next_path_position()
		var arah := berikut - global_position
		arah.y = 0.0
		if arah.length() > 0.05:
			arah = arah.normalized()
			velocity = arah * laju
			_model.rotation.y = lerp_angle(_model.rotation.y, atan2(-arah.x, -arah.z), 8.0 * delta)
	var lama := global_position
	move_and_slide()
	if laju > 0.0 and lama.distance_to(global_position) < laju * delta * 0.2:
		_diam += delta
	else:
		_diam = 0.0
	var t := Time.get_ticks_msec() / 1000.0
	_model.position.y = absf(sin(t * laju * 2.5)) * 0.08 if laju > 0.0 else 0.0
	_model.rotation.z = sin(t * laju * 2.5) * 0.04 if laju > 0.0 else 0.0
