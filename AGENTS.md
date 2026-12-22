# Animation 3 — Project Rules for New Conversations

This workspace (`d:\Animation 3`) is a 9:16 (`1080x1920`, `30fps`) Blender Eevee + ffmpeg cartoon animation pipeline.

- **Pipeline skill:** Activate `.agents/skills/cartoon-blender-pipeline/SKILL.md` whenever the user asks to make a new episode, scene, or animation.
- **Blender binary:** Installed at `D:\blender\blender.exe` (auto-detected by `tools/render_shot.py`).
- **Baseline characters:** 2.5D chibi cutout puppet rigs in `assets/characters/chibi_pack/rig/parts/` loaded via `tools/chibi_rig.py` (`chibi_skin` in shot JSON; 17 skins ready: `bapak`, `boy`, `raka`, `bima`, `girl`, `sari`, `maya`, `ibu`, `ibu_hijab`, `ibu_hijab_maroon`, `ibu_hijab_sage`, `ibu_daster`, `ibu_ungu`, `kakek`, `nenek`, `ujang`, `dandi`).
- **Permanent Movement & Camera Baseline:**
  - **Full XYZ camera-following:** `face_camera` defaults to `true` (`CamBillboard` `COPY_ROTATION` on X, Y, Z in `tools/render_shot.py`), keeping 2.5D characters flat-on to the camera from every angle (including high-angle swoops).
  - **Keyframe movement (no stretching):** Drive acting via `pose_keyframes`, `location_keyframes`, and `talking_ranges` without `body.scale` stretching.
  - **Dynamic continuous-take camera:** Prefer `camera.keyframes` + Eevee `motion_blur: true` featuring high-angle diagonal swoops, whip-pan ping-pongs, comedic slow push-ins, evidence zooms onto props, and crash zoom-ins on reactions/punchlines.
- **Mandatory rules:** Follow `docs/RULES.md` (always visually inspect renders via `read_file`, score against `docs/LOOK_CHECK.md`, cap at 5 iterations, draft first then final, fail loudly on missing assets).
