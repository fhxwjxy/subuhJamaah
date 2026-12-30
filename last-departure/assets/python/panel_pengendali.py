from math import radians, sin, cos
import os
import bpy

ASSET_NAME = "PanelPengendali"
EXPORT_FILENAME = "Panel_pengendali.glb"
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


KEMIRINGAN = 30.0                    # derajat, konsol miring ke arah pemain (+Z)
PUSAT_KONSOL = (0.0, 1.05, 0.0)      # pusat pelat konsol di atas lemari


def di_pelat(lx, ly, lz):
    """Titik LOKAL pelat konsol -> koordinat game. Sama dengan matriks
    Translasi(PUSAT) x RotasiX(30): putar dulu di titik asal, baru geser."""
    t = radians(KEMIRINGAN)
    y = ly * cos(t) - lz * sin(t)
    z = ly * sin(t) + lz * cos(t)
    return (PUSAT_KONSOL[0] + lx, PUSAT_KONSOL[1] + y, PUSAT_KONSOL[2] + z)


def build_and_export():
    reset_scene()
    root = bpy.data.objects.new(ASSET_NAME, None)
    bpy.context.scene.collection.objects.link(root)

    abu = get_or_create_material("Mat_Panel_Abu", (0.30, 0.34, 0.38, 1.0), metallic=0.5, roughness=0.5)
    abu_terang = get_or_create_material("Mat_Panel_AbuTerang", (0.38, 0.42, 0.46, 1.0), metallic=0.5, roughness=0.45)
    hitam = get_or_create_material("Mat_Panel_Hitam", (0.05, 0.05, 0.06, 1.0), metallic=0.3, roughness=0.6)
    baja = get_or_create_material("Mat_Panel_Baja", (0.65, 0.67, 0.70, 1.0), metallic=0.85, roughness=0.35)
    baja_gelap = get_or_create_material("Mat_Panel_BajaGelap", (0.14, 0.14, 0.16, 1.0), metallic=0.7, roughness=0.5)
    # Layar: merah redup + sedikit emisi = belum aktif (panel_pengendali.gd menggantinya saat listrik hidup)
    layar_off = get_or_create_material("Mat_Panel_LayarOff", (0.35, 0.05, 0.05, 1.0), roughness=0.3,
                                       emisi=(0.25, 0.02, 0.02, 1.0), kuat_emisi=1.0)
    hijau = get_or_create_material("Mat_Panel_Hijau", (0.10, 0.65, 0.20, 1.0), roughness=0.4)
    kuning = get_or_create_material("Mat_Panel_Kuning", (0.85, 0.70, 0.10, 1.0), roughness=0.4)
    merah = get_or_create_material("Mat_Panel_Merah", (0.75, 0.08, 0.06, 1.0), roughness=0.4)
    oranye = get_or_create_material("Mat_Panel_Oranye", (0.90, 0.40, 0.05, 1.0), roughness=0.35)

    badan = kosong(root, "Badan")
    # ---- Lemari penopang (tidak miring) ----
    kotak(badan, "Alas_Lemari", (0.64, 0.08, 0.44), (0, 0.04, -0.02), mat=baja_gelap, bevel=0.01)
    kotak(badan, "Lemari", (0.60, 1.00, 0.40), (0, 0.50, -0.02), mat=abu, bevel=0.015)
    kotak(badan, "Pintu_Depan", (0.50, 0.56, 0.008), (0, 0.50, 0.184), mat=abu_terang)
    kotak(badan, "Gagang_Pintu", (0.03, 0.14, 0.02), (0.19, 0.50, 0.198), mat=baja)
    kotak(badan, "Kisi_Dasar", (0.42, 0.10, 0.004), (0, 0.12, 0.182), mat=hitam)
    for i in range(5):
        kotak(badan, f"Kisi_{i}", (0.40, 0.012, 0.008), (0, 0.09 + 0.016 * i, 0.185), mat=baja_gelap)
    kotak(badan, "Label_Bahaya", (0.18, 0.08, 0.004), (-0.15, 0.89, 0.182), mat=kuning)
    kotak(badan, "Garis_Bahaya", (0.18, 0.015, 0.006), (-0.15, 0.86, 0.183), mat=hitam)
    kotak(badan, "Kap_Belakang", (0.60, 0.14, 0.10), (0, 1.07, -0.17), mat=abu, bevel=0.01)
    tabung(badan, "Dasar_Suar", 0.035, 0.02, (0.22, 1.15, -0.17), mat=hitam, segmen=16)
    tabung(badan, "Suar", 0.03, 0.06, (0.22, 1.19, -0.17), mat=oranye, segmen=16)

    # ---- Pelat konsol miring 30 derajat ----
    rot = (KEMIRINGAN, 0.0, 0.0)
    kotak(badan, "Pelat_Konsol", (0.64, 0.05, 0.38), PUSAT_KONSOL, rot=rot, mat=hitam, bevel=0.008)
    kotak(badan, "Bingkai_Layar", (0.48, 0.008, 0.24), di_pelat(0, 0.029, -0.06), rot=rot, mat=baja_gelap)
    # Tiga tombol besar (hijau, kuning, merah) + lampu kecil di atasnya
    for x, warna, nama in ((-0.18, hijau, "Hijau"), (0.0, kuning, "Kuning"), (0.18, merah, "Merah")):
        tabung(badan, f"Tombol_{nama}", 0.035, 0.02, di_pelat(x, 0.035, 0.12), miring=(KEMIRINGAN, 0.0), mat=warna, segmen=20)
        kotak(badan, f"Lampu_{nama}", (0.02, 0.01, 0.02), di_pelat(x, 0.030, 0.17), rot=rot, mat=warna)
    # Kolom saklar di kiri, dua potensiometer di kanan
    for i, lz in enumerate((-0.13, -0.05, 0.03, 0.11)):
        kotak(badan, f"Dasar_Saklar_{i}", (0.035, 0.012, 0.035), di_pelat(-0.285, 0.031, lz), rot=rot, mat=baja_gelap)
        tabung(badan, f"Tuas_Saklar_{i}", 0.01, 0.03, di_pelat(-0.285, 0.052, lz), miring=(KEMIRINGAN, 0.0), mat=baja, segmen=8)
    for i, lz in enumerate((-0.05, 0.05)):
        tabung(badan, f"Potensio_{i}", 0.025, 0.02, di_pelat(0.285, 0.035, lz), miring=(KEMIRINGAN, 0.0), mat=baja, segmen=20)

    # ---- Layar = SATU mesh sendiri (panel_pengendali.gd mencari "Layar" bertipe MeshInstance3D) ----
    kotak(root, "Layar", (0.44, 0.01, 0.20), di_pelat(0, 0.036, -0.06), rot=rot, mat=layar_off)

    ekspor()


if __name__ == "__main__":
    build_and_export()
