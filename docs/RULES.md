# Project Rules — 3D Cartoon Animation Pipeline

Target output: vertical 9:16 (`1080x1920`, `30fps`) explainer videos in the style of the reference videos in `refs/`.

Stack:
- **Blender** (Eevee, headless via `bpy` scripts) for rendering
- **ffmpeg** for video/audio/caption assembly
- **Python 3** for pipeline tooling

## Hard Rules

1. **Always inspect renders visually.** Never claim a visual result is good without looking at it. After every render, open the output PNG, compare it with the nearest reference in `refs/`, and list concrete differences before changing anything.
2. **Cap iterations at 5.** Iterate at most 5 times per task, then stop and report with images and remaining differences.
3. **One-command reproducibility.** Everything must be reproducible by one command (`python tools/render_shot.py <shot.json>`). No manual Blender GUI steps.
4. **Render quality presets.**
   - Draft renders: `540x960`, `16` samples.
   - Final renders: `1080x1920`, `30fps`.
5. **Clean structure & licensing.** Keep scripts small and in `tools/`. Keep assets in `assets/` with `assets/LICENSES.md` recording the name, source URL, license, and author for every third-party asset.
6. **Ask before adding dependencies or paid services.** Do not silently install tools, packages, or paid services without approval.
