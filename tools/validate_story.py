"""Validate a storyboard JSON before generating shot JSONs (fail-loud on missing assets).

Usage:
    python tools/validate_story.py shots/<episode>_storyboard.json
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


def validate_storyboard(path: Path) -> tuple[list[str], list[str]]:
    """Return (errors, missing_assets)."""
    errors: list[str] = []
    missing_assets: list[str] = []

    if not path.exists():
        return [f"Storyboard file not found: {path}"], []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"Invalid JSON syntax: {exc}"], []

    for field in ("episode", "title", "set", "characters", "beats"):
        if field not in data:
            errors.append(f"Missing required top-level field: '{field}'")

    set_name = data.get("set")
    if set_name and set_name not in VALID_SETS:
        missing_assets.append(f"SET: '{set_name}' (not built yet in tools/sets.py; available: {sorted(VALID_SETS)})")

    # Check characters exist in assets/characters/ OR chibi_pack/rig/parts/
    available_chars = {p.stem.lower() for p in (PROJECT_ROOT / "assets" / "characters").glob("*.json")}
    chibi_parts = PROJECT_ROOT / "assets" / "characters" / "chibi_pack" / "rig" / "parts"
    if chibi_parts.exists():
        available_chars |= {d.name.lower() for d in chibi_parts.iterdir() if d.is_dir() and (d / "rig_manifest.json").exists()}
    for ch in data.get("characters", []):
        cname = str(ch).strip().lower()
        if cname not in available_chars:
            missing_assets.append(f"CHARACTER: '{ch}' (not in assets/characters/ or chibi_pack/rig/parts/)")

    beats = data.get("beats", [])
    if not isinstance(beats, list) or not beats:
        errors.append("'beats' must be a non-empty list.")
    else:
        for i, beat in enumerate(beats):
            bp = f"beats[{i}]"
            if not beat.get("line"):
                errors.append(f"{bp}: missing 'line' text.")
            if not beat.get("speaker"):
                errors.append(f"{bp}: missing 'speaker'.")
            if beat.get("wall_screen"):
                wp = PROJECT_ROOT / beat["wall_screen"]
                if not wp.exists():
                    missing_assets.append(f"WALL_SCREEN ({bp}): {beat['wall_screen']}")
            for prop in beat.get("required_props", []):
                pp = PROJECT_ROOT / prop
                if not pp.exists():
                    missing_assets.append(f"PROP ({bp}): {prop}")

    return errors, missing_assets


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit("Usage: python tools/validate_story.py <storyboard.json>")
    p = Path(sys.argv[1])
    if not p.is_absolute():
        p = PROJECT_ROOT / p
    errors, missing = validate_storyboard(p)
    if errors:
        print("STORYBOARD ERRORS:", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
    if missing:
        print("MISSING ASSETS (fail-loud — build or approve before rendering):", file=sys.stderr)
        for m in missing:
            print(f"  - {m}", file=sys.stderr)
    if errors or missing:
        raise SystemExit(1)
    print(f"VALID STORYBOARD: {p}")


if __name__ == "__main__":
    main()
