"""Blender 2.5D cutout puppet rig loader for the user's chibi-base-character-pack.

Loads any skin in assets/characters/chibi_pack/rig/parts/<skin>/ using its exact
rig_manifest.json pivots, builds a clean FK hierarchy (root -> body -> head/arms/legs +
swappable expr/eyes/mouth + optional hand_item), and shades each PNG as flat unlit
alpha-cutout art inside our richly lit 3D Blender sets.

Verification test (renders cast sheet + chibi characters inside the 3D office):
    python tools/chibi_rig.py
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CHIBI_RIG_ROOT = PROJECT_ROOT / "assets" / "characters" / "chibi_pack" / "rig"
CHIBI_PARTS_DIR = CHIBI_RIG_ROOT / "parts"
COMMON_PROPS_DIR = CHIBI_PARTS_DIR / "common"

PX_TO_WORLD = 1.0 / 500.0
DEFAULT_SCALE = 0.78  # Maps ~1000px character height to ~1.55m office world scale

# 2D cutout pose library (angles in degrees, positive = CCW on screen when facing camera)
CHIBI_POSES: dict[str, dict] = {
    "idle": {
        "body_dz": 0.0, "body_tilt": 0.0, "head_rot": 2.0,
        "arm_l": -6.0, "arm_r": 6.0, "leg_l": 0.0, "leg_r": 0.0,
        "expr": "senyum", "eyes": "open", "mouth": "smile",
    },
    "talk": {
        "body_dz": 0.0, "body_tilt": -3.5, "head_rot": 6.0,
        "arm_l": -32.0, "arm_r": 48.0, "leg_l": 0.0, "leg_r": 0.0,
        "expr": "senyum", "eyes": "open", "mouth": "open_a",
    },
    "wave": {
        "body_dz": 0.02, "body_tilt": -5.0, "head_rot": 7.0,
        "arm_l": -14.0, "arm_r": 128.0, "leg_l": 0.0, "leg_r": 0.0,
        "expr": "gembira", "eyes": "happy", "mouth": "open_a",
    },
    "cheer": {
        "body_dz": 0.04, "body_tilt": 0.0, "head_rot": -4.0,
        "arm_l": -132.0, "arm_r": 132.0, "leg_l": -8.0, "leg_r": 8.0,
        "expr": "gembira", "eyes": "happy", "mouth": "open_a",
    },
    "point": {
        "body_dz": 0.0, "body_tilt": 5.0, "head_rot": -7.0,
        "arm_l": -12.0, "arm_r": 102.0, "leg_l": -4.0, "leg_r": 4.0,
        "expr": "kaget", "eyes": "open", "mouth": "open_a",
    },
    "shock": {
        "body_dz": 0.04, "body_tilt": 0.0, "head_rot": -5.0,
        "arm_l": -118.0, "arm_r": 118.0, "leg_l": -6.0, "leg_r": 6.0,
        "expr": "kaget", "eyes": "wide", "mouth": "open_o",
    },
    "shrug": {
        "body_dz": 0.0, "body_tilt": 4.0, "head_rot": 10.0,
        "arm_l": -64.0, "arm_r": 64.0, "leg_l": 0.0, "leg_r": 0.0,
        "expr": "terdiam", "eyes": "half", "mouth": "closed",
    },
    "think": {
        "body_dz": 0.0, "body_tilt": -4.0, "head_rot": -10.0,
        "arm_l": -12.0, "arm_r": 72.0, "leg_l": 0.0, "leg_r": 0.0,
        "expr": "terdiam", "eyes": "half", "mouth": "closed",
    },
    "angry": {
        "body_dz": -0.02, "body_tilt": 5.0, "head_rot": -5.0,
        "arm_l": -26.0, "arm_r": 28.0, "leg_l": -6.0, "leg_r": 6.0,
        "expr": "marah", "eyes": "glare", "mouth": "open_a",
    },
    "sad": {
        "body_dz": -0.03, "body_tilt": -5.0, "head_rot": -12.0,
        "arm_l": 10.0, "arm_r": -10.0, "leg_l": 0.0, "leg_r": 0.0,
        "expr": "sedih", "eyes": "closed", "mouth": "frown",
    },
    "sit": {
        "body_dz": -0.18, "body_tilt": 0.0, "head_rot": 0.0,
        "arm_l": -18.0, "arm_r": 18.0, "leg_l": -28.0, "leg_r": 28.0,
        "expr": "senyum", "eyes": "open", "mouth": "smile",
    },
    "walk": {
        "body_dz": 0.02, "body_tilt": 6.0, "head_rot": -4.0,
        "arm_l": 30.0, "arm_r": -30.0, "leg_l": -24.0, "leg_r": 24.0,
        "expr": "senyum", "eyes": "open", "mouth": "smile",
    },
}

# Map generic English mouth/brow names to chibi pack part keys
MOUTH_MAP = {
    "smile": "mouth_smile",
    "flat": "mouth_closed",
    "closed": "mouth_closed",
    "frown": "mouth_frown",
    "small_open": "mouth_open_o",
    "open_o": "mouth_open_o",
    "wide_open": "mouth_open_a",
    "open_a": "mouth_open_a",
    "shout": "mouth_open_a",
}

EYE_MAP = {
    "open": "eyes_open",
    "half": "eyes_half",
    "closed": "eyes_closed",
    "wide": "eyes_wide",
    "happy": "eyes_happy",
    "glare": "eyes_glare",
}

BROW_TO_EXPR = {
    "neutral": "expr_senyum",
    "raised": "expr_kaget",
    "angry": "expr_marah",
    "worried": "expr_sedih",
    "senyum": "expr_senyum",
    "kaget": "expr_kaget",
    "gembira": "expr_gembira",
    "terdiam": "expr_terdiam",
    "melotot": "expr_melotot",
    "marah": "expr_marah",
    "cemberut": "expr_cemberut",
    "sedih": "expr_sedih",
}


def list_available_skins() -> list[str]:
    if not CHIBI_PARTS_DIR.exists():
        return []
    return sorted(
        d.name for d in CHIBI_PARTS_DIR.iterdir()
        if d.is_dir() and (d / "rig_manifest.json").exists()
    )


def _require_bpy():
    import bpy
    import bmesh
    from mathutils import Euler, Vector
    return bpy, bmesh, Euler, Vector


def _make_cutout_material(name: str, img_path: Path, emission_strength: float = 1.0):
    """2-tone cel-shaded alpha-cutout shader (keeps 2D outlines crisp while catching scene light)."""
    bpy, _, _, _ = _require_bpy()
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = emission_strength
    tex = nt.nodes.new("ShaderNodeTexImage")

    img = bpy.data.images.load(str(img_path.resolve()), check_existing=True)
    tex.image = img

    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.inputs["Saturation"].default_value = 1.32
    hsv.inputs["Value"].default_value = 0.98

    diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
    diff.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    s2rgb = nt.nodes.new("ShaderNodeShaderToRGB")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "EASE"
    ramp.color_ramp.elements[0].position = 0.15
    ramp.color_ramp.elements[0].color = (0.82, 0.82, 0.84, 1.0)
    ramp.color_ramp.elements[1].position = 0.50
    ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)

    # Subtle directional UV cel gradient (brighter top-left, softer shadow bottom-right)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    uv_sub = nt.nodes.new("ShaderNodeMath")
    uv_sub.operation = "SUBTRACT"
    # Y - X gives diagonal top-left (+1) to bottom-right (-1)
    uv_ramp = nt.nodes.new("ShaderNodeValToRGB")
    uv_ramp.color_ramp.interpolation = "EASE"
    uv_ramp.color_ramp.elements[0].position = 0.0
    uv_ramp.color_ramp.elements[0].color = (0.88, 0.88, 0.90, 1.0)
    uv_ramp.color_ramp.elements[1].position = 0.75
    uv_ramp.color_ramp.elements[1].color = (1.03, 1.03, 1.03, 1.0)

    uv_map = nt.nodes.new("ShaderNodeMapRange")
    uv_map.inputs["From Min"].default_value = -1.0
    uv_map.inputs["From Max"].default_value = 1.0
    uv_map.inputs["To Min"].default_value = 0.0
    uv_map.inputs["To Max"].default_value = 1.0

    light_mult = nt.nodes.new("ShaderNodeMix")
    light_mult.data_type = "RGBA"
    light_mult.blend_type = "MULTIPLY"
    light_mult.inputs["Factor"].default_value = 1.0

    mult = nt.nodes.new("ShaderNodeMix")
    mult.data_type = "RGBA"
    mult.blend_type = "MULTIPLY"
    mult.inputs["Factor"].default_value = 1.0

    nt.links.new(tex.outputs["Color"], hsv.inputs["Color"])
    nt.links.new(hsv.outputs["Color"], mult.inputs[6])
    nt.links.new(diff.outputs["BSDF"], s2rgb.inputs["Shader"])
    nt.links.new(s2rgb.outputs["Color"], ramp.inputs["Fac"])
    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Y"], uv_sub.inputs[0])
    nt.links.new(sep.outputs["X"], uv_sub.inputs[1])
    nt.links.new(uv_sub.outputs["Value"], uv_map.inputs["Value"])
    nt.links.new(uv_map.outputs["Result"], uv_ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], light_mult.inputs[6])
    nt.links.new(uv_ramp.outputs["Color"], light_mult.inputs[7])
    nt.links.new(light_mult.outputs[2], mult.inputs[7])
    nt.links.new(mult.outputs[2], em.inputs["Color"])
    nt.links.new(tex.outputs["Alpha"], mix.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix.inputs[1])
    nt.links.new(em.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])

    # Clean alpha cutout in Eevee
    if hasattr(mat, "blend_method"):
        mat.blend_method = "CLIP"
    if hasattr(mat, "alpha_threshold"):
        mat.alpha_threshold = 0.08
    return mat


def _to_world_xz(anchor_x: float, anchor_y: float, scale: float) -> tuple[float, float]:
    return (
        (anchor_x - 500.0) * PX_TO_WORLD * scale,
        (1310.0 - anchor_y) * PX_TO_WORLD * scale,
    )


def _make_pivoted_plane(name: str, meta: dict, img_path: Path, scale: float, col, emission_strength: float = 1.0):
    """Build a vertical XZ plane facing -Y whose origin sits exactly at pivotPx."""
    bpy, bmesh, _, _ = _require_bpy()
    w = float(meta["width"]) * PX_TO_WORLD * scale
    h = float(meta["height"]) * PX_TO_WORLD * scale
    piv_x = float(meta["pivotPx"][0]) * PX_TO_WORLD * scale
    piv_y = float(meta["pivotPx"][1]) * PX_TO_WORLD * scale

    # Image top is y=0, bottom is y=height. In Blender +Z is up:
    x0 = -piv_x
    x1 = w - piv_x
    z1 = piv_y
    z0 = piv_y - h

    bm = bmesh.new()
    v0 = bm.verts.new((x0, 0.0, z0))
    v1 = bm.verts.new((x1, 0.0, z0))
    v2 = bm.verts.new((x1, 0.0, z1))
    v3 = bm.verts.new((x0, 0.0, z1))
    face = bm.faces.new([v0, v1, v2, v3])
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for loop, uv in zip(face.loops, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))):
        loop[uv_layer].uv = uv

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    mat = _make_cutout_material(f"Mat_{name}", img_path, emission_strength=emission_strength)
    obj.data.materials.append(mat)
    return obj


def build_chibi_character(
    skin: str,
    location=(0.0, 0.0, 0.0),
    rotation_z: float = 0.0,
    scale: float = DEFAULT_SCALE,
    hand_item: str | None = None,
    name_prefix: str | None = None,
    emission_strength: float = 1.0,
    facing: str = "front",
):
    """Build a 2.5D rigged chibi character from assets/characters/chibi_pack/rig/parts/<skin>/."""
    bpy, _, Euler, Vector = _require_bpy()
    skin_dir = CHIBI_PARTS_DIR / skin
    manifest_path = skin_dir / "rig_manifest.json"
    if not manifest_path.exists():
        raise FileNotFoundError(
            f"Chibi skin '{skin}' not found at {manifest_path}. Available: {list_available_skins()}"
        )

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    parts = manifest["parts"]
    char_name = name_prefix or skin

    col = bpy.data.collections.new(f"Chibi_{char_name}")
    bpy.context.scene.collection.children.link(col)

    # Root empty at feet (world placement)
    root = bpy.data.objects.new(f"{char_name}_Root", None)
    root.empty_display_type = "PLAIN_AXES"
    root.empty_display_size = 0.25
    col.objects.link(root)

    # Body pivot empty (for squash/stretch, bounce, body tilt)
    torso_meta = parts["torso"]
    tx, tz = _to_world_xz(torso_meta["anchorInFullCanvas"][0], torso_meta["anchorInFullCanvas"][1], scale)
    body = bpy.data.objects.new(f"{char_name}_Body", None)
    col.objects.link(body)
    body.parent = root
    body.location = Vector((tx, 0.0, tz))

    def attach_part(part_key: str, y_depth: float, parent_obj, parent_world_xz: tuple[float, float], custom_dir: Path | None = None, custom_meta: dict | None = None):
        meta = custom_meta or parts[part_key]
        img_file = (custom_dir or skin_dir) / meta["file"]
        obj = _make_pivoted_plane(f"{char_name}_{part_key}", meta, img_file, scale, col, emission_strength=emission_strength)
        px, pz = _to_world_xz(meta["anchorInFullCanvas"][0], meta["anchorInFullCanvas"][1], scale)
        obj.parent = parent_obj
        obj.location = Vector((px - parent_world_xz[0], y_depth, pz - parent_world_xz[1]))
        return obj

    # Legs (parented to root so legs stay grounded while torso bounces slightly)
    leg_l_meta = dict(parts["leg_left"])
    leg_r_meta = dict(parts["leg_right"])
    if facing == "back":
        if (skin_dir / "leg_left_back.png").exists():
            leg_l_meta["file"] = "leg_left_back.png"
        if (skin_dir / "leg_right_back.png").exists():
            leg_r_meta["file"] = "leg_right_back.png"
    attach_part("leg_left", -0.001, root, (0.0, 0.0), custom_meta=leg_l_meta)
    attach_part("leg_right", -0.002, root, (0.0, 0.0), custom_meta=leg_r_meta)

    # Arms & Torso (parented to body)
    attach_part("arm_left", -0.004, body, (tx, tz))
    arm_r = attach_part("arm_right", -0.005, body, (tx, tz))
    torso_meta = dict(parts["torso"])
    if facing == "back" and (skin_dir / "torso_back.png").exists():
        torso_meta["file"] = "torso_back.png"
    attach_part("torso", -0.008, body, (tx, tz), custom_meta=torso_meta)

    # Optional hand prop parented to arm_right
    if hand_item:
        props_manifest_path = COMMON_PROPS_DIR / "props_manifest.json"
        if props_manifest_path.exists():
            cprops = json.loads(props_manifest_path.read_text(encoding="utf-8"))
            pkey = f"prop_{hand_item}" if not hand_item.startswith("prop_") else hand_item
            if pkey in cprops:
                pmeta = dict(cprops[pkey])
                hs = manifest.get("rigMeta", {}).get("handSocketR")
                if hs:
                    pmeta["anchorInFullCanvas"] = hs
                arm_r_ax, arm_r_az = _to_world_xz(
                    parts["arm_right"]["anchorInFullCanvas"][0],
                    parts["arm_right"]["anchorInFullCanvas"][1],
                    scale,
                )
                prop_obj = attach_part(pkey, -0.002, arm_r, (arm_r_ax, arm_r_az), custom_dir=COMMON_PROPS_DIR, custom_meta=pmeta)
                if pkey == "prop_pentungan":
                    # Rotate outward (+Y) so the club points away from body instead of into shoulder
                    prop_obj.rotation_euler = (0.0, math.radians(82.0), 0.0)

    # Head base (parented to body)
    head_meta = dict(parts["head_base"])
    if facing == "back" and (skin_dir / "head_back.png").exists():
        head_meta["file"] = "head_back.png"
    head = attach_part("head_base", -0.012, body, (tx, tz), custom_meta=head_meta)
    hx, hz = _to_world_xz(head_meta["anchorInFullCanvas"][0], head_meta["anchorInFullCanvas"][1], scale)

    # Face overlays (only when facing front)
    if facing != "back":
        for k in parts:
            if k.startswith("expr_"):
                attach_part(k, -0.003, head, (hx, hz))
            elif k.startswith("eyes_"):
                attach_part(k, -0.005, head, (hx, hz))
            elif k.startswith("mouth_"):
                attach_part(k, -0.007, head, (hx, hz))

    # Store metadata
    root["rig_type"] = "chibi_2d"
    root["char_name"] = char_name
    root["chibi_skin"] = skin
    root["base_body_z"] = tz

    # Default pose & expression
    apply_chibi_pose(root, "idle")

    root.location = Vector(location)
    root.rotation_euler = Euler((0.0, 0.0, rotation_z), "XYZ")
    return root


def _find_part(root, suffix: str):
    char_name = root.get("char_name", root.name.replace("_Root", ""))
    target = f"{char_name}_{suffix}"
    stack = [root]
    while stack:
        cur = stack.pop()
        if cur.name == target:
            return cur
        stack.extend(cur.children)
    return None


def _all_descendants(root):
    out = []
    stack = list(root.children)
    while stack:
        cur = stack.pop()
        out.append(cur)
        stack.extend(cur.children)
    return out


def _set_constant_interp(obj, frame: int):
    if not (obj.animation_data and obj.animation_data.action):
        return
    act = obj.animation_data.action
    fcurves = list(act.fcurves) if hasattr(act, "fcurves") else []
    if not fcurves and hasattr(act, "layers"):
        for layer in act.layers:
            for strip in layer.strips:
                for bag in getattr(strip, "channelbags", []):
                    fcurves.extend(bag.fcurves)
    for fc in fcurves:
        for kp in fc.keyframe_points:
            if int(round(kp.co.x)) == frame:
                kp.interpolation = "CONSTANT"


def set_chibi_expression(
    root,
    expr: str | None = None,
    eyes: str | None = None,
    mouth: str | None = None,
    brow: str | None = None,
    frame: int | None = None,
) -> None:
    """Swap active expression overlay, eyes, and mouth (supports both English & Indonesian names)."""
    char_name = root.get("char_name", root.name.replace("_Root", ""))
    desc = _all_descendants(root)

    # Resolve expr key
    expr_key = None
    if expr:
        expr_key = expr if expr.startswith("expr_") else BROW_TO_EXPR.get(expr, f"expr_{expr}")
    elif brow:
        expr_key = BROW_TO_EXPR.get(brow, "expr_senyum")

    if expr_key is not None:
        for obj in desc:
            if obj.name.startswith(f"{char_name}_expr_"):
                is_active = (obj.name == f"{char_name}_{expr_key}")
                obj.scale = (1.0, 1.0, 1.0) if is_active else (0.0, 0.0, 0.0)
                if frame is not None:
                    obj.keyframe_insert(data_path="scale", frame=frame)
                    _set_constant_interp(obj, frame)

    if eyes is not None:
        eye_key = eyes if eyes.startswith("eyes_") else EYE_MAP.get(eyes, f"eyes_{eyes}")
        for obj in desc:
            if obj.name.startswith(f"{char_name}_eyes_"):
                is_active = (obj.name == f"{char_name}_{eye_key}")
                obj.scale = (1.0, 1.0, 1.0) if is_active else (0.0, 0.0, 0.0)
                if frame is not None:
                    obj.keyframe_insert(data_path="scale", frame=frame)
                    _set_constant_interp(obj, frame)

    if mouth is not None:
        m_key = mouth if mouth.startswith("mouth_") else MOUTH_MAP.get(mouth, f"mouth_{mouth}")
        for obj in desc:
            if obj.name.startswith(f"{char_name}_mouth_"):
                is_active = (obj.name == f"{char_name}_{m_key}")
                obj.scale = (1.0, 1.0, 1.0) if is_active else (0.0, 0.0, 0.0)
                if frame is not None:
                    obj.keyframe_insert(data_path="scale", frame=frame)
                    _set_constant_interp(obj, frame)


def apply_chibi_pose(root, pose_name: str, frame: int | None = None, apply_expr: bool = True) -> None:
    """Apply a named 2.5D pose to a chibi cutout rig (optionally keyframed)."""
    spec = CHIBI_POSES.get(pose_name, CHIBI_POSES["idle"])
    base_bz = float(root.get("base_body_z", 0.42))

    body = _find_part(root, "Body")
    head = _find_part(root, "head_base")
    arm_l = _find_part(root, "arm_left")
    arm_r = _find_part(root, "arm_right")
    leg_l = _find_part(root, "leg_left")
    leg_r = _find_part(root, "leg_right")

    if body:
        body.location.z = base_bz + float(spec["body_dz"])
        body.rotation_euler = (0.0, math.radians(-spec["body_tilt"]), 0.0)
        if frame is not None:
            body.keyframe_insert(data_path="location", frame=frame)
            body.keyframe_insert(data_path="rotation_euler", frame=frame)

    for part, key in ((head, "head_rot"), (arm_l, "arm_l"), (arm_r, "arm_r"), (leg_l, "leg_l"), (leg_r, "leg_r")):
        if part:
            part.rotation_euler = (0.0, math.radians(-spec[key]), 0.0)
            if frame is not None:
                part.keyframe_insert(data_path="rotation_euler", frame=frame)

    if apply_expr:
        set_chibi_expression(root, expr=spec["expr"], eyes=spec["eyes"], mouth=spec["mouth"], frame=frame)


def animate_chibi_acting(root, cspec: dict, dur: int) -> None:
    """Keyframe clean poses (with rotation/position anticipation & overshoot), talking nods, expressions, and blinks."""
    pose_kfs = sorted(cspec.get("pose_keyframes", [{"frame": 1, "pose": "idle"}]), key=lambda k: k["frame"])
    base_bz = float(root.get("base_body_z", 0.42))
    body = _find_part(root, "Body")
    head = _find_part(root, "head_base")
    arm_l = _find_part(root, "arm_left")
    arm_r = _find_part(root, "arm_right")
    leg_l = _find_part(root, "leg_left")
    leg_r = _find_part(root, "leg_right")
    is_frozen = bool(cspec.get("frozen", False))

    prev = CHIBI_POSES["idle"]
    for idx, pk in enumerate(pose_kfs):
        f = int(pk["frame"])
        pname = pk["pose"]
        tgt = CHIBI_POSES.get(pname, CHIBI_POSES["idle"])
        use_antic = bool(pk.get("anticipation", False)) and idx > 0 and f > 5 and not is_frozen

        if use_antic:
            _walk_ranges = [
                (int(mr["start"]), int(mr["end"])) if isinstance(mr, dict) else (int(mr[0]), int(mr[1]))
                for mr in cspec.get("_moving_ranges", [])
            ]
            f_ant = max(2, f - 4)
            _ant_walk = any(s <= f_ant <= e for s, e in _walk_ranges)
            if body:
                body.location.z = base_bz + prev["body_dz"] - 0.025
                body.rotation_euler = (0.0, math.radians(-(prev["body_tilt"] - 0.22 * (tgt["body_tilt"] - prev["body_tilt"]))), 0.0)
                body.keyframe_insert(data_path="location", frame=f_ant)
                body.keyframe_insert(data_path="rotation_euler", frame=f_ant)
            for part, key in ((head, "head_rot"), (arm_l, "arm_l"), (arm_r, "arm_r"), (leg_l, "leg_l"), (leg_r, "leg_r")):
                if part:
                    if _ant_walk and key in ("leg_l", "leg_r"):
                        continue
                    ang = prev[key] - 0.22 * (tgt[key] - prev[key])
                    part.rotation_euler = (0.0, math.radians(-ang), 0.0)
                    part.keyframe_insert(data_path="rotation_euler", frame=f_ant)

            f_over = min(dur - 2, f + 3)
            f_settle = min(dur, f + 7)
            _over_walk = any(s <= f_over <= e for s, e in _walk_ranges)
            if f_over > f:
                if body:
                    body.location.z = base_bz + tgt["body_dz"] + 0.018
                    body.rotation_euler = (0.0, math.radians(-(tgt["body_tilt"] + 0.16 * (tgt["body_tilt"] - prev["body_tilt"]))), 0.0)
                    body.keyframe_insert(data_path="location", frame=f_over)
                    body.keyframe_insert(data_path="rotation_euler", frame=f_over)
                for part, key in ((head, "head_rot"), (arm_l, "arm_l"), (arm_r, "arm_r"), (leg_l, "leg_l"), (leg_r, "leg_r")):
                    if part:
                        if _over_walk and key in ("leg_l", "leg_r"):
                            continue
                        ang = tgt[key] + 0.16 * (tgt[key] - prev[key])
                        part.rotation_euler = (0.0, math.radians(-ang), 0.0)
                        part.keyframe_insert(data_path="rotation_euler", frame=f_over)
                apply_chibi_pose(root, pname, frame=f_settle, apply_expr=False)

        apply_chibi_pose(root, pname, frame=f, apply_expr=False)
        prev = tgt

    # Expression keyframes
    expr_kfs = sorted(cspec.get("expression_keyframes", [{"frame": 1, "mouth": "smile", "brow": "neutral"}]), key=lambda k: k["frame"])
    for ek in expr_kfs:
        set_chibi_expression(
            root,
            expr=ek.get("expr"),
            eyes=ek.get("eyes", "open"),
            mouth=ek.get("mouth", "smile"),
            brow=ek.get("brow"),
            frame=int(ek["frame"]),
        )

    # Talking mouth chatter + calm conversational head nods & hand gestures during talking_ranges
    if not is_frozen:
        mouth_cycle = ("open_a", "open_o", "open_a", "smile")
        for tr in cspec.get("talking_ranges", []):
            sf, ef = max(1, int(tr[0])), min(dur, int(tr[1]))
            for m_idx, tf in enumerate(range(sf, ef + 1, 8)):
                set_chibi_expression(root, mouth=mouth_cycle[m_idx % len(mouth_cycle)], frame=tf)
            for g_idx, gf in enumerate(range(sf, ef + 1, 16)):
                sign = 1.0 if g_idx % 2 == 0 else -1.0
                if head:
                    head.rotation_euler = (0.0, math.radians(sign * 2.5), 0.0)
                    head.keyframe_insert(data_path="rotation_euler", frame=gf)
                if arm_l:
                    arm_l.rotation_euler = (0.0, math.radians(-(-8.0 + sign * 4.0)), 0.0)
                    arm_l.keyframe_insert(data_path="rotation_euler", frame=gf)
                if arm_r:
                    arm_r.rotation_euler = (0.0, math.radians(-(12.0 - sign * 5.0)), 0.0)
                    arm_r.keyframe_insert(data_path="rotation_euler", frame=gf)

        # Automatic walk-cycle: calm 14f cadence, flat-on Z=0 legs (no 180° Z-flip edge-on clipping)
        moving_ranges = cspec.get("_moving_ranges", [])
        def _mr_bounds(mr) -> tuple[int, int, float]:
            if isinstance(mr, dict):
                return int(mr["start"]), int(mr["end"]), float(mr.get("dx", 0.0))
            return int(mr[0]), int(mr[1]), 0.0

        def _in_ranges(fr: int, ranges: list) -> bool:
            for r in ranges:
                rs, re, _ = _mr_bounds(r)
                if rs <= fr <= re:
                    return True
            return False

        for mr_idx, mr in enumerate(moving_ranges):
            raw_sf, raw_ef, _dx = _mr_bounds(mr)
            sf, ef = max(1, raw_sf), min(dur, raw_ef)
            if ef <= sf:
                continue
            for w_idx, wf in enumerate(range(sf, ef + 1, 14)):
                even = (w_idx % 2 == 0)
                sign = 1.0 if even else -1.0
                if body:
                    body.location.z = base_bz + (0.038 if even else 0.018)
                    body.rotation_euler = (0.0, math.radians(sign * 1.8), 0.0)
                    body.keyframe_insert(data_path="location", frame=wf)
                    body.keyframe_insert(data_path="rotation_euler", frame=wf)
                if leg_l and leg_r:
                    leg_l.rotation_euler = (0.0, math.radians(sign * 10.0), 0.0)
                    leg_r.rotation_euler = (0.0, math.radians(-sign * 10.0), 0.0)
                    leg_l.keyframe_insert(data_path="rotation_euler", frame=wf)
                    leg_r.keyframe_insert(data_path="rotation_euler", frame=wf)
                if arm_l and not _in_ranges(wf, cspec.get("talking_ranges", [])):
                    arm_l.rotation_euler = (0.0, math.radians(-sign * 10.0), 0.0)
                    arm_l.keyframe_insert(data_path="rotation_euler", frame=wf)
                if arm_r and not _in_ranges(wf, cspec.get("talking_ranges", [])):
                    arm_r.rotation_euler = (0.0, math.radians(sign * 10.0), 0.0)
                    arm_r.keyframe_insert(data_path="rotation_euler", frame=wf)

            # Reset legs cleanly to neutral stance when stopping (unless next range continues immediately)
            next_sf = _mr_bounds(moving_ranges[mr_idx + 1])[0] if mr_idx + 1 < len(moving_ranges) else None
            if next_sf is None or next_sf > ef + 2:
                if leg_l:
                    leg_l.rotation_euler = (0.0, 0.0, 0.0)
                    leg_l.keyframe_insert(data_path="rotation_euler", frame=ef)
                if leg_r:
                    leg_r.rotation_euler = (0.0, 0.0, 0.0)
                    leg_r.keyframe_insert(data_path="rotation_euler", frame=ef)

        # Gentle keyframed idle/listening motion (no scale stretching!) between poses & walks
        if dur >= 28:
            for b_idx, bf in enumerate(range(20, dur - 4, 28)):
                if any(abs(bf - int(pk["frame"])) <= 6 for pk in pose_kfs):
                    continue
                if _in_ranges(bf, cspec.get("talking_ranges", [])) or _in_ranges(bf, moving_ranges):
                    continue
                active_pose = pose_kfs[0]["pose"]
                for pk in pose_kfs:
                    if int(pk["frame"]) <= bf:
                        active_pose = pk["pose"]
                ps = CHIBI_POSES.get(active_pose, CHIBI_POSES["idle"])
                sign = 1.0 if b_idx % 2 == 0 else -1.0
                if body:
                    body.location.z = base_bz + ps["body_dz"] + (0.007 if sign > 0 else 0.0)
                    body.rotation_euler = (0.0, math.radians(-(ps["body_tilt"] + sign * 1.2)), 0.0)
                    body.keyframe_insert(data_path="location", frame=bf)
                    body.keyframe_insert(data_path="rotation_euler", frame=bf)
                if head:
                    head.rotation_euler = (0.0, math.radians(-(ps["head_rot"] - sign * 2.0)), 0.0)
                    head.keyframe_insert(data_path="rotation_euler", frame=bf)
                if arm_l:
                    arm_l.rotation_euler = (0.0, math.radians(-(ps["arm_l"] + sign * 4.0)), 0.0)
                    arm_l.keyframe_insert(data_path="rotation_euler", frame=bf)
                if arm_r:
                    arm_r.rotation_euler = (0.0, math.radians(-(ps["arm_r"] - sign * 4.0)), 0.0)
                    arm_r.keyframe_insert(data_path="rotation_euler", frame=bf)

    # 3-frame blinks (explicit or automatic every ~85 frames when not frozen)
    blink_frames = list(cspec.get("blinks", []))
    if not blink_frames and not is_frozen and dur >= 90:
        blink_frames = list(range(65, dur - 10, 85))
    for bf in blink_frames:
        bf = int(bf)
        set_chibi_expression(root, eyes="open", frame=max(1, bf - 1))
        set_chibi_expression(root, eyes="closed", frame=bf)
        set_chibi_expression(root, eyes="open", frame=min(dur, bf + 3))


# ---------------------------------------------------------------------------
# Verification: render chibi characters inside our 3D lit Blender office
# ---------------------------------------------------------------------------
def _verify_chibi_in_office():
    bpy, _, _, _ = _require_bpy()
    sys.path.insert(0, str(PROJECT_ROOT / "tools"))
    import make_character as mc
    import sets as set_mod

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    mc.configure_eevee(scene, width=540, height=960, samples=16)

    office = set_mod.load_set("office")
    p1 = office["positions"]["pos_1"]
    p2 = office["positions"]["pos_2"]

    c1 = build_chibi_character(
        "boy",
        location=p1["location"],
        rotation_z=math.radians(4.0),
        hand_item="hp",
        name_prefix="Boy",
    )
    apply_chibi_pose(c1, "wave")

    c2 = build_chibi_character(
        "girl",
        location=p2["location"],
        rotation_z=math.radians(-14.0),
        hand_item="tas",
        name_prefix="Girl",
    )
    apply_chibi_pose(c2, "shock")

    out_dir = PROJECT_ROOT / "out" / "draft"
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. Medium-wide two-shot in the 3D office
    cam1 = set_mod.setup_camera(scene, (0.20, -2.95, 1.24), (0.20, -0.25, 0.96), lens=28.0, fstop=2.4, focus_distance=2.68, name="ChibiWide")
    scene.render.filepath = str((out_dir / "chibi_office_wide.png").resolve())
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam1, do_unlink=True)

    # 2. Close-up on boy with foreground blurred plant
    cam2 = set_mod.setup_camera(scene, (-0.46, -2.42, 1.10), (-0.35, -0.35, 1.12), lens=46.0, fstop=1.9, focus_distance=2.04, name="ChibiCU")
    scene.render.filepath = str((out_dir / "chibi_office_closeup.png").resolve())
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam2, do_unlink=True)

    print(f"Verified chibi rig in 3D office. Available skins ({len(list_available_skins())}): {list_available_skins()}")


if __name__ == "__main__":
    if "bpy" in sys.modules:
        _verify_chibi_in_office()
    else:
        sys.path.insert(0, str(PROJECT_ROOT / "tools"))
        from render_shot import find_blender

        blender_bin = find_blender()
        if not blender_bin:
            raise SystemExit("Blender not found.")
        res = subprocess.run([blender_bin, "--background", "--factory-startup", "--python", str(Path(__file__).resolve())])
        raise SystemExit(res.returncode)
