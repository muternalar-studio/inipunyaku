"""Lint assets/ directory, character JSON configs, and assets/LICENSES.md compliance.

Usage:
    python tools/lint_assets.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = PROJECT_ROOT / "assets"


def lint_assets() -> list[str]:
    errors: list[str] = []

    licenses_path = ASSETS_DIR / "LICENSES.md"
    if not licenses_path.exists():
        errors.append("Missing assets/LICENSES.md.")
    else:
        lic_txt = licenses_path.read_text(encoding="utf-8")
        if "| --- |" not in lic_txt or len(lic_txt.strip().splitlines()) < 6:
            errors.append("assets/LICENSES.md appears empty or missing license table rows.")

    # Validate all character configs
    char_dir = ASSETS_DIR / "characters"
    char_jsons = list(char_dir.glob("*.json")) if char_dir.exists() else []
    if not char_jsons:
        errors.append("No character JSON files found in assets/characters/.")

    required_colors = {"skin", "hair", "shirt", "collar", "pants", "shoes", "outline", "accent"}
    for cj in char_jsons:
        try:
            cfg = json.loads(cj.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"{cj.name}: invalid JSON ({exc})")
            continue
        for key in ("name", "height", "head_ratio", "outline_width", "colors", "hair_style"):
            if key not in cfg:
                errors.append(f"{cj.name}: missing required key '{key}'")
        hr = float(cfg.get("head_ratio", 0.0))
        if not (0.40 <= hr <= 0.55):
            errors.append(f"{cj.name}: head_ratio={hr} outside target cartoon range [0.40, 0.55]")
        cols = set(cfg.get("colors", {}).keys())
        missing_cols = required_colors - cols
        if missing_cols:
            errors.append(f"{cj.name}: missing color keys {sorted(missing_cols)}")

    if not (char_dir / "poses.blend").exists():
        errors.append("Missing assets/characters/poses.blend (run `python tools/make_character.py`).")

    # Validate all shot JSONs in shots/
    sys.path.insert(0, str(PROJECT_ROOT / "tools"))
    from validate_shot import validate_shot_file

    shots_dir = PROJECT_ROOT / "shots"
    if shots_dir.exists():
        for sj in sorted(shots_dir.glob("*.json")):
            if sj.name.endswith("_storyboard.json"):
                continue
            for err in validate_shot_file(sj):
                errors.append(f"shots/{sj.name}: {err}")

    return errors


def main() -> None:
    errs = lint_assets()
    if errs:
        print("ASSET LINT FAILED:", file=sys.stderr)
        for e in errs:
            print(f"  - {e}", file=sys.stderr)
        raise SystemExit(1)
    print("ASSET LINT PASSED: all character configs, poses.blend, shots, and LICENSES.md verified.")


if __name__ == "__main__":
    main()
