extends Node3D
## Alur 3 level, objek interaktif, item, checkpoint, dan akhir permainan.

const World := preload("res://scripts/world.gd")
const Pemain := preload("res://scripts/player.gd")
const Monster := preload("res://scripts/monster.gd")
const Hud := preload("res://scripts/hud.gd")

const JUDUL := {1: "LEVEL 1 - Find the Signal", 2: "LEVEL 2 - Send the Message", 3: "LEVEL 3 - Last Departure"}
const PESAN_RADIO := "RADIO: \"Signal received. We have located your position. A rescue train is being\ndispatched to your station. Please proceed to the platform when the access system is activated.\""
const WAKTU_KERETA := 25.0

var dunia: Node3D
var pemain: CharacterBody3D
var monster: CharacterBody3D
var hud: CanvasLayer

var kunci := {}                 # kunci yang dipegang di level ini
var listrik := false
var panel_aktif := false
var hitung_kereta := -1.0
var kereta_siap := false
var selesai := false
var detector := 0.0
var _pintu := {}                # nama -> {badan, terbuka}
var _pintu_kaca: Node3D         # pintu peron (masuk)
var _pintu_tepi: Node3D         # pintu kaca di tepi rel
var _penghalang := {}           # kotak tumbukan pintu kaca
var _kereta: Node3D


func _ready() -> void:
	get_tree().paused = false
	listrik = GameState.level >= 3
	_lingkungan()
	dunia = World.new()
	add_child(dunia)
	dunia.bangun()
	dunia.pasang_lampu(listrik)
	hud = Hud.new()
	hud.process_mode = Node.PROCESS_MODE_ALWAYS
	add_child(hud)
	_isi_stasiun()
	_pasang_pintu()
	_pasang_objektif()
	_pasang_item()
	_buat_pemain_dan_monster()
	dunia.bake_navigasi()
	Sfx.main("suasana", -12.0, true, self)
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	hud.pesan(JUDUL[GameState.level] + "\nCheckpoint tersimpan.", 4.0)


func _lingkungan() -> void:
	var we := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.01, 0.012, 0.015)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.35, 0.42, 0.5)
	env.ambient_light_energy = 0.9 if listrik else 0.6
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.glow_enabled = true
	env.fog_enabled = true
	env.fog_light_color = Color(0.05, 0.08, 0.1)
	env.fog_density = 0.008 if listrik else 0.018
	we.environment = env
	add_child(we)


# ---------------- dekorasi dengan aset Python ----------------

func _isi_stasiun() -> void:
	var p := World.pos
	# A-01 gerbang tiket di akses masuk (celah tengah untuk lewat)
	for c in [9.2, 12.8]:
		dunia.aset("gerbang", p.call(c, 2.3))
	# A-03 bangku
	for c in [7.6, 11.0, 14.4]:
		dunia.aset("bangku", p.call(c, 6.5), 180.0)
	for c in [6.0, 15.0]:
		dunia.aset("bangku", p.call(c, 22.0))
	# A-02 mesin tiket
	for r in [3.8, 5.2]:
		dunia.aset("mesin_tiket", p.call(22.2, r), 90.0)
	# A-04 papan petunjuk. Muka papan menghadap utara. arah: 1 = panah ke timur, -1 = ke barat.
	_papan(p.call(8.5, 9.0), "SECURITY / RADIO", -1.0)
	_papan(p.call(13.5, 9.0), "LOKET / GENERATOR", 1.0)
	_papan(p.call(12.4, 11.3), "LORONG TURUN KE PERON", -1.0)
	_papan(p.call(7.0, 19.2), "PERON", 1.0)
	_papan(p.call(15.0, 16.2), "CONTROLLER", 1.0)
	# eskalator mati (hiasan)
	var besi: StandardMaterial3D = dunia.warna(Color(0.18, 0.19, 0.21), 0.0, 0.7)
	for c in [10.0, 12.0]:
		for i in 6:
			dunia.balok(dunia.nav, Vector3(1.3, 0.25 * (i + 1), 0.4), p.call(c, 0.5 - i * 0.16, 0.125 * (i + 1)), besi)
	# garis kuning-hitam (bahaya) di depan ruang generator
	for i in 8:
		var w := Color(0.95, 0.75, 0.05) if i % 2 == 0 else Color(0.03, 0.03, 0.03)
		dunia.balok(dunia, Vector3(0.5, 0.02, 0.25), p.call(16.6, 11.0, 0.01) + Vector3(0, 0, -0.875 + i * 0.25), dunia.warna(w), 0)


func _papan(titik: Vector3, teks: String, arah: float) -> void:
	var n: Node3D = dunia.aset("papan", titik, 0.0, false)
	n.scale.x = arah          # -1 mencerminkan model sehingga panahnya berbalik
	var l := Label3D.new()
	l.text = teks
	l.font_size = 48
	l.pixel_size = 0.004
	l.position = titik + Vector3(0, 2.18, -0.08)
	l.rotation_degrees.y = 180.0
	l.modulate = Color(1.0, 0.9, 0.4)
	add_child(l)


# ---------------- pintu ----------------

func _pasang_pintu() -> void:
	var lv := GameState.level
	_pintu_biasa("radio", 5, 11, true, "Kunci Ruang Radio", lv >= 2)
	_pintu_biasa("generator", 17, 11, true, "Kartu Akses Generator", lv >= 3)
	_pintu_biasa("controller", 16, 17, true, "Kunci Ruang Controller", false)
	# rolling door menuju peron: terbuka otomatis saat listrik menyala
	_pintu_biasa("lorong_turun", 10.5, 12.0, false, "listrik", lv >= 3)

	# A-10 pintu kaca peron (masuk peron, dibuka lewat panel)
	_pintu_kaca = dunia.aset("pintu_kaca", World.pos(10.5, 20), 180.0, false)
	_penghalang["masuk"] = _kotak_penghalang(World.pos(10.5, 20, 1.3), Vector3(4.2, 2.6, 0.3))
	Interactable.buat(self, World.pos(10.5, 19.75, 1.2), Vector3(4.0, 2.4, 0.2),
		func() -> String: return "" if panel_aktif else "Pintu kaca terkunci - aktifkan panel di Ruang Controller",
		func() -> void: pass)
	# A-10 berderet di tepi rel; yang tengah (c = 10.5) terbuka saat kereta datang
	for i in range(-3, 4):
		var n: Node3D = dunia.aset("pintu_kaca", World.pos(10.5 + i * 2.1, 24.5), 0.0, false)
		if i == 0:
			_pintu_tepi = n
	var rangka: StandardMaterial3D = dunia.warna(Color(0.2, 0.22, 0.25), 0.0, 0.7)
	for c in [2.82, 18.18]:
		dunia.balok(self, Vector3(1.4, 2.4, 0.15), World.pos(c, 24.5, 1.2), rangka, 0)
	# rel dan dinding terowongan di belakang pintu kaca
	dunia.balok(self, Vector3(60, 0.2, 4.0), World.pos(10.5, 25.6, -0.7), dunia.warna(Color(0.07, 0.06, 0.05)), 0)
	for z in [25.2, 25.9]:
		dunia.balok(self, Vector3(60, 0.12, 0.1), World.pos(10.5, z, -0.55), dunia.warna(Color(0.4, 0.4, 0.42), 0.0, 0.9), 0)
	dunia.balok(self, Vector3(60, 4.5, 0.2), World.pos(10.5, 26.6, 1.5), dunia.warna(Color(0.09, 0.1, 0.11)), 0)
	# kaca tetap di pintu masuk peron tetap padat setelah daun pintu bergeser
	for dx in [-1.55, 1.55]:
		_kotak_penghalang(World.pos(10.5, 20, 1.3) + Vector3(dx, 0, 0), Vector3(1.0, 2.6, 0.3))
	_penghalang["tepi"] = _kotak_penghalang(World.pos(10.5, 24.55, 1.3), Vector3(34.0, 2.6, 0.2))


func _kotak_penghalang(titik: Vector3, ukuran: Vector3) -> StaticBody3D:
	var b := StaticBody3D.new()
	b.position = titik
	var cs := CollisionShape3D.new()
	var s := BoxShape3D.new()
	s.size = ukuran
	cs.shape = s
	b.add_child(cs)
	dunia.nav.add_child(b)
	return b


func _pintu_biasa(nama: String, c: float, r: float, menghadap_x: bool, syarat: String, terbuka: bool) -> void:
	if terbuka:
		return
	var ukuran := Vector3(0.25, 3.2, 2.0) if menghadap_x else Vector3(4.0, 3.2, 0.25)
	var titik := World.pos(c, r, 1.6)
	var badan: Node3D = dunia.balok(dunia.nav, ukuran, titik, dunia.warna(Color(0.16, 0.2, 0.24), 0.0, 0.6))
	# garis biru = pintu yang butuh aktivasi (sesuai GDD)
	dunia.balok(badan, ukuran * Vector3(1.0, 0.03, 1.0) + Vector3(0.02, 0, 0.02), Vector3(0, -0.4, 0),
		dunia.warna(Color(0.1, 0.45, 1.0), 1.5), 0)
	var sisi := ukuran + Vector3(0.2, -0.6, 0.1) if menghadap_x else ukuran + Vector3(0.0, -0.6, 0.2)
	_pintu[nama] = {"badan": badan, "titik": titik}
	_pintu[nama]["objek"] = Interactable.buat(self, titik, sisi,
		func() -> String:
			if syarat == "listrik":
				return "Rolling door mati - tidak ada listrik"
			return "[E] Buka pintu" if kunci.has(syarat) else "Terkunci - butuh " + syarat,
		func() -> void:
			if kunci.has(syarat):
				buka_pintu(nama))


func buka_pintu(nama: String) -> void:
	if not _pintu.has(nama):
		return
	var data: Dictionary = _pintu[nama]
	_pintu.erase(nama)
	data.objek.hapus()
	var badan: Node3D = data.badan
	Sfx.main_3d(badan, "pintu", 0.0)
	pemain.suara.emit(data.titik, 8.0)
	badan.get_parent().remove_child(badan)     # keluarkan dari sumber navmesh
	add_child(badan)
	(badan as StaticBody3D).collision_layer = 0
	dunia.bake_navigasi()
	create_tween().tween_property(badan, "position:y", 4.6, 1.0)


func _geser_kaca(pintu: Node3D, penghalang: String) -> void:
	for data in [["PintuKiri", -1.49], ["PintuKanan", 1.49]]:
		var daun := pintu.find_child(data[0], true, false) as Node3D
		if daun:
			create_tween().tween_property(daun, "position:x", data[1], 1.2)
	var b: StaticBody3D = _penghalang[penghalang]
	if penghalang == "masuk":
		b.queue_free()
		dunia.nav.remove_child(b)
		dunia.bake_navigasi()
	Sfx.main_3d(pintu, "pintu", 2.0)


# ---------------- objek tujuan ----------------

func _pasang_objektif() -> void:
	var lv := GameState.level
	var p := World.pos

	# Catatan petunjuk di loket
	_catatan(p.call(19.0, 3.4), "CATATAN PETUGAS:\n\"Kunci ruang radio disimpan di meja Ruang Security, seberang ruang tunggu.\"")
	_catatan(p.call(13.0, 3.3), "PENGUMUMAN:\n\"Listrik darurat mati. Generator di ujung timur lorong.\nKartu aksesnya dititipkan di Loket Tiket.\"")

	# Level 1: kunci radio di security
	if lv == 1:
		_barang_kunci("Kunci Ruang Radio", p.call(1.0, 4.0))
	if lv == 2:
		_barang_kunci("Kartu Akses Generator", p.call(19.0, 6.5))
	if lv == 3:
		_barang_kunci("Kunci Ruang Controller", p.call(1.0, 6.5))

	# A-08 radio di atas meja
	_meja(p.call(0.3, 12.0), Vector3(0.9, 0.8, 1.8))
	var radio: Node3D = dunia.aset("radio", p.call(0.3, 12.0, 0.8), 90.0, false)
	Interactable.buat(self, radio.position + Vector3(0.1, 0.4, 0), Vector3(0.8, 0.9, 1.1),
		func() -> String:
			if GameState.level == 1:
				return "[E] Ambil radio komunikasi"
			if GameState.level == 2:
				return "[E] Kirim sinyal bantuan" if listrik else "Radio mati - nyalakan generator dulu"
			return "Sinyal sudah terkirim",
		_pakai_radio)

	# A-06 generator + A-07 tuas
	dunia.aset("generator", p.call(20.6, 13.4), 180.0)
	var tuas: Node3D = dunia.aset("tuas", p.call(18.7, 13.9), 180.0, false)
	var batang := tuas.find_child("Tuas", true, false) as Node3D
	if batang:
		batang.rotation_degrees.x = 35.0 if listrik else -35.0
	Interactable.buat(self, tuas.position + Vector3(0, 0.55, 0), Vector3(0.9, 1.2, 0.8),
		func() -> String: return "Generator menyala" if listrik else "[E] Tarik tuas generator (BERISIK!)",
		func() -> void:
			if listrik or GameState.level != 2:
				return
			listrik = true
			if batang:
				create_tween().tween_property(batang, "rotation_degrees:x", 35.0, 0.5)
			Sfx.main_3d(tuas, "tuas", 4.0)
			Sfx.main_3d(tuas, "generator", 6.0, true, 80.0)
			monster.dengar(tuas.position, 200.0)     # seluruh stasiun mendengar
			for l in dunia.lampu:
				l.light_color = Color(0.85, 0.93, 1.0)
				l.set_meta("dasar", 1.6)
				l.set_meta("kedip", false)
				l.light_energy = 1.6
			hud.pesan("Generator menyala! Makhluk itu datang ke sumber suara.\nKembali ke Ruang Radio!", 6.0))
	if lv == 3:
		Sfx.main_3d(tuas, "generator", 0.0, true, 50.0)

	# A-09 panel pengendali pintu
	var panel: Node3D = dunia.aset("panel", p.call(21.0, 17.5), -90.0)
	Interactable.buat(self, panel.position + Vector3(0, 0.8, 0), Vector3(1.0, 1.6, 1.0),
		func() -> String:
			if panel_aktif:
				return "Pintu peron sudah dibuka"
			return "[E] Aktifkan pintu peron" if GameState.level == 3 else "Panel mati",
		func() -> void:
			if panel_aktif or GameState.level != 3:
				return
			panel_aktif = true
			Sfx.main_3d(panel, "tuas", 2.0)
			_geser_kaca(_pintu_kaca, "masuk")
			hud.pesan("Pintu kaca peron terbuka. Pergi ke PERON dan tunggu kereta.", 6.0))


func _pakai_radio() -> void:
	if GameState.level == 1:
		Sfx.main("statik", -4.0)
		_naik_level("Radio ditemukan... tapi listrik mati.")
	elif GameState.level == 2 and listrik:
		Sfx.main("statik", -4.0)
		_naik_level(PESAN_RADIO)


func _catatan(titik: Vector3, isi: String) -> void:
	_meja(titik, Vector3(1.0, 0.8, 0.7))
	dunia.balok(self, Vector3(0.3, 0.02, 0.4), titik + Vector3(0, 0.82, 0), dunia.warna(Color(0.95, 0.92, 0.75), 0.6), 0)
	Interactable.buat(self, titik + Vector3(0, 1.0, 0), Vector3(1.1, 0.5, 0.8),
		func() -> String: return "[E] Baca catatan",
		func() -> void: hud.pesan(isi, 6.0))


func _meja(titik: Vector3, ukuran: Vector3) -> void:
	dunia.balok(dunia.nav, ukuran, titik + Vector3(0, ukuran.y / 2.0, 0), dunia.warna(Color(0.25, 0.17, 0.1)))


func _barang_kunci(nama: String, titik: Vector3) -> void:
	_meja(titik, Vector3(1.2, 0.8, 0.8))
	var benda: Node3D = dunia.balok(self, Vector3(0.32, 0.08, 0.14), titik + Vector3(0, 0.88, 0), dunia.warna(Color(1.0, 0.8, 0.2), 2.0), 0)
	var cahaya := OmniLight3D.new()
	cahaya.light_color = Color(1.0, 0.8, 0.3)
	cahaya.omni_range = 2.0
	cahaya.position.y = 0.3
	benda.add_child(cahaya)
	var objek: Array = [null]
	objek[0] = Interactable.buat(self, titik + Vector3(0, 1.05, 0), Vector3(1.3, 0.6, 0.9),
		func() -> String: return "[E] Ambil " + nama,
		func() -> void:
			kunci[nama] = true
			Sfx.main("ambil")
			hud.pesan("Mendapat " + nama)
			benda.queue_free()
			objek[0].hapus())


# ---------------- item buff ----------------

func _pasang_item() -> void:
	_item("adrenalin", "adr1", World.pos(21.0, 6.8), "Adrenaline Injector", Color(0.2, 1.0, 0.4))
	_item("adrenalin", "adr2", World.pos(7.0, 16.5), "Adrenaline Injector", Color(0.2, 1.0, 0.4))
	_item("detector", "det1", World.pos(3.5, 3.5), "Creature Detector", Color(0.2, 0.6, 1.0))
	_item("detector", "det2", World.pos(21.5, 10.5), "Creature Detector", Color(0.2, 0.6, 1.0))
	_item("medkit", "med1", World.pos(3.5, 14.0), "Medical Kit", Color(1.0, 0.25, 0.25))
	_item("medkit", "med2", World.pos(21.0, 19.0), "Medical Kit", Color(1.0, 0.25, 0.25))


func _item(jenis: String, id: String, titik: Vector3, nama: String, w: Color) -> void:
	if id in GameState.item_diambil:
		return
	var benda: Node3D = dunia.balok(self, Vector3(0.3, 0.2, 0.22), titik + Vector3(0, 0.5, 0), dunia.warna(w, 1.2), 0)
	var putih: StandardMaterial3D = dunia.warna(Color.WHITE, 0.8)
	dunia.balok(benda, Vector3(0.18, 0.21, 0.06), Vector3.ZERO, putih, 0)
	var objek: Array = [null]
	objek[0] = Interactable.buat(self, titik + Vector3(0, 0.55, 0), Vector3(0.7, 0.7, 0.7),
		func() -> String: return "[E] Ambil " + nama,
		func() -> void:
			GameState.inventaris[jenis] += 1
			GameState.item_diambil.append(id)
			Sfx.main("ambil")
			hud.pesan("Mendapat " + nama)
			benda.queue_free()
			objek[0].hapus())


func pakai_item(jenis: String) -> void:
	if GameState.inventaris[jenis] <= 0:
		return
	if jenis == "medkit":
		if GameState.nyawa >= GameState.MAX_NYAWA:
			hud.pesan("Nyawa masih penuh.", 2.0)
			return
		GameState.nyawa += 1
	elif jenis == "adrenalin":
		pemain.boost = 12.0
	else:
		detector = 12.0
	GameState.inventaris[jenis] -= 1
	Sfx.main("item")


# ---------------- pemain, makhluk ----------------

func _buat_pemain_dan_monster() -> void:
	pemain = Pemain.new()
	pemain.dunia = dunia
	var lv := GameState.level
	pemain.position = World.pos(11, 1.6) if lv == 1 else World.pos(2.0, 12.0)
	add_child(pemain)
	pemain.yaw.rotation.y = PI if lv == 1 else -PI / 2.0

	monster = Monster.new()
	monster.pemain = pemain
	monster.position = {1: World.pos(16, 11), 2: World.pos(15, 4), 3: World.pos(7, 17)}[lv]
	var rute := {
		1: [[8, 10], [8, 4], [15, 4], [15, 10], [20, 5], [2, 5]],
		2: [[15, 10], [8, 10], [11, 7], [20, 5], [11, 4]],
		3: [[13, 18], [11, 13], [8, 10], [15, 10], [10.5, 17], [8, 18]],
	}
	for t in rute[lv]:
		monster.titik_patrol.append(World.pos(t[0], t[1]))
	add_child(monster)
	pemain.suara.connect(monster.dengar)
	monster.menangkap.connect(_tertangkap)


func _tertangkap() -> void:
	if selesai:
		return
	selesai = true
	pemain.aktif = false
	Sfx.main("tertangkap", 2.0)
	var hidup := GameState.tertangkap()
	var lanjut := func() -> void: get_tree().reload_current_scene()
	if hidup:
		hud.layar("TERTANGKAP", "Sisa nyawa: %d\nKembali ke checkpoint awal level." % GameState.nyawa,
			[["Lanjut", lanjut], ["Menu Utama", _ke_menu]])
	else:
		hud.layar("GAME OVER", "Semua nyawa habis.", [
			["Ulang dari Awal", func() -> void:
				GameState.permainan_baru()
				get_tree().reload_current_scene()],
			["Menu Utama", _ke_menu]])


func _naik_level(isi: String) -> void:
	pemain.aktif = false
	selesai = true
	GameState.mulai_level(GameState.level + 1)
	get_tree().paused = true
	hud.layar("LEVEL SELESAI", isi, [["Lanjut ke " + JUDUL[GameState.level],
		func() -> void: get_tree().reload_current_scene()]])


func _ke_menu() -> void:
	get_tree().paused = false
	get_tree().change_scene_to_file("res://scenes/main_menu.tscn")


# ---------------- kereta & akhir ----------------

func _datangkan_kereta() -> void:
	_kereta = Node3D.new()
	add_child(_kereta)
	var badan: StandardMaterial3D = dunia.warna(Color(0.55, 0.6, 0.66), 0.0, 0.8)
	var kaca: StandardMaterial3D = dunia.warna(Color(1.0, 0.9, 0.6), 1.2)
	for x in [-9.0, 9.0]:
		dunia.balok(_kereta, Vector3(15.0, 2.6, 2.4), Vector3(x, 1.4, 0), badan, 0)
		for i in 5:
			dunia.balok(_kereta, Vector3(1.8, 0.8, 0.05), Vector3(x - 5.6 + i * 2.8, 1.8, -1.23), kaca, 0)
	dunia.balok(_kereta, Vector3(3.0, 2.6, 0.1), Vector3(0, 1.4, 1.2), kaca, 0)
	dunia.balok(_kereta, Vector3(3.0, 0.2, 2.4), Vector3(0, 2.7, 0), badan, 0)
	_kereta.position = World.pos(10.5, 25.4) + Vector3(60, 0, 0)
	Sfx.main("kereta", 0.0)
	var t := create_tween()
	t.tween_property(_kereta, "position:x", World.pos(10.5, 25.4).x, 5.0).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_CUBIC)
	t.tween_callback(_kereta_tiba)


func _kereta_tiba() -> void:
	kereta_siap = true
	_geser_kaca(_pintu_tepi, "tepi")
	_penghalang["tepi"].collision_layer = 0
	hud.pesan("Kereta sudah tiba! MASUK ke kereta!", 6.0)


func _menang() -> void:
	selesai = true
	pemain.aktif = false
	pemain.visible = false
	monster.process_mode = Node.PROCESS_MODE_DISABLED
	Sfx.main("menang")
	create_tween().tween_property(_kereta, "position:x", -70.0, 4.0).set_ease(Tween.EASE_IN).set_trans(Tween.TRANS_QUAD)
	await get_tree().create_timer(3.0).timeout
	hud.layar("MISSION COMPLETED", "Kereta meninggalkan stasiun. Kamu selamat.\nSisa nyawa: %d" % GameState.nyawa, [
		["Main Lagi", func() -> void:
			GameState.permainan_baru()
			get_tree().reload_current_scene()],
		["Menu Utama", _ke_menu]])


# ---------------- per frame ----------------

func _unhandled_input(e: InputEvent) -> void:
	if selesai:
		return
	if e.is_action_pressed("interaksi") and pemain.bidik:
		pemain.bidik.aksi.call()
	for i in 3:
		if e.is_action_pressed("item_%d" % (i + 1)):
			pakai_item(["adrenalin", "detector", "medkit"][i])
	if e.is_action_pressed("jeda"):
		jeda()


func jeda() -> void:
	get_tree().paused = true
	hud.layar("JEDA", "Level %d" % GameState.level, [
		["Lanjutkan", func() -> void:
			get_tree().paused = false
			hud.tutup_layar()
			Input.mouse_mode = Input.MOUSE_MODE_CAPTURED],
		["Menu Utama", _ke_menu]])


func _tujuan_sekarang() -> String:
	match GameState.level:
		1:
			return "Cari Kunci Ruang Radio di Security" if not kunci.has("Kunci Ruang Radio") else "Temukan radio komunikasi"
		2:
			if listrik:
				return "Kirim sinyal dari Ruang Radio"
			return "Cari Kartu Akses Generator" if not kunci.has("Kartu Akses Generator") else "Nyalakan generator"
		_:
			if not panel_aktif:
				return "Cari Kunci Ruang Controller" if not kunci.has("Kunci Ruang Controller") else "Aktifkan panel pintu peron"
			if kereta_siap:
				return "Masuk ke kereta!"
			return "Pergi ke peron" if hitung_kereta < 0.0 else "Bertahan! Kereta tiba %d detik" % ceili(hitung_kereta)


func _process(delta: float) -> void:
	if get_tree().paused:
		return
	detector = maxf(detector - delta, 0.0)

	if panel_aktif and not selesai:
		if hitung_kereta < 0.0 and _kereta == null and pemain.position.z > World.pos(0, 20.8).z:
			hitung_kereta = WAKTU_KERETA
			monster.dengar(pemain.position, 200.0)
			hud.pesan("Alarm kedatangan berbunyi... makhluk itu mendengarnya!", 4.0)
		elif hitung_kereta > 0.0:
			hitung_kereta -= delta
			if hitung_kereta <= 0.0:
				_datangkan_kereta()
		if kereta_siap and pemain.position.z > World.pos(0, 24.2).z and absf(pemain.position.x - World.pos(10.5, 0).x) < 2.0:
			_menang()

	var inv: Dictionary = GameState.inventaris
	hud.lbl_status.text = "Nyawa: %d/%d    Level %d" % [GameState.nyawa, GameState.MAX_NYAWA, GameState.level]
	hud.lbl_tujuan.text = "Tujuan: " + _tujuan_sekarang()
	var buff := ""
	if pemain.boost > 0.0:
		buff += "   Adrenaline %ds" % ceili(pemain.boost)
	if detector > 0.0:
		buff += "   Detector %ds" % ceili(detector)
	hud.lbl_item.text = "[1] Adrenaline x%d  [2] Detector x%d  [3] Medkit x%d%s\nKunci: %s" % [
		inv.adrenalin, inv.detector, inv.medkit, buff, ", ".join(kunci.keys()) if kunci else "-"]
	hud.lbl_prompt.text = pemain.bidik.teks.call() if pemain.bidik and not selesai else ""
	hud.stamina.value = pemain.stamina
	hud.lbl_bahaya.text = "DIKEJAR!" if monster.status == Monster.Status.CHASE else ("curiga..." if monster.kewaspadaan > 0.1 else "")

	hud.panah.visible = detector > 0.0
	if detector > 0.0:
		var s := monster.position - pemain.position
		var lokal: Vector3 = Basis(Vector3.UP, -pemain.yaw.rotation.y) * s
		hud.panah.rotation = atan2(lokal.x, -lokal.z)
