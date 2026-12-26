from pustaka_3d import balok, silinder, bahan, Bagian, simpan_glb, gabung, translasi, rotasi_x

ABU      = bahan(0.30, 0.34, 0.38, metalik=0.5, kasar=0.5)
HITAM    = bahan(0.05, 0.05, 0.06, metalik=0.3, kasar=0.6)
LAYAR_OFF = bahan(0.35, 0.05, 0.05, cahaya=(0.25, 0.02, 0.02))     # merah redup = belum aktif
HIJAU    = bahan(0.10, 0.65, 0.20)
KUNING   = bahan(0.85, 0.70, 0.10)
MERAH    = bahan(0.75, 0.08, 0.06)

KEMIRINGAN = 30                                # derajat

# Matriks yang menempatkan pusat pelat konsol di atas badan, lalu memiringkannya.
# Dibaca kanan->kiri: putar 30 derajat dulu (di titik asal), baru geser ke atas badan.
M_konsol = gabung(translasi(0, 1.05, 0.0), rotasi_x(KEMIRINGAN))

# ---- Badan (tidak miring) + pelat miring ----------------------------------
badan = Bagian("Badan")
badan.tambah(balok(0.60, 1.00, 0.40), ABU, translasi(0, 0.50, -0.02))      # lemari penopang
badan.tambah(balok(0.64, 0.05, 0.38), HITAM, M_konsol)                     # pelat konsol miring
# Tiga tombol di atas pelat. Posisi (x, y=permukaan pelat, z) ADALAH koordinat lokal pelat.
# y lokal = 0.05/2 + setengah tinggi tombol (0.02/2) = 0.035
for x, warna in ((-0.18, HIJAU), (0.0, KUNING), (0.18, MERAH)):
    badan.tambah(silinder(0.035, 0.02, 12), warna, gabung(M_konsol, translasi(x, 0.035, 0.12)))

# ---- Layar (node sendiri) -------------------------------------------------
# Layar ikut miring dengan pelat: letak lokal (0, 0.027, -0.05) dibawa oleh M_konsol.
layar = Bagian("Layar")
layar.tambah(balok(0.44, 0.01, 0.20), LAYAR_OFF, gabung(M_konsol, translasi(0, 0.03, -0.06)))

simpan_glb("panel_pengendali", [badan, layar], "panel_pengendali.glb")
