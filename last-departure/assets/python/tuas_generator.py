from math import radians, sin, cos
import os
import bpy

ASSET_NAME = "TuasGenerator"
EXPORT_FILENAME = "tuas_generator.glb"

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


TINGGI_POROS = 0.30       # tinggi engsel dari lantai (meter) -> pivot node "Tuas"
PANJANG_BATANG = 0.50


def build_and_export():
    reset_scene()
    root = bpy.data.objects.new(ASSET_NAME, None)
    bpy.context.scene.collection.objects.link(root)

    abu = get_or_create_material("Mat_Tuas_Abu", (0.35, 0.37, 0.40, 1.0), metallic=0.6, roughness=0.5)
    hitam = get_or_create_material("Mat_Tuas_Hitam", (0.07, 0.07, 0.08, 1.0), metallic=0.4, roughness=0.7)
    baja = get_or_create_material("Mat_Tuas_Baja", (0.70, 0.72, 0.75, 1.0), metallic=0.9, roughness=0.3)
    baja_gelap = get_or_create_material("Mat_Tuas_BajaGelap", (0.22, 0.23, 0.25, 1.0), metallic=0.8, roughness=0.45)
    merah = get_or_create_material("Mat_Tuas_Merah", (0.80, 0.08, 0.06, 1.0), metallic=0.1, roughness=0.35)
    merah_gelap = get_or_create_material("Mat_Tuas_MerahGelap", (0.45, 0.04, 0.03, 1.0), metallic=0.1, roughness=0.4)
    hijau = get_or_create_material("Mat_Tuas_Hijau", (0.10, 0.60, 0.20, 1.0), roughness=0.5)
    kuning = get_or_create_material("Mat_Tuas_Kuning", (0.90, 0.75, 0.05, 1.0), roughness=0.5)

    # ---- Dudukan (DIAM) ----
    dudukan = kosong(root, "Dudukan")
    kotak(dudukan, "Pelat_Dasar", (0.40, 0.05, 0.30), (0, 0.025, 0), mat=abu, bevel=0.008)
    for i, (x, z) in enumerate(((-0.16, -0.11), (0.16, -0.11), (-0.16, 0.11), (0.16, 0.11))):
        tabung(dudukan, f"Baut_{i}", 0.015, 0.012, (x, 0.056, z), mat=baja, segmen=8)
    kotak(dudukan, "Rumah_Tuas", (0.30, 0.25, 0.18), (0, 0.175, 0), mat=abu, bevel=0.015)
    kotak(dudukan, "Pita_Hitam", (0.31, 0.03, 0.19), (0, 0.09, 0), mat=hitam)
    kotak(dudukan, "Celah_Tuas", (0.06, 0.02, 0.16), (0, 0.30, 0), mat=hitam)
    # Pin engsel di kedua sisi atas rumah (menunjukkan sumbu putar tuas = sumbu X)
    for i, x in enumerate((-0.16, 0.16)):
        tabung(dudukan, f"Pin_Engsel_{i}", 0.03, 0.02, (x, 0.30, 0), sumbu="x", mat=baja_gelap, segmen=16)
    tabung(dudukan, "Selongsong_Kabel", 0.02, 0.12, (0.10, 0.36, -0.05), mat=hitam, segmen=12)
    # Label di sisi depan rumah (+Z): hijau, merah, kuning
    kotak(dudukan, "Label_Hijau", (0.06, 0.03, 0.006), (0.07, 0.21, 0.093), mat=hijau)
    kotak(dudukan, "Label_Merah", (0.06, 0.03, 0.006), (-0.07, 0.21, 0.093), mat=merah)
    kotak(dudukan, "Label_Kuning", (0.14, 0.05, 0.006), (0, 0.12, 0.093), mat=kuning)

    # ---- Tuas (BERGERAK). Node "Tuas" = PIVOT di engsel (0, 0.30, 0); semua anaknya
    # memakai koordinat LOKAL, jadi tuas.gd cukup memutar node ini (rotation_degrees.x).
    tuas = kosong(root, "Tuas", pos=(0.0, TINGGI_POROS, 0.0))
    tabung(tuas, "Batang", 0.025, PANJANG_BATANG, (0, PANJANG_BATANG / 2, 0), mat=baja, segmen=16)
    tabung(tuas, "Kerah", 0.04, 0.04, (0, 0.03, 0), mat=baja_gelap, segmen=16)
    tabung(tuas, "Knob", 0.05, 0.12, (0, PANJANG_BATANG + 0.06, 0), mat=merah, segmen=20)
    tabung(tuas, "Cincin_Bawah", 0.052, 0.012, (0, 0.53, 0), mat=merah_gelap, segmen=20)
    tabung(tuas, "Cincin_Atas", 0.052, 0.012, (0, 0.59, 0), mat=merah_gelap, segmen=20)
    tabung(tuas, "Tutup_Knob", 0.04, 0.015, (0, 0.6275, 0), mat=merah_gelap, segmen=20)

    ekspor()


if __name__ == "__main__":
    build_and_export()
