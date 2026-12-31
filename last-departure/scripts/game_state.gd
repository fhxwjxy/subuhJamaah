extends Node
## Data yang bertahan antar level: nyawa, level aktif, inventaris, checkpoint.

const MAX_NYAWA := 3

var level := 1
var nyawa := MAX_NYAWA
var inventaris := {"adrenalin": 0, "detector": 0, "medkit": 0}
var item_diambil: Array[String] = []
var _simpan_inventaris := {}
var _simpan_item: Array[String] = []


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	var tombol := {
		"maju": [KEY_W], "mundur": [KEY_S], "kiri": [KEY_A], "kanan": [KEY_D],
		"lari": [KEY_SHIFT], "jongkok": [KEY_CTRL, KEY_C], "interaksi": [KEY_E],
		"senter": [KEY_F], "item_1": [KEY_1], "item_2": [KEY_2], "item_3": [KEY_3],
		"jeda": [KEY_ESCAPE],
		"lihat_kiri": [KEY_LEFT], "lihat_kanan": [KEY_RIGHT],
		"lihat_atas": [KEY_UP], "lihat_bawah": [KEY_DOWN],
	}
	for aksi in tombol:
		if not InputMap.has_action(aksi):
			InputMap.add_action(aksi)
			for kode in tombol[aksi]:
				var e := InputEventKey.new()
				e.physical_keycode = kode
				InputMap.action_add_event(aksi, e)


func permainan_baru() -> void:
	nyawa = MAX_NYAWA
	inventaris = {"adrenalin": 0, "detector": 0, "medkit": 0}
	item_diambil = []
	mulai_level(1)


## Checkpoint: kondisi inventaris disimpan di awal setiap level.
func mulai_level(n: int) -> void:
	level = n
	_simpan_inventaris = inventaris.duplicate()
	_simpan_item = item_diambil.duplicate()


## Mengembalikan true kalau masih ada nyawa.
func tertangkap() -> bool:
	nyawa -= 1
	inventaris = _simpan_inventaris.duplicate()
	item_diambil = _simpan_item.duplicate()
	return nyawa > 0
