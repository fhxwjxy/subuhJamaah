from pustaka_3d import balok, bahan, Bagian, simpan_glb, translasi

RANGKA = bahan(0.20, 0.22, 0.25, metalik=0.7, kasar=0.4)
KACA   = bahan(0.55, 0.80, 0.90, a=0.28, kasar=0.05)          # transparan
STRIP  = bahan(0.90, 0.75, 0.05)                              # garis kuning keselamatan
KUNING_GELAP = bahan(0.20, 0.17, 0.02)

LEBAR_KACA = 0.98
TINGGI_KACA = 2.15
TEBAL_KACA = 0.03
Y_KACA = 0.05 + TINGGI_KACA / 2        # kaca bertumpu di atas rel bawah (0.05)

# ---- Rangka + kaca tetap (diam) -------------------------------------------
rangka = Bagian("Rangka")
rangka.tambah(balok(0.12, 2.40, 0.15), RANGKA, translasi(-2.04, 1.20, 0))    # tiang kiri
rangka.tambah(balok(0.12, 2.40, 0.15), RANGKA, translasi(2.04, 1.20, 0))     # tiang kanan
rangka.tambah(balok(4.20, 0.20, 0.15), RANGKA, translasi(0, 2.30, 0))        # balok atas
rangka.tambah(balok(4.20, 0.05, 0.15), RANGKA, translasi(0, 0.025, 0))       # rel bawah
# Kaca tetap kiri dan kanan (di belakang jalur kaca geser: z = -0.03)
for x in (-1.49, 1.49):
    rangka.tambah(balok(LEBAR_KACA, TINGGI_KACA, TEBAL_KACA), KACA, translasi(x, Y_KACA, -0.03))

# ---- Dua kaca geser. posisi = letak awal (tertutup) -----------------------
def buat_pintu(nama, x):
    p = Bagian(nama, posisi=(x, Y_KACA, 0.045))        # z = 0.045: di depan kaca tetap
    p.tambah(balok(LEBAR_KACA, TINGGI_KACA, TEBAL_KACA), KACA)
    # Garis kuning peringatan setinggi pinggang, ditempel di permukaan depan kaca
    p.tambah(balok(LEBAR_KACA, 0.06, TEBAL_KACA + 0.004), STRIP, translasi(0, 0.0, 0))
    return p

simpan_glb("pintu_kaca_peron",
           [rangka, buat_pintu("PintuKiri", -0.5), buat_pintu("PintuKanan", 0.5)],
           "pintu_kaca_peron.glb")
