"""Assemble rendered shot MP4s with transitions, voiceover, music ducking, and burned-in ASS captions.

Usage:
    python tools/assemble.py shots/ep01_hook.json --quality draft
    python tools/assemble.py shots/ep01_hook.json --quality final --audio assets/audio/ep01_hook_vo.wav --timestamps assets/audio/ep01_hook_timestamps.json
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

sys.path.insert(0, str(PROJECT_ROOT / "tools"))
from captions import generate_ass


def _resolve(p: str | Path) -> Path:
    path = Path(p)
    return path if path.is_absolute() else PROJECT_ROOT / path


def _probe_duration(media_path: Path) -> float:
    cmd = [
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(media_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise SystemExit(f"ffprobe failed on {media_path}: {res.stderr}")
    return float(res.stdout.strip())


def _concat_with_transitions(shot_mp4s: list[Path], transitions: list[str], out_video: Path) -> None:
    """Join shot MP4s supporting hard_cut, whip_cut (slideleft), and quick_fade."""
    has_xfade = any(t in ("whip_cut", "quick_fade") for t in transitions[:-1])
    if not has_xfade or len(shot_mp4s) == 1:
        with tempfile.NamedTemporaryFile("w", suffix="_concat.txt", delete=False, encoding="utf-8") as tmp:
            for p in shot_mp4s:
                safe = str(p.resolve()).replace("\\", "/")
                tmp.write(f"file '{safe}'\n")
            concat_file = Path(tmp.name)
        try:
            cmd = [
                "ffmpeg", "-y",
                "-f", "concat", "-safe", "0", "-i", str(concat_file),
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
                str(out_video),
            ]
            res = subprocess.run(cmd, capture_output=True, text=True)
            if res.returncode != 0:
                print(res.stderr, file=sys.stderr)
                raise SystemExit(f"ffmpeg concat failed: {res.returncode}")
        finally:
            concat_file.unlink(missing_ok=True)
        return

    # Build xfade chain when whip_cut or quick_fade is requested (normalize timebases first)
    durs = [_probe_duration(p) for p in shot_mp4s]
    inputs: list[str] = []
    filters: list[str] = []
    for i, p in enumerate(shot_mp4s):
        inputs.extend(["-i", str(p)])
        filters.append(f"[{i}:v]fps=30,settb=AVTB[vin{i}]")

    prev_label = "[vin0]"
    offset = durs[0]
    for i in range(1, len(shot_mp4s)):
        t_type = transitions[i - 1]
        if t_type == "whip_cut":
            xf_name, xf_dur = "slideleft", 0.167
        elif t_type == "quick_fade":
            xf_name, xf_dur = "fade", 0.267
        else:
            xf_name, xf_dur = "fade", 0.034
        cur_offset = max(0.0, offset - xf_dur)
        out_lbl = f"[vx{i}]"
        filters.append(f"{prev_label}[vin{i}]xfade=transition={xf_name}:duration={xf_dur:.3f}:offset={cur_offset:.3f}{out_lbl}")
        prev_label = out_lbl
        offset = cur_offset + durs[i]

    cmd = [
        "ffmpeg", "-y", *inputs,
        "-filter_complex", ";".join(filters),
        "-map", prev_label,
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
        str(out_video),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        print(res.stderr, file=sys.stderr)
        raise SystemExit(f"ffmpeg xfade failed: {res.returncode}")


def assemble_scene(
    json_path: Path,
    quality: str = "draft",
    audio_override: str | None = None,
    music_override: str | None = None,
    sfx_override: str | None = None,
    timestamps_override: str | None = None,
    out_override: str | None = None,
) -> Path:
    data = json.loads(json_path.read_text(encoding="utf-8"))
    ep_name = data.get("name", json_path.stem)
    shots = data["shots"] if "shots" in data else [data]
    out_root = PROJECT_ROOT / "out" / quality
    out_mp4 = _resolve(out_override) if out_override else (out_root / f"{ep_name}.mp4")

    shot_mp4s: list[Path] = []
    transitions: list[str] = []
    for s in shots:
        p = out_root / f"{s['name']}.mp4"
        if not p.exists():
            raise SystemExit(f"Missing rendered shot MP4: {p}")
        shot_mp4s.append(p)
        transitions.append(s.get("transition", "hard_cut"))

    # 1. Join video shots with transitions
    joined_tmp = out_root / f"_{ep_name}_joined.mp4"
    _concat_with_transitions(shot_mp4s, transitions, joined_tmp)

    # 2. Optional ASS captions
    ts_str = timestamps_override or data.get("timestamps")
    ass_path: Path | None = None
    if ts_str:
        ts_file = _resolve(ts_str)
        ass_path = out_root / f"{ep_name}.ass"
        w, h = (1080, 1920) if quality == "final" else (540, 960)
        fsize = 76 if quality == "final" else 38
        generate_ass(ts_file, ass_path, play_res_x=w, play_res_y=h, font_size=fsize)

    # 3. Mux video + captions + voiceover + optional auto-ducked music / SFX
    audio_str = audio_override or data.get("audio")
    music_str = music_override or data.get("music")
    sfx_str = sfx_override or data.get("sfx")

    cmd = ["ffmpeg", "-y", "-i", str(joined_tmp)]
    filter_parts: list[str] = []
    v_map = "0:v"

    if ass_path is not None:
        # Escape Windows drive colon and backslashes for ffmpeg ass filter
        esc_ass = str(ass_path.resolve()).replace("\\", "/").replace(":", "\\:")
        esc_fonts = "C\\:/Windows/Fonts"
        filter_parts.append(f"[0:v]ass='{esc_ass}':fontsdir='{esc_fonts}'[vcap]")
        v_map = "[vcap]"

    if audio_str and (music_str or sfx_str):
        cmd.extend(["-i", str(_resolve(audio_str))])
        mix_inputs = ["[vo_out]"]
        sc_splits = 1 + (1 if music_str else 0) + (1 if sfx_str else 0)
        sc_labels = [f"[vo_sc{i}]" for i in range(sc_splits - 1)]
        filter_parts.append(f"[1:a]asplit={sc_splits}[vo_out]{''.join(sc_labels)}")
        next_idx = 2
        sc_idx = 0
        if music_str:
            cmd.extend(["-i", str(_resolve(music_str))])
            filter_parts.append(
                f"[{next_idx}:a]volume=0.25[mus_lvl];"
                f"[mus_lvl]{sc_labels[sc_idx]}sidechaincompress=threshold=0.03:ratio=8:attack=15:release=250[mus_duck]"
            )
            mix_inputs.append("[mus_duck]")
            next_idx += 1
            sc_idx += 1
        if sfx_str:
            cmd.extend(["-i", str(_resolve(sfx_str))])
            filter_parts.append(
                f"[{next_idx}:a]volume=0.72[sfx_lvl];"
                f"[sfx_lvl]{sc_labels[sc_idx]}sidechaincompress=threshold=0.05:ratio=2.2:attack=10:release=180[sfx_duck]"
            )
            mix_inputs.append("[sfx_duck]")
        filter_parts.append(
            f"{''.join(mix_inputs)}amix=inputs={len(mix_inputs)}:duration=first:normalize=0:dropout_transition=2[aout]"
        )
        a_map = "[aout]"
    elif audio_str:
        cmd.extend(["-i", str(_resolve(audio_str))])
        a_map = "1:a"
    else:
        cmd.extend(["-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000"])
        a_map = "1:a"

    if filter_parts:
        cmd.extend(["-filter_complex", ";".join(filter_parts)])

    cmd.extend(["-map", v_map, "-map", a_map])
    if v_map == "0:v":
        cmd.extend(["-c:v", "copy"])
    else:
        cmd.extend(["-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18"])
    cmd.extend(["-c:a", "aac", "-b:a", "192k", "-shortest", str(out_mp4)])

    res = subprocess.run(cmd, capture_output=True, text=True)
    joined_tmp.unlink(missing_ok=True)
    if res.returncode != 0:
        print(res.stderr, file=sys.stderr)
        raise SystemExit(f"ffmpeg assembly failed with code {res.returncode}")

    print(f"Assembled {out_mp4} ({len(shot_mp4s)} shots, captions={'yes' if ass_path else 'no'})")
    return out_mp4


def main() -> None:
    parser = argparse.ArgumentParser(description="Assemble rendered shots with transitions, audio, and captions.")
    parser.add_argument("shot_json", help="Path to scene JSON.")
    parser.add_argument("--quality", choices=["draft", "final"], default="draft")
    parser.add_argument("--audio", help="Override voiceover audio path.")
    parser.add_argument("--music", help="Optional background music path (auto-ducked).")
    parser.add_argument("--sfx", help="Optional SFX/ambience WAV path (gently ducked under VO).")
    parser.add_argument("--timestamps", help="Word-level timestamps JSON for ASS captions.")
    parser.add_argument("--out", help="Override output MP4 path.")
    args = parser.parse_args()

    assemble_scene(
        _resolve(args.shot_json),
        quality=args.quality,
        audio_override=args.audio,
        music_override=args.music,
        sfx_override=args.sfx,
        timestamps_override=args.timestamps,
        out_override=args.out,
    )


if __name__ == "__main__":
    main()
