from math import radians
import os
import bpy

ASSET_NAME = "MesinTiket"
EXPORT_FILENAME = "MesinTiket.glb"


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def get_or_create_material(name, rgba, metallic=0.0, roughness=0.45):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
    return mat


def add_part(parent, name, size, loc, rot_deg=(0.0, 0.0, 0.0), mat=None):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = size
    obj.rotation_euler = tuple(radians(a) for a in rot_deg)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    if mat:
        obj.data.materials.append(mat)
    obj.parent = parent
    return obj


def get_export_path():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    assets_dir = os.path.abspath(os.path.join(script_dir, ".."))
    return os.path.join(assets_dir, "exported", EXPORT_FILENAME)


def build_and_export():
    reset_scene()
    root = bpy.data.objects.new(ASSET_NAME, None)
    bpy.context.scene.collection.objects.link(root)

    mat_body = get_or_create_material(
        "Mat_Kiosk_Body", (0.20, 0.23, 0.25, 1.0), metallic=0.55, roughness=0.42
    )
    mat_accent = get_or_create_material(
        "Mat_Kiosk_Accent", (0.85, 0.58, 0.16, 1.0), metallic=0.15, roughness=0.38
    )
    mat_screen = get_or_create_material(
        "Mat_Kiosk_Screen", (0.09, 0.24, 0.34, 1.0), metallic=0.1, roughness=0.15
    )
    mat_dark = get_or_create_material(
        "Mat_Kiosk_Dark", (0.08, 0.09, 0.10, 1.0), metallic=0.6, roughness=0.5
    )

    # Kaki dasar & bodi utama kiosk (menghadap +Y)
    add_part(root, "Base_Plinth", (0.82, 0.52, 0.10), (0.0, 0.0, 0.05), mat=mat_dark)
    add_part(root, "Main_Body", (0.76, 0.44, 1.56), (0.0, 0.0, 0.88), mat=mat_body)
    add_part(root, "Top_Header", (0.78, 0.46, 0.14), (0.0, 0.0, 1.71), mat=mat_accent)

    # Layar sentuh miring ke depan (+Y)
    add_part(root, "Screen_Bezel", (0.54, 0.04, 0.42), (0.0, 0.23, 1.24), (-18.0, 0.0, 0.0), mat=mat_dark)
    add_part(root, "Screen_Glass", (0.48, 0.02, 0.36), (0.0, 0.248, 1.24), (-18.0, 0.0, 0.0), mat=mat_screen)

    # Meja kecil, slot kartu/tunai, dan lubang keluar tiket
    add_part(root, "Counter_Shelf", (0.66, 0.16, 0.04), (0.0, 0.28, 0.94), mat=mat_dark)
    add_part(root, "Card_Reader", (0.14, 0.05, 0.18), (-0.20, 0.235, 0.78), (-12.0, 0.0, 0.0), mat=mat_dark)
    add_part(root, "Cash_Slot", (0.18, 0.04, 0.06), (0.06, 0.23, 0.79), mat=mat_dark)
    add_part(root, "Ticket_Tray", (0.28, 0.08, 0.12), (0.0, 0.24, 0.56), mat=mat_dark)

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


if __name__ == "__main__":
    build_and_export()