class_name Interactable
extends StaticBody3D
## Kotak tak terlihat yang bisa dibidik RayCast3D. Teks & aksinya diisi oleh game.gd

var teks: Callable     # () -> String
var aksi: Callable     # () -> void


static func buat(induk: Node, titik: Vector3, ukuran: Vector3, teks_fn: Callable, aksi_fn: Callable) -> Interactable:
	var i := Interactable.new()
	i.collision_layer = 4
	i.collision_mask = 0
	i.position = titik
	var bentuk := CollisionShape3D.new()
	var bs := BoxShape3D.new()
	bs.size = ukuran
	bentuk.shape = bs
	i.add_child(bentuk)
	i.teks = teks_fn
	i.aksi = aksi_fn
	i.add_to_group("interaksi")
	induk.add_child(i)
	return i


func hapus() -> void:
	remove_from_group("interaksi")
	queue_free()
