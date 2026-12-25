"""
A-08  RADIO KOMUNIKASI  (Level 1-2 - ruang radio)
Cara pakai :  python radio_komunikasi.py   ->  ../models/radio_komunikasi.glb

Fungsi di game: alat mengirim sinyal bantuan (skrip Godot: radio.gd).
Bagian "Lampu" dipisah agar warnanya bisa diganti saat listrik menyala.
Sisi depan radio menghadap +Z.
"""
from pustaka_3d import (balok, silinder, bahan, Bagian, simpan_glb,
                        gabung, translasi, rotasi_x, rotasi_z)

HIJAU  = bahan(0.25, 0.33, 0.22, kasar=0.7)             # badan radio (hijau militer)
HITAM  = bahan(0.06, 0.06, 0.07, kasar=0.6)
ABU    = bahan(0.60, 0.62, 0.64, metalik=0.7, kasar=0.4)
LAMPU_MATI = bahan(0.25, 0.04, 0.04)                    # merah gelap = radio mati

body = Bagian("Badan")
# Badan radio. Alas menyentuh y=0 -> geser naik setengah tinggi (0.30/2 = 0.15)
body.tambah(balok(0.50, 0.30, 0.20), HIJAU, translasi(0, 0.15, 0))
# Speaker di depan (+Z). Ditempel di permukaan depan: z = 0.10 (setengah dalam badan)
body.tambah(balok(0.22, 0.20, 0.01), HITAM, translasi(-0.10, 0.15, 0.105))
# Dua knob: silinder diputar 90 derajat mengelilingi X agar menghadap depan (+Z)
body.tambah(silinder(0.035, 0.03, 14), ABU, gabung(translasi(0.12, 0.20, 0.11), rotasi_x(90)))
body.tambah(silinder(0.035, 0.03, 14), ABU, gabung(translasi(0.12, 0.09, 0.11), rotasi_x(90)))
# Gagang di atas
body.tambah(balok(0.30, 0.03, 0.03), HITAM, translasi(0, 0.315, 0))
# Antena: batang tegak yang DIMIRINGKAN 15 derajat (rotasi sumbu Z).
# Urutan: geser batang agar pangkalnya di titik asal -> putar -> geser ke tempat pemasangan.
body.tambah(silinder(0.008, 0.45, 8), ABU,
            gabung(translasi(0.20, 0.30, -0.05), rotasi_z(-15), translasi(0, 0.225, 0)))

# Lampu indikator (node sendiri). Diletakkan di sudut kiri atas depan badan.
lampu = Bagian("Lampu", posisi=(0.18, 0.26, 0.105))
lampu.tambah(balok(0.04, 0.04, 0.02), LAMPU_MATI)

simpan_glb("radio_komunikasi", [body, lampu], "radio_komunikasi.glb")
