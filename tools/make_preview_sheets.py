"""Stitch 24 9:16 Ep07 preview stills into 4 crisp labeled 2x3 contact sheets.

Run:
    python tools/make_preview_sheets.py
"""

from __future__ import annotations

import json
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _load_font(size: int, bold: bool = True):
    candidates = [
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\segoeui.ttf",
    ]
    for p in candidates:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def main() -> None:
    sb = json.loads((PROJECT_ROOT / "shots" / "ep07_cermin_warung_kopi_storyboard.json").read_text(encoding="utf-8"))
    beats = sb["beats"]
    draft_dir = PROJECT_ROOT / "out" / "draft"

    tile_w, tile_h = 360, 640  # Exact 9:16
    hdr_h = 88
    pad = 18
    cols, rows = 3, 2
    sheet_w = cols * tile_w + (cols + 1) * pad
    sheet_h = rows * (tile_h + hdr_h) + (rows + 1) * pad + 56

    f_title = _load_font(26, bold=True)
    f_shot = _load_font(18, bold=True)
    f_line = _load_font(14, bold=False)

    for page in range(4):
        chunk = beats[page * 6 : (page + 1) * 6]
        if not chunk:
            continue
        canvas = Image.new("RGB", (sheet_w, sheet_h), (20, 22, 28))
        d = ImageDraw.Draw(canvas)
        s_start = page * 6 + 1
        s_end = s_start + len(chunk) - 1
        d.text(
            (pad, 14),
            f"EP07 CERMIN DI WARUNG KOPI — PREVIEW 9:16 (S{s_start:02d}–S{s_end:02d})",
            fill=(252, 222, 118),
            font=f_title,
        )

        for idx, beat in enumerate(chunk):
            r = idx // cols
            c = idx % cols
            x0 = pad + c * (tile_w + pad)
            y0 = 56 + pad + r * (tile_h + hdr_h + pad)

            # Header box
            d.rounded_rectangle([x0, y0, x0 + tile_w, y0 + hdr_h - 4], radius=8, fill=(34, 38, 48))
            shot_id = beat["shot"].upper().replace("EP07_", "")
            cam = beat.get("camera_preset", "")
            spk = beat.get("speaker", "")
            d.text((x0 + 10, y0 + 6), f"{shot_id} | {cam} | {spk}", fill=(120, 232, 175), font=f_shot)

            wrapped = textwrap.wrap(beat.get("line", ""), width=42)[:2]
            for li, line in enumerate(wrapped):
                d.text((x0 + 10, y0 + 32 + li * 20), line, fill=(232, 236, 242), font=f_line)

            # Paste 9:16 hero image
            hero_p = draft_dir / beat["shot"] / "hero.png"
            if hero_p.exists():
                im = Image.open(hero_p).convert("RGB").resize((tile_w, tile_h), Image.Resampling.LANCZOS)
                canvas.paste(im, (x0, y0 + hdr_h))
                d.rectangle([x0, y0 + hdr_h, x0 + tile_w - 1, y0 + hdr_h + tile_h - 1], outline=(72, 78, 92), width=2)
            else:
                d.rectangle([x0, y0 + hdr_h, x0 + tile_w, y0 + hdr_h + tile_h], fill=(80, 24, 24))
                d.text((x0 + 20, y0 + hdr_h + 40), f"MISSING: {hero_p.name}", fill=(255, 255, 255), font=f_shot)

        out_p = draft_dir / f"ep07_preview_sheet_{page + 1}.png"
        canvas.save(out_p)
        print(f"Saved {out_p}")


if __name__ == "__main__":
    main()
