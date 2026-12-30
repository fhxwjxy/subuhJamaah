extends Control

const KONTROL := """W A S D : bergerak        Mouse / tombol panah : melihat
Shift : lari        Ctrl atau C : jongkok (lebih senyap)
E : interaksi        F : senter        Esc : jeda
1 : Adrenaline        2 : Creature Detector        3 : Medical Kit"""

var _hud: CanvasLayer


func _ready() -> void:
	get_tree().paused = false
	Sfx.main("suasana", -10.0, true, self)
	_hud = preload("res://scripts/hud.gd").new()
	add_child(_hud)
	for anak in _hud.get_children():
		anak.visible = false
	_menu()


func _menu() -> void:
	_hud.layar("LAST DEPARTURE", "Kereta terakhir tidak akan menunggu.\nTim subuhJamaah", [
		["Mulai", _mulai],
		["Kontrol", func() -> void: _hud.layar("Kontrol", KONTROL, [["Kembali", _menu]], 1.0)],
		["Keluar", func() -> void: get_tree().quit()],
	], 1.0)


func _mulai() -> void:
	GameState.permainan_baru()
	get_tree().change_scene_to_file("res://scenes/game.tscn")
