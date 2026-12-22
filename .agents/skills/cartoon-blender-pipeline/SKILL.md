---
name: cartoon-blender-pipeline
description: End-to-end 9:16 vertical 3D cartoon explainer video pipeline (Blender Eevee headless + ffmpeg + ASS word-pop captions) in the flat-character / richly-lit-3D-world style. Use when the user supplies a plain story script (and optional voiceover) to produce a storyboard, shot JSONs, draft renders, and final 1080x1920 30fps MP4.
---

# 3D Cartoon Animation Pipeline (`SKILL.md`)

Target format: vertical `9:16` (`1080x1920`, `30fps`) explainer videos combining the user's baseline 2.5D chibi cutout puppet rigs (`assets/characters/chibi_pack/rig/parts/` via `tools/chibi_rig.py`, 11 ready skins: `bapak`, `boy`, `girl`, `ibu`, `ibu_hijab`, `ibu_daster`, `ibu_ungu`, `kakek`, `nenek`, `ujang`, `dandi`, plus optional procedural 3D characters in `tools/make_character.py`) with richly lit 3D sets (`tools/sets.py`), shallow DoF, dynamic continuous `camera.keyframes` choreography (high-angle swoops, whip-pan ping-pongs with Eevee motion blur, evidence zooms, crash zoom-ins), full XYZ camera-billboard tracking (`face_camera: true` default), keyframed character movement (`pose_keyframes` + `location_keyframes`, no rubbery stretching), and bold word-pop ASS captions (`tools/captions.py`).

## Mandatory Rules (Read First)
Always follow [docs/RULES.md](docs/RULES.md), [docs/STYLE_BIBLE.md](docs/STYLE_BIBLE.md), [docs/LOOK_CHECK.md](docs/LOOK_CHECK.md), and [docs/SHOT_SCHEMA.md](docs/SHOT_SCHEMA.md):
1. **Never claim a render looks good without opening the PNG** and checking it against `docs/LOOK_CHECK.md`.
2. **Cap iterations at 5** per visual task, then report with images and remaining differences.
3. **One-command reproducibility** — no manual Blender GUI steps.
4. **Fail loudly on missing assets** — never silently substitute a missing character, set, or prop.
5. **Draft first (`540x960`, 16 samples), get user approval, then final (`1080x1920`, 24 samples).**

---

## Story-to-Video Workflow

### Step 1 — Intake & Short Clarifying Batch
When the user gives a plain story script (+ optional voiceover file):
- Inspect existing libraries first (`assets/characters/*.json`, `tools/sets.py`, `assets/props/`).
- If any key details are missing (**location/set**, **mood/lighting**, **cast**, **voiceover source**), ask in **one short batch** (2–4 concise questions) instead of guessing.

### Step 2 — Storyboard & Asset-Needs Check
1. Write `shots/<episode>_storyboard.json` breaking the script into `1.5–3.5s` beats (`speaker`, `line`, `emotion`, `camera_preset`, `wall_screen`, `required_props`).
2. Run:
   ```powershell
   python tools/validate_story.py shots/<episode>_storyboard.json
   ```
3. If any character, set, or prop is missing, **stop and present the Asset-Needs List** to the user. Build new characters by adding `assets/characters/<name>.json` and verifying with `python tools/make_character.py`; record any third-party assets in `assets/LICENSES.md`.

### Step 3 — Audio & Word-Level Timestamps
- If the TTS provider outputs word-level timestamps JSON (`{"words": [{"word": "...", "start": 0.1, "end": 0.4}, ...]}`), use it directly.
- Otherwise run the built-in forced-alignment fallback:
  ```powershell
  python tools/captions.py align assets/audio/<ep>_script.txt assets/audio/<ep>_vo.wav assets/audio/<ep>_timestamps.json
  ```

### Step 4 — Generate & Validate Shot JSON
1. Write `shots/<episode>.json` following `docs/SHOT_SCHEMA.md`, reusing:
   - Camera presets (`wide`, `medium`, `close_up`, `extreme_close_up`, `over_the_shoulder`, `low_angle`, `push_in`, `pull_out`, `whip_pan`, `foreground_occluder: true`)
   - Transitions (`hard_cut`, `whip_cut`, `quick_fade`)
   - Audio-synced durations (`start_word` / `end_word` or explicit `duration_frames`)
   - Acting beats (`pose_keyframes` with `anticipation: true`, `expression_keyframes`, `talking_ranges`, `blinks`)
2. Validate both the shot JSON and asset library:
   ```powershell
   python tools/validate_shot.py shots/<episode>.json
   python tools/lint_assets.py
   ```

### Step 5 — Draft Render & Visual QA Gate
1. Render draft (`540x960`, 16 samples):
   ```powershell
   python tools/render_shot.py shots/<episode>.json --quality draft
   python tools/assemble.py shots/<episode>.json --quality draft
   ```
2. Open at least 2–3 frames per shot and score every shot against `docs/LOOK_CHECK.md` (require `>= 10/12`).
3. Present the draft MP4 + key stills to the user for review before final rendering.

### Step 6 — Final Render (`1080x1920`, 30fps)
Once the user approves the draft:
```powershell
python tools/render_shot.py shots/<episode>.json --quality final
python tools/assemble.py shots/<episode>.json --quality final --audio assets/audio/<ep>_vo.wav --timestamps assets/audio/<ep>_timestamps.json
```
Inspect final captioned frames to verify zero caption clipping or timing drift, then deliver `out/final/<episode>.mp4`.
