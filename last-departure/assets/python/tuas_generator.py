"""
A-07  TUAS GENERATOR  (Level 2 - ruang generator)
Cara pakai :  python tuas_generator.py   ->  ../models/tuas_generator.glb

Objek interaksi: pemain menarik tuas -> generator menyala (skrip Godot:
tuas_generator.gd). Model dibagi 2 bagian:
   "Dudukan" : kotak penopang, DIAM.
   "Tuas"    : batang + bola merah, BERGERAK (diputar di Godot).

KUNCI PENTING (materi transformasi): titik pusat bagian "Tuas" diletakkan
tepat di poros engsel. Di Godot, rotasi selalu terhadap titik pusat node,
jadi tuas akan berputar di engselnya, bukan di tengah batang.
"""
from pustaka_3d import balok, silinder, bahan, Bagian, simpan_glb, translasi

ABU    = bahan(0.35, 0.37, 0.40, metalik=0.6, kasar=0.5)
HITAM  = bahan(0.07, 0.07, 0.08, metalik=0.4, kasar=0.7)
BAJA   = bahan(0.70, 0.72, 0.75, metalik=0.9, kasar=0.3)
MERAH  = bahan(0.80, 0.08, 0.06)

TINGGI_POROS = 0.30           # tinggi engsel dari lantai (meter)
PANJANG_BATANG = 0.50

# ---- Dudukan (diam) -------------------------------------------------------
dudukan = Bagian("Dudukan")
dudukan.tambah(balok(0.40, 0.05, 0.30), ABU, translasi(0, 0.025, 0))                 # pelat dasar
dudukan.tambah(balok(0.30, 0.25, 0.18), ABU, translasi(0, 0.05 + 0.125, 0))          # rumah tuas
dudukan.tambah(balok(0.06, 0.02, 0.20), HITAM, translasi(0, 0.30, 0))                # celah tuas di atas rumah

# ---- Tuas (bergerak). posisi = letak poros terhadap model -----------------
tuas = Bagian("Tuas", posisi=(0.0, TINGGI_POROS, 0.0))
# Batang dibuat berpusat di (0,0,0) lalu digeser NAIK setengah panjangnya,
# sehingga pangkal batang tepat di titik poros (0,0,0) milik node "Tuas".
tuas.tambah(silinder(0.025, PANJANG_BATANG, 12), BAJA, translasi(0, PANJANG_BATANG / 2, 0))
# Bola/knob merah di ujung batang
tuas.tambah(silinder(0.05, 0.12, 14), MERAH, translasi(0, PANJANG_BATANG + 0.06, 0))

simpan_glb("tuas_generator", [dudukan, tuas], "tuas_generator.glb")
