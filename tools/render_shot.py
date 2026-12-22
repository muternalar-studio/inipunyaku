"""Headless & hybrid Blender shot/scene renderer (one-command reproducible).

Automatically saves each built shot to out/blend/<shot_name>.blend (unless
--no-save-blend is passed or the shot specifies blend_override) so any scene
can be opened and tweaked in Blender GUI and re-rendered via --from-blend.

Usage:
    python tools/render_shot.py                                 # Phase 0 test cube
    python tools/render_shot.py shots/ep01_hook.json            # Draft render + save .blend
    python tools/render_shot.py shots/ep01_hook.json --quality final   # Final render (1080x1920)
    python tools/render_shot.py shots/ep01_hook.json --shot ep01_hook_s01
    python tools/render_shot.py shots/ep01_hook.json --shot ep01_hook_s01 --gui
    python tools/render_shot.py --from-blend out/blend/ep01_hook_s01.blend --quality draft
"""

from __future__ import annotations

import argparse
import glob
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

TEST_SCENE_BPY = r'''
import math
import sys
from pathlib import Path
import bpy

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
out_path = Path(argv[0]) if argv else Path("out/draft/test.png")
width = int(argv[1]) if len(argv) > 1 else 540
height = int(argv[2]) if len(argv) > 2 else 960
samples = int(argv[3]) if len(argv) > 3 else 16

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
engine_enum = [i.identifier for i in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engine_enum else "BLENDER_EEVEE"
scene.eevee.taa_render_samples = samples
scene.render.resolution_x = width
scene.render.resolution_y = height
scene.render.resolution_percentage = 100
scene.render.fps = 30
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = str(out_path.resolve())

world = bpy.data.worlds.new("World")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
if bg:
    bg.inputs[0].default_value = (0.12, 0.14, 0.18, 1.0)
    bg.inputs[1].default_value = 0.8

bpy.ops.mesh.primitive_cube_add(size=2.0, location=(0.0, 0.0, 1.0))
cube = bpy.context.active_object
mat = bpy.data.materials.new("TestCubeMat")
mat.use_nodes = True
bsdf = mat.node_tree.nodes.get("Principled BSDF")
if bsdf:
    bsdf.inputs["Base Color"].default_value = (0.92, 0.42, 0.24, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.4
cube.data.materials.append(mat)

bpy.ops.mesh.primitive_plane_add(size=12.0, location=(0.0, 0.0, 0.0))
plane = bpy.context.active_object
pmat = bpy.data.materials.new("GroundMat")
pmat.use_nodes = True
pbsdf = pmat.node_tree.nodes.get("Principled BSDF")
if pbsdf:
    pbsdf.inputs["Base Color"].default_value = (0.28, 0.30, 0.34, 1.0)
    pbsdf.inputs["Roughness"].default_value = 0.7
plane.data.materials.append(pmat)

ld = bpy.data.lights.new("Sun", type="SUN")
ld.energy = 3.5
lo = bpy.data.objects.new("Sun", ld)
scene.collection.objects.link(lo)
lo.rotation_euler = (math.radians(48), math.radians(15), math.radians(38))

cd = bpy.data.cameras.new("Camera")
cd.lens = 50.0
co = bpy.data.objects.new("Camera", cd)
scene.collection.objects.link(co)
co.location = (5.0, -5.0, 3.6)
co.rotation_euler = (cube.location - co.location).to_track_quat("-Z", "Y").to_euler()
scene.camera = co

out_path.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.render.render(write_still=True)
'''


def find_blender(explicit: str | None = None) -> str | None:
    if explicit:
        return explicit if Path(explicit).exists() else None
    env_bin = os.environ.get("BLENDER_BIN")
    if env_bin and Path(env_bin).exists():
        return env_bin
    on_path = shutil.which("blender")
    if on_path:
        return on_path
    patterns = [
        r"D:\blender\blender.exe",
        r"D:\blender\*\blender.exe",
        r"C:\Program Files\Blender Foundation\Blender *\blender.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Programs\Blender Foundation\Blender *\blender.exe"),
        r"C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe",
    ]
    matches: list[str] = []
    for pat in patterns:
        matches.extend(glob.glob(pat))
    if matches:
        matches.sort(reverse=True)
        return matches[0]
    return None


def _encode_png_seq_to_mp4(seq_dir: Path, out_mp4: Path, fps: int = 30) -> None:
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg",
        "-y",
        "-framerate",
        str(fps),
        "-i",
        str(seq_dir / "frame_%04d.png"),
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-crf",
        "18",
        str(out_mp4),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        print(res.stderr, file=sys.stderr)
        raise SystemExit(f"ffmpeg failed encoding {out_mp4}")


def _encode_animatic_still_to_mp4(still_png: Path, out_mp4: Path, duration_frames: int, fps: int = 30) -> None:
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    dur_sec = duration_frames / float(fps)
    cmd = [
        "ffmpeg",
        "-y",
        "-loop", "1",
        "-i", str(still_png),
        "-t", f"{dur_sec:.4f}",
        "-r", str(fps),
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-crf", "18",
        str(out_mp4),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        print(res.stderr, file=sys.stderr)
        raise SystemExit(f"ffmpeg failed encoding animatic {out_mp4}")


def _resolve_path(p: str | Path) -> Path:
    path = Path(p)
    return path if path.is_absolute() else PROJECT_ROOT / path


def _quality_settings(quality: str) -> tuple[int, int, int]:
    if quality == "final":
        return 1080, 1920, 24
    return 540, 960, 16


def _render_active_scene(
    bpy,
    scene,
    out_dir: Path,
    shot_name: str,
    dur: int,
    width: int,
    height: int,
    animatic: bool,
    preview_frame: int | None = None,
) -> None:
    """Render either a single animatic hero PNG or full PNG animation sequence."""
    t0 = time.perf_counter()
    out_dir.mkdir(parents=True, exist_ok=True)
    if animatic:
        default_hero = max(1, min(dur, dur // 2))
        hero_f = max(1, min(dur, int(preview_frame))) if preview_frame is not None else default_hero
        scene.frame_set(hero_f)
        scene.render.filepath = str((out_dir / "hero.png").resolve())
        bpy.ops.render.render(write_still=True)
        meta = {"fps": int(scene.render.fps), "duration_frames": int(dur)}
        (out_dir / "hero_meta.json").write_text(json.dumps(meta), encoding="utf-8")
        elapsed = time.perf_counter() - t0
        print(f"[ANIMATIC_DONE] {shot_name} | hero_frame={hero_f}/{dur} | {width}x{height} | total={elapsed:.2f}s")
    else:
        scene.render.filepath = str((out_dir / "frame_").resolve())
        bpy.ops.render.render(animation=True)
        elapsed = time.perf_counter() - t0
        print(
            f"[SHOT_DONE] {shot_name} | {dur} frames | {width}x{height} | "
            f"total={elapsed:.2f}s | per_frame={elapsed / max(dur, 1):.3f}s"
        )


def _blender_from_blend(blend_path: Path, quality: str, animatic: bool, out_name: str | None = None) -> None:
    import bpy
    import make_character as mc

    if not blend_path.exists():
        raise SystemExit(f"Blend file not found: {blend_path}")

    bpy.ops.wm.open_mainfile(filepath=str(blend_path.resolve()))
    scene = bpy.context.scene
    width, height, samples = _quality_settings(quality)
    mc.configure_eevee(scene, width=width, height=height, samples=samples)

    dur = max(1, int(scene.frame_end - scene.frame_start + 1))
    shot_name = out_name or blend_path.stem
    out_dir = PROJECT_ROOT / "out" / quality / shot_name
    _render_active_scene(bpy, scene, out_dir, shot_name, dur, width, height, animatic)


# ---------------------------------------------------------------------------
# Blender-side shot rendering engine (invoked when running inside bpy)
# ---------------------------------------------------------------------------
def _blender_render_shots():
    import bpy
    from mathutils import Vector

    sys.path.insert(0, str(PROJECT_ROOT / "tools"))
    import camera_presets as cp
    import chibi_rig as cr
    import make_character as mc
    import sets as set_mod

    argv = sys.argv[sys.argv.index("--") + 1:]
    mode = argv[0]

    if mode == "from_blend":
        blend_path = Path(argv[1])
        quality = argv[2]
        animatic = (argv[3] == "1")
        _blender_from_blend(blend_path, quality, animatic)
        return

    # mode == "from_json"
    shot_json_path = Path(argv[1])
    quality = argv[2]
    only_shot = argv[3] if len(argv) > 3 and argv[3] else None
    animatic = (len(argv) > 4 and argv[4] == "1")
    save_blend = (len(argv) > 5 and argv[5] == "1")
    no_render = (len(argv) > 6 and argv[6] == "1")

    data = json.loads(shot_json_path.read_text(encoding="utf-8"))
    shots_list = data["shots"] if "shots" in data else [data]
    set_name = data.get("set", "office")
    fps = int(data.get("fps", 30))
    wall_screen_path = data.get("wall_screen")

    # Optional word-level timestamps for audio-synced shot durations (Phase 6)
    word_ts = None
    if data.get("timestamps"):
        ts_path = _resolve_path(data["timestamps"])
        if ts_path.exists():
            ts_data = json.loads(ts_path.read_text(encoding="utf-8"))
            word_ts = ts_data.get("words", ts_data) if isinstance(ts_data, dict) else ts_data

    width, height, samples = _quality_settings(quality)
    out_root = PROJECT_ROOT / "out" / quality

    for shot in shots_list:
        shot_name = shot["name"]
        if only_shot and shot_name != only_shot:
            continue

        override_str = shot.get("blend_override")
        if override_str:
            override_path = _resolve_path(override_str)
            if not override_path.exists():
                raise SystemExit(f"Shot '{shot_name}' blend_override not found: {override_path}")
            if save_blend:
                print(f"[BLEND_OVERRIDE_SKIP] {shot_name} -> keeping existing {override_path}")
            if not no_render:
                _blender_from_blend(override_path, quality, animatic, out_name=shot_name)
            continue

        if "duration_frames" in shot:
            dur = int(shot["duration_frames"])
        elif word_ts is not None and "start_word" in shot and "end_word" in shot:
            sw, ew = int(shot["start_word"]), int(shot["end_word"])
            t_start = float(word_ts[sw]["start"])
            t_end = float(word_ts[min(ew, len(word_ts)) - 1]["end"])
            dur = max(15, int(round((t_end - t_start) * fps)))
        else:
            dur = 90
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        mc.configure_eevee(scene, width=width, height=height, samples=samples)
        scene.render.fps = fps
        scene.frame_start = 1
        scene.frame_end = dur
        if shot.get("motion_blur", data.get("motion_blur", True)):
            scene.render.use_motion_blur = True
            if hasattr(scene.render, "motion_blur_shutter"):
                scene.render.motion_blur_shutter = float(shot.get("motion_blur_shutter", 0.45))

        # Load set
        s_info = set_mod.load_set(shot.get("set", set_name))
        ws_img = shot.get("wall_screen", wall_screen_path)
        if ws_img and s_info.get("wall_screen"):
            set_mod.set_wall_screen_image(s_info["wall_screen"], ws_img)

        # Optional 3D car animation keyframes (e.g. house_yard set)
        car_obj = s_info.get("car_root")
        if car_obj is not None and shot.get("car_keyframes"):
            for ckf in sorted(shot["car_keyframes"], key=lambda k: k["frame"]):
                cf = int(ckf["frame"])
                if "location" in ckf:
                    car_obj.location = Vector(ckf["location"])
                    car_obj.keyframe_insert(data_path="location", frame=cf)
                if "rotation_z" in ckf:
                    car_obj.rotation_euler = (0.0, 0.0, math.radians(float(ckf["rotation_z"])))
                    car_obj.keyframe_insert(data_path="rotation_euler", frame=cf)

        # Animate right-side house door open while warga enter, then swing shut (ep06_t02_warga)
        if shot.get("name") == "ep06_t02_warga":
            door_obj = bpy.data.objects.get("KG_Door_R2")
            if door_obj is not None:
                # Open inward into the house (hinged cleanly at y=2.66)
                door_obj.location = Vector((2.10, 2.64, 0.98))
                door_obj.rotation_euler = (0.0, 0.0, math.radians(88.0))
                door_obj.keyframe_insert(data_path="location", frame=1)
                door_obj.keyframe_insert(data_path="rotation_euler", frame=1)
                door_obj.keyframe_insert(data_path="location", frame=225)
                door_obj.keyframe_insert(data_path="rotation_euler", frame=225)
                # Closed flush in doorframe
                door_obj.location = Vector((1.73, 2.25, 0.98))
                door_obj.rotation_euler = (0.0, 0.0, 0.0)
                door_obj.keyframe_insert(data_path="location", frame=265)
                door_obj.keyframe_insert(data_path="rotation_euler", frame=265)

        # Build & animate characters
        char_locs: dict[str, tuple[float, float, float]] = {}
        char_rigs: list[tuple[object, dict, tuple[float, float, float]]] = []
        for cspec in shot.get("characters", []):
            cname = cspec["name"]
            if "location" in cspec:
                loc = tuple(cspec["location"])
                rot_deg = float(cspec.get("rotation_z", 0.0))
            else:
                pos_key = cspec.get("position", "pos_1")
                pdef = s_info["positions"][pos_key]
                loc = tuple(pdef["location"])
                rot_deg = float(cspec.get("rotation_z", pdef["rotation_z"]))
            char_locs[cname] = loc

            if cspec.get("chibi_skin"):
                # Compute real position-change ranges (dist > 0.20) + horizontal direction from location_keyframes.
                # Ignore tiny shifts (< 0.20) used only for camera framing or idle weight-shifts.
                moving_ranges: list[dict] = []
                lkfs = sorted(cspec.get("location_keyframes", []), key=lambda k: k["frame"])
                for i in range(len(lkfs) - 1):
                    p0, p1 = lkfs[i]["location"], lkfs[i + 1]["location"]
                    dist = math.sqrt(sum((a - b) ** 2 for a, b in zip(p0, p1)))
                    if dist > 0.20:
                        moving_ranges.append({
                            "start": int(lkfs[i]["frame"]),
                            "end": int(lkfs[i + 1]["frame"]),
                            "dx": float(p1[0] - p0[0]),
                        })
                if moving_ranges:
                    cspec = dict(cspec)
                    cspec["_moving_ranges"] = moving_ranges

                rig = cr.build_chibi_character(
                    cspec["chibi_skin"],
                    location=loc,
                    rotation_z=math.radians(rot_deg),
                    scale=float(cspec.get("scale", cr.DEFAULT_SCALE)),
                    hand_item=cspec.get("hand_item"),
                    name_prefix=cname,
                )
                cr.animate_chibi_acting(rig, cspec, dur)
            else:
                rig = mc.build_character(
                    cspec["config"],
                    location=loc,
                    rotation_z=math.radians(rot_deg),
                    name_prefix=cname,
                )
                if "outline_width" in cspec:
                    mc.set_outline_width(rig, float(cspec["outline_width"]))

                _animate_character_acting(rig, cspec, dur, mc)
            char_rigs.append((rig, cspec, loc))
            root_obj = rig.get("root") if isinstance(rig, dict) else getattr(rig, "root", rig)
            if root_obj is not None and cspec.get("location_keyframes"):
                for lkf in sorted(cspec["location_keyframes"], key=lambda k: k["frame"]):
                    root_obj.location = Vector(lkf["location"])
                    root_obj.keyframe_insert(data_path="location", frame=int(lkf["frame"]))

        # Animate 3D water splash arc directly out of Lira's bucket (after characters are built)
        if shot.get("set") == "kampung_gang_splash":
            scene.frame_set(20)
            depsgraph = bpy.context.evaluated_depsgraph_get()
            ember_obj = bpy.data.objects.get("Lira_Item_ember")
            if ember_obj is not None:
                eb = ember_obj.evaluated_get(depsgraph).matrix_world.translation
                bx, by, bz = float(eb.x), float(eb.y), float(eb.z) + 0.05
            else:
                bx, by, bz = 0.72, 0.58, 0.62
            scene.frame_set(1)
            for i in range(18):
                drop = bpy.data.objects.get(f"KG_SplashDrop_{i}")
                if drop is None:
                    continue
                t = i / 17.0
                launch_f = 18 + int(i * 1.3)
                mid_f = launch_f + 10
                hit_f = launch_f + 22
                end_f = min(dur, hit_f + 26)
                orig_scale = tuple(drop.scale)
                # Hidden inside Lira's bucket before splash
                drop.location = Vector((bx + (i % 3 - 1) * 0.02, by, bz))
                drop.scale = Vector((0.0, 0.0, 0.0))
                drop.keyframe_insert(data_path="location", frame=1)
                drop.keyframe_insert(data_path="scale", frame=1)
                drop.keyframe_insert(data_path="location", frame=max(1, launch_f - 1))
                drop.keyframe_insert(data_path="scale", frame=max(1, launch_f - 1))
                # Burst out of the bucket
                drop.scale = Vector(orig_scale)
                drop.keyframe_insert(data_path="scale", frame=launch_f)
                # Mid-air arc from bucket toward Dandi's face
                drop.location = Vector((
                    bx + (-0.46 - bx) * (0.45 + 0.25 * t),
                    by - 0.14 + (i % 3 - 1) * 0.04,
                    max(bz + 0.25, 1.15) + (i % 2) * 0.10,
                ))
                drop.keyframe_insert(data_path="location", frame=mid_f)
                # Splash impact on Dandi's face/chest
                drop.location = Vector((
                    -0.46 + ((i % 4) - 1.5) * 0.07,
                    0.48 + ((i % 3) - 1) * 0.04,
                    0.96 + (i % 3) * 0.09,
                ))
                drop.keyframe_insert(data_path="location", frame=hit_f)
                # Drip down and fade out
                drop.location = Vector((
                    -0.46 + ((i % 4) - 1.5) * 0.08,
                    0.48 + ((i % 3) - 1) * 0.04,
                    0.22,
                ))
                drop.scale = Vector((0.0, 0.0, 0.0))
                drop.keyframe_insert(data_path="location", frame=end_f)
                drop.keyframe_insert(data_path="scale", frame=end_f)

        # Resolve camera preset, explicit endpoints, or multi-keyframe timeline (Si Ronyoo style)
        raw_cam = shot["camera"]
        cam_kfs = raw_cam.get("keyframes")
        if isinstance(cam_kfs, list) and len(cam_kfs) >= 1:
            cam_kfs_sorted = sorted(cam_kfs, key=lambda k: k["frame"])
            first_kf = cam_kfs_sorted[0]
            s_loc = Vector(first_kf["location"])
            s_tgt = Vector(first_kf["target"])
            lens = float(first_kf.get("lens", raw_cam.get("lens", 40.0)))
            fstop = float(first_kf.get("fstop", raw_cam.get("fstop", 2.4)))
            focus_bias = float(raw_cam.get("focus_target_offset", -0.20))

            cam = set_mod.setup_camera(
                scene,
                s_loc,
                s_tgt,
                lens=lens,
                fstop=fstop,
                focus_distance=max(0.4, (s_tgt - s_loc).length + focus_bias),
                name=f"Cam_{shot_name}",
            )
            cp.spawn_foreground_occluder(scene, cam, raw_cam.get("foreground_occluder", False), duration=dur)

            for kf in cam_kfs_sorted:
                f_idx = int(kf["frame"])
                loc_v = Vector(kf["location"])
                tgt_v = Vector(kf["target"])
                cam.location = loc_v
                cam.rotation_euler = (tgt_v - loc_v).to_track_quat("-Z", "Y").to_euler()
                cam.keyframe_insert(data_path="location", frame=f_idx)
                cam.keyframe_insert(data_path="rotation_euler", frame=f_idx)
                if "lens" in kf:
                    cam.data.lens = float(kf["lens"])
                    cam.data.keyframe_insert(data_path="lens", frame=f_idx)
                cam.data.dof.focus_distance = max(0.4, (tgt_v - loc_v).length + focus_bias)
                cam.data.dof.keyframe_insert(data_path="focus_distance", frame=f_idx)
        else:
            subj_name = raw_cam.get("subject")
            subj_loc = char_locs.get(subj_name) if subj_name else next(iter(char_locs.values()), (0.0, 0.0, 0.0))
            cam_spec = cp.resolve_camera_spec(raw_cam, subject_loc=subj_loc)

            s_loc = Vector(cam_spec["start_location"])
            e_loc = Vector(cam_spec["end_location"])
            s_tgt = Vector(cam_spec["start_target"])
            e_tgt = Vector(cam_spec["end_target"])
            lens = float(cam_spec["lens"])
            fstop = float(cam_spec["fstop"])
            focus_bias = float(cam_spec["focus_target_offset"])

            cam = set_mod.setup_camera(
                scene,
                s_loc,
                s_tgt,
                lens=lens,
                fstop=fstop,
                focus_distance=max(0.4, (s_tgt - s_loc).length + focus_bias),
                name=f"Cam_{shot_name}",
            )
            cp.spawn_foreground_occluder(scene, cam, cam_spec.get("foreground_occluder", False), duration=dur)

            # Keyframe camera at start and end with smooth easing
            for frame, loc_v, tgt_v in ((1, s_loc, s_tgt), (dur, e_loc, e_tgt)):
                cam.location = loc_v
                cam.rotation_euler = (tgt_v - loc_v).to_track_quat("-Z", "Y").to_euler()
                cam.keyframe_insert(data_path="location", frame=frame)
                cam.keyframe_insert(data_path="rotation_euler", frame=frame)
                cam.data.dof.focus_distance = max(0.4, (tgt_v - loc_v).length + focus_bias)
                cam.data.dof.keyframe_insert(data_path="focus_distance", frame=frame)

        # Continuous XYZ camera-frame alignment on every character (default True -> full XYZ)
        # An empty parented to the camera rotated -90 deg on X gives the exact upright billboard orientation
        # so 2.5D characters always stay parallel to the camera frame across pitch (X), roll (Y), and yaw (Z).
        cam_bb_ref = bpy.data.objects.new(f"CamBillboard_{shot_name}", None)
        scene.collection.objects.link(cam_bb_ref)
        cam_bb_ref.parent = cam
        cam_bb_ref.rotation_euler = (-math.pi / 2.0, 0.0, 0.0)

        for rig, cspec, loc in char_rigs:
            fc_mode = cspec.get("face_camera", True)
            if fc_mode:
                root_obj = rig.get("root") if isinstance(rig, dict) else getattr(rig, "root", rig)
                if root_obj is not None:
                    cr_con = root_obj.constraints.new(type="COPY_ROTATION")
                    cr_con.name = "FaceCameraXYZ"
                    cr_con.target = cam_bb_ref if fc_mode != "z_only" else cam
                    cr_con.use_x = (fc_mode != "z_only")
                    cr_con.use_y = (fc_mode != "z_only")
                    cr_con.use_z = True
                    cr_con.mix_mode = "REPLACE"

        if save_blend:
            blend_dir = PROJECT_ROOT / "out" / "blend"
            blend_dir.mkdir(parents=True, exist_ok=True)
            blend_path = blend_dir / f"{shot_name}.blend"
            bpy.ops.file.pack_all()
            bpy.ops.wm.save_as_mainfile(filepath=str(blend_path.resolve()))
            print(f"[BLEND_SAVED] {blend_path}")

        if not no_render:
            seq_dir = out_root / shot_name
            _render_active_scene(
                bpy,
                scene,
                seq_dir,
                shot_name,
                dur,
                width,
                height,
                animatic,
                preview_frame=shot.get("preview_frame"),
            )


def _animate_character_acting(rig, cspec: dict, dur: int, mc) -> None:
    """Apply poses with anticipation + overshoot, talking head nods, expressions, and 3-frame blinks."""
    pose_kfs = sorted(cspec.get("pose_keyframes", [{"frame": 1, "pose": "idle"}]), key=lambda k: k["frame"])

    prev_bones: dict[str, tuple[float, float, float]] = {}
    prev_hips_dz = 0.0

    for idx, pk in enumerate(pose_kfs):
        f = int(pk["frame"])
        pname = pk["pose"]
        use_antic = bool(pk.get("anticipation", False)) and idx > 0 and f > 5

        target_spec = mc.STATIC_POSES.get(pname, mc.STATIC_POSES["idle"])
        target_bones = target_spec["bones"]
        target_hips = float(target_spec.get("hips_dz", 0.0))

        # Anticipation (3 frames before big move: slight pull back in opposite direction + dip)
        if use_antic:
            f_ant = max(2, f - 4)
            for pb in rig.pose.bones:
                pb.location = (0.0, 0.0, 0.0)
                pb.rotation_euler = (0.0, 0.0, 0.0)
            rig.pose.bones["hips"].location = (0.0, prev_hips_dz - 0.025, 0.0)
            rig.pose.bones["hips"].keyframe_insert(data_path="location", frame=f_ant)
            for bname in set(prev_bones) | set(target_bones):
                if bname not in rig.pose.bones:
                    continue
                p0 = prev_bones.get(bname, (0.0, 0.0, 0.0))
                p1 = target_bones.get(bname, (0.0, 0.0, 0.0))
                ant_deg = tuple(p0[i] - 0.18 * (p1[i] - p0[i]) for i in range(3))
                rig.pose.bones[bname].rotation_euler = tuple(math.radians(a) for a in ant_deg)
            for pb in rig.pose.bones:
                pb.keyframe_insert(data_path="rotation_euler", frame=f_ant)

            # Small overshoot (3 frames after target frame) then settle (7 frames after)
            f_over = min(dur - 2, f + 3)
            f_settle = min(dur, f + 7)
            if f_over > f:
                for pb in rig.pose.bones:
                    pb.location = (0.0, 0.0, 0.0)
                    pb.rotation_euler = (0.0, 0.0, 0.0)
                rig.pose.bones["hips"].location = (0.0, target_hips + 0.018, 0.0)
                rig.pose.bones["hips"].keyframe_insert(data_path="location", frame=f_over)
                for bname in set(prev_bones) | set(target_bones):
                    if bname not in rig.pose.bones:
                        continue
                    p0 = prev_bones.get(bname, (0.0, 0.0, 0.0))
                    p1 = target_bones.get(bname, (0.0, 0.0, 0.0))
                    over_deg = tuple(p1[i] + 0.14 * (p1[i] - p0[i]) for i in range(3))
                    rig.pose.bones[bname].rotation_euler = tuple(math.radians(a) for a in over_deg)
                for pb in rig.pose.bones:
                    pb.keyframe_insert(data_path="rotation_euler", frame=f_over)
                mc.apply_pose(rig, pname, frame=f_settle, apply_expr=False)

        # Land main pose
        mc.apply_pose(rig, pname, frame=f, apply_expr=False)
        prev_bones = dict(target_bones)
        prev_hips_dz = target_hips

    # Expression keyframes (mouth swaps + brow presets)
    expr_kfs = sorted(cspec.get("expression_keyframes", [{"frame": 1, "mouth": "smile", "brow": "neutral"}]), key=lambda k: k["frame"])
    for ek in expr_kfs:
        mc.set_expression(
            rig,
            mouth=ek.get("mouth", "smile"),
            brow=ek.get("brow", "neutral"),
            blink=False,
            frame=int(ek["frame"]),
        )

    # 3-frame blinks (open -> shut -> open)
    char_name = rig.get("char_name", rig.name.replace("_Rig", ""))
    for bf in cspec.get("blinks", []):
        bf = int(bf)
        for side in ("L", "R"):
            eye = next((c for c in rig.children if c.name == f"{char_name}_Eye_{side}"), None)
            if eye is None:
                continue
            for f_b, sc_z in ((max(1, bf - 1), 1.0), (bf, 0.06), (min(dur, bf + 1), 0.06), (min(dur, bf + 2), 1.0)):
                eye.scale = (1.0, 1.0, sc_z)
                eye.keyframe_insert(data_path="scale", frame=f_b)


def render_test_scene(blender_bin: str, out_path: Path, quality: str) -> float:
    width, height, samples = (1080, 1920, 32) if quality == "final" else (540, 960, 16)
    with tempfile.NamedTemporaryFile("w", suffix="_test_scene.py", delete=False, encoding="utf-8") as tmp:
        tmp.write(TEST_SCENE_BPY)
        script_path = tmp.name
    try:
        cmd = [
            blender_bin, "--background", "--factory-startup", "--python", script_path,
            "--", str(out_path), str(width), str(height), str(samples),
        ]
        t0 = time.perf_counter()
        result = subprocess.run(cmd, capture_output=True, text=True)
        elapsed = time.perf_counter() - t0
        if result.returncode != 0:
            print(result.stdout)
            print(result.stderr, file=sys.stderr)
            raise SystemExit(f"Blender exited with code {result.returncode}")
        return elapsed
    finally:
        try:
            os.remove(script_path)
        except OSError:
            pass


def _encode_shot_output(
    shot_name: str,
    quality: str,
    animatic: bool,
    default_dur: int = 90,
    default_fps: int = 30,
) -> None:
    out_root = PROJECT_ROOT / "out" / quality
    seq_dir = out_root / shot_name
    mp4_path = out_root / f"{shot_name}.mp4"
    if animatic:
        meta_path = seq_dir / "hero_meta.json"
        if meta_path.exists():
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            dur = int(meta.get("duration_frames", default_dur))
            fps = int(meta.get("fps", default_fps))
        else:
            dur, fps = default_dur, default_fps
        _encode_animatic_still_to_mp4(seq_dir / "hero.png", mp4_path, dur, fps=fps)
    else:
        _encode_png_seq_to_mp4(seq_dir, mp4_path, fps=default_fps)
    print(f"Encoded {mp4_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Render shot JSON or .blend via Blender (auto-saves out/blend/<shot>.blend).")
    parser.add_argument("shot_json", nargs="?", help="Path to shot or scene JSON.")
    parser.add_argument("--from-blend", help="Render directly from an existing .blend file.")
    parser.add_argument("--quality", choices=["draft", "final"], default="draft")
    parser.add_argument("--animatic", action="store_true", help="Fast 1-keyframe-per-shot preview mode for rapid frame review.")
    parser.add_argument("--shot", help="Render/open only a single named shot from a multi-shot JSON.")
    parser.add_argument("--blender", help="Explicit path to blender executable.")
    parser.add_argument("--out", help="Override output path (test cube only).")
    parser.add_argument("--no-save-blend", action="store_true", help="Do not save out/blend/<shot_name>.blend.")
    parser.add_argument("--no-render", action="store_true", help="Build and save .blend without rendering PNGs/MP4.")
    parser.add_argument("--gui", action="store_true", help="Open the shot in Blender GUI instead of rendering headless.")
    args = parser.parse_args()

    if args.shot_json and args.from_blend:
        raise SystemExit("Cannot pass both shot_json and --from-blend at the same time.")

    blender_bin = find_blender(args.blender)
    if not blender_bin:
        print("ERROR: Blender not found.", file=sys.stderr)
        raise SystemExit(1)

    if args.from_blend:
        blend_path = _resolve_path(args.from_blend)
        if not blend_path.exists():
            raise SystemExit(f"Blend file not found: {blend_path}")

        if args.gui:
            subprocess.Popen([blender_bin, str(blend_path.resolve())])
            print(f"[GUI_OPENED] {blend_path}")
            return

        cmd = [
            blender_bin,
            "--background",
            "--factory-startup",
            "--python",
            str(Path(__file__).resolve()),
            "--",
            "from_blend",
            str(blend_path.resolve()),
            args.quality,
            "1" if args.animatic else "0",
        ]
        t0 = time.perf_counter()
        res = subprocess.run(cmd)
        if res.returncode != 0:
            raise SystemExit(res.returncode)

        _encode_shot_output(blend_path.stem, args.quality, args.animatic)
        print(f"Total render + encode wall time ({args.quality}): {time.perf_counter() - t0:.2f}s")
        return

    if not args.shot_json:
        out_path = Path(args.out) if args.out else PROJECT_ROOT / "out" / args.quality / "test.png"
        elapsed = render_test_scene(blender_bin, out_path, args.quality)
        print(f"Rendered {out_path} ({args.quality}) in {elapsed:.2f}s using {blender_bin}")
        return

    json_path = _resolve_path(args.shot_json)
    if not json_path.exists():
        raise SystemExit(f"Shot JSON not found: {json_path}")

    data = json.loads(json_path.read_text(encoding="utf-8"))
    shots_list = data["shots"] if "shots" in data else [data]
    fps = int(data.get("fps", 30))

    if args.gui:
        if len(shots_list) > 1 and not args.shot:
            raise SystemExit("Multi-shot JSON requires --shot <name> when using --gui.")
        target_shot = next((s for s in shots_list if not args.shot or s["name"] == args.shot), None)
        if target_shot is None:
            raise SystemExit(f"Shot '{args.shot}' not found in {json_path}")

        if target_shot.get("blend_override"):
            target_blend = _resolve_path(target_shot["blend_override"])
            if not target_blend.exists():
                raise SystemExit(f"Shot '{target_shot['name']}' blend_override not found: {target_blend}")
        else:
            build_cmd = [
                blender_bin,
                "--background",
                "--factory-startup",
                "--python",
                str(Path(__file__).resolve()),
                "--",
                "from_json",
                str(json_path.resolve()),
                args.quality,
                target_shot["name"],
                "0",
                "1",  # save_blend
                "1",  # no_render
            ]
            res = subprocess.run(build_cmd)
            if res.returncode != 0:
                raise SystemExit(res.returncode)
            target_blend = PROJECT_ROOT / "out" / "blend" / f"{target_shot['name']}.blend"

        subprocess.Popen([blender_bin, str(target_blend.resolve())])
        print(f"[GUI_OPENED] {target_blend}")
        return

    save_blend = not args.no_save_blend
    no_render = args.no_render
    if no_render and not save_blend:
        raise SystemExit("--no-render cannot be combined with --no-save-blend.")

    cmd = [
        blender_bin,
        "--background",
        "--factory-startup",
        "--python",
        str(Path(__file__).resolve()),
        "--",
        "from_json",
        str(json_path.resolve()),
        args.quality,
        args.shot or "",
        "1" if args.animatic else "0",
        "1" if save_blend else "0",
        "1" if no_render else "0",
    ]
    t0 = time.perf_counter()
    res = subprocess.run(cmd)
    if res.returncode != 0:
        raise SystemExit(res.returncode)

    if no_render:
        print(f"Finished building .blend in {time.perf_counter() - t0:.2f}s (render skipped).")
        return

    for shot in shots_list:
        sname = shot["name"]
        if args.shot and sname != args.shot:
            continue
        _encode_shot_output(sname, args.quality, args.animatic, default_dur=int(shot.get("duration_frames", 90)), default_fps=fps)

    print(f"Total render + encode wall time ({args.quality}): {time.perf_counter() - t0:.2f}s")


if __name__ == "__main__":
    if "bpy" in sys.modules:
        _blender_render_shots()
    else:
        main()
