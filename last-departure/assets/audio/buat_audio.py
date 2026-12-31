"""Membuat semua efek suara Last Departure dengan Python (tanpa library tambahan).
Jalankan:  python buat_audio.py
Tidak ada suara unduhan, jadi tidak ada urusan lisensi."""
import math
import os
import random
import struct
import wave

RATE = 22050
FOLDER = os.path.dirname(os.path.abspath(__file__))
random.seed(7)


def simpan(nama, data):
    puncak = max(1.0, max(abs(v) for v in data))
    with wave.open(os.path.join(FOLDER, nama + ".wav"), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes(b"".join(struct.pack("<h", int(v / puncak * 30000)) for v in data))
    print("[OK]", nama + ".wav")


def bunyi(detik, fungsi):
    return [fungsi(i / RATE) for i in range(int(detik * RATE))]


def halus(data, k):
    """Low-pass sederhana: makin besar k makin teredam."""
    y, hasil = 0.0, []
    for v in data:
        y += (v - y) / k
        hasil.append(y)
    return hasil


def noise(detik, k=1.0, amp=lambda t: 1.0):
    n = halus([random.uniform(-1, 1) for _ in range(int(detik * RATE))], k)
    return [v * amp(i / RATE) for i, v in enumerate(n)]


def sinus(f, t):
    return math.sin(2 * math.pi * f * t)


def campur(*daftar):
    return [sum(d[i] if i < len(d) else 0.0 for d in daftar) for i in range(max(map(len, daftar)))]


def skala(data, s):
    return [v * s for v in data]


def luruh(k):
    return lambda t: math.exp(-t * k)


# langkah kaki tiga permukaan
simpan("langkah_ubin", campur(noise(0.14, 3, luruh(35)), bunyi(0.14, lambda t: 0.3 * sinus(140, t) * math.exp(-t * 40))))
simpan("langkah_besi", campur(noise(0.25, 2, luruh(30)),
       bunyi(0.25, lambda t: (0.5 * sinus(410, t) + 0.3 * sinus(1130, t)) * math.exp(-t * 18))))
simpan("langkah_beton", noise(0.18, 8, luruh(25)))

# suasana stasiun (loop 8 detik) : dengung + angin lorong
angin = noise(8, 60)
simpan("suasana", [0.35 * sinus(50, i / RATE) + 0.2 * sinus(75, i / RATE)
                   + angin[i] * 3 * (0.6 + 0.4 * sinus(0.25, i / RATE)) for i in range(len(angin))])

# generator (loop 2 detik)
deru = noise(2, 10)
simpan("generator", [0.5 * sinus(60, i / RATE) + 0.3 * sinus(121, i / RATE)
                     + deru[i] * (0.8 + 0.8 * max(0, sinus(12, i / RATE))) for i in range(len(deru))])

# makhluk
kasar = noise(1.1, 6)
simpan("geram", [(sinus(70 + 12 * sinus(5, i / RATE), i / RATE) * 0.7 + kasar[i] * 1.5)
                 * math.sin(math.pi * i / len(kasar)) for i in range(len(kasar))])
jerit = noise(0.9, 2)
simpan("teriak", [(sinus(420 + 260 * sinus(9, i / RATE), i / RATE) + jerit[i])
                  * math.sin(math.pi * i / len(jerit)) for i in range(len(jerit))])
simpan("tertangkap", campur(noise(1.2, 3, luruh(3)), bunyi(1.2, lambda t: sinus(90 - 40 * t, t) * math.exp(-t * 2))))

# interaksi
simpan("pintu", campur(noise(0.9, 12, lambda t: math.sin(math.pi * t / 0.9)),
                       bunyi(0.9, lambda t: 0.15 * sinus(95, t))))
simpan("tuas", campur(noise(0.3, 2, luruh(20)), bunyi(0.3, lambda t: sinus(220, t) * math.exp(-t * 15))))
simpan("klik", noise(0.04, 1, luruh(90)))
simpan("ambil", bunyi(0.25, lambda t: sinus(660 if t < 0.1 else 990, t) * math.exp(-t * 8)))
simpan("item", bunyi(0.5, lambda t: sinus(300 + 900 * t, t) * math.exp(-t * 4)))
simpan("statik", campur(noise(1.6, 1.5, lambda t: 0.6),
                        bunyi(1.6, lambda t: 0.5 * sinus(880, t) if int(t * 8) % 3 == 0 else 0.0)))
simpan("kereta", campur(noise(5, 25, lambda t: min(1.0, t / 2.0) * 3),
                        bunyi(5, lambda t: (0.4 * sinus(311, t) + 0.4 * sinus(370, t)) if t < 1.4 else 0.0)))
simpan("menang", bunyi(2.4, lambda t: sinus([392, 494, 587, 784][min(3, int(t * 3))], t) * math.exp(-max(0, t - 1) * 2)))
