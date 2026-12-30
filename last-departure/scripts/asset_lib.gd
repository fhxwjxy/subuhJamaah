class_name AssetLib
## Memuat 10 aset .glb buatan Python. Kalau berkas tidak ada, muncul kotak ungu.

const DIR := "res://assets/exported/"
const BERKAS := {
	"gerbang": ["GerbangTiket.glb"],                                   # A-01
	"mesin_tiket": ["MesinTiket.glb"],                                 # A-02
	"bangku": ["BangkuStasiun.glb"],                                   # A-03
	"papan": ["A04_Papan_Petunjuk.glb"],                               # A-04
	"monster": ["Monster.glb", "monster.glb"],                         # A-05
	"generator": ["Generator.glb"],                                    # A-06
	"tuas": ["tuas_generator.glb", "Tuas_generator.glb"],              # A-07
	"radio": ["radio_komunikasi.glb", "Radio_komunikasi.glb"],         # A-08
	"panel": ["panel_pengendali.glb", "Panel_pengendali.glb"],         # A-09
	"pintu_kaca": ["pintu_kaca_peron.glb", "Pintu_kaca_peron.glb"],    # A-10
}


static func buat(id: String) -> Node3D:
	for nama in BERKAS[id]:
		if ResourceLoader.exists(DIR + nama):
			return (load(DIR + nama) as PackedScene).instantiate()
	push_warning("Aset belum ada: " + id)
	var m := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = Vector3.ONE
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color.MAGENTA
	box.material = mat
	m.mesh = box
	m.position.y = 0.5
	var n := Node3D.new()
	n.add_child(m)
	return n


## Kotak pembatas gabungan seluruh mesh di dalam node (koordinat lokal node).
static func aabb(node: Node3D) -> AABB:
	var hasil := AABB()
	var pertama := true
	for m in node.find_children("*", "MeshInstance3D", true, false):
		var t: Transform3D = m.transform
		var p: Node = m.get_parent()
		while p != node:
			t = (p as Node3D).transform * t
			p = p.get_parent()
		var kotak: AABB = t * (m as MeshInstance3D).get_aabb()
		hasil = kotak if pertama else hasil.merge(kotak)
		pertama = false
	return hasil
