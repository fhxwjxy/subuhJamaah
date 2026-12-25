"""
A-06  GENERATOR  (Level 2 - ruang generator)
Cara pakai :  python generator.py   ->  menghasilkan ../models/generator.glb

Fungsi di game: sumber listrik untuk radio. Menyala saat tuas ditarik
(skrip Godot: generator.gd). Ukuran dalam METER, sumbu Y = atas,
sisi depan model menghadap +Z.
"""
from pustaka_3d import (balok, silinder, bahan, Bagian, simpan_glb,
                        gabung, translasi, rotasi_x, rotasi_z)

# ---- Bahan / warna --------------------------------------------------------
KUNING   = bahan(0.85, 0.65, 0.10, metalik=0.3, kasar=0.6)   # badan generator
BAJA     = bahan(0.55, 0.57, 0.60, metalik=0.8, kasar=0.4)   # tabung mesin
HITAM    = bahan(0.08, 0.08, 0.09, metalik=0.5, kasar=0.7)   # rangka, knalpot
MERAH    = bahan(0.75, 0.10, 0.08)                           # tombol

# ---- Satu bagian saja ("Badan") karena seluruh benda bergetar bersama --
g = Bagian("Badan")

# 1) Rangka dasar. balok(lebar X, tinggi Y, dalam Z) selalu dibuat di pusat (0,0,0),
#    jadi kita GESER (translasi) naik setengah tingginya agar alasnya menyentuh lantai y=0.
g.tambah(balok(2.0, 0.2, 1.0), HITAM, translasi(0, 0.1, 0))

# 2) Badan utama, bertumpu di atas rangka (alas rangka 0.2 + setengah badan 0.45 = 0.65)
g.tambah(balok(1.8, 0.9, 0.8), KUNING, translasi(0, 0.65, 0))

# 3) Tabung mesin di atas badan. silinder() sumbunya searah Y (tegak),
#    kita ingin ROTASI 90 derajat mengelilingi sumbu Z agar berbaring searah X.
#    Urutan gabung dibaca kanan->kiri: putar dulu, baru geser ke posisinya.
g.tambah(silinder(0.30, 1.4, 24), BAJA,
         gabung(translasi(0, 1.40, 0), rotasi_z(90)))

# 4) Cerobong knalpot (tegak, tidak perlu diputar, cukup digeser)
g.tambah(silinder(0.07, 0.5, 12), HITAM, translasi(0.65, 1.35, -0.2))

# 5) Panel kecil di sisi depan (+Z) badan + tombol merah.
g.tambah(balok(0.6, 0.3, 0.04), HITAM, translasi(-0.4, 0.75, 0.42))
#    Tombol: silinder tegak diputar 90 derajat mengelilingi X agar sumbunya menghadap +Z (ke depan).
g.tambah(silinder(0.05, 0.05, 12), MERAH,
         gabung(translasi(-0.55, 0.75, 0.46), rotasi_x(90)))
g.tambah(silinder(0.05, 0.05, 12), MERAH,
         gabung(translasi(-0.25, 0.75, 0.46), rotasi_x(90)))

simpan_glb("generator", [g], "generator.glb")
