import os
from math import radians
import bpy

COLLECTION_NAME = "A04_Papan_Petunjuk"
EXPORT_FILENAME = "A04_Papan_Petunjuk.glb"


def clear_collection(col_name: str):
    col = bpy.data.collections.get(col_name)
    if col is None:
        col = bpy.data.collections.new(col_name)
        bpy.context.scene.collection.children.link(col)
        return col
    for obj in list(col.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    return col


def get_or_create_material(name: str, base_color, metallic=0.0, roughness=0.5, emission_strength=0.0):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = base_color
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = base_color
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def add_box(col, name, size, location, rotation_deg=(0.0, 0.0, 0.0), mat=None, bevel_width=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = size
    obj.rotation_euler = tuple(radians(a) for a in rotation_deg)
    if bevel_width > 0.0:
        bev = obj.modifiers.new(name="Bevel", type="BEVEL")
        bev.width = bevel_width
        bev.segments = 2
        bev.limit_method = "ANGLE"
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    if mat is not None:
        obj.data.materials.clear()
        obj.data.materials.append(mat)
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)
    return obj


def get_repo_export_path() -> str:
    # Lokasi file ini ada di .../subuhJamaah/assets/python/a04_papan_petunjuk.py
    # Naik 2 tingkat -> .../subuhJamaah, lalu masuk ke assets/exported/
    script_dir = os.path.dirname(os.path.abspath(__file__))
    repo_root = os.path.abspath(os.path.join(script_dir, "..", ".."))
    return os.path.join(repo_root, "assets", "exported", EXPORT_FILENAME)


def build_sign(export_glb: bool = True):
    col = clear_collection(COLLECTION_NAME)

    mat_metal_dark = get_or_create_material("Mat_Sign_Pole", (0.12, 0.14, 0.13, 1.0), metallic=0.75, roughness=0.45)
    mat_panel = get_or_create_material("Mat_Sign_Panel", (0.08, 0.10, 0.09, 1.0), metallic=0.2, roughness=0.55)
    mat_stripe = get_or_create_material(
        "Mat_Sign_Stripe", (0.78, 0.56, 0.12, 1.0), metallic=0.1, roughness=0.35, emission_strength=0.4
    )

    # Baseplate kiri & kanan (sedikit di belakang papan)
    for side, x in enumerate((-0.65, 0.65)):
        add_box(col, f"Baseplate_{side}", (0.28, 0.28, 0.04), (x, -0.08, 0.02), mat=mat_metal_dark, bevel_width=0.008)
        add_box(col, f"Pole_{side}", (0.08, 0.08, 1.82), (x, -0.08, 0.93), mat=mat_metal_dark, bevel_width=0.006)

    # Papan utama (menghadap +Y, sedikit mendongak ke pemain)
    board_z = 1.68
    board_rot = (-8.0, 0.0, 0.0)
    add_box(col, "Sign_Frame", (1.66, 0.07, 0.54), (0.0, 0.0, board_z), board_rot, mat=mat_metal_dark, bevel_width=0.01)
    add_box(col, "Sign_Face", (1.56, 0.03, 0.44), (0.0, 0.028, board_z), board_rot, mat=mat_panel, bevel_width=0.004)

    # Panah mengarah ke KANAN (+X) — pusat di board_z
    add_box(col, "Arrow_Bar", (0.62, 0.016, 0.065), (-0.16, 0.047, board_z), board_rot, mat=mat_stripe)
    add_box(col, "Arrow_Head_Top", (0.26, 0.016, 0.065), (0.22, 0.047, board_z + 0.065), (-8.0, 38.0, 0.0), mat=mat_stripe)
    add_box(col, "Arrow_Head_Bot", (0.26, 0.016, 0.065), (0.22, 0.047, board_z - 0.065), (-8.0, -38.0, 0.0), mat=mat_stripe)

    # Garis aksen bawah pas di dalam frame
    add_box(col, "Bottom_Trim", (1.44, 0.016, 0.028), (0.0, 0.047, board_z - 0.18), board_rot, mat=mat_stripe)

    if export_glb:
        out_path = get_repo_export_path()
        os.makedirs(os.path.dirname(out_path), exist_ok=True)

        bpy.ops.object.select_all(action="DESELECT")
        for obj in col.objects:
            obj.select_set(True)

        bpy.ops.export_scene.gltf(
            filepath=out_path,
            use_selection=True,
            export_format="GLB",
            export_apply=True,
        )
        print(f"[A-04] Exported to: {out_path}")


if __name__ == "__main__":
    build_sign(export_glb=True)