"""Validate shot / scene JSON files against docs/SHOT_SCHEMA.md.

Usage:
    python tools/validate_shot.py shots/ep01_hook.json
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

VALID_SETS = {
    "office", "market", "house_hall", "bathroom", "science_vessel", "rain_road", "house_yard",
    "minimarket_dim", "minimarket_bright", "minimarket_cctv", "waralaba_street",
    "kampung_gang", "kampung_gang_drop", "kampung_gang_splash", "kampung_gang_freeze",
    "warung_kopi", "warung_kopi_door_open", "warung_kopi_dark", "warung_kopi_reveal",
}
VALID_POSITIONS = {
    "office": {"pos_1", "pos_2", "pos_3"},
    "market": {"pos_1", "pos_2", "pos_3"},
    "house_hall": {"pos_1", "pos_2", "pos_3"},
    "bathroom": {"pos_1", "pos_2", "pos_3"},
    "science_vessel": {"pos_1", "pos_2", "pos_3"},
    "rain_road": {"pos_1", "pos_2", "pos_3"},
    "house_yard": {"pos_1", "pos_2", "pos_3"},
    "minimarket_dim": {"pos_1", "pos_2", "pos_3"},
    "minimarket_bright": {"pos_1", "pos_2", "pos_3"},
    "minimarket_cctv": {"pos_1", "pos_2", "pos_3"},
    "waralaba_street": {"pos_1", "pos_2", "pos_3"},
    "kampung_gang": {"pos_1", "pos_2", "pos_3"},
    "kampung_gang_drop": {"pos_1", "pos_2", "pos_3"},
    "kampung_gang_splash": {"pos_1", "pos_2", "pos_3"},
    "kampung_gang_freeze": {"pos_1", "pos_2", "pos_3"},
    "warung_kopi": {"pos_1", "pos_2", "pos_3"},
    "warung_kopi_door_open": {"pos_1", "pos_2", "pos_3"},
    "warung_kopi_dark": {"pos_1", "pos_2", "pos_3"},
    "warung_kopi_reveal": {"pos_1", "pos_2", "pos_3"},
}
VALID_POSES = {"idle", "talk", "point", "shock", "shrug", "think", "sit", "walk", "wave", "cheer", "angry", "sad"}
VALID_MOUTHS = {"smile", "flat", "closed", "small_open", "open_o", "wide_open", "open_a", "frown", "shout"}
VALID_BROWS = {"neutral", "raised", "angry", "worried", "senyum", "kaget", "gembira", "terdiam", "melotot", "marah", "cemberut", "sedih"}
VALID_TRANSITIONS = {"hard_cut", "whip_cut", "quick_fade"}

sys.path.insert(0, str(PROJECT_ROOT / "tools"))
from camera_presets import PRESET_ALIASES


def _resolve(p: str) -> Path:
    path = Path(p)
    return path if path.is_absolute() else PROJECT_ROOT / path


def validate_shot_file(json_path: Path) -> list[str]:
    errors: list[str] = []
    if not json_path.exists():
        return [f"File not found: {json_path}"]
    try:
        data = json.loads(json_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"Invalid JSON syntax: {exc}"]

    if not isinstance(data, dict):
        return ["Root JSON value must be an object."]

    if not data.get("name") or not isinstance(data["name"], str):
        errors.append("Missing or invalid top-level 'name' (string).")

    set_name = data.get("set")
    if set_name not in VALID_SETS:
        errors.append(f"Invalid top-level 'set': {set_name!r}. Valid: {sorted(VALID_SETS)}")

    if data.get("wall_screen") and not _resolve(data["wall_screen"]).exists():
        errors.append(f"Missing wall_screen texture file: {data['wall_screen']}")
    if data.get("audio") and not _resolve(data["audio"]).exists():
        errors.append(f"Missing audio file: {data['audio']}")
    if data.get("music") and not _resolve(data["music"]).exists():
        errors.append(f"Missing music file: {data['music']}")
    if data.get("timestamps") and not _resolve(data["timestamps"]).exists():
        errors.append(f"Missing timestamps file: {data['timestamps']}")

    shots = data.get("shots")
    if not isinstance(shots, list) or len(shots) == 0:
        errors.append("Top-level 'shots' must be a non-empty list.")
        return errors

    seen_names: set[str] = set()
    for i, shot in enumerate(shots):
        prefix = f"shots[{i}]"
        if not isinstance(shot, dict):
            errors.append(f"{prefix}: must be an object.")
            continue
        sname = shot.get("name")
        if not sname or not isinstance(sname, str):
            errors.append(f"{prefix}: missing string 'name'.")
        elif sname in seen_names:
            errors.append(f"{prefix}: duplicate shot name '{sname}'.")
        else:
            seen_names.add(sname)

        has_dur = isinstance(shot.get("duration_frames"), int) and shot["duration_frames"] >= 1
        has_words = isinstance(shot.get("start_word"), int) and isinstance(shot.get("end_word"), int)
        if not has_dur and not has_words:
            errors.append(f"{prefix} ({sname}): must define 'duration_frames' (>=1) or 'start_word'+'end_word'.")

        trans = shot.get("transition", "hard_cut")
        if trans not in VALID_TRANSITIONS:
            errors.append(f"{prefix} ({sname}): invalid transition {trans!r}. Valid: {sorted(VALID_TRANSITIONS)}")

        if shot.get("wall_screen") and not _resolve(shot["wall_screen"]).exists():
            errors.append(f"{prefix} ({sname}): missing wall_screen file {shot['wall_screen']!r}")

        if "blend_override" in shot and shot["blend_override"] is not None:
            bo = shot["blend_override"]
            if not isinstance(bo, str) or not bo.strip():
                errors.append(f"{prefix} ({sname}): 'blend_override' must be a non-empty file path string.")
            elif not _resolve(bo).exists():
                errors.append(f"{prefix} ({sname}): missing blend_override file {bo!r}")

        # Camera validation
        cam = shot.get("camera")
        if not isinstance(cam, dict):
            errors.append(f"{prefix} ({sname}): missing 'camera' object.")
        else:
            has_explicit = "start_location" in cam and "start_target" in cam
            has_kfs = isinstance(cam.get("keyframes"), list) and len(cam["keyframes"]) >= 1
            preset = cam.get("preset")
            if not has_explicit and not has_kfs:
                if not preset or str(preset).strip().lower() not in PRESET_ALIASES:
                    errors.append(
                        f"{prefix} ({sname}): camera needs valid 'preset' ({sorted(set(PRESET_ALIASES.values()))}) "
                        f"or explicit 'start_location'+'start_target' or 'keyframes'."
                    )

        shot_set = shot.get("set", set_name)
        if shot_set not in VALID_SETS:
            errors.append(f"{prefix} ({sname}): invalid shot 'set': {shot_set!r}. Valid: {sorted(VALID_SETS)}")
        # Characters validation
        chars = shot.get("characters")
        if not isinstance(chars, list) or len(chars) == 0:
            errors.append(f"{prefix} ({sname}): 'characters' must be a non-empty list.")
            continue
        char_names = set()
        for ci, ch in enumerate(chars):
            cp = f"{prefix}.characters[{ci}]"
            cname = ch.get("name")
            if not cname:
                errors.append(f"{cp}: missing 'name'.")
            else:
                char_names.add(cname)
            skin = ch.get("chibi_skin")
            cfg = ch.get("config")
            if skin:
                manifest_p = PROJECT_ROOT / "assets" / "characters" / "chibi_pack" / "rig" / "parts" / skin / "rig_manifest.json"
                if not manifest_p.exists():
                    errors.append(f"{cp} ({cname}): chibi_skin {skin!r} not found at {manifest_p}.")
            elif not cfg or not _resolve(cfg).exists():
                errors.append(f"{cp} ({cname}): missing character 'chibi_skin' or valid 'config' file {cfg!r}.")
            if "location" not in ch:
                pos = ch.get("position")
                valid_pos = VALID_POSITIONS.get(shot_set, set())
                if pos not in valid_pos:
                    errors.append(f"{cp} ({cname}): invalid position {pos!r}. Valid for '{shot_set}': {sorted(valid_pos)}")
            for pk in ch.get("pose_keyframes", []):
                if pk.get("pose") not in VALID_POSES:
                    errors.append(f"{cp} ({cname}): invalid pose {pk.get('pose')!r}. Valid: {sorted(VALID_POSES)}")
            for ek in ch.get("expression_keyframes", []):
                if "mouth" in ek and ek["mouth"] not in VALID_MOUTHS:
                    errors.append(f"{cp} ({cname}): invalid mouth {ek['mouth']!r}. Valid: {sorted(VALID_MOUTHS)}")
                if "brow" in ek and ek["brow"] not in VALID_BROWS:
                    errors.append(f"{cp} ({cname}): invalid brow {ek['brow']!r}. Valid: {sorted(VALID_BROWS)}")

        if isinstance(cam, dict) and cam.get("subject") and cam["subject"] not in char_names:
            errors.append(f"{prefix} ({sname}): camera subject {cam['subject']!r} not in shot characters {sorted(char_names)}")

    return errors


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit("Usage: python tools/validate_shot.py <shot.json> [...]")
    failed = False
    for arg in sys.argv[1:]:
        p = _resolve(arg)
        errs = validate_shot_file(p)
        if errs:
            failed = True
            print(f"INVALID: {p}", file=sys.stderr)
            for e in errs:
                print(f"  - {e}", file=sys.stderr)
        else:
            print(f"VALID: {p}")
    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    main()
