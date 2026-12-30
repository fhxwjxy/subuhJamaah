from math import radians, sin, cos
import os
import bpy

ASSET_NAME = "RadioKomunikasi"
EXPORT_FILENAME = "Radio_komunikasi.glb"

def reset_scene():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh, do_unlink=True)
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat, do_unlink=True)

def G(x, y, z):
    """Titik koordinat game (x, y-atas, z-depan) -> koordinat Blender."""
    return (x, -z, y)


def get_or_create_material(name, rgba, metallic=0.0, roughness=0.5,
                           emisi=None, kuat_emisi=1.0, alpha=None):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
        if emisi is not None:
            # nama input emisi berbeda antar versi Blender (4.x: "Emission Color")
            for kunci in ("Emission Color", "Emission"):
                soket = bsdf.inputs.get(kunci)
                if soket is not None:
                    soket.default_value = emisi
                    break
            kuat = bsdf.inputs.get("Emission Strength")
            if kuat is not None:
                kuat.default_value = kuat_emisi
        if alpha is not None:
            bsdf.inputs["Alpha"].default_value = alpha
            try:
                mat.blend_method = "BLEND"          # Blender < 4.2
            except Exception:
                pass
            try:
                mat.surface_render_method = "BLENDED"   # Blender >= 4.2
            except Exception:
                pass
    return mat


def halus(obj):
    """Shading halus untuk silinder (opsional; diabaikan jika versi Blender tidak punya)."""
    try:
        bpy.ops.object.shade_smooth_by_angle(angle=radians(35))   # Blender 4.1+
    except Exception:
        try:
            bpy.ops.object.shade_smooth()
            obj.data.use_auto_smooth = True                        # Blender < 4.1
            obj.data.auto_smooth_angle = radians(35)
        except Exception:
            pass


def kosong(induk, nama, pos=(0.0, 0.0, 0.0)):
    """Node kosong (Empty) = 'pegangan' grup. pos = koordinat game LOKAL terhadap induk.
    Dipakai sebagai PIVOT untuk bagian yang digerakkan skrip Godot."""
    o = bpy.data.objects.new(nama, None)
    bpy.context.scene.collection.objects.link(o)
    o.parent = induk
    o.location = G(*pos)
    return o


def kotak(induk, nama, ukuran, pos, rot=(0.0, 0.0, 0.0), mat=None, bevel=0.0):
    """Balok. ukuran = (lebar x, tinggi y, dalam z) dalam meter, pos = PUSAT balok
    (koordinat game lokal terhadap induk), rot = putaran derajat (x, y, z) game."""
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=G(*pos))
    obj = bpy.context.active_object
    obj.name = nama
    obj.data.name = nama
    # Skala (urutan sumbu game -> Blender: x tetap, z game jadi Y Blender, y game jadi Z Blender)
    obj.scale = (ukuran[0], ukuran[2], ukuran[1])
    obj.rotation_euler = (radians(rot[0]), radians(-rot[2]), radians(rot[1]))
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    if bevel > 0.0:
        # sudut membulat tipis agar tepi menangkap cahaya; dibatasi < setengah sisi terkecil
        lebar = min(bevel, min(ukuran) * 0.45)
        mod = obj.modifiers.new("Bevel", "BEVEL")
        mod.width = lebar
        mod.segments = 2
    if mat:
        obj.data.materials.append(mat)
    obj.parent = induk
    return obj


def tabung(induk, nama, radius, panjang, pos, sumbu="y", miring=(0.0, 0.0), mat=None, segmen=24):
    """Silinder. pos = PUSAT silinder (game lokal). sumbu = arah panjang silinder
    di sumbu GAME: "y" (tegak), "x" (mendatar kiri-kanan), "z" (menghadap depan).
    miring = (putar-x, putar-z) derajat game, hanya untuk sumbu "y"."""
    bpy.ops.mesh.primitive_cylinder_add(vertices=segmen, radius=radius, depth=panjang,
                                        location=G(*pos))
    obj = bpy.context.active_object
    obj.name = nama
    obj.data.name = nama
    if sumbu == "x":
        obj.rotation_euler = (0.0, radians(90.0), 0.0)     # sumbu Z-Blender -> +X
    elif sumbu == "z":
        obj.rotation_euler = (radians(90.0), 0.0, 0.0)     # sumbu Z-Blender -> +Z game
    else:
        obj.rotation_euler = (radians(miring[0]), radians(-miring[1]), 0.0)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    halus(obj)
    if mat:
        obj.data.materials.append(mat)
    obj.parent = induk
    return obj


def get_export_path():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    assets_dir = os.path.abspath(os.path.join(script_dir, ".."))
    return os.path.join(assets_dir, "exported", EXPORT_FILENAME)


def ekspor():
    out_path = get_export_path()
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(
        filepath=out_path,
        use_selection=True,
        export_format="GLB",
        export_apply=True,
    )
    print(f"[EXPORT] {out_path}")


def build_and_export():
    reset_scene()
    root = bpy.data.objects.new(ASSET_NAME, None)
    bpy.context.scene.collection.objects.link(root)

    hijau = get_or_create_material("Mat_Radio_Hijau", (0.25, 0.33, 0.22, 1.0), roughness=0.7)
    hijau_gelap = get_or_create_material("Mat_Radio_HijauGelap", (0.16, 0.22, 0.14, 1.0), roughness=0.8)
    hitam = get_or_create_material("Mat_Radio_Hitam", (0.06, 0.06, 0.07, 1.0), roughness=0.6)
    abu = get_or_create_material("Mat_Radio_Abu", (0.60, 0.62, 0.64, 1.0), metallic=0.7, roughness=0.4)
    baja_gelap = get_or_create_material("Mat_Radio_BajaGelap", (0.25, 0.26, 0.28, 1.0), metallic=0.6, roughness=0.5)
    layar = get_or_create_material("Mat_Radio_Layar", (0.05, 0.14, 0.09, 1.0), roughness=0.3)
    kuning = get_or_create_material("Mat_Radio_Kuning", (0.65, 0.50, 0.08, 1.0), roughness=0.6)
    # Lampu indikator: merah gelap = radio mati (radio.gd mengganti warnanya saat menyala)
    lampu_mati = get_or_create_material("Mat_Radio_LampuMati", (0.25, 0.04, 0.04, 1.0), roughness=0.3)

    badan = kosong(root, "Badan")
    # Badan radio 0.50 x 0.30 x 0.20, alas di y=0
    kotak(badan, "Badan_Radio", (0.50, 0.30, 0.20), (0, 0.15, 0), mat=hijau, bevel=0.012)
    kotak(badan, "Alas_Radio", (0.51, 0.04, 0.21), (0, 0.02, 0), mat=hijau_gelap)
    # Speaker (depan = +Z): pelat hitam + 5 bilah kisi
    kotak(badan, "Grill_Speaker", (0.22, 0.20, 0.01), (-0.10, 0.15, 0.105), mat=hitam)
    for i in range(5):
        kotak(badan, f"Bilah_Speaker_{i}", (0.19, 0.012, 0.006), (-0.10, 0.08 + 0.035 * i, 0.113), mat=baja_gelap)
    # Dua knob (silinder menghadap +Z) + tutup hitam
    for i, y in enumerate((0.20, 0.09)):
        tabung(badan, f"Knob_{i}", 0.035, 0.03, (0.12, y, 0.11), sumbu="z", mat=abu, segmen=20)
        tabung(badan, f"Tutup_Knob_{i}", 0.022, 0.01, (0.12, y, 0.13), sumbu="z", mat=hitam, segmen=16)
    # Layar frekuensi + bingkai lampu indikator
    kotak(badan, "Layar_Frekuensi", (0.16, 0.035, 0.008), (-0.10, 0.275, 0.104), mat=layar)
    kotak(badan, "Bingkai_Lampu", (0.055, 0.055, 0.01), (0.18, 0.26, 0.102), mat=hitam)
    # Gagang jinjing di atas: dua tiang + batang
    for i, x in enumerate((-0.13, 0.13)):
        kotak(badan, f"Tiang_Gagang_{i}", (0.03, 0.05, 0.03), (x, 0.325, 0), mat=hitam)
    kotak(badan, "Gagang", (0.30, 0.03, 0.03), (0, 0.355, 0), mat=hitam, bevel=0.005)
    # Antena: dimiringkan 15 derajat mengelilingi sumbu Z (ke arah +X). Pusat silinder
    # = pangkal + (sin15, cos15) * setengah panjang (rotasi 2D sederhana).
    panjang_antena = 0.45
    pangkal = (0.20, 0.30, -0.05)
    sudut = radians(15)
    pusat = (pangkal[0] + sin(sudut) * panjang_antena / 2,
             pangkal[1] + cos(sudut) * panjang_antena / 2,
             pangkal[2])
    tabung(badan, "Dudukan_Antena", 0.02, 0.03, (0.20, 0.315, -0.05), mat=hitam, segmen=12)
    tabung(badan, "Antena", 0.008, panjang_antena, pusat, miring=(0.0, -15.0), mat=abu, segmen=8)
    ujung = (pangkal[0] + sin(sudut) * panjang_antena, pangkal[1] + cos(sudut) * panjang_antena, pangkal[2])
    tabung(badan, "Ujung_Antena", 0.012, 0.02, ujung, miring=(0.0, -15.0), mat=hitam, segmen=8)
    # Detail kecil: pengait baterai, strip stensil, soket daya di sisi kanan
    for i, x in enumerate((-0.17, 0.17)):
        kotak(badan, f"Pengait_{i}", (0.06, 0.04, 0.012), (x, 0.05, 0.104), mat=abu)
    kotak(badan, "Strip_Stensil", (0.10, 0.02, 0.004), (0.02, 0.045, 0.102), mat=kuning)
    tabung(badan, "Soket_Daya", 0.015, 0.02, (0.26, 0.12, 0.0), sumbu="x", mat=hitam, segmen=12)

    # Lampu = SATU mesh sendiri (radio.gd mencari node "Lampu" bertipe MeshInstance3D)
    lampu = kotak(root, "Lampu", (0.04, 0.04, 0.02), (0.18, 0.26, 0.105), mat=lampu_mati)

    ekspor()


if __name__ == "__main__":
    build_and_export()
