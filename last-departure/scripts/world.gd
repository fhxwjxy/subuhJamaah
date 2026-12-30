extends Node3D
## Membangun stasiun sesuai denah GDD. 1 sel = 2 x 2 meter.
## Kolom c bertambah ke timur (+X), baris r bertambah ke selatan (+Z).

const SEL := 2.0
const TINGGI := 3.2

# [nama, c0, r0, c1, r1, permukaan]
const RUANG := [
	["AKSES MASUK", 9, 0, 13, 2, "ubin"],
	["RUANG TUNGGU", 6, 3, 16, 9, "ubin"],
	["RUANG SECURITY", 0, 3, 4, 7, "ubin"],
	["pintu_security", 5, 5, 5, 5, "ubin"],
	["LOKET TIKET", 18, 3, 22, 7, "ubin"],
	["pintu_loket", 17, 5, 17, 5, "ubin"],
	["LORONG UTAMA", 6, 10, 16, 11, "ubin"],
	["RUANG RADIO", 0, 10, 4, 14, "ubin"],
	["pintu_radio", 5, 11, 5, 11, "ubin"],
	["RUANG GENERATOR", 18, 10, 22, 14, "besi"],
	["pintu_generator", 17, 11, 17, 11, "besi"],
	["lorong_turun", 10, 12, 11, 15, "ubin"],
	["LORONG PERON", 6, 16, 15, 19, "ubin"],
	["RUANG CONTROLLER", 17, 16, 21, 19, "ubin"],
	["pintu_controller", 16, 17, 16, 17, "ubin"],
	["pintu_peron", 10, 20, 11, 20, "beton"],
	["PERON", 3, 21, 18, 24, "beton"],
]

var lantai := {}          # Vector2i -> nama ruang
var permukaan := {}       # Vector2i -> "ubin" / "besi" / "beton"
var lampu: Array[OmniLight3D] = []
var nav: NavigationRegion3D
var _mat := {}


static func pos(c: float, r: float, y := 0.0) -> Vector3:
	return Vector3((c - 11.0) * SEL, y, r * SEL)


func permukaan_di(p: Vector3) -> String:
	var sel := Vector2i(roundi(p.x / SEL + 11.0), roundi(p.z / SEL))
	return permukaan.get(sel, "ubin")


func bangun() -> void:
	nav = NavigationRegion3D.new()
	add_child(nav)
	_mat["lantai_ubin"] = _bahan_ubin(Color(0.38, 0.40, 0.40), 0.5)
	_mat["lantai_besi"] = _bahan_ubin(Color(0.22, 0.20, 0.18), 1.0)
	_mat["lantai_beton"] = _bahan_ubin(Color(0.30, 0.29, 0.27), 0.25)
	_mat["dinding"] = _bahan_ubin(Color(0.33, 0.42, 0.40), 1.0)
	_mat["plafon"] = warna(Color(0.12, 0.13, 0.14))
	_mat["list"] = warna(Color(0.10, 0.30, 0.30))

	for r in RUANG:
		for c in range(r[1], r[3] + 1):
			for b in range(r[2], r[4] + 1):
				lantai[Vector2i(c, b)] = r[0]
				permukaan[Vector2i(c, b)] = r[5]

	for sel in lantai:
		var p := pos(sel.x, sel.y)
		balok(nav, Vector3(SEL, 0.2, SEL), p + Vector3(0, -0.1, 0), _mat["lantai_" + permukaan[sel]])
		balok(self, Vector3(SEL, 0.2, SEL), p + Vector3(0, TINGGI + 0.1, 0), _mat["plafon"], 2)
		for arah in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
			if lantai.has(sel + arah):
				continue
			if sel.y == 24 and arah == Vector2i(0, 1):
				continue   # tepi peron: ditutup pintu kaca, bukan dinding
			var ukuran := Vector3(0.2, TINGGI, SEL) if arah.x != 0 else Vector3(SEL, TINGGI, 0.2)
			var titik := p + Vector3(arah.x, 0, arah.y) * SEL * 0.5
			balok(nav, ukuran, titik + Vector3(0, TINGGI / 2, 0), _mat["dinding"])
			var list := Vector3(0.24, 0.25, SEL) if arah.x != 0 else Vector3(SEL, 0.25, 0.24)
			balok(self, list, titik + Vector3(0, 1.1, 0), _mat["list"], 0)

	# Nama ruangan menggantung di atas
	for r in RUANG:
		var nama: String = r[0]
		if nama == nama.to_upper():
			var l := Label3D.new()
			l.text = nama
			l.font_size = 64
			l.pixel_size = 0.005
			l.billboard = BaseMaterial3D.BILLBOARD_FIXED_Y
			l.modulate = Color(0.6, 0.95, 0.9)
			l.position = pos((r[1] + r[3]) / 2.0, (r[2] + r[4]) / 2.0, 2.85)
			add_child(l)


## Lampu darurat. Kalau listrik menyala (level 3) lampu jadi terang.
func pasang_lampu(listrik: bool) -> void:
	var titik := [[11, 1], [8, 5], [14, 5], [11, 8], [2, 5], [20, 5], [7, 10.5], [15, 10.5],
		[2, 12], [20, 12], [10.5, 13.5], [8, 17.5], [13, 17.5], [19, 17.5], [6, 22.5], [11, 22.5], [16, 22.5]]
	for i in titik.size():
		var l := OmniLight3D.new()
		l.position = pos(titik[i][0], titik[i][1], 2.7)
		l.omni_range = 11.0
		l.light_color = Color(0.85, 0.93, 1.0) if listrik else Color(1.0, 0.72, 0.45)
		l.light_energy = 1.8 if listrik else 1.2
		l.set_meta("dasar", l.light_energy)
		l.set_meta("kedip", not listrik and i % 3 == 0)
		add_child(l)
		lampu.append(l)


func _process(_delta: float) -> void:
	var t := Time.get_ticks_msec() / 1000.0
	for i in lampu.size():
		if lampu[i].get_meta("kedip"):
			var redup := sin(t * 13.0 + i) * sin(t * 3.1 + i * 2.0) > 0.55
			lampu[i].light_energy = float(lampu[i].get_meta("dasar")) * (0.15 if redup else 1.0)


## NavigationMesh dibuat ulang setiap kali ada pintu yang terbuka.
func bake_navigasi() -> void:
	var nm := NavigationMesh.new()
	nm.geometry_parsed_geometry_type = NavigationMesh.PARSED_GEOMETRY_STATIC_COLLIDERS
	nm.geometry_collision_mask = 1
	nm.agent_radius = 0.5
	nm.agent_height = 2.25
	nm.agent_max_climb = 0.25
	nm.cell_size = 0.25
	nm.cell_height = 0.25
	var sumber := NavigationMeshSourceGeometryData3D.new()
	NavigationServer3D.parse_source_geometry_data(nm, sumber, nav)
	NavigationServer3D.bake_from_source_geometry_data(nm, sumber)
	nav.navigation_mesh = nm


# ---------- alat bantu ----------

func warna(c: Color, cahaya := 0.0, metalik := 0.1) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.metallic = metalik
	m.roughness = 0.75
	if cahaya > 0.0:
		m.emission_enabled = true
		m.emission = c
		m.emission_energy_multiplier = cahaya
	return m


func _bahan_ubin(dasar: Color, skala: float) -> StandardMaterial3D:
	var img := Image.create(64, 64, true, Image.FORMAT_RGB8)
	var acak := RandomNumberGenerator.new()
	acak.seed = 7
	for x in 64:
		for y in 64:
			var v := acak.randf_range(0.86, 1.06)
			if x % 32 < 2 or y % 32 < 2:
				v = 0.55
			img.set_pixel(x, y, Color(dasar.r * v, dasar.g * v, dasar.b * v))
	img.generate_mipmaps()
	var m := StandardMaterial3D.new()
	m.albedo_texture = ImageTexture.create_from_image(img)
	m.uv1_triplanar = true
	m.uv1_world_triplanar = true
	m.uv1_scale = Vector3.ONE * skala
	m.roughness = 0.8
	return m


## Balok dengan tumbukan. layer 1 = dunia, 2 = plafon, 0 = hiasan saja.
func balok(induk: Node, ukuran: Vector3, titik: Vector3, bahan: Material, layer := 1) -> Node3D:
	var m := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = ukuran
	box.material = bahan
	m.mesh = box
	if layer == 0:
		m.position = titik
		induk.add_child(m)
		return m
	var badan := StaticBody3D.new()
	badan.collision_layer = layer
	badan.collision_mask = 0
	badan.position = titik
	var bentuk := CollisionShape3D.new()
	var bs := BoxShape3D.new()
	bs.size = ukuran
	bentuk.shape = bs
	badan.add_child(bentuk)
	badan.add_child(m)
	induk.add_child(badan)
	return badan


## Taruh aset Python di dunia. padat = diberi kotak tumbukan.
func aset(id: String, titik: Vector3, putar_y := 0.0, padat := true, skala := 1.0) -> Node3D:
	var n := AssetLib.buat(id)
	n.position = titik
	n.rotation_degrees.y = putar_y
	n.scale = Vector3.ONE * skala
	nav.add_child(n)
	if padat:
		var kotak := AssetLib.aabb(n)
		var badan := StaticBody3D.new()
		var bentuk := CollisionShape3D.new()
		var bs := BoxShape3D.new()
		bs.size = kotak.size
		bentuk.shape = bs
		bentuk.position = kotak.get_center()
		badan.add_child(bentuk)
		n.add_child(badan)
	return n
