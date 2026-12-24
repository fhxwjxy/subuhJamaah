from math import radians
import os
import bpy

ASSET_NAME = "BangkuStasiun"
EXPORT_FILENAME = "BangkuStasiun.glb"


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def get_or_create_material(name, rgba, metallic=0.0, roughness=0.5):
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

    mat_frame = get_or_create_material(
        "Mat_Bench_Frame", (0.14, 0.16, 0.15, 1.0), metallic=0.75, roughness=0.45
    )
    mat_wood = get_or_create_material(
        "Mat_Bench_Wood", (0.34, 0.22, 0.13, 1.0), metallic=0.0, roughness=0.7
    )

    # Kaki penyangga kiri & kanan
    for x in (-0.78, 0.78):
        add_part(root, f"Leg_{x:.2f}", (0.08, 0.56, 0.44), (x, 0.0, 0.22), mat=mat_frame)

    # Papan dudukan (3 bilah)
    for i, y in enumerate((-0.18, 0.0, 0.18)):
        add_part(root, f"Seat_Slat_{i}", (1.85, 0.15, 0.05), (0.0, y, 0.465), mat=mat_wood)

    # Sandaran (2 bilah + tiang belakang)
    for i, z in enumerate((0.68, 0.84)):
        add_part(
            root,
            f"Back_Slat_{i}",
            (1.85, 0.05, 0.12),
            (0.0, -0.25, z),
            (-10.0, 0.0, 0.0),
            mat=mat_wood,
        )
    for x in (-0.78, 0.78):
        add_part(
            root,
            f"Back_Post_{x:.2f}",
            (0.07, 0.07, 0.52),
            (x, -0.24, 0.68),
            (-10.0, 0.0, 0.0),
            mat=mat_frame,
        )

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