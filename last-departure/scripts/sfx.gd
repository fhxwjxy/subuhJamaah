extends Node
## Pemutar suara. Semua berkas dibuat oleh assets/audio/buat_audio.py


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS


func stream(nama: String, ulang := false) -> AudioStream:
	var path := "res://assets/audio/%s.wav" % nama
	if not ResourceLoader.exists(path):
		return null
	var s: AudioStreamWAV = load(path)
	if ulang:
		s = s.duplicate()
		s.loop_mode = AudioStreamWAV.LOOP_FORWARD
		s.loop_end = int(s.get_length() * s.mix_rate)
	return s


## Suara 2D (antarmuka, musik, suasana).
func main(nama: String, db := 0.0, ulang := false, induk: Node = null) -> AudioStreamPlayer:
	var p := AudioStreamPlayer.new()
	p.stream = stream(nama, ulang)
	p.volume_db = db
	(induk if induk else self).add_child(p)
	p.play()
	if not ulang:
		p.finished.connect(p.queue_free)
	return p


## Suara 3D yang punya posisi di dunia.
func main_3d(induk: Node3D, nama: String, db := 0.0, ulang := false, jarak := 30.0) -> AudioStreamPlayer3D:
	var p := AudioStreamPlayer3D.new()
	p.stream = stream(nama, ulang)
	p.volume_db = db
	p.max_distance = jarak
	p.unit_size = 6.0
	induk.add_child(p)
	p.play()
	if not ulang:
		p.finished.connect(p.queue_free)
	return p
