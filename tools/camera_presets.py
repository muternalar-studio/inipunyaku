"""Camera preset library and foreground-occluder helper for 9:16 cartoon shots.

Every preset computes start/end camera locations, targets, focal length, and DoF
relative to a subject character's position and facing direction, so shot JSONs stay short.

Verification contact sheet:
    python tools/camera_presets.py
"""

from __future__ import annotations

import math
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Canonical preset names + hyphen/space aliases
PRESET_ALIASES: dict[str, str] = {
    "wide": "wide",
    "medium": "medium",
    "close_up": "close_up",
    "close-up": "close_up",
    "closeup": "close_up",
    "extreme_close_up": "extreme_close_up",
    "extreme-close-up": "extreme_close_up",
    "extreme close-up": "extreme_close_up",
    "over_the_shoulder": "over_the_shoulder",
    "over-the-shoulder": "over_the_shoulder",
    "over the shoulder": "over_the_shoulder",
    "ots": "over_the_shoulder",
    "low_angle": "low_angle",
    "low-angle": "low_angle",
    "low angle": "low_angle",
    "push_in": "push_in",
    "push-in": "push_in",
    "push in": "push_in",
    "pull_out": "pull_out",
    "pull-out": "pull_out",
    "pull out": "pull_out",
    "whip_pan": "whip_pan",
    "whip-pan": "whip_pan",
    "whip pan": "whip_pan",
}

# Defaults for 9:16 vertical framing (character height ~1.55m, head center ~1.18m)
CAMERA_PRESETS: dict[str, dict] = {
    "wide": {
        "lens": 26.0,
        "fstop": 2.8,
        "distance": 2.85,
        "end_distance": 2.75,
        "cam_z": 1.32,
        "target_z": 1.00,
        "lateral": 0.45,
        "end_lateral": 0.45,
        "focus_offset": -0.25,
        "motion": "subtle_drift",
    },
    "medium": {
        "lens": 36.0,
        "fstop": 2.2,
        "distance": 2.05,
        "end_distance": 1.98,
        "cam_z": 1.15,
        "target_z": 0.98,
        "lateral": 0.18,
        "end_lateral": 0.18,
        "focus_offset": -0.30,
        "motion": "subtle_drift",
    },
    "close_up": {
        "lens": 46.0,
        "fstop": 1.9,
        "distance": 1.92,
        "end_distance": 1.85,
        "cam_z": 1.14,
        "target_z": 1.14,
        "lateral": -0.08,
        "end_lateral": -0.08,
        "focus_offset": -0.32,
        "motion": "subtle_drift",
    },
    "extreme_close_up": {
        "lens": 64.0,
        "fstop": 1.6,
        "distance": 1.72,
        "end_distance": 1.66,
        "cam_z": 1.18,
        "target_z": 1.18,
        "lateral": 0.0,
        "end_lateral": 0.0,
        "focus_offset": -0.34,
        "motion": "subtle_drift",
    },
    "over_the_shoulder": {
        "lens": 38.0,
        "fstop": 2.0,
        "distance": 1.85,
        "end_distance": 1.78,
        "cam_z": 1.24,
        "target_z": 1.12,
        "lateral": -0.62,
        "end_lateral": -0.58,
        "focus_offset": -0.28,
        "motion": "subtle_drift",
    },
    "low_angle": {
        "lens": 32.0,
        "fstop": 2.0,
        "distance": 1.85,
        "end_distance": 1.78,
        "cam_z": 0.62,
        "target_z": 1.08,
        "lateral": 0.42,
        "end_lateral": 0.42,
        "focus_offset": -0.30,
        "motion": "subtle_drift",
    },
    "push_in": {
        "lens": 42.0,
        "fstop": 2.0,
        "distance": 2.25,
        "end_distance": 1.72,
        "cam_z": 1.12,
        "target_z": 1.10,
        "lateral": -0.10,
        "end_lateral": -0.06,
        "focus_offset": -0.30,
        "motion": "push",
    },
    "pull_out": {
        "lens": 42.0,
        "fstop": 2.2,
        "distance": 1.72,
        "end_distance": 2.38,
        "cam_z": 1.12,
        "target_z": 1.06,
        "lateral": 0.0,
        "end_lateral": 0.14,
        "focus_offset": -0.30,
        "motion": "pull",
    },
    "whip_pan": {
        "lens": 40.0,
        "fstop": 2.2,
        "distance": 2.05,
        "end_distance": 2.05,
        "cam_z": 1.15,
        "target_z": 1.12,
        "lateral": -0.15,
        "end_lateral": 0.95,
        "target_lateral_end": 1.10,
        "focus_offset": -0.30,
        "motion": "whip",
    },
}


def canonical_preset_name(name: str) -> str:
    key = name.strip().lower()
    if key in PRESET_ALIASES:
        return PRESET_ALIASES[key]
    raise ValueError(f"Unknown camera preset '{name}'. Valid presets: {sorted(CAMERA_PRESETS.keys())}")


def resolve_camera_spec(cam_spec: dict, subject_loc=(0.0, 0.0, 0.0)) -> dict:
    """Resolve a short preset-based camera dict into explicit start/end locations, targets, lens, fstop."""
    # If explicit coordinates are already provided, respect them with defaults
    if "start_location" in cam_spec and "start_target" in cam_spec:
        return {
            "start_location": list(cam_spec["start_location"]),
            "end_location": list(cam_spec.get("end_location", cam_spec["start_location"])),
            "start_target": list(cam_spec["start_target"]),
            "end_target": list(cam_spec.get("end_target", cam_spec["start_target"])),
            "lens": float(cam_spec.get("lens", 45.0)),
            "fstop": float(cam_spec.get("fstop", 2.2)),
            "focus_target_offset": float(cam_spec.get("focus_target_offset", -0.30)),
            "foreground_occluder": cam_spec.get("foreground_occluder", False),
            "motion": cam_spec.get("motion", "linear"),
        }

    pname = canonical_preset_name(cam_spec.get("preset", "medium"))
    p = CAMERA_PRESETS[pname]

    sx, sy, sz = subject_loc
    dist0 = float(cam_spec.get("distance", p["distance"]))
    dist1 = float(cam_spec.get("end_distance", p["end_distance"]))
    cam_z = float(cam_spec.get("cam_z", sz + p["cam_z"]))
    tgt_z = float(cam_spec.get("target_z", sz + p["target_z"]))
    lat0 = float(cam_spec.get("lateral", p["lateral"]))
    lat1 = float(cam_spec.get("end_lateral", p["end_lateral"]))
    tgt_lat_end = float(cam_spec.get("target_lateral_end", p.get("target_lateral_end", 0.0)))

    # Camera sits in front of subject (-Y direction)
    s_loc = [sx + lat0, sy - dist0, cam_z]
    e_loc = [sx + lat1, sy - dist1, cam_z]
    s_tgt = [sx, sy, tgt_z]
    e_tgt = [sx + tgt_lat_end, sy, tgt_z]

    return {
        "start_location": list(cam_spec.get("start_location", s_loc)),
        "end_location": list(cam_spec.get("end_location", e_loc)),
        "start_target": list(cam_spec.get("start_target", s_tgt)),
        "end_target": list(cam_spec.get("end_target", e_tgt)),
        "lens": float(cam_spec.get("lens", p["lens"])),
        "fstop": float(cam_spec.get("fstop", p["fstop"])),
        "focus_target_offset": float(cam_spec.get("focus_target_offset", p["focus_offset"])),
        "foreground_occluder": cam_spec.get("foreground_occluder", False),
        "motion": cam_spec.get("motion", p["motion"]),
    }


def spawn_foreground_occluder(scene, cam_obj, style: str | bool = True, duration: int = 90):
    """Attach a stylized blurred foreground leaf/prop near the lens edge for depth parallax."""
    import bpy
    import bmesh
    from mathutils import Matrix, Vector

    if not style:
        return None

    col = bpy.data.collections.new("FG_Occluder")
    scene.collection.children.link(col)

    mat = bpy.data.materials.new("FG_OccluderMat")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        # Lush muted plant green (or warm terracotta if style == 'mug')
        if style == "mug":
            bsdf.inputs["Base Color"].default_value = (0.58, 0.16, 0.08, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.45
        else:
            bsdf.inputs["Base Color"].default_value = (0.045, 0.21, 0.07, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.55

    bm = bmesh.new()
    if style == "mug":
        bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=0.06, radius2=0.06, depth=0.14)
    else:
        bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=10, radius=1.0)
        bmesh.ops.transform(bm, matrix=Matrix.Diagonal((0.12, 0.04, 0.22, 1.0)), verts=bm.verts)
    mesh = bpy.data.meshes.new("FG_OccluderMesh")
    bm.to_mesh(mesh)
    bm.free()
    for poly in mesh.polygons:
        poly.use_smooth = True

    obj = bpy.data.objects.new("FG_OccluderObj", mesh)
    col.objects.link(obj)
    obj.data.materials.append(mat)

    # Parent to camera in camera-local space: -Z is forward, -X is left, -Y is bottom
    obj.parent = cam_obj
    obj.location = Vector((-0.24, -0.22, -0.68))
    obj.rotation_euler = (math.radians(15), math.radians(22), math.radians(-18))

    # Subtle parallax drift across the frame during the shot
    obj.keyframe_insert(data_path="location", frame=1)
    obj.location = Vector((-0.29, -0.20, -0.66))
    obj.keyframe_insert(data_path="location", frame=max(2, duration))
    return obj


# ---------------------------------------------------------------------------
# Phase 5 Verification: render 1 still per preset + contact sheet
# ---------------------------------------------------------------------------
def _verify_presets_blender():
    import bpy
    from mathutils import Vector

    sys.path.insert(0, str(PROJECT_ROOT / "tools"))
    import make_character as mc
    import sets as set_mod

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    mc.configure_eevee(scene, width=360, height=640, samples=12)

    office = set_mod.load_set("office")
    p1 = office["positions"]["pos_1"]
    p2 = office["positions"]["pos_2"]
    raka = mc.build_character(
        PROJECT_ROOT / "assets" / "characters" / "raka.json",
        location=p1["location"],
        rotation_z=math.radians(4.0),
        name_prefix="Raka",
    )
    nadia = mc.build_character(
        PROJECT_ROOT / "assets" / "characters" / "nadia.json",
        location=p2["location"],
        rotation_z=math.radians(-22.0),
        name_prefix="Nadia",
    )
    mc.apply_pose(raka, "talk")
    mc.set_expression(raka, mouth="smile", brow="raised")
    mc.apply_pose(nadia, "idle")

    out_dir = PROJECT_ROOT / "out" / "draft" / "presets"
    out_dir.mkdir(parents=True, exist_ok=True)

    tests = [
        ("wide", {"preset": "wide"}),
        ("medium", {"preset": "medium"}),
        ("close_up", {"preset": "close_up"}),
        ("extreme_close_up", {"preset": "extreme_close_up"}),
        ("over_the_shoulder", {"preset": "over_the_shoulder"}),
        ("low_angle", {"preset": "low_angle"}),
        ("push_in", {"preset": "push_in"}),
        ("pull_out", {"preset": "pull_out"}),
        ("whip_pan", {"preset": "whip_pan"}),
        ("fg_occluder", {"preset": "close_up", "foreground_occluder": True}),
    ]

    for label, spec in tests:
        res = resolve_camera_spec(spec, subject_loc=p1["location"])
        # For pull_out/whip_pan show mid-move so motion is visible
        use_end = label in ("pull_out", "whip_pan")
        cloc = Vector(res["end_location"] if use_end else res["start_location"])
        ctgt = Vector(res["end_target"] if use_end else res["start_target"])
        fdist = max(0.4, (ctgt - cloc).length + res["focus_target_offset"])
        cam = set_mod.setup_camera(scene, cloc, ctgt, lens=res["lens"], fstop=res["fstop"], focus_distance=fdist, name=f"Cam_{label}")
        occ = spawn_foreground_occluder(scene, cam, res["foreground_occluder"], duration=60)
        scene.render.filepath = str((out_dir / f"{label}.png").resolve())
        bpy.ops.render.render(write_still=True)
        if occ is not None:
            bpy.data.objects.remove(occ, do_unlink=True)
        bpy.data.objects.remove(cam, do_unlink=True)


def _stitch_contact_sheet():
    out_dir = PROJECT_ROOT / "out" / "draft" / "presets"
    contact = PROJECT_ROOT / "out" / "draft" / "camera_presets_contact.png"
    labels = [
        "wide", "medium", "close_up", "extreme_close_up", "over_the_shoulder",
        "low_angle", "push_in", "pull_out", "whip_pan", "fg_occluder",
    ]
    inputs = []
    filters = []
    for i, lbl in enumerate(labels):
        inputs.extend(["-i", str(out_dir / f"{lbl}.png")])
        safe_lbl = lbl.replace("_", " ").upper()
        filters.append(
            f"[{i}:v]drawbox=x=0:y=0:w=iw:h=44:color=black@0.65:t=fill,"
            f"drawtext=fontfile='C\\:/Windows/Fonts/arialbd.ttf':text='{safe_lbl}':fontcolor=white:fontsize=22:x=(w-text_w)/2:y=11[v{i}]"
        )
    stack_in = "".join(f"[v{i}]" for i in range(len(labels)))
    filters.append(f"{stack_in}xstack=inputs=10:layout=0_0|w0_0|w0+w1_0|w0+w1+w2_0|w0+w1+w2+w3_0|0_h0|w0_h0|w0+w1_h0|w0+w1+w2_h0|w0+w1+w2+w3_h0[out]")
    cmd = ["ffmpeg", "-y", *inputs, "-filter_complex", ";".join(filters), "-map", "[out]", "-frames:v", "1", str(contact)]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        print(res.stderr, file=sys.stderr)
        raise SystemExit(f"ffmpeg contact sheet failed: {res.returncode}")
    print(f"Created contact sheet: {contact}")


if __name__ == "__main__":
    if "bpy" in sys.modules:
        _verify_presets_blender()
    else:
        sys.path.insert(0, str(PROJECT_ROOT / "tools"))
        from render_shot import find_blender

        blender_bin = find_blender()
        if not blender_bin:
            raise SystemExit("Blender not found.")
        res = subprocess.run([blender_bin, "--background", "--factory-startup", "--python", str(Path(__file__).resolve())])
        if res.returncode != 0:
            raise SystemExit(res.returncode)
        _stitch_contact_sheet()
