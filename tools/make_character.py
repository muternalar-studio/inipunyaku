"""Scripted 3D cartoon character builder & turnaround/pose-sheet verifier.

Can be run directly via Python (spawns headless Blender):
    python tools/make_character.py

Or imported inside a Blender Python session:
    import make_character
    rig = make_character.build_character("assets/characters/raka.json")
"""

from __future__ import annotations

import json
import math
import os
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# ---------------------------------------------------------------------------
# Pose definitions (bone name -> (rx, ry, rz) in degrees, optional hips_dz)
# Character faces -Y; +X is character's left, -X is character's right, +Z is up.
# ---------------------------------------------------------------------------
STATIC_POSES: dict[str, dict] = {
    "idle": {
        "hips_dz": 0.0,
        "bones": {
            "spine": (2, 0, 0),
            "head": (-2, 2, 4),
            "upper_arm.L": (4, 0, -10),
            "lower_arm.L": (-14, 0, 0),
            "upper_arm.R": (4, 0, 10),
            "lower_arm.R": (-14, 0, 0),
            "thigh.L": (0, 0, -3),
            "shin.L": (2, 0, 0),
            "thigh.R": (0, 0, 3),
            "shin.R": (2, 0, 0),
        },
        "expr": {"mouth": "smile", "brow": "neutral"},
    },
    "talk": {
        "hips_dz": 0.0,
        "bones": {
            "spine": (3, 0, -4),
            "head": (-3, 5, 6),
            "upper_arm.L": (-34, 0, -36),
            "lower_arm.L": (-52, 0, -12),
            "upper_arm.R": (-16, 0, 18),
            "lower_arm.R": (-36, 0, 10),
            "thigh.L": (0, 0, -4),
            "thigh.R": (0, 0, 4),
        },
        "expr": {"mouth": "small_open", "brow": "raised"},
    },
    "point": {
        "hips_dz": 0.0,
        "bones": {
            "spine": (4, 0, 10),
            "head": (-3, -4, -10),
            "upper_arm.L": (-25, 0, -88),
            "lower_arm.L": (-12, 0, -8),
            "upper_arm.R": (8, 0, 16),
            "lower_arm.R": (-24, 0, 0),
            "thigh.L": (-6, 0, -5),
            "thigh.R": (6, 0, 5),
        },
        "expr": {"mouth": "wide_open", "brow": "raised"},
    },
    "shock": {
        "hips_dz": 0.04,
        "bones": {
            "spine": (-8, 0, 0),
            "head": (-8, -3, 0),
            "upper_arm.L": (-78, 0, -58),
            "lower_arm.L": (-55, 0, 26),
            "upper_arm.R": (-78, 0, 58),
            "lower_arm.R": (-55, 0, -26),
            "thigh.L": (-8, 0, -8),
            "shin.L": (12, 0, 0),
            "thigh.R": (-8, 0, 8),
            "shin.R": (12, 0, 0),
        },
        "expr": {"mouth": "shout", "brow": "raised"},
    },
    "shrug": {
        "hips_dz": 0.0,
        "bones": {
            "spine": (2, 0, 0),
            "head": (3, 12, 5),
            "upper_arm.L": (-18, 0, -56),
            "lower_arm.L": (-64, 0, -34),
            "upper_arm.R": (-18, 0, 56),
            "lower_arm.R": (-64, 0, 34),
            "thigh.L": (0, 0, -5),
            "thigh.R": (0, 0, 5),
        },
        "expr": {"mouth": "flat", "brow": "worried"},
    },
    "think": {
        "hips_dz": 0.0,
        "bones": {
            "spine": (4, 0, -5),
            "head": (7, -10, 6),
            "upper_arm.L": (8, 0, -14),
            "lower_arm.L": (-20, 0, 0),
            "upper_arm.R": (-68, 0, 12),
            "lower_arm.R": (-98, 0, -18),
            "thigh.L": (0, 0, -4),
            "thigh.R": (0, 0, 4),
        },
        "expr": {"mouth": "flat", "brow": "worried"},
    },
    "sit": {
        "hips_dz": -0.17,
        "bones": {
            "spine": (5, 0, 0),
            "head": (-4, 0, 0),
            "upper_arm.L": (-20, 0, -18),
            "lower_arm.L": (-46, 0, 0),
            "upper_arm.R": (-20, 0, 18),
            "lower_arm.R": (-46, 0, 0),
            "thigh.L": (-86, 0, -6),
            "shin.L": (86, 0, 0),
            "thigh.R": (-86, 0, 6),
            "shin.R": (86, 0, 0),
        },
        "expr": {"mouth": "smile", "brow": "neutral"},
    },
}

# Walk cycle keyframes over 24 frames (looping at frame 1 == frame 25)
WALK_KEYFRAMES: list[tuple[int, float, dict[str, tuple[float, float, float]]]] = [
    (
        1,
        0.0,
        {
            "spine": (6, 0, 6),
            "head": (-4, 0, -4),
            "upper_arm.L": (26, 12, 0),
            "lower_arm.L": (-22, 0, 0),
            "upper_arm.R": (-26, -12, 0),
            "lower_arm.R": (-32, 0, 0),
            "thigh.L": (-30, 2, 0),
            "shin.L": (12, 0, 0),
            "thigh.R": (26, -2, 0),
            "shin.R": (24, 0, 0),
        },
    ),
    (
        7,
        0.035,
        {
            "spine": (4, 0, 0),
            "head": (-2, 0, 0),
            "upper_arm.L": (0, 12, 0),
            "lower_arm.L": (-18, 0, 0),
            "upper_arm.R": (0, -12, 0),
            "lower_arm.R": (-18, 0, 0),
            "thigh.L": (-4, 2, 0),
            "shin.L": (4, 0, 0),
            "thigh.R": (-18, -2, 0),
            "shin.R": (50, 0, 0),
        },
    ),
    (
        13,
        0.0,
        {
            "spine": (6, 0, -6),
            "head": (-4, 0, 4),
            "upper_arm.L": (-26, 12, 0),
            "lower_arm.L": (-32, 0, 0),
            "upper_arm.R": (26, -12, 0),
            "lower_arm.R": (-22, 0, 0),
            "thigh.L": (26, 2, 0),
            "shin.L": (24, 0, 0),
            "thigh.R": (-30, -2, 0),
            "shin.R": (12, 0, 0),
        },
    ),
    (
        19,
        0.035,
        {
            "spine": (4, 0, 0),
            "head": (-2, 0, 0),
            "upper_arm.L": (0, 12, 0),
            "lower_arm.L": (-18, 0, 0),
            "upper_arm.R": (0, -12, 0),
            "lower_arm.R": (-18, 0, 0),
            "thigh.L": (-18, 2, 0),
            "shin.L": (50, 0, 0),
            "thigh.R": (-4, -2, 0),
            "shin.R": (4, 0, 0),
        },
    ),
    (
        25,
        0.0,
        {
            "spine": (6, 0, 6),
            "head": (-4, 0, -4),
            "upper_arm.L": (26, 12, 0),
            "lower_arm.L": (-22, 0, 0),
            "upper_arm.R": (-26, -12, 0),
            "lower_arm.R": (-32, 0, 0),
            "thigh.L": (-30, 2, 0),
            "shin.L": (12, 0, 0),
            "thigh.R": (26, -2, 0),
            "shin.R": (24, 0, 0),
        },
    ),
]


# ---------------------------------------------------------------------------
# Blender-side implementation (imported only when bpy is available)
# ---------------------------------------------------------------------------
def _require_bpy():
    import bpy
    import bmesh
    from mathutils import Euler, Matrix, Vector
    return bpy, bmesh, Euler, Matrix, Vector


def configure_eevee(scene, width: int = 540, height: int = 960, samples: int = 16) -> None:
    bpy, _, _, _, _ = _require_bpy()
    engine_enum = [
        item.identifier
        for item in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items
    ]
    if "BLENDER_EEVEE_NEXT" in engine_enum:
        scene.render.engine = "BLENDER_EEVEE_NEXT"
    else:
        scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = samples
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.fps = 30
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"


def _srgb_to_linear(c: float) -> float:
    if c <= 0.04045:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4


def make_flat_material(
    name: str,
    rgba: list[float] | tuple[float, ...],
    backface_cull: bool = False,
    cel_shaded: bool = False,
    hair_highlight: bool = False,
):
    bpy, _, _, _, _ = _require_bpy()
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    lin = (_srgb_to_linear(rgba[0]), _srgb_to_linear(rgba[1]), _srgb_to_linear(rgba[2]), rgba[3])
    em.inputs["Strength"].default_value = 1.0

    if cel_shaded:
        diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
        diff.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
        s2rgb = nt.nodes.new("ShaderNodeShaderToRGB")
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.interpolation = "EASE"
        ramp.color_ramp.elements[0].position = 0.18
        ramp.color_ramp.elements[0].color = (0.76, 0.76, 0.78, 1.0)
        ramp.color_ramp.elements[1].position = 0.52
        ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)

        mult = nt.nodes.new("ShaderNodeMix")
        mult.data_type = "RGBA"
        mult.blend_type = "MULTIPLY"
        mult.inputs["Factor"].default_value = 1.0
        mult.inputs[6].default_value = lin

        nt.links.new(diff.outputs["BSDF"], s2rgb.inputs["Shader"])
        nt.links.new(s2rgb.outputs["Color"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], mult.inputs[7])

        if hair_highlight:
            geom = nt.nodes.new("ShaderNodeNewGeometry")
            sep = nt.nodes.new("ShaderNodeSeparateXYZ")
            hramp = nt.nodes.new("ShaderNodeValToRGB")
            hramp.color_ramp.interpolation = "EASE"
            hramp.color_ramp.elements[0].position = 0.74
            hramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
            hramp.color_ramp.elements[1].position = 0.90
            hramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)

            hadd = nt.nodes.new("ShaderNodeMix")
            hadd.data_type = "RGBA"
            hadd.blend_type = "MIX"
            hadd.inputs[7].default_value = (0.28, 0.28, 0.30, 1.0)

            hscale = nt.nodes.new("ShaderNodeMath")
            hscale.operation = "MULTIPLY"
            hscale.inputs[1].default_value = 0.28

            nt.links.new(geom.outputs["Normal"], sep.inputs["Vector"])
            nt.links.new(sep.outputs["Z"], hramp.inputs["Fac"])
            nt.links.new(hramp.outputs["Color"], hscale.inputs[0])
            nt.links.new(hscale.outputs["Value"], hadd.inputs["Factor"])
            nt.links.new(mult.outputs[2], hadd.inputs[6])
            nt.links.new(hadd.outputs[2], em.inputs["Color"])
        else:
            nt.links.new(mult.outputs[2], em.inputs["Color"])
    else:
        em.inputs["Color"].default_value = lin

    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    mat.use_backface_culling = backface_cull
    return mat


def add_inverted_hull_outline(obj, outline_mat, width: float) -> None:
    if len(obj.data.materials) == 0:
        raise ValueError(f"Object {obj.name} needs a base material before adding outline")
    obj.data.materials.append(outline_mat)
    mod = obj.modifiers.new(name="Outline", type="SOLIDIFY")
    mod.thickness = width
    mod.offset = 1.0
    mod.use_flip_normals = True
    mod.use_even_offset = False
    mod.use_rim = False
    mod.material_offset = 1


def _link_obj(obj, collection):
    collection.objects.link(obj)
    return obj


def _parent_to_bone(obj, rig, bone_name: str):
    bpy, _, _, _, _ = _require_bpy()
    obj.parent = rig
    obj.parent_type = "BONE"
    obj.parent_bone = bone_name
    # Reset inverse so obj.location is in bone-tail local space; we compute explicit world->bone
    bone = rig.data.bones[bone_name]
    # In Blender BONE parenting, child space origin is at the bone's TAIL in bone local orientation.
    # Setting matrix_parent_inverse = (rig.matrix_world @ bone.matrix_local @ Translation((0, bone.length, 0))).inverted()
    # keeps obj at its current world transform!
    from mathutils import Matrix
    tail_mat = rig.matrix_world @ bone.matrix_local @ Matrix.Translation((0.0, bone.length, 0.0))
    obj.matrix_parent_inverse = tail_mat.inverted()


def _create_mesh_obj(name: str, bm, collection, mat, outline_mat=None, outline_width: float = 0.0, smooth: bool = True):
    bpy, _, _, _, _ = _require_bpy()
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        for poly in mesh.polygons:
            poly.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    _link_obj(obj, collection)
    obj.data.materials.append(mat)
    if outline_mat is not None and outline_width > 0.0:
        add_inverted_hull_outline(obj, outline_mat, outline_width)
    return obj


def _make_capsule_bm(p0, p1, radius: float, segs: int = 16, rings: int = 8):
    _, bmesh, _, Matrix, Vector = _require_bpy()
    v0 = Vector(p0)
    v1 = Vector(p1)
    axis = v1 - v0
    length = axis.length
    mid = (v0 + v1) * 0.5

    bm = bmesh.new()
    # Cylinder body
    if length > 1e-5:
        bmesh.ops.create_cone(
            bm,
            cap_ends=False,
            segments=segs,
            radius1=radius,
            radius2=radius,
            depth=length,
        )
    # Two sphere caps at +Z and -Z
    bm_top = bmesh.new()
    bmesh.ops.create_uvsphere(bm_top, u_segments=segs, v_segments=rings, radius=radius)
    bmesh.ops.translate(bm_top, verts=bm_top.verts, vec=(0, 0, length * 0.5))
    bm_bot = bmesh.new()
    bmesh.ops.create_uvsphere(bm_bot, u_segments=segs, v_segments=rings, radius=radius)
    bmesh.ops.translate(bm_bot, verts=bm_bot.verts, vec=(0, 0, -length * 0.5))

    # Merge caps into bm
    for cap_bm in (bm_top, bm_bot):
        vert_map = {}
        for v in cap_bm.verts:
            vert_map[v.index] = bm.verts.new(v.co)
        for f in cap_bm.faces:
            try:
                bm.faces.new([vert_map[v.index] for v in f.verts])
            except ValueError:
                pass
        cap_bm.free()

    # Rotate +Z to axis and translate to mid
    if length > 1e-5:
        quat = Vector((0, 0, 1)).rotation_difference(axis.normalized())
        rot_mat = quat.to_matrix().to_4x4()
        bmesh.ops.transform(bm, matrix=Matrix.Translation(mid) @ rot_mat, verts=bm.verts)
    else:
        bmesh.ops.translate(bm, verts=bm.verts, vec=mid)
    return bm


def _make_ellipsoid_bm(center, radii, u_segs: int = 28, v_segs: int = 18):
    _, bmesh, _, Matrix, _ = _require_bpy()
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=u_segs, v_segments=v_segs, radius=1.0)
    rx, ry, rz = radii
    mat = Matrix.Translation(center) @ Matrix.Diagonal((rx, ry, rz, 1.0))
    bmesh.ops.transform(bm, matrix=mat, verts=bm.verts)
    return bm


def _make_arc_ribbon_bm(width: float, curve_z: float, thickness: float, depth: float = 0.012, steps: int = 14):
    """Flat 2D curved stroke in XZ plane (extruded slightly along Y) for cartoon mouth."""
    _, bmesh, _, _, Vector = _require_bpy()
    bm = bmesh.new()
    pts_top = []
    pts_bot = []
    half_w = width * 0.5
    for i in range(steps + 1):
        t = (i / steps) * 2.0 - 1.0  # -1 .. +1
        x = t * half_w
        z = curve_z * (t * t)
        # Approximate normal in XZ
        dz_dx = (2.0 * curve_z * t) / max(half_w, 1e-5)
        n = Vector((-dz_dx, 0.0, 1.0)).normalized()
        pts_top.append(Vector((x, 0.0, z)) + n * (thickness * 0.5))
        pts_bot.append(Vector((x, 0.0, z)) - n * (thickness * 0.5))

    front_top = [bm.verts.new((p.x, -depth * 0.5, p.z)) for p in pts_top]
    front_bot = [bm.verts.new((p.x, -depth * 0.5, p.z)) for p in pts_bot]
    back_top = [bm.verts.new((p.x, depth * 0.5, p.z)) for p in pts_top]
    back_bot = [bm.verts.new((p.x, depth * 0.5, p.z)) for p in pts_bot]

    for i in range(steps):
        bm.faces.new([front_bot[i], front_bot[i + 1], front_top[i + 1], front_top[i]])
        bm.faces.new([back_top[i], back_top[i + 1], back_bot[i + 1], back_bot[i]])
        bm.faces.new([front_top[i], front_top[i + 1], back_top[i + 1], back_top[i]])
        bm.faces.new([back_bot[i], back_bot[i + 1], front_bot[i + 1], front_bot[i]])
    # End caps
    bm.faces.new([back_bot[0], front_bot[0], front_top[0], back_top[0]])
    bm.faces.new([front_bot[-1], back_bot[-1], back_top[-1], front_top[-1]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _make_torus_bm(major_r: float, minor_r: float, major_seg: int = 24, minor_seg: int = 10):
    """Torus lying in the XZ plane (axis along Y) for round glasses rims."""
    _, bmesh, _, _, _ = _require_bpy()
    bm = bmesh.new()
    rings = []
    for i in range(major_seg):
        theta = (i / major_seg) * 2.0 * math.pi
        ct, st = math.cos(theta), math.sin(theta)
        ring = []
        for j in range(minor_seg):
            phi = (j / minor_seg) * 2.0 * math.pi
            cp, sp = math.cos(phi), math.sin(phi)
            r = major_r + minor_r * cp
            x = r * ct
            z = r * st
            y = minor_r * sp
            ring.append(bm.verts.new((x, y, z)))
        rings.append(ring)
    for i in range(major_seg):
        r0 = rings[i]
        r1 = rings[(i + 1) % major_seg]
        for j in range(minor_seg):
            jn = (j + 1) % minor_seg
            bm.faces.new([r0[j], r1[j], r1[jn], r0[jn]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def build_character(config_path: str | Path, location=(0.0, 0.0, 0.0), rotation_z: float = 0.0, name_prefix: str | None = None):
    """Build a complete rigged cartoon character from a JSON config.

    Returns the Armature object (which carries custom metadata for expression/outline control).
    """
    bpy, bmesh, Euler, Matrix, Vector = _require_bpy()
    cfg_path = Path(config_path)
    if not cfg_path.is_absolute():
        cfg_path = PROJECT_ROOT / cfg_path
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))

    char_name = name_prefix or cfg["name"]
    height = float(cfg.get("height", 1.55))
    head_ratio = float(cfg.get("head_ratio", 0.47))
    outline_w = float(cfg.get("outline_width", 0.034))
    colors = cfg["colors"]
    hair_style = cfg.get("hair_style", "side_sweep")
    accessories = cfg.get("accessories", [])

    # Create collection for character
    col = bpy.data.collections.new(f"Char_{char_name}")
    bpy.context.scene.collection.children.link(col)

    # Materials (2-tone cel-shaded body + flat face/outline)
    m_skin = make_flat_material(f"{char_name}_Skin", colors["skin"], cel_shaded=True)
    m_hair = make_flat_material(f"{char_name}_Hair", colors["hair"], cel_shaded=True, hair_highlight=True)
    m_shirt = make_flat_material(f"{char_name}_Shirt", colors["shirt"], cel_shaded=True)
    m_collar = make_flat_material(f"{char_name}_Collar", colors["collar"], cel_shaded=True)
    m_pants = make_flat_material(f"{char_name}_Pants", colors["pants"], cel_shaded=True)
    m_shoes = make_flat_material(f"{char_name}_Shoes", colors["shoes"], cel_shaded=True)
    m_accent = make_flat_material(f"{char_name}_Accent", colors["accent"], cel_shaded=True)
    m_face = make_flat_material(f"{char_name}_FaceDark", colors["outline"])
    m_white = make_flat_material(f"{char_name}_White", [0.98, 0.98, 0.99, 1.0])
    m_tongue = make_flat_material(f"{char_name}_Tongue", [0.88, 0.34, 0.40, 1.0])
    m_outline = make_flat_material(f"{char_name}_Outline", colors["outline"], backface_cull=True)

    # Proportions (Z=0 at shoe bottom)
    shoe_h = height * 0.048
    ankle_z = shoe_h
    knee_z = height * 0.165
    hip_z = height * 0.285
    torso_top_z = height * 0.515
    neck_top_z = height * 0.545
    head_h = height * head_ratio
    head_rz = head_h * 0.5
    head_rx = head_rz * 1.12
    head_ry = head_rz * 0.86
    head_center_z = height - head_rz

    hip_x = height * 0.054
    shoulder_x = height * 0.098
    shoulder_z = torso_top_z - height * 0.036
    upper_arm_len = height * 0.145
    lower_arm_len = height * 0.135
    limb_r = height * 0.019  # thin constant-width noodle limbs (~0.029 m)

    # --- Build FK Armature ---
    arm_data = bpy.data.armatures.new(f"{char_name}_Armature")
    rig = bpy.data.objects.new(f"{char_name}_Rig", arm_data)
    _link_obj(rig, col)
    rig.location = (0.0, 0.0, 0.0)

    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def add_bone(bname, head_pt, tail_pt, parent=None, connected=False):
        b = eb.new(bname)
        b.head = Vector(head_pt)
        b.tail = Vector(tail_pt)
        if parent is not None:
            b.parent = parent
            b.use_connect = connected
        return b

    b_hips = add_bone("hips", (0, 0, hip_z), (0, 0, hip_z + 0.08))
    b_spine = add_bone("spine", (0, 0, hip_z), (0, 0, torso_top_z), parent=b_hips)
    b_neck = add_bone("neck", (0, 0, torso_top_z), (0, 0, neck_top_z), parent=b_spine, connected=True)
    b_head = add_bone("head", (0, 0, neck_top_z), (0, 0, height), parent=b_neck, connected=True)

    for side, sign in (("L", 1.0), ("R", -1.0)):
        sx = sign * shoulder_x
        elbow_pt = (sx + sign * 0.03, 0.0, shoulder_z - upper_arm_len)
        wrist_pt = (sx + sign * 0.05, 0.0, shoulder_z - upper_arm_len - lower_arm_len)
        b_ua = add_bone(f"upper_arm.{side}", (sx, 0.0, shoulder_z), elbow_pt, parent=b_spine)
        add_bone(f"lower_arm.{side}", elbow_pt, wrist_pt, parent=b_ua, connected=True)

        hx = sign * hip_x
        b_th = add_bone(f"thigh.{side}", (hx, 0.0, hip_z), (hx, 0.0, knee_z), parent=b_hips)
        add_bone(f"shin.{side}", (hx, 0.0, knee_z), (hx, 0.0, ankle_z), parent=b_th, connected=True)

    bpy.ops.object.mode_set(mode="OBJECT")

    for pb in rig.pose.bones:
        pb.rotation_mode = "XYZ"

    # --- Head Mesh (flat unlit skin + thick dark outline) ---
    bm_head = _make_ellipsoid_bm((0, 0, head_center_z), (head_rx, head_ry, head_rz), u_segs=32, v_segs=20)
    head_obj = _create_mesh_obj(f"{char_name}_Head", bm_head, col, m_skin, m_outline, outline_w)
    _parent_to_bone(head_obj, rig, "head")

    # Ears (small rounded side nubs)
    for side, sign in (("L", 1.0), ("R", -1.0)):
        bm_ear = _make_ellipsoid_bm(
            (sign * (head_rx * 0.96), 0.02, head_center_z - head_rz * 0.08),
            (head_rx * 0.13, head_ry * 0.14, head_rz * 0.17),
            u_segs=16,
            v_segs=12,
        )
        ear_obj = _create_mesh_obj(f"{char_name}_Ear_{side}", bm_ear, col, m_skin, m_outline, outline_w * 0.75)
        _parent_to_bone(ear_obj, rig, "head")

    # Neck (short flat skin cylinder)
    bm_neck = _make_capsule_bm((0, 0, torso_top_z - 0.02), (0, 0, neck_top_z + 0.04), height * 0.032)
    neck_obj = _create_mesh_obj(f"{char_name}_Neck", bm_neck, col, m_skin, m_outline, outline_w * 0.65)
    _parent_to_bone(neck_obj, rig, "neck")

    # --- Torso & Collar ---
    bm_torso = bmesh.new()
    # Smooth tapered rounded pill torso (no mid-belly discontinuity)
    bmesh.ops.create_uvsphere(bm_torso, u_segments=24, v_segments=16, radius=1.0)
    for v in bm_torso.verts:
        z_norm = v.co.z  # -1..1
        taper = 0.96 - 0.10 * z_norm
        v.co.x *= height * 0.106 * taper
        v.co.y *= height * 0.074 * taper
        v.co.z = (hip_z + torso_top_z) * 0.5 + z_norm * ((torso_top_z - hip_z) * 0.56)
    torso_obj = _create_mesh_obj(f"{char_name}_Torso", bm_torso, col, m_shirt, m_outline, outline_w * 0.85)
    _parent_to_bone(torso_obj, rig, "spine")

    # Collar accent ring
    bm_col = _make_ellipsoid_bm((0, 0, torso_top_z - 0.005), (height * 0.068, height * 0.056, height * 0.026), u_segs=20, v_segs=10)
    col_obj = _create_mesh_obj(f"{char_name}_Collar", bm_col, col, m_collar, m_outline, outline_w * 0.55)
    _parent_to_bone(col_obj, rig, "spine")

    # Pelvis / hips cap (pants color so leg transition looks seamless)
    bm_pelvis = _make_ellipsoid_bm((0, 0, hip_z + 0.015), (height * 0.105, height * 0.072, height * 0.052), u_segs=20, v_segs=12)
    pelvis_obj = _create_mesh_obj(f"{char_name}_Pelvis", bm_pelvis, col, m_pants, m_outline, outline_w * 0.8)
    _parent_to_bone(pelvis_obj, rig, "hips")

    # --- Noodle Limbs, Mitten Hands & Shoes ---
    for side, sign in (("L", 1.0), ("R", -1.0)):
        sx = sign * shoulder_x
        elbow_pt = (sx + sign * 0.03, 0.0, shoulder_z - upper_arm_len)
        wrist_pt = (sx + sign * 0.05, 0.0, shoulder_z - upper_arm_len - lower_arm_len)

        bm_ua = _make_capsule_bm((sx, 0.0, shoulder_z), elbow_pt, limb_r)
        ua_obj = _create_mesh_obj(f"{char_name}_UpperArm_{side}", bm_ua, col, m_shirt, m_outline, outline_w * 0.65)
        _parent_to_bone(ua_obj, rig, f"upper_arm.{side}")

        bm_la = _make_capsule_bm(elbow_pt, wrist_pt, limb_r * 0.94)
        la_obj = _create_mesh_obj(f"{char_name}_LowerArm_{side}", bm_la, col, m_skin, m_outline, outline_w * 0.62)
        _parent_to_bone(la_obj, rig, f"lower_arm.{side}")

        # Mitten hand
        hand_pt = (wrist_pt[0], wrist_pt[1], wrist_pt[2] - limb_r * 1.1)
        bm_hand = _make_ellipsoid_bm(hand_pt, (limb_r * 1.45, limb_r * 1.25, limb_r * 1.65), u_segs=16, v_segs=12)
        hand_obj = _create_mesh_obj(f"{char_name}_Hand_{side}", bm_hand, col, m_skin, m_outline, outline_w * 0.60)
        _parent_to_bone(hand_obj, rig, f"lower_arm.{side}")

        # Thigh & Shin
        hx = sign * hip_x
        bm_th = _make_capsule_bm((hx, 0.0, hip_z), (hx, 0.0, knee_z), limb_r * 1.12)
        th_obj = _create_mesh_obj(f"{char_name}_Thigh_{side}", bm_th, col, m_pants, m_outline, outline_w * 0.65)
        _parent_to_bone(th_obj, rig, f"thigh.{side}")

        bm_sh = _make_capsule_bm((hx, 0.0, knee_z), (hx, 0.0, ankle_z), limb_r * 1.02)
        sh_obj = _create_mesh_obj(f"{char_name}_Shin_{side}", bm_sh, col, m_pants, m_outline, outline_w * 0.65)
        _parent_to_bone(sh_obj, rig, f"shin.{side}")

        # Shoe (bottom rests at Z = 0.0)
        shoe_rz = shoe_h * 0.5
        bm_shoe = _make_ellipsoid_bm((hx, -height * 0.025, shoe_rz), (limb_r * 1.55, height * 0.056, shoe_rz), u_segs=16, v_segs=12)
        shoe_obj = _create_mesh_obj(f"{char_name}_Shoe_{side}", bm_shoe, col, m_shoes, m_outline, outline_w * 0.62)
        _parent_to_bone(shoe_obj, rig, f"shin.{side}")

    # --- Hair Styles ---
    if hair_style == "side_sweep":
        # Smooth offset back/top hair dome (no creased/degenerate faces)
        bm_cap = _make_ellipsoid_bm(
            (0.0, head_ry * 0.16, head_center_z + head_rz * 0.12),
            (head_rx * 1.05, head_ry * 1.02, head_rz * 1.02),
            u_segs=32,
            v_segs=20,
        )
        hair_cap = _create_mesh_obj(f"{char_name}_HairCap", bm_cap, col, m_hair, m_outline, outline_w * 0.9)
        _parent_to_bone(hair_cap, rig, "head")

        # Swept front quiff tufts
        tuft_specs = [
            ((-head_rx * 0.28, -head_ry * 0.68, head_center_z + head_rz * 0.78), (head_rx * 0.50, head_ry * 0.36, head_rz * 0.25), (10, -18, 12)),
            ((head_rx * 0.26, -head_ry * 0.72, head_center_z + head_rz * 0.72), (head_rx * 0.44, head_ry * 0.30, head_rz * 0.22), (14, 16, -15)),
            ((-head_rx * 0.62, -head_ry * 0.42, head_center_z + head_rz * 0.48), (head_rx * 0.25, head_ry * 0.24, head_rz * 0.28), (0, -25, 22)),
        ]
        for idx, (pos, rad, rot_deg) in enumerate(tuft_specs):
            bm_t = _make_ellipsoid_bm((0, 0, 0), rad, u_segs=20, v_segs=14)
            t_obj = _create_mesh_obj(f"{char_name}_HairTuft_{idx}", bm_t, col, m_hair, m_outline, outline_w * 0.75)
            t_obj.location = pos
            t_obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
            _parent_to_bone(t_obj, rig, "head")

    elif hair_style == "high_ponytail":
        # Smooth offset back/top hair dome (no creased/degenerate faces)
        bm_cap = _make_ellipsoid_bm(
            (0.0, head_ry * 0.16, head_center_z + head_rz * 0.12),
            (head_rx * 1.05, head_ry * 1.02, head_rz * 1.02),
            u_segs=32,
            v_segs=20,
        )
        hair_cap = _create_mesh_obj(f"{char_name}_HairCap", bm_cap, col, m_hair, m_outline, outline_w * 0.9)
        _parent_to_bone(hair_cap, rig, "head")

        # Side-parted swept bangs framing forehead
        bang_specs = [
            ((-head_rx * 0.34, -head_ry * 0.74, head_center_z + head_rz * 0.68), (head_rx * 0.50, head_ry * 0.28, head_rz * 0.25), (8, -22, 16)),
            ((head_rx * 0.42, -head_ry * 0.70, head_center_z + head_rz * 0.62), (head_rx * 0.38, head_ry * 0.26, head_rz * 0.24), (10, 24, -18)),
            # Side cheek locks
            ((-head_rx * 0.86, -head_ry * 0.22, head_center_z + head_rz * 0.05), (head_rx * 0.17, head_ry * 0.20, head_rz * 0.44), (0, -8, 12)),
            ((head_rx * 0.86, -head_ry * 0.22, head_center_z + head_rz * 0.05), (head_rx * 0.17, head_ry * 0.20, head_rz * 0.44), (0, 8, -12)),
        ]
        for idx, (pos, rad, rot_deg) in enumerate(bang_specs):
            bm_b = _make_ellipsoid_bm((0, 0, 0), rad, u_segs=20, v_segs=14)
            b_obj = _create_mesh_obj(f"{char_name}_HairBang_{idx}", bm_b, col, m_hair, m_outline, outline_w * 0.75)
            b_obj.location = pos
            b_obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
            _parent_to_bone(b_obj, rig, "head")

        # High ponytail puff at upper back
        pony_pos = (0.0, head_ry * 1.15, head_center_z + head_rz * 0.52)
        bm_pony = _make_ellipsoid_bm((0, 0, 0), (head_rx * 0.40, head_ry * 0.44, head_rz * 0.56), u_segs=22, v_segs=16)
        pony_obj = _create_mesh_obj(f"{char_name}_Ponytail", bm_pony, col, m_hair, m_outline, outline_w * 0.85)
        pony_obj.location = pony_pos
        pony_obj.rotation_euler = (math.radians(-26), 0.0, 0.0)
        _parent_to_bone(pony_obj, rig, "head")

    elif hair_style == "top_bun":
        # Smooth hair dome + center-parted front hairline + classic top bun (konde)
        bm_cap = _make_ellipsoid_bm(
            (0.0, head_ry * 0.14, head_center_z + head_rz * 0.12),
            (head_rx * 1.05, head_ry * 1.02, head_rz * 1.02),
            u_segs=32,
            v_segs=20,
        )
        hair_cap = _create_mesh_obj(f"{char_name}_HairCap", bm_cap, col, m_hair, m_outline, outline_w * 0.9)
        _parent_to_bone(hair_cap, rig, "head")

        # Soft parted front hair framing forehead
        for idx, (pos, rad, rot_deg) in enumerate((
            ((-head_rx * 0.36, -head_ry * 0.72, head_center_z + head_rz * 0.66), (head_rx * 0.46, head_ry * 0.28, head_rz * 0.24), (10, -20, 14)),
            ((head_rx * 0.36, -head_ry * 0.72, head_center_z + head_rz * 0.66), (head_rx * 0.46, head_ry * 0.28, head_rz * 0.24), (10, 20, -14)),
        )):
            bm_b = _make_ellipsoid_bm((0, 0, 0), rad, u_segs=20, v_segs=14)
            b_obj = _create_mesh_obj(f"{char_name}_HairBang_{idx}", bm_b, col, m_hair, m_outline, outline_w * 0.75)
            b_obj.location = pos
            b_obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
            _parent_to_bone(b_obj, rig, "head")

        # Top bun (konde) on crown of head
        bm_bun = _make_ellipsoid_bm(
            (0.0, head_ry * 0.16, head_center_z + head_rz * 1.16),
            (head_rx * 0.36, head_ry * 0.34, head_rz * 0.28),
            u_segs=22,
            v_segs=16,
        )
        bun_obj = _create_mesh_obj(f"{char_name}_TopBun", bm_bun, col, m_hair, m_outline, outline_w * 0.85)
        _parent_to_bone(bun_obj, rig, "head")

    # --- Face Parts (2D unlit meshes sitting cleanly in front of head surface) ---
    def front_y(x_pos: float, z_rel: float, extra: float = 0.014) -> float:
        nx = min(0.92, abs(x_pos) / head_rx)
        nz = min(0.92, abs(z_rel) / head_rz)
        radicand = max(0.08, 1.0 - nx * nx - nz * nz)
        return -head_ry * math.sqrt(radicand) - extra

    eye_x = head_rx * 0.30
    eye_z_rel = head_rz * 0.02
    eye_z = head_center_z + eye_z_rel
    eye_y = front_y(eye_x, eye_z_rel, extra=0.015)

    for side, sign in (("L", 1.0), ("R", -1.0)):
        bm_eye = _make_ellipsoid_bm((0, 0, 0), (head_rx * 0.068, 0.012, head_rz * 0.115), u_segs=18, v_segs=12)
        eye_obj = _create_mesh_obj(f"{char_name}_Eye_{side}", bm_eye, col, m_face)
        eye_obj.location = (sign * eye_x, eye_y, eye_z)
        eye_obj.rotation_euler = (0.0, 0.0, sign * math.radians(-14))
        _parent_to_bone(eye_obj, rig, "head")

        # Brows
        brow_z_rel = head_rz * 0.24
        brow_z = head_center_z + brow_z_rel
        brow_y = front_y(eye_x, brow_z_rel, extra=0.017)
        bm_brow = _make_capsule_bm((-head_rx * 0.125, 0, 0), (head_rx * 0.125, 0, 0), head_rz * 0.056, segs=12, rings=6)
        brow_obj = _create_mesh_obj(f"{char_name}_Brow_{side}", bm_brow, col, m_face)
        brow_obj.location = (sign * eye_x, brow_y, brow_z)
        brow_obj.rotation_euler = (0.0, 0.0, sign * math.radians(-14))
        _parent_to_bone(brow_obj, rig, "head")
        # Save neutral local location/rotation for brow presets
        brow_obj["neutral_loc"] = list(brow_obj.location)
        brow_obj["neutral_rot"] = list(brow_obj.rotation_euler)

    # Mouth set (all at mouth center, toggled via scale 1 vs 0)
    mouth_z_rel = -head_rz * 0.28
    mouth_z = head_center_z + mouth_z_rel
    mouth_y = front_y(0.0, mouth_z_rel, extra=0.016)
    mouth_center = (0.0, mouth_y, mouth_z)

    # 1. smile
    bm_m = _make_arc_ribbon_bm(width=head_rx * 0.36, curve_z=head_rz * 0.068, thickness=head_rz * 0.072)
    m_smile = _create_mesh_obj(f"{char_name}_Mouth_smile", bm_m, col, m_face)
    m_smile.location = (0.0, mouth_y, mouth_z - head_rz * 0.025)
    _parent_to_bone(m_smile, rig, "head")

    # 2. flat
    bm_m = _make_arc_ribbon_bm(width=head_rx * 0.30, curve_z=0.0, thickness=head_rz * 0.070)
    m_flat = _create_mesh_obj(f"{char_name}_Mouth_flat", bm_m, col, m_face)
    m_flat.location = mouth_center
    _parent_to_bone(m_flat, rig, "head")

    # 3. frown
    bm_m = _make_arc_ribbon_bm(width=head_rx * 0.32, curve_z=-head_rz * 0.064, thickness=head_rz * 0.070)
    m_frown = _create_mesh_obj(f"{char_name}_Mouth_frown", bm_m, col, m_face)
    m_frown.location = (0.0, mouth_y, mouth_z + head_rz * 0.025)
    _parent_to_bone(m_frown, rig, "head")

    # 4. small_open
    bm_m = _make_ellipsoid_bm((0, 0, 0), (head_rx * 0.11, 0.012, head_rz * 0.095), u_segs=18, v_segs=12)
    m_small = _create_mesh_obj(f"{char_name}_Mouth_small_open", bm_m, col, m_face)
    m_small.location = mouth_center
    _parent_to_bone(m_small, rig, "head")

    # 5. wide_open (with tongue accent)
    bm_m = _make_ellipsoid_bm((0, 0, 0), (head_rx * 0.18, 0.013, head_rz * 0.145), u_segs=20, v_segs=12)
    m_wide = _create_mesh_obj(f"{char_name}_Mouth_wide_open", bm_m, col, m_face)
    m_wide.location = mouth_center
    _parent_to_bone(m_wide, rig, "head")
    bm_tng = _make_ellipsoid_bm((0, -0.008, -head_rz * 0.055), (head_rx * 0.10, 0.008, head_rz * 0.055), u_segs=14, v_segs=10)
    tng_obj = _create_mesh_obj(f"{char_name}_Mouth_wide_open_tongue", bm_tng, col, m_tongue)
    tng_obj.parent = m_wide

    # 6. shout (tall open mouth with teeth & tongue)
    bm_m = _make_ellipsoid_bm((0, 0, 0), (head_rx * 0.20, 0.014, head_rz * 0.21), u_segs=20, v_segs=12)
    m_shout = _create_mesh_obj(f"{char_name}_Mouth_shout", bm_m, col, m_face)
    m_shout.location = (0.0, mouth_y, mouth_z - head_rz * 0.02)
    _parent_to_bone(m_shout, rig, "head")
    bm_teeth = _make_ellipsoid_bm((0, -0.008, head_rz * 0.12), (head_rx * 0.13, 0.008, head_rz * 0.042), u_segs=14, v_segs=8)
    teeth_obj = _create_mesh_obj(f"{char_name}_Mouth_shout_teeth", bm_teeth, col, m_white)
    teeth_obj.parent = m_shout
    bm_tng2 = _make_ellipsoid_bm((0, -0.008, -head_rz * 0.095), (head_rx * 0.11, 0.008, head_rz * 0.06), u_segs=14, v_segs=8)
    tng2_obj = _create_mesh_obj(f"{char_name}_Mouth_shout_tongue", bm_tng2, col, m_tongue)
    tng2_obj.parent = m_shout

    # --- Accessories ---
    if "round_glasses" in accessories:
        glass_y = front_y(eye_x, eye_z_rel, extra=0.040)
        rim_r = head_rx * 0.195
        wire_r = head_rx * 0.022
        for side, sign in (("L", 1.0), ("R", -1.0)):
            bm_rim = _make_torus_bm(rim_r, wire_r)
            rim_obj = _create_mesh_obj(f"{char_name}_GlassesRim_{side}", bm_rim, col, m_face)
            rim_obj.location = (sign * eye_x, glass_y, eye_z)
            rim_obj.rotation_euler = (0.0, 0.0, sign * math.radians(-10))
            _parent_to_bone(rim_obj, rig, "head")
        # Bridge
        bm_br = _make_capsule_bm((-eye_x + rim_r * 0.92, glass_y, eye_z + 0.008), (eye_x - rim_r * 0.92, glass_y, eye_z + 0.008), wire_r)
        br_obj = _create_mesh_obj(f"{char_name}_GlassesBridge", bm_br, col, m_face)
        _parent_to_bone(br_obj, rig, "head")

    if "hair_band" in accessories:
        # Accent hairband ring at the base of the ponytail
        bm_hb = _make_torus_bm(head_rx * 0.24, head_rx * 0.065)
        hb_obj = _create_mesh_obj(f"{char_name}_HairBand", bm_hb, col, m_accent, m_outline, outline_w * 0.5)
        hb_obj.location = (0.0, head_ry * 0.88, head_center_z + head_rz * 0.44)
        hb_obj.rotation_euler = (math.radians(65), 0.0, 0.0)
        _parent_to_bone(hb_obj, rig, "head")

    if "mustache" in accessories:
        must_z_rel = -head_rz * 0.16
        must_y = front_y(0.0, must_z_rel, extra=0.020)
        bm_must = _make_arc_ribbon_bm(width=head_rx * 0.26, curve_z=-head_rz * 0.045, thickness=head_rz * 0.036)
        must_obj = _create_mesh_obj(f"{char_name}_Mustache", bm_must, col, m_face)
        must_obj.location = (0.0, must_y, head_center_z + must_z_rel)
        _parent_to_bone(must_obj, rig, "head")

    if "apron" in accessories:
        # Minimarket cashier apron bib + front pocket + yellow name tag on front of torso
        ap_z = (hip_z + torso_top_z) * 0.50
        ap_y = -height * 0.066
        bm_ap = _make_ellipsoid_bm((0.0, ap_y, ap_z), (height * 0.072, height * 0.022, (torso_top_z - hip_z) * 0.42), u_segs=18, v_segs=12)
        ap_obj = _create_mesh_obj(f"{char_name}_Apron", bm_ap, col, m_collar, m_outline, outline_w * 0.55)
        _parent_to_bone(ap_obj, rig, "spine")

        bm_pk = _make_ellipsoid_bm((0.0, ap_y - height * 0.014, ap_z - height * 0.035), (height * 0.040, height * 0.010, height * 0.026), u_segs=14, v_segs=8)
        pk_obj = _create_mesh_obj(f"{char_name}_ApronPocket", bm_pk, col, m_pants, m_outline, outline_w * 0.35)
        _parent_to_bone(pk_obj, rig, "spine")

        bm_tag = _make_ellipsoid_bm((height * 0.032, ap_y - height * 0.015, ap_z + height * 0.038), (height * 0.020, height * 0.008, height * 0.009), u_segs=12, v_segs=8)
        tag_obj = _create_mesh_obj(f"{char_name}_NameTag", bm_tag, col, m_accent, m_outline, outline_w * 0.25)
        _parent_to_bone(tag_obj, rig, "spine")

    # Store metadata on rig
    rig["char_name"] = char_name
    rig["config_path"] = str(cfg_path)
    rig["outline_width"] = outline_w

    # Default expression
    set_expression(rig, mouth="smile", brow="neutral", blink=False)

    # Apply world placement
    rig.location = Vector(location)
    rig.rotation_euler = Euler((0.0, 0.0, rotation_z), "XYZ")
    return rig


def set_outline_width(rig, width: float) -> None:
    """Adjust inverted-hull outline thickness for every mesh under a character rig."""
    base_w = float(rig.get("outline_width", 0.022))
    ratio = width / max(base_w, 1e-5)
    for obj in rig.children:
        mod = obj.modifiers.get("Outline")
        if mod and mod.type == "SOLIDIFY":
            mod.thickness = mod.thickness * ratio
    rig["outline_width"] = width


def set_expression(rig, mouth: str = "smile", brow: str = "neutral", blink: bool = False, frame: int | None = None) -> None:
    """Set (and optionally keyframe) mouth swap, brow pose, and eye blink."""
    char_name = rig.get("char_name", rig.name.replace("_Rig", ""))
    mouths = ["smile", "flat", "small_open", "wide_open", "frown", "shout"]
    for m in mouths:
        obj = next((c for c in rig.children if c.name == f"{char_name}_Mouth_{m}"), None)
        if obj is None:
            continue
        sc = (1.0, 1.0, 1.0) if m == mouth else (0.0, 0.0, 0.0)
        obj.scale = sc
        if frame is not None:
            obj.keyframe_insert(data_path="scale", frame=frame)
            if obj.animation_data and obj.animation_data.action:
                for fc in _iter_fcurves(obj.animation_data.action):
                    for kp in fc.keyframe_points:
                        if int(round(kp.co.x)) == frame:
                            kp.interpolation = "CONSTANT"

    # Eye blink (scale Z to 0.06)
    for side in ("L", "R"):
        eye = next((c for c in rig.children if c.name == f"{char_name}_Eye_{side}"), None)
        if eye is not None:
            eye.scale = (1.0, 1.0, 0.06 if blink else 1.0)
            if frame is not None:
                eye.keyframe_insert(data_path="scale", frame=frame)

    # Brow presets
    brow_offsets = {
        "neutral": (0.0, 0.0),
        "raised": (0.032, 8.0),
        "angry": (-0.018, -18.0),
        "worried": (0.018, 16.0),
    }
    dz, tilt_deg = brow_offsets.get(brow, (0.0, 0.0))
    for side, sign in (("L", 1.0), ("R", -1.0)):
        b_obj = next((c for c in rig.children if c.name == f"{char_name}_Brow_{side}"), None)
        if b_obj is not None:
            nloc = b_obj.get("neutral_loc", list(b_obj.location))
            nrot = b_obj.get("neutral_rot", list(b_obj.rotation_euler))
            b_obj.location = (nloc[0], nloc[1], nloc[2] + dz)
            b_obj.rotation_euler = (nrot[0], nrot[1] + sign * math.radians(tilt_deg), nrot[2])
            if frame is not None:
                b_obj.keyframe_insert(data_path="location", frame=frame)
                b_obj.keyframe_insert(data_path="rotation_euler", frame=frame)


def _iter_fcurves(action):
    """Iterate fcurves across Blender 3.x/4.x/5.x (including slotted actions)."""
    if hasattr(action, "fcurves"):
        return list(action.fcurves)
    fcurves = []
    if hasattr(action, "layers"):
        for layer in action.layers:
            for strip in layer.strips:
                for bag in getattr(strip, "channelbags", []):
                    fcurves.extend(bag.fcurves)
    return fcurves


def apply_pose(rig, pose_name: str, frame: int | None = None, apply_expr: bool = True) -> None:
    """Apply a named pose (or walk mid-stride) to a character rig."""
    # Reset all pose bones first
    for pb in rig.pose.bones:
        pb.location = (0.0, 0.0, 0.0)
        pb.rotation_euler = (0.0, 0.0, 0.0)
        pb.scale = (1.0, 1.0, 1.0)

    if pose_name == "walk":
        _, hips_dz, bones = WALK_KEYFRAMES[0]
        expr = {"mouth": "smile", "brow": "neutral"}
    else:
        spec = STATIC_POSES[pose_name]
        hips_dz = spec.get("hips_dz", 0.0)
        bones = spec["bones"]
        expr = spec.get("expr", {})

    if "hips" in rig.pose.bones:
        rig.pose.bones["hips"].location = (0.0, hips_dz, 0.0)  # bone local Y is world +Z for vertical hips bone
        if frame is not None:
            rig.pose.bones["hips"].keyframe_insert(data_path="location", frame=frame)

    for bname, degs in bones.items():
        if bname in rig.pose.bones:
            pb = rig.pose.bones[bname]
            pb.rotation_euler = tuple(math.radians(a) for a in degs)
    if frame is not None:
        for pb in rig.pose.bones:
            pb.keyframe_insert(data_path="rotation_euler", frame=frame)

    if apply_expr and expr:
        set_expression(rig, mouth=expr.get("mouth", "smile"), brow=expr.get("brow", "neutral"), frame=frame)


def create_pose_actions(rig) -> list:
    """Create Blender Actions for all static poses + looping walk cycle."""
    bpy, _, _, _, _ = _require_bpy()
    if not rig.animation_data:
        rig.animation_data_create()
    actions = []

    for pose_name in STATIC_POSES:
        act = bpy.data.actions.new(name=f"pose_{pose_name}")
        act.use_fake_user = True
        rig.animation_data.action = act
        apply_pose(rig, pose_name, frame=1, apply_expr=False)
        actions.append(act)

    # Looping walk cycle action
    walk_act = bpy.data.actions.new(name="pose_walk")
    walk_act.use_fake_user = True
    rig.animation_data.action = walk_act
    for f, hips_dz, bones in WALK_KEYFRAMES:
        for pb in rig.pose.bones:
            pb.location = (0.0, 0.0, 0.0)
            pb.rotation_euler = (0.0, 0.0, 0.0)
        rig.pose.bones["hips"].location = (0.0, hips_dz, 0.0)
        rig.pose.bones["hips"].keyframe_insert(data_path="location", frame=f)
        for bname, degs in bones.items():
            if bname in rig.pose.bones:
                rig.pose.bones[bname].rotation_euler = tuple(math.radians(a) for a in degs)
        for pb in rig.pose.bones:
            pb.keyframe_insert(data_path="rotation_euler", frame=f)
    actions.append(walk_act)

    # Reset back to idle
    rig.animation_data.action = None
    apply_pose(rig, "idle")
    return actions


def _setup_neutral_studio(width: int, height: int, samples: int = 16):
    bpy, _, _, _, _ = _require_bpy()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    configure_eevee(scene, width=width, height=height, samples=samples)

    world = bpy.data.worlds.new("NeutralWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.42, 0.44, 0.48, 1.0)
        bg.inputs[1].default_value = 1.0

    # Neutral floor plane
    bpy.ops.mesh.primitive_plane_add(size=30.0, location=(0.0, 0.0, 0.0))
    floor = bpy.context.active_object
    fmat = make_flat_material("StudioFloor", [0.36, 0.38, 0.42, 1.0])
    floor.data.materials.append(fmat)

    # Soft key light (only affects non-emissive or shadows)
    ldata = bpy.data.lights.new("KeySun", type="SUN")
    ldata.energy = 2.0
    lobj = bpy.data.objects.new("KeySun", ldata)
    scene.collection.objects.link(lobj)
    lobj.rotation_euler = (math.radians(50), math.radians(10), math.radians(30))
    return scene


def _add_label(text: str, location, size: float = 0.16):
    bpy, _, _, _, _ = _require_bpy()
    font_curve = bpy.data.curves.new(type="FONT", name=f"Label_{text}")
    font_curve.body = text
    font_curve.size = size
    font_curve.align_x = "CENTER"
    obj = bpy.data.objects.new(f"LabelObj_{text}", font_curve)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = location
    obj.rotation_euler = (math.radians(90), 0.0, 0.0)
    mat = make_flat_material(f"LabelMat_{text}", [0.95, 0.96, 0.98, 1.0])
    obj.data.materials.append(mat)
    return obj


def render_turnaround(config_path: Path, out_path: Path) -> None:
    bpy, _, _, _, Vector = _require_bpy()
    scene = _setup_neutral_studio(width=1200, height=720, samples=16)

    views = [
        ("FRONT", -1.25, 0.0),
        ("3/4", 0.0, math.radians(-38.0)),
        ("SIDE", 1.25, math.radians(-90.0)),
    ]
    for label, x_pos, rot_z in views:
        rig = build_character(config_path, location=(x_pos, 0.0, 0.0), rotation_z=rot_z, name_prefix=f"Turn_{label}")
        apply_pose(rig, "idle")
        _add_label(label, (x_pos, -0.35, -0.22), size=0.14)

    cam_data = bpy.data.cameras.new("TurnCam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = 4.2
    cam_obj = bpy.data.objects.new("TurnCam", cam_data)
    scene.collection.objects.link(cam_obj)
    cam_obj.location = (0.0, -5.0, 0.72)
    cam_obj.rotation_euler = (math.radians(90), 0.0, 0.0)
    scene.camera = cam_obj

    out_path.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(out_path.resolve())
    bpy.ops.render.render(write_still=True)


def render_pose_sheet(config_path: Path, out_path: Path) -> None:
    bpy, _, _, _, _ = _require_bpy()
    scene = _setup_neutral_studio(width=1280, height=960, samples=16)

    pose_names = ["idle", "talk", "point", "shock", "shrug", "think", "sit", "walk"]
    cols = 4
    spacing_x = 1.45
    spacing_z = 2.05

    for idx, pname in enumerate(pose_names):
        col_i = idx % cols
        row_i = idx // cols
        x_pos = (col_i - 1.5) * spacing_x
        z_pos = (1 - row_i) * spacing_z
        rot_z = math.radians(-22.0) if pname == "walk" else math.radians(-12.0)
        rig = build_character(config_path, location=(x_pos, 0.0, z_pos), rotation_z=rot_z, name_prefix=f"Pose_{pname}")
        apply_pose(rig, pname)
        _add_label(pname.upper(), (x_pos, -0.35, z_pos - 0.24), size=0.14)

    cam_data = bpy.data.cameras.new("PoseCam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = 6.2
    cam_obj = bpy.data.objects.new("PoseCam", cam_data)
    scene.collection.objects.link(cam_obj)
    cam_obj.location = (0.0, -6.0, 1.75)
    cam_obj.rotation_euler = (math.radians(90), 0.0, 0.0)
    scene.camera = cam_obj

    out_path.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(out_path.resolve())
    bpy.ops.render.render(write_still=True)


def export_poses_blend(config_path: Path, out_blend: Path) -> None:
    bpy, _, _, _, _ = _require_bpy()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    rig = build_character(config_path, name_prefix="BaseChar")
    create_pose_actions(rig)
    out_blend.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out_blend.resolve()))


def _blender_main():
    char_configs = [
        PROJECT_ROOT / "assets" / "characters" / "raka.json",
        PROJECT_ROOT / "assets" / "characters" / "nadia.json",
    ]
    out_dir = PROJECT_ROOT / "out" / "draft"

    # 1. Export poses.blend
    export_poses_blend(char_configs[0], PROJECT_ROOT / "assets" / "characters" / "poses.blend")

    # 2. Render turnarounds & pose sheets for both characters
    for cfg in char_configs:
        stem = cfg.stem
        render_turnaround(cfg, out_dir / f"{stem}_turnaround.png")
        render_pose_sheet(cfg, out_dir / f"{stem}_poses.png")


if __name__ == "__main__":
    if "bpy" in sys.modules:
        _blender_main()
    else:
        # Spawn headless Blender to run this script
        sys.path.insert(0, str(PROJECT_ROOT / "tools"))
        from render_shot import find_blender

        blender_bin = find_blender()
        if not blender_bin:
            raise SystemExit("Blender executable not found.")
        cmd = [
            blender_bin,
            "--background",
            "--factory-startup",
            "--python",
            str(Path(__file__).resolve()),
        ]
        res = subprocess.run(cmd)
        raise SystemExit(res.returncode)
