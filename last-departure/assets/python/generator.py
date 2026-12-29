from math import radians, sin, cos
import os
import bpy

ASSET_NAME = "Generator"
EXPORT_FILENAME = "Generator.glb"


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

    # ---- Bahan (warna industri: kuning generator, baja, hitam) ----
    kuning = get_or_create_material("Mat_Gen_Kuning", (0.85, 0.65, 0.10, 1.0), metallic=0.3, roughness=0.6)
    kuning_kusam = get_or_create_material("Mat_Gen_KuningKusam", (0.50, 0.37, 0.06, 1.0), metallic=0.2, roughness=0.85)
    baja = get_or_create_material("Mat_Gen_Baja", (0.55, 0.57, 0.60, 1.0), metallic=0.8, roughness=0.4)
    baja_gelap = get_or_create_material("Mat_Gen_BajaGelap", (0.24, 0.25, 0.27, 1.0), metallic=0.7, roughness=0.5)
    hitam = get_or_create_material("Mat_Gen_Hitam", (0.08, 0.08, 0.09, 1.0), metallic=0.5, roughness=0.7)
    merah = get_or_create_material("Mat_Gen_Merah", (0.75, 0.10, 0.08, 1.0), metallic=0.1, roughness=0.4)
    label = get_or_create_material("Mat_Gen_Label", (0.90, 0.88, 0.80, 1.0), metallic=0.0, roughness=0.6)
    layar = get_or_create_material("Mat_Gen_Layar", (0.04, 0.10, 0.09, 1.0), metallic=0.1, roughness=0.3)

    # ---- "Badan" = SATU node untuk seluruh generator, karena generator.gd
    # menggetarkan node ini (seluruh benda bergetar bersama). Semua bagian jadi anaknya.
    badan = kosong(root, "Badan")

    # 1) Rangka dasar (skid): dua rel + tiga palang + pelat dek. Alas menyentuh lantai y=0.
    kotak(badan, "Rel_Belakang", (2.0, 0.14, 0.12), (0, 0.07, -0.44), mat=hitam, bevel=0.01)
    kotak(badan, "Rel_Depan", (2.0, 0.14, 0.12), (0, 0.07, 0.44), mat=hitam, bevel=0.01)
    for i, x in enumerate((-0.8, 0.0, 0.8)):
        kotak(badan, f"Palang_{i}", (0.10, 0.10, 0.76), (x, 0.07, 0), mat=hitam)
    kotak(badan, "Dek", (1.96, 0.06, 0.96), (0, 0.17, 0), mat=hitam, bevel=0.01)

    # 2) Badan utama 1.8 x 0.9 x 0.8 (bertumpu di atas dek, y 0.20 -> 1.10)
    kotak(badan, "Badan_Utama", (1.8, 0.9, 0.8), (0, 0.65, 0), mat=kuning, bevel=0.03)
    kotak(badan, "Pita_Kusam", (1.81, 0.10, 0.81), (0, 0.25, 0), mat=kuning_kusam)     # kotor/karat di bawah
    kotak(badan, "Pita_Atas", (1.81, 0.04, 0.81), (0, 1.08, 0), mat=baja_gelap)        # bingkai atas
    # Kisi ventilasi di kedua ujung (x = +0.9 dan -0.9)
    for sisi, x in (("Kanan", 0.903), ("Kiri", -0.903)):
        kotak(badan, f"Kisi_{sisi}_Dasar", (0.012, 0.62, 0.56), (x, 0.65, 0), mat=hitam)
        for i in range(6):
            kotak(badan, f"Kisi_{sisi}_{i}", (0.016, 0.04, 0.5),
                  (x + (0.009 if x > 0 else -0.009), 0.40 + 0.1 * i, 0), mat=baja_gelap)
    # Garis sambungan pintu servis + kunci di sisi depan (+Z)
    kotak(badan, "Sambungan_A", (0.012, 0.80, 0.008), (-0.08, 0.65, 0.402), mat=hitam)
    kotak(badan, "Sambungan_B", (0.012, 0.80, 0.008), (0.85, 0.65, 0.402), mat=hitam)
    kotak(badan, "Kunci_Pintu", (0.04, 0.10, 0.02), (0.78, 0.65, 0.41), mat=baja)

    # 3) Tangki bahan bakar: silinder berbaring searah X (sumbu = "x"), di atas badan
    tabung(badan, "Tangki", 0.30, 1.40, (0, 1.40, 0), sumbu="x", mat=baja, segmen=32)
    for i, x in enumerate((-0.40, 0.40)):
        tabung(badan, f"Ikat_Tangki_{i}", 0.31, 0.06, (x, 1.40, 0), sumbu="x", mat=baja_gelap, segmen=32)
        kotak(badan, f"Dudukan_Tangki_{i}", (0.16, 0.04, 0.5), (x, 1.12, 0), mat=hitam)
    for i, x in enumerate((-0.68, 0.68)):
        tabung(badan, f"Cincin_Ujung_{i}", 0.32, 0.04, (x, 1.40, 0), sumbu="x", mat=baja_gelap, segmen=32)
    tabung(badan, "Tutup_BBM", 0.06, 0.05, (-0.35, 1.725, 0), mat=hitam, segmen=16)
    tabung(badan, "Pengukur_BBM", 0.05, 0.03, (0.30, 1.40, 0.31), sumbu="z", mat=baja_gelap, segmen=20)
    tabung(badan, "Muka_Pengukur", 0.04, 0.006, (0.30, 1.40, 0.327), sumbu="z", mat=label, segmen=20)

    # 4) Cerobong knalpot (tegak). Digeser ke x=0.78 agar tidak menembus tangki (ujung tangki x=0.70)
    tabung(badan, "Knalpot", 0.07, 0.5, (0.78, 1.35, -0.2), mat=hitam, segmen=16)
    tabung(badan, "Pelindung_Panas", 0.085, 0.14, (0.78, 1.22, -0.2), mat=baja_gelap, segmen=16)
    tabung(badan, "Tutup_Knalpot", 0.10, 0.03, (0.78, 1.615, -0.2), mat=hitam, segmen=16)

    # 5) Panel kontrol di sisi depan (+Z): pelat hitam, 2 tombol merah, jam hitung, label
    kotak(badan, "Panel_Kontrol", (0.6, 0.3, 0.04), (-0.4, 0.75, 0.42), mat=hitam, bevel=0.008)
    for i, x in enumerate((-0.55, -0.25)):
        # tombol = silinder yang sumbunya menghadap +Z (depan)
        tabung(badan, f"Tombol_{i}", 0.05, 0.05, (x, 0.75, 0.46), sumbu="z", mat=merah, segmen=20)
    kotak(badan, "Jam_Hitung", (0.16, 0.05, 0.01), (-0.4, 0.84, 0.445), mat=layar)
    kotak(badan, "Label_Peringatan_Merah", (0.20, 0.12, 0.006), (0.40, 0.80, 0.403), mat=merah)
    kotak(badan, "Label_Peringatan_Putih", (0.16, 0.08, 0.008), (0.40, 0.80, 0.404), mat=label)
    # Dua soket keluaran daya
    for i, x in enumerate((0.30, 0.50)):
        tabung(badan, f"Soket_{i}", 0.05, 0.03, (x, 0.50, 0.415), sumbu="z", mat=baja_gelap, segmen=20)
        tabung(badan, f"Lubang_Soket_{i}", 0.03, 0.01, (x, 0.50, 0.431), sumbu="z", mat=hitam, segmen=16)

    ekspor()


if __name__ == "__main__":
    build_and_export()
