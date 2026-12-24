from math import radians
import os
import bpy

ASSET_NAME = "GerbangTiket"
EXPORT_FILENAME = "GerbangTiket.glb"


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
        "Mat_Gate_Body", (0.18, 0.20, 0.22, 1.0), metallic=0.65, roughness=0.42
    )
    mat_top = get_or_create_material(
        "Mat_Gate_Top", (0.11, 0.13, 0.15, 1.0), metallic=0.4, roughness=0.35
    )
    mat_indicator = get_or_create_material(
        "Mat_Gate_Indicator", (0.16, 0.78, 0.48, 1.0), metallic=0.05, roughness=0.25
    )
    mat_flap = get_or_create_material(
        "Mat_Gate_Flap", (0.85, 0.88, 0.90, 1.0), metallic=0.1, roughness=0.2
    )

    # Kabinet turnstile kiri & kanan (lebar jalur tengah ~0.68m)
    for side, x in enumerate((-0.55, 0.55)):
        add_part(root, f"Cabinet_{side}", (0.24, 1.18, 0.96), (x, 0.0, 0.48), mat=mat_body)
        add_part(root, f"Top_Plate_{side}", (0.26, 1.20, 0.05), (x, 0.0, 0.985), mat=mat_top)
        add_part(root, f"Reader_Pad_{side}", (0.14, 0.16, 0.03), (x, 0.36, 1.02), (-15.0, 0.0, 0.0), mat=mat_top)
        add_part(root, f"Status_Led_{side}", (0.06, 0.18, 0.02), (x, 0.52, 1.02), mat=mat_indicator)

    # Daun penghalang / flap di celah tengah
    add_part(root, "Flap_Left", (0.28, 0.03, 0.62), (-0.28, 0.05, 0.64), mat=mat_flap)
    add_part(root, "Flap_Right", (0.28, 0.03, 0.62), (0.28, 0.05, 0.64), mat=mat_flap)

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