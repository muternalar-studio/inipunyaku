"""Voiceover word-timestamp alignment and bold word-pop ASS caption generator.

Style target (9:16 1080x1920):
- Bold rounded/sans font, thick dark outline + drop shadow
- Centered in the lower third with 9:16 safe margins (MarginV=360)
- Grouped in punchy 2-3 word chunks; active word pops in accent yellow (#FFD84D)

Usage:
    python tools/captions.py generate <timestamps.json> <out.ass>
    python tools/captions.py align <script.txt> <audio.wav> <out_timestamps.json>
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _fmt_ass_time(sec: float) -> str:
    sec = max(0.0, float(sec))
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = int(sec % 60)
    cs = int(round((sec - math.floor(sec)) * 100))
    if cs >= 100:
        cs = 0
        s += 1
        if s >= 60:
            s = 0
            m += 1
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


import math


def _probe_duration(audio_path: Path) -> float:
    cmd = [
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(audio_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise SystemExit(f"ffprobe failed on {audio_path}: {res.stderr}")
    return float(res.stdout.strip())


def align_script_to_audio(script_text: str, audio_path: Path) -> list[dict]:
    """Fallback forced alignment using ffmpeg silence detection + syllable weighting.

    Used when the TTS provider does not emit native word-level timestamps.
    """
    duration = _probe_duration(audio_path)
    words = [w for w in re.split(r"\s+", script_text.strip()) if w]
    if not words:
        return []

    # Detect non-silent speech window
    cmd = [
        "ffmpeg", "-i", str(audio_path),
        "-af", "silencedetect=noise=-35dB:d=0.18",
        "-f", "null", "-",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    sil_starts = [float(x) for x in re.findall(r"silence_start:\s*([0-9.]+)", res.stderr)]
    sil_ends = [float(x) for x in re.findall(r"silence_end:\s*([0-9.]+)", res.stderr)]

    speech_start = sil_ends[0] if (sil_starts and sil_starts[0] < 0.05 and sil_ends) else 0.05
    speech_end = sil_starts[-1] if (sil_starts and sil_starts[-1] > duration - 1.5 and (not sil_ends or sil_ends[-1] < sil_starts[-1])) else max(speech_start + 0.5, duration - 0.08)
    total_speech = max(0.2, speech_end - speech_start)

    # Weight each word by character/syllable length + punctuation pause
    weights = []
    for w in words:
        base = max(2, len(re.sub(r"[^A-Za-z0-9]", "", w)))
        pause = 2.5 if w.endswith((".", "!", "?")) else (1.2 if w.endswith(",") else 0.0)
        weights.append(base + pause)
    w_sum = sum(weights)

    out = []
    t = speech_start
    for w, wt in zip(words, weights):
        dt = total_speech * (wt / w_sum)
        out.append({"word": w, "start": round(t, 3), "end": round(t + dt, 3)})
        t += dt
    return out


def generate_ass(
    timestamps_path: Path,
    out_ass: Path,
    play_res_x: int = 1080,
    play_res_y: int = 1920,
    words_per_chunk: int = 3,
    font_name: str = "Arial",
    font_size: int = 76,
    accent_bgr: str = "&H004DD8FF&",  # Warm golden yellow (#FFD84D)
) -> Path:
    """Generate a bold word-pop ASS subtitle file from word-level timestamps JSON."""
    raw = json.loads(timestamps_path.read_text(encoding="utf-8"))
    words = raw.get("words", raw) if isinstance(raw, dict) else raw
    if not words:
        raise ValueError(f"No words found in {timestamps_path}")

    margin_v = max(120, int(round(play_res_y * 0.1875)))
    margin_lr = max(45, int(round(play_res_x * 0.0833)))

    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {play_res_x}
PlayResY: {play_res_y}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{font_name},{font_size},&H00FFFFFF&,{accent_bgr},&H001A1414&,&H90000000&,-1,0,0,0,100,100,1,0,1,8,3,2,{margin_lr},{margin_lr},{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

    # Group words into chunks (max words_per_chunk AND <= 16 chars so long words never clip 9:16 edges)
    chunks: list[list[dict]] = []
    cur: list[dict] = []
    cur_len = 0
    for w_obj in words:
        wlen = len(str(w_obj["word"]).strip())
        if cur and (len(cur) >= words_per_chunk or cur_len + 1 + wlen > 16):
            chunks.append(cur)
            cur = [w_obj]
            cur_len = wlen
        else:
            cur.append(w_obj)
            cur_len = cur_len + (1 if cur_len else 0) + wlen
    if cur:
        chunks.append(cur)

    events: list[str] = []
    for chunk in chunks:
        for active_idx, active_w in enumerate(chunk):
            t0 = float(active_w["start"])
            # Extend seamlessly to next word's start inside the same chunk so captions never flicker
            if active_idx + 1 < len(chunk):
                t1 = max(float(active_w["end"]), float(chunk[active_idx + 1]["start"]))
            else:
                t1 = float(active_w["end"])
            if t1 <= t0:
                t1 = t0 + 0.12

            parts = []
            for j, w_obj in enumerate(chunk):
                txt = str(w_obj["word"]).strip().upper()
                if j == active_idx:
                    # Highlighted active word with crisp pop animation (118% -> 100% over 85ms)
                    parts.append(
                        f"{{\\c{accent_bgr}\\fscx118\\fscy118\\t(0,85,\\fscx100\\fscy100)}}{txt}{{\\r}}"
                    )
                else:
                    parts.append(txt)
            line_text = " ".join(parts)
            events.append(
                f"Dialogue: 0,{_fmt_ass_time(t0)},{_fmt_ass_time(t1)},Default,,0,0,0,,{line_text}"
            )

    out_ass.parent.mkdir(parents=True, exist_ok=True)
    out_ass.write_text(header + "\n".join(events) + "\n", encoding="utf-8")
    return out_ass


def main() -> None:
    parser = argparse.ArgumentParser(description="Word alignment & ASS caption generator.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_gen = sub.add_parser("generate", help="Generate .ass from word timestamps JSON.")
    p_gen.add_argument("timestamps_json")
    p_gen.add_argument("out_ass")
    p_gen.add_argument("--words-per-chunk", type=int, default=3)

    p_aln = sub.add_parser("align", help="Align plain script text to audio via silence/syllable fallback.")
    p_aln.add_argument("script_txt")
    p_aln.add_argument("audio_file")
    p_aln.add_argument("out_json")

    args = parser.parse_args()
    if args.cmd == "generate":
        out = generate_ass(Path(args.timestamps_json), Path(args.out_ass), words_per_chunk=args.words_per_chunk)
        print(f"Generated ASS captions: {out}")
    elif args.cmd == "align":
        txt = Path(args.script_txt).read_text(encoding="utf-8")
        words = align_script_to_audio(txt, Path(args.audio_file))
        out_p = Path(args.out_json)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps({"words": words}, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Aligned {len(words)} words -> {out_p}")


if __name__ == "__main__":
    main()
