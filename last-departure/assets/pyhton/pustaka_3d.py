import json
import math
import os
import struct

def identitas():
    return [[1, 0, 0, 0],
            [0, 1, 0, 0],
            [0, 0, 1, 0],
            [0, 0, 0, 1]]


def translasi(tx, ty, tz):
    return [[1, 0, 0, tx],
            [0, 1, 0, ty],
            [0, 0, 1, tz],
            [0, 0, 0, 1]]


def skala(sx, sy, sz):
    return [[sx, 0, 0, 0],
            [0, sy, 0, 0],
            [0, 0, sz, 0],
            [0, 0, 0, 1]]


def rotasi_x(derajat):
    c, s = math.cos(math.radians(derajat)), math.sin(math.radians(derajat))
    return [[1, 0, 0, 0],
            [0, c, -s, 0],
            [0, s, c, 0],
            [0, 0, 0, 1]]


def rotasi_y(derajat):
    c, s = math.cos(math.radians(derajat)), math.sin(math.radians(derajat))
    return [[c, 0, s, 0],
            [0, 1, 0, 0],
            [-s, 0, c, 0],
            [0, 0, 0, 1]]


def rotasi_z(derajat):
    c, s = math.cos(math.radians(derajat)), math.sin(math.radians(derajat))
    return [[c, -s, 0, 0],
            [s, c, 0, 0],
            [0, 0, 1, 0],
            [0, 0, 0, 1]]


def kali(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)]
            for i in range(4)]


def gabung(*matriks):
    hasil = identitas()
    for m in matriks:
        hasil = kali(hasil, m)
    return hasil


def terapkan(m, titik):
    x, y, z = titik
    v = (x, y, z, 1)                      # koordinat homogen
    return tuple(sum(m[i][k] * v[k] for k in range(4)) for i in range(3))


def _quad(a, b, c, d):
    return [(a, b, c), (a, c, d)]


def balok(lebar, tinggi, dalam):
    x, y, z = lebar / 2, tinggi / 2, dalam / 2
    segitiga = []
    segitiga += _quad((x, -y, z), (x, -y, -z), (x, y, -z), (x, y, z))        # sisi +X
    segitiga += _quad((-x, -y, -z), (-x, -y, z), (-x, y, z), (-x, y, -z))    # sisi -X
    segitiga += _quad((-x, y, z), (x, y, z), (x, y, -z), (-x, y, -z))        # sisi atas (+Y)
    segitiga += _quad((-x, -y, -z), (x, -y, -z), (x, -y, z), (-x, -y, z))    # sisi bawah (-Y)
    segitiga += _quad((-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z))        # sisi depan (+Z)
    segitiga += _quad((x, -y, -z), (-x, -y, -z), (-x, y, -z), (x, y, -z))    # sisi belakang (-Z)
    return segitiga


def silinder(jari_jari, tinggi, sisi=20):
    h = tinggi / 2
    segitiga = []
    for i in range(sisi):
        a0 = 2 * math.pi * i / sisi
        a1 = 2 * math.pi * (i + 1) / sisi
        x0, z0 = jari_jari * math.cos(a0), jari_jari * math.sin(a0)
        x1, z1 = jari_jari * math.cos(a1), jari_jari * math.sin(a1)
        # dinding samping
        segitiga += _quad((x1, -h, z1), (x0, -h, z0), (x0, h, z0), (x1, h, z1))
        # tutup atas dan tutup bawah
        segitiga.append(((0, h, 0), (x1, h, z1), (x0, h, z0)))
        segitiga.append(((0, -h, 0), (x0, -h, z0), (x1, -h, z1)))
    return segitiga


def transformasi_mesh(mesh, m):
    """Menerapkan matriks m ke SEMUA titik pada sebuah mesh."""
    return [tuple(terapkan(m, p) for p in segitiga) for segitiga in mesh]


def bahan(r, g, b, a=1.0, metalik=0.0, kasar=0.8, cahaya=(0, 0, 0)):
    return {"warna": [r, g, b, a], "metalik": metalik, "kasar": kasar, "cahaya": list(cahaya)}


class Bagian:
    def __init__(self, nama, posisi=(0.0, 0.0, 0.0)):
        self.nama = nama
        self.posisi = posisi
        self.potongan = []          # daftar (mesh, bahan)

    def tambah(self, mesh, bahan_pakai, matriks=None):
        """Menambah sebuah bentuk. Jika 'matriks' diberikan, bentuk ditransformasi dulu."""
        if matriks is not None:
            mesh = transformasi_mesh(mesh, matriks)
        self.potongan.append((mesh, bahan_pakai))
        return self


def _normal_segitiga(p0, p1, p2):
    ux, uy, uz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    vx, vy, vz = p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2]
    nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
    panjang = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
    return (nx / panjang, ny / panjang, nz / panjang)


def simpan_glb(nama_model, daftar_bagian, nama_berkas):
    daftar_bahan = []                # semua bahan unik
    def indeks_bahan(b):
        if b not in daftar_bahan:
            daftar_bahan.append(b)
        return daftar_bahan.index(b)

    biner = bytearray()
    buffer_views, accessors, meshes, nodes = [], [], [], []

    for bagian in daftar_bagian:
        primitif = []
        for mesh, b in bagian.potongan:
            posisi, normal = [], []
            for tri in mesh:
                n = _normal_segitiga(*tri)     # flat shading: 1 normal per segitiga
                for p in tri:
                    posisi.append(p)
                    normal.append(n)

            ids = {}
            for nama_atribut, data in (("POSITION", posisi), ("NORMAL", normal)):
                mulai = len(biner)
                for v in data:
                    biner += struct.pack("<3f", *v)
                buffer_views.append({"buffer": 0, "byteOffset": mulai,
                                     "byteLength": len(biner) - mulai, "target": 34962})
                acc = {"bufferView": len(buffer_views) - 1, "componentType": 5126,
                       "count": len(data), "type": "VEC3"}
                if nama_atribut == "POSITION":       # glTF mewajibkan min/max untuk POSITION
                    acc["min"] = [min(v[i] for v in data) for i in range(3)]
                    acc["max"] = [max(v[i] for v in data) for i in range(3)]
                accessors.append(acc)
                ids[nama_atribut] = len(accessors) - 1

            primitif.append({"attributes": ids, "material": indeks_bahan(b), "mode": 4})

        meshes.append({"name": bagian.nama, "primitives": primitif})
        nodes.append({"name": bagian.nama, "mesh": len(meshes) - 1,
                      "translation": list(bagian.posisi)})

    # node akar (indeks terakhir) menampung semua bagian sebagai anak
    nodes.append({"name": nama_model, "children": list(range(len(daftar_bagian)))})

    materials = []
    for b in daftar_bahan:
        m = {"pbrMetallicRoughness": {"baseColorFactor": b["warna"],
                                      "metallicFactor": b["metalik"],
                                      "roughnessFactor": b["kasar"]}}
        if any(b["cahaya"]):
            m["emissiveFactor"] = b["cahaya"]
        if b["warna"][3] < 1.0:
            m["alphaMode"] = "BLEND"
            m["doubleSided"] = True
        materials.append(m)

    gltf = {"asset": {"version": "2.0", "generator": "pustaka_3d.py (Last Departure)"},
            "scene": 0, "scenes": [{"nodes": [len(nodes) - 1]}],
            "nodes": nodes, "meshes": meshes, "materials": materials,
            "accessors": accessors, "bufferViews": buffer_views,
            "buffers": [{"byteLength": len(biner)}]}

    json_bytes = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    json_bytes += b" " * (-len(json_bytes) % 4)          # panjang chunk harus kelipatan 4
    biner += b"\x00" * (-len(biner) % 4)
    total = 12 + 8 + len(json_bytes) + 8 + len(biner)

    folder_skrip = os.path.dirname(os.path.abspath(__file__))
    folder_hasil = os.path.join(folder_skrip, "..", "models")
    os.makedirs(folder_hasil, exist_ok=True)
    path = os.path.normpath(os.path.join(folder_hasil, nama_berkas))

    with open(path, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, total))            # header GLB
        f.write(struct.pack("<I4s", len(json_bytes), b"JSON") + json_bytes)
        f.write(struct.pack("<I4s", len(biner), b"BIN\x00") + bytes(biner))

    jumlah_segitiga = sum(len(m) for b in daftar_bagian for m, _ in b.potongan)
    print(f"[OK] {nama_berkas}: {len(daftar_bagian)} bagian, {jumlah_segitiga} segitiga -> {path}")
    return path
