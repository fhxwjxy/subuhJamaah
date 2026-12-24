from math import radians
import os
import bmesh
import bpy
from mathutils import Vector

ASSET_NAME = "monster"
EXPORT_FILENAME = "monster.glb"


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def get_or_create_material(name, rgba, metallic=0.0, roughness=0.5, subsurface=0.0):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
        if "Subsurface Weight" in bsdf.inputs:
            bsdf.inputs["Subsurface Weight"].default_value = subsurface
    return mat


def add_limb_chain(parent, name_prefix, points, radii, mat, segments=10):
    """Membangun segmen organik memanjang (tapered tube) mengikuti daftar titik 3D."""
    created = []
    for i in range(len(points) - 1):
        p0 = Vector(points[i])
        p1 = Vector(points[i + 1])
        vec = p1 - p0
        length = vec.length
        if length < 1e-4:
            continue

        r0 = radii[i]
        r1 = radii[i + 1]

        mesh = bpy.data.meshes.new(f"{name_prefix}_Mesh_{i}")
        obj = bpy.data.objects.new(f"{name_prefix}_{i}", mesh)
        bpy.context.scene.collection.objects.link(obj)

        bm = bmesh.new()
        bmesh.ops.create_cone(
            bm,
            cap_ends=True,
            cap_tris=False,
            segments=segments,
            radius1=r0,
            radius2=r1,
            depth=length,
        )
        bmesh.ops.subdivide_edges(
            bm,
            edges=bm.edges[:],
            cuts=1,
            use_grid_fill=True,
        )
        bm.to_mesh(mesh)
        bm.free()

        quat = Vector((0.0, 0.0, 1.0)).rotation_difference(vec.normalized())
        obj.location = (p0 + p1) * 0.5
        obj.rotation_euler = quat.to_euler()

        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

        if mat:
            obj.data.materials.append(mat)
        obj.parent = parent
        created.append(obj)
    return created


def add_part(parent, name, shape, size, loc, rot_deg=(0.0, 0.0, 0.0), mat=None, subdiv=1):
    bpy.ops.object.select_all(action="DESELECT")
    if shape == "cube":
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    elif shape == "sphere":
        bpy.ops.mesh.primitive_uv_sphere_add(segments=18, ring_count=14, radius=0.5, location=loc)
    elif shape == "cone":
        bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=0.5, radius2=0.03, depth=1.0, location=loc)
    else:
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)

    obj = bpy.context.active_object
    obj.name = name
    obj.scale = size
    obj.rotation_euler = tuple(radians(a) for a in rot_deg)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    if subdiv > 0 and shape != "cone":
        mod = obj.modifiers.new(name="Subsurf", type="SUBSURF")
        mod.levels = subdiv
        mod.render_levels = subdiv
        bpy.ops.object.convert(target="MESH")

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

    scale = 1.5

    mat_skin = get_or_create_material(
        "Mat_Creature_Skin", (0.055, 0.052, 0.062, 1.0), metallic=0.18, roughness=0.42, subsurface=0.08
    )
    mat_flesh = get_or_create_material(
        "Mat_Creature_Flesh", (0.26, 0.07, 0.08, 1.0), metallic=0.05, roughness=0.55, subsurface=0.25
    )
    mat_bone = get_or_create_material(
        "Mat_Creature_Teeth", (0.72, 0.69, 0.63, 1.0), metallic=0.0, roughness=0.38
    )

    # Pinggul & torso condong ke depan (+Y)
    add_part(root, "Pelvis", "sphere", (0.42 * scale, 0.34 * scale, 0.28 * scale), (0.0, -0.04 * scale, 0.96 * scale), mat=mat_skin)
    add_part(root, "Abdomen", "sphere", (0.36 * scale, 0.30 * scale, 0.40 * scale), (0.0, 0.03 * scale, 1.18 * scale), (-14.0, 0.0, 0.0), mat=mat_skin)
    add_part(root, "Chest", "sphere", (0.58 * scale, 0.42 * scale, 0.48 * scale), (0.0, 0.14 * scale, 1.44 * scale), (-18.0, 0.0, 0.0), mat=mat_skin)

    # Tulang rusuk / tonjolan dada
    for i in range(4):
        z = (1.30 + i * 0.085) * scale
        y = (0.24 + i * 0.025) * scale
        add_part(root, f"Rib_{i}", "cube", (0.46 * scale, 0.09 * scale, 0.045 * scale), (0.0, y, z), (-10.0, 0.0, 0.0), mat=mat_skin, subdiv=1)

    # Duri punggung: pangkal lebar masuk ke dalam tubuh, ujung runcing mengarah ke belakang/atas
    spine_specs = [
        # (p_base, p_mid, p_tip, r_base, r_mid, r_tip)
        ((0.0, -0.02, 0.92), (0.0, -0.26, 0.93), (0.0, -0.46, 0.87), 0.085, 0.052, 0.008),
        ((0.0, -0.03, 1.06), (0.0, -0.28, 1.12), (0.0, -0.48, 1.12), 0.090, 0.055, 0.008),
        ((0.0, 0.00, 1.24), (0.0, -0.27, 1.34), (0.0, -0.49, 1.38), 0.095, 0.058, 0.008),
        ((0.0, 0.04, 1.40), (0.0, -0.24, 1.54), (0.0, -0.47, 1.62), 0.092, 0.054, 0.008),
        ((0.0, 0.08, 1.54), (0.0, -0.19, 1.70), (0.0, -0.42, 1.80), 0.080, 0.046, 0.008),
        ((0.0, 0.12, 1.64), (0.0, -0.13, 1.80), (0.0, -0.34, 1.90), 0.065, 0.036, 0.007),
    ]
    for i, (b, m, t, rb, rm, rt) in enumerate(spine_specs):
        pts = [Vector(p) * scale for p in (b, m, t)]
        radii = [rb * scale, rm * scale, rt * scale]
        add_limb_chain(root, f"Spine_Spike_{i}", pts, radii, mat_skin, segments=8)

    # Leher & kepala lonjong gelap dengan rongga mulut
    add_limb_chain(
        root,
        "Neck",
        [(0.0, 0.18 * scale, 1.56 * scale), (0.0, 0.27 * scale, 1.72 * scale)],
        [0.16 * scale, 0.12 * scale],
        mat_flesh,
        segments=10,
    )
    add_part(
        root,
        "Head_Cranium",
        "sphere",
        (0.32 * scale, 0.44 * scale, 0.36 * scale),
        (0.0, 0.34 * scale, 1.80 * scale),
        (12.0, 0.0, 0.0),
        mat=mat_skin,
        subdiv=2,
    )
    add_part(
        root,
        "Mouth_Cavity",
        "sphere",
        (0.18 * scale, 0.14 * scale, 0.22 * scale),
        (0.0, 0.50 * scale, 1.74 * scale),
        mat=mat_flesh,
    )
    for side in (-1.0, 1.0):
        for j in range(3):
            x = side * (0.03 + j * 0.025) * scale
            add_part(
                root,
                f"Tooth_Top_{side}_{j}",
                "cone",
                (0.022 * scale, 0.022 * scale, 0.055 * scale),
                (x, 0.53 * scale, (1.81 - j * 0.012) * scale),
                (180.0, 0.0, 0.0),
                mat=mat_bone,
            )

    # Lengan panjang bertekuk siku + cakar melengkung (kiri & kanan)
    for side, sx in enumerate((-1.0, 1.0)):
        tag = "L" if side == 0 else "R"
        shoulder = Vector((sx * 0.28 * scale, 0.16 * scale, 1.54 * scale))
        elbow = Vector((sx * 0.72 * scale, 0.10 * scale, 1.62 * scale))
        wrist = Vector((sx * 0.80 * scale, 0.34 * scale, 0.46 * scale))
        tip = Vector((sx * 0.64 * scale, 0.54 * scale, 0.06 * scale))

        add_limb_chain(
            root,
            f"Arm_{tag}",
            [shoulder, elbow, wrist],
            [0.15 * scale, 0.11 * scale, 0.075 * scale],
            mat_skin,
            segments=10,
        )
        add_part(
            root,
            f"Shoulder_Ridge_{tag}",
            "cone",
            (0.14 * scale, 0.14 * scale, 0.24 * scale),
            shoulder + Vector((0, -0.04 * scale, 0.08 * scale)),
            (-25.0, sx * 25.0, 0.0),
            mat=mat_skin,
        )

        for c_idx, (offset_tip, r_claw) in enumerate([
            (Vector((0.0, 0.0, 0.0)), 0.055 * scale),
            (Vector((sx * 0.14 * scale, -0.08 * scale, 0.04 * scale)), 0.038 * scale),
            (Vector((-sx * 0.10 * scale, -0.14 * scale, 0.08 * scale)), 0.032 * scale),
        ]):
            claw_end = tip + offset_tip
            mid = (wrist + claw_end) * 0.5 + Vector((0.0, 0.06 * scale, -0.04 * scale))
            add_limb_chain(
                root,
                f"Claw_{tag}_{c_idx}",
                [wrist, mid, claw_end],
                [0.065 * scale, 0.038 * scale, r_claw * 0.18],
                mat_skin,
                segments=8,
            )

    # Tungkai bertekuk (digitigrade) menapak di lantai z = 0
    for side, sx in enumerate((-1.0, 1.0)):
        tag = "L" if side == 0 else "R"
        hip = Vector((sx * 0.16 * scale, -0.04 * scale, 0.94 * scale))
        knee = Vector((sx * 0.25 * scale, 0.24 * scale, 0.68 * scale))
        ankle = Vector((sx * 0.23 * scale, 0.06 * scale, 0.26 * scale))
        toe = Vector((sx * 0.24 * scale, 0.34 * scale, 0.04 * scale))

        add_limb_chain(
            root,
            f"Leg_{tag}",
            [hip, knee, ankle, toe],
            [0.15 * scale, 0.10 * scale, 0.065 * scale, 0.04 * scale],
            mat_skin,
            segments=10,
        )
        add_part(
            root,
            f"Haunch_{tag}",
            "cone",
            (0.14 * scale, 0.14 * scale, 0.24 * scale),
            hip + Vector((0, -0.12 * scale, 0.04 * scale)),
            (-65.0, 0.0, 0.0),
            mat=mat_skin,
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