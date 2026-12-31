extends CanvasLayer
## HUD, menu jeda, layar Game Over dan Mission Completed.

var lbl_status: Label
var lbl_tujuan: Label
var lbl_prompt: Label
var lbl_pesan: Label
var lbl_item: Label
var lbl_bahaya: Label
var panah: Polygon2D
var stamina: ProgressBar
var _layar: Control
var _waktu_pesan := 0.0


func _ready() -> void:
	layer = 5
	lbl_status = _label(Control.PRESET_TOP_LEFT, 20)
	lbl_tujuan = _label(Control.PRESET_TOP_WIDE, 22)
	lbl_item = _label(Control.PRESET_BOTTOM_LEFT, 18)
	lbl_prompt = _label(Control.PRESET_CENTER, 22)
	lbl_prompt.position.y += 60
	lbl_pesan = _label(Control.PRESET_BOTTOM_WIDE, 20)
	lbl_pesan.position.y -= 90
	lbl_bahaya = _label(Control.PRESET_TOP_RIGHT, 22)
	var titik := _label(Control.PRESET_CENTER, 22)
	titik.text = "+"

	stamina = ProgressBar.new()
	stamina.show_percentage = false
	stamina.max_value = 1.0
	stamina.step = 0.01
	stamina.set_anchors_preset(Control.PRESET_TOP_LEFT)
	stamina.position = Vector2(20, 52)
	stamina.size = Vector2(180, 10)
	add_child(stamina)

	panah = Polygon2D.new()
	panah.polygon = PackedVector2Array([Vector2(0, -130), Vector2(-14, -100), Vector2(14, -100)])
	panah.color = Color(1.0, 0.2, 0.15, 0.9)
	panah.visible = false
	add_child(panah)


func _label(preset: int, ukuran: int) -> Label:
	var l := Label.new()
	l.add_theme_font_size_override("font_size", ukuran)
	l.add_theme_color_override("font_outline_color", Color.BLACK)
	l.add_theme_constant_override("outline_size", 6)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(l)
	l.set_anchors_and_offsets_preset(preset, Control.PRESET_MODE_MINSIZE, 20)
	l.grow_horizontal = Control.GROW_DIRECTION_BOTH
	l.grow_vertical = Control.GROW_DIRECTION_BOTH
	if preset == Control.PRESET_TOP_LEFT:
		l.grow_horizontal = Control.GROW_DIRECTION_END
		l.grow_vertical = Control.GROW_DIRECTION_END
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	if preset == Control.PRESET_BOTTOM_LEFT:
		l.grow_horizontal = Control.GROW_DIRECTION_END
		l.grow_vertical = Control.GROW_DIRECTION_BEGIN
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	if preset == Control.PRESET_TOP_RIGHT:
		l.grow_horizontal = Control.GROW_DIRECTION_BEGIN
		l.grow_vertical = Control.GROW_DIRECTION_END
	if preset == Control.PRESET_TOP_WIDE:
		l.grow_vertical = Control.GROW_DIRECTION_END
		l.offset_top = 70
	if preset == Control.PRESET_BOTTOM_WIDE:
		l.grow_vertical = Control.GROW_DIRECTION_BEGIN
	return l


func pesan(teks: String, detik := 4.0) -> void:
	lbl_pesan.text = teks
	_waktu_pesan = detik


func _process(delta: float) -> void:
	panah.position = get_viewport().get_visible_rect().size / 2.0
	if not get_tree().paused:
		_waktu_pesan -= delta
		if _waktu_pesan <= 0.0:
			lbl_pesan.text = ""


## Layar penuh dengan judul dan tombol. tombol = [[teks, Callable], ...]
func layar(judul: String, isi: String, tombol: Array, gelap := 0.82) -> void:
	tutup_layar()
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_layar = ColorRect.new()
	_layar.color = Color(0.02, 0.04, 0.05, gelap)
	add_child(_layar)
	_layar.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var tengah := CenterContainer.new()
	_layar.add_child(tengah)
	tengah.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var kotak := VBoxContainer.new()
	kotak.add_theme_constant_override("separation", 14)
	tengah.add_child(kotak)
	for data in [[judul, 48], [isi, 20]]:
		var l := Label.new()
		l.text = data[0]
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		l.add_theme_font_size_override("font_size", data[1])
		kotak.add_child(l)
	for t in tombol:
		var b := Button.new()
		b.text = t[0]
		b.custom_minimum_size = Vector2(280, 46)
		b.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
		b.pressed.connect(t[1])
		kotak.add_child(b)


func tutup_layar() -> void:
	if _layar:
		_layar.queue_free()
		_layar = null


func ada_layar() -> bool:
	return _layar != null
