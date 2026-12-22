"""Build labeled frame-by-frame contact sheets from rendered draft hero.png stills."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _load_font(size: int):
    for candidate in ("C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/arial.ttf"):
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size=size)
    return ImageFont.load_default()


def build_sheets(shot_json: Path, quality: str = "draft", out_dir: Path | None = None, cols: int = 5, rows: int = 2) -> list[Path]:
    data = json.loads(shot_json.read_text(encoding="utf-8"))
    ep_name = data["name"]
    shots = data["shots"]
    draft_root = PROJECT_ROOT / "out" / quality
    target_dir = out_dir or draft_root
    target_dir.mkdir(parents=True, exist_ok=True)

    cell_w, cell_h = 360, 640
    header_h = 68
    pad = 16
    per_sheet = cols * rows
    font_title = _load_font(22)
    font_sub = _load_font(15)

    out_paths: list[Path] = []
    for sheet_idx in range(0, len(shots), per_sheet):
        chunk = shots[sheet_idx : sheet_idx + per_sheet]
        actual_rows = (len(chunk) + cols - 1) // cols
        W = pad + cols * (cell_w + pad)
        H = pad + actual_rows * (cell_h + header_h + pad)
        canvas = Image.new("RGB", (W, H), (18, 20, 26))
        draw = ImageDraw.Draw(canvas)

        for idx, shot in enumerate(chunk):
            r = idx // cols
            c = idx % cols
            x = pad + c * (cell_w + pad)
            y = pad + r * (cell_h + header_h + pad)
            sname = shot["name"]
            still = draft_root / sname / "hero.png"
            if still.exists():
                im = Image.open(still).convert("RGB").resize((cell_w, cell_h), Image.Resampling.LANCZOS)
                canvas.paste(im, (x, y + header_h))
            else:
                draw.rectangle((x, y + header_h, x + cell_w, y + header_h + cell_h), fill=(40, 40, 50))

            # Label bar
            draw.rectangle((x, y, x + cell_w, y + header_h), fill=(28, 32, 42))
            cam_p = shot.get("camera", {}).get("preset", "custom")
            dur_s = shot.get("duration_frames", 90) / float(data.get("fps", 30))
            title = f"{sname}  |  {cam_p}  ({dur_s:.1f}s)"
            draw.text((x + 10, y + 8), title, fill=(255, 218, 86), font=font_title)
            desc = shot.get("description", "")
            if len(desc) > 48:
                desc = desc[:45] + "..."
            draw.text((x + 10, y + 38), desc, fill=(226, 232, 240), font=font_sub)

        page = (sheet_idx // per_sheet) + 1
        out_p = target_dir / f"{ep_name}_preview_sheet_{page}.png"
        canvas.save(out_p)
        out_paths.append(out_p)
        print(f"Saved contact sheet: {out_p}")

    return out_paths


if __name__ == "__main__":
    sj = Path(sys.argv[1])
    out_d = Path(sys.argv[2]) if len(sys.argv) > 2 else None
    build_sheets(sj, out_dir=out_d)
