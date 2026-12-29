from math import radians, sin, cos
import os
import bpy

ASSET_NAME = "PintuKacaPeron"
EXPORT_FILENAME = "pintu_kaca_peron.glb"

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


LEBAR_KACA = 0.98
TINGGI_KACA = 2.15
TEBAL_KACA = 0.03
Y_KACA = 0.05 + TINGGI_KACA / 2       # kaca bertumpu di atas rel bawah (0.05)  = 1.125
Z_KACA_GESER = 0.045                  # kaca geser di depan kaca tetap (z = -0.03)


def buat_pintu(root, sisi, x, mat_kaca, mat_buram, mat_strip, mat_profil):
    """Satu daun pintu = node kosong (PIVOT di pusat daun) berisi kaca + strip + profil tepi.
    pintu_kaca.gd menggeser node ini pada sumbu X (position:x)."""
    pintu = kosong(root, f"Pintu{sisi}", pos=(x, Y_KACA, Z_KACA_GESER))
    kotak(pintu, f"Kaca_Geser_{sisi}", (LEBAR_KACA, TINGGI_KACA, TEBAL_KACA), (0, 0, 0), mat=mat_kaca)
    kotak(pintu, f"Strip_Kuning_{sisi}", (LEBAR_KACA, 0.06, TEBAL_KACA + 0.004), (0, 0, 0), mat=mat_strip)
    kotak(pintu, f"Pita_Buram_{sisi}", (LEBAR_KACA, 0.30, TEBAL_KACA + 0.004), (0, -0.70, 0), mat=mat_buram)
    for k, dx in enumerate((-0.485, 0.485)):
        kotak(pintu, f"Profil_Tepi_{sisi}_{k}", (0.03, TINGGI_KACA, 0.05), (dx, 0, 0), mat=mat_profil)
    return pintu


def build_and_export():
    reset_scene()
    root = bpy.data.objects.new(ASSET_NAME, None)
    bpy.context.scene.collection.objects.link(root)

    rangka_m = get_or_create_material("Mat_Pintu_Rangka", (0.20, 0.22, 0.25, 1.0), metallic=0.7, roughness=0.4)
    profil_m = get_or_create_material("Mat_Pintu_Profil", (0.45, 0.47, 0.50, 1.0), metallic=0.8, roughness=0.35)
    kaca = get_or_create_material("Mat_Pintu_Kaca", (0.55, 0.80, 0.90, 1.0), roughness=0.05, alpha=0.28)
    buram = get_or_create_material("Mat_Pintu_Buram", (0.85, 0.90, 0.92, 1.0), roughness=0.4, alpha=0.55)
    strip = get_or_create_material("Mat_Pintu_StripKuning", (0.90, 0.75, 0.05, 1.0), roughness=0.5)
    hitam = get_or_create_material("Mat_Pintu_Hitam", (0.03, 0.03, 0.035, 1.0), metallic=0.3, roughness=0.8)
    led = get_or_create_material("Mat_Pintu_LedMerah", (0.80, 0.05, 0.04, 1.0), roughness=0.4,
                                 emisi=(0.9, 0.05, 0.03, 1.0), kuat_emisi=1.5)

    # ---- Rangka (diam): tiang, balok atas, rel bawah, kaca tetap ----
    rangka = kosong(root, "Rangka")
    for sisi, x in (("Kiri", -2.04), ("Kanan", 2.04)):
        kotak(rangka, f"Tiang_{sisi}", (0.12, 2.40, 0.15), (x, 1.20, 0), mat=rangka_m, bevel=0.01)
        kotak(rangka, f"Plat_Kaki_{sisi}", (0.12, 0.02, 0.20), (x, 0.01, 0), mat=hitam)
    kotak(rangka, "Balok_Atas", (4.20, 0.20, 0.15), (0, 2.30, 0), mat=rangka_m, bevel=0.01)
    kotak(rangka, "Rel_Bawah", (4.20, 0.05, 0.15), (0, 0.025, 0), mat=rangka_m)
    kotak(rangka, "Aksen_Kuning", (4.0, 0.02, 0.004), (0, 2.22, 0.077), mat=strip)
    for sisi, x in (("Kiri", -1.49), ("Kanan", 1.49)):
        kotak(rangka, f"Kaca_Tetap_{sisi}", (LEBAR_KACA, TINGGI_KACA, TEBAL_KACA), (x, Y_KACA, -0.03), mat=kaca)
    for sisi, x in (("Kiri", -1.0), ("Kanan", 1.0)):
        kotak(rangka, f"Tiang_Tengah_{sisi}", (0.05, TINGGI_KACA, 0.07), (x, Y_KACA, -0.03), mat=profil_m)
    # Lampu indikator di atas tiap pintu (merah = pintu tertutup)
    for sisi, x in (("Kiri", -0.5), ("Kanan", 0.5)):
        kotak(rangka, f"Lampu_Penunjuk_{sisi}", (0.30, 0.04, 0.02), (x, 2.30, 0.085), mat=led)
    # Garis peringatan kuning di lantai sisi peron (+Z)
    kotak(rangka, "Garis_Peringatan", (4.20, 0.012, 0.30), (0, 0.006, 0.40), mat=strip)

    # ---- Dua daun pintu geser. posisi node = letak awal (tertutup) ----
    buat_pintu(root, "Kiri", -0.5, kaca, buram, strip, profil_m)
    buat_pintu(root, "Kanan", 0.5, kaca, buram, strip, profil_m)

    ekspor()


if __name__ == "__main__":
    build_and_export()
