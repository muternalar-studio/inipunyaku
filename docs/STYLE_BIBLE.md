# Style Bible — Garis Pustaka / AGOY360 Look

> **Source note:** Derived directly from the target look specification (Phase 1 proceeded without raw videos in `refs/`). If reference videos are added to `refs/` later, extract frames into `refs/frames/` and hero stills into `refs/hero/` to refine these numbers.

## 1. Core Visual Signature

**Flat 2D-feeling characters inside a richly lit 3D world.**
- Characters are completely unlit/flat-shaded on skin (emission shader) with thick dark silhouettes.
- The 3D environment is properly lit with warm/cool contrast, soft shadows, ambient occlusion, contact shadows, subtle bloom/glare, and shallow depth of field.
- This contrast between crisp flat graphic characters and atmospheric 3D space is the defining look.

---

## 2. Character Design & Proportions

| Attribute | Target Specification |
| --- | --- |
| **Total height** | `1.55 m` (default male / Maskir), `1.48 m` (default female / Doi) |
| **Head height** | `45% – 50%` of total character height (`~0.72 m` tall, slightly wider/flattened rounded bean/oval shape) |
| **Head shading** | Flat unlit Emission shader (strength `1.0`), no specular, no diffuse falloff on skin |
| **Silhouette outline** | Inverted-hull Solidify modifier (flipped normals, `material_offset = 1`, pure dark charcoal/black Emission `#14141A`) |
| **Outline thickness** | `2.8% – 4.0%` of head width (`~0.022 m` world-space default), exposed as an adjustable parameter per shot so close-ups and wide shots stay visually consistent |
| **Torso** | Compact rounded pill/trapezoid (`~26%` of total height), flat-shaded or very gentle toon ramp, also outlined |
| **Limbs** | Thin constant-width noodle tubes (beveled curves / capsule segments, radius `~0.032 m`), solid dark or sleeve-colored, simple rounded mitten hands (`~0.065 m`) and stubby capsule shoes |
| **Hair & accessories** | Simple bold sculpted shapes (layered bangs/bob/ponytail/quiff/glasses), flat-shaded with matching dark outline |

### Face Construction (2D Graphic Parts on 3D Head)
All facial features are separate small flat/slightly-curved meshes sitting `~0.008–0.015 m` in front of the head surface (dark Emission `#14141A`, white teeth/highlights `#FFFFFF`, tongue `#E05A6D` where applicable), never 3D-shaded:
- **Eyes:** Simple vertical oval/dot shapes. **Blink** = scale local Z (vertical) to `0.06` over 3 frames (1 frame down, 1 hold, 1 up).
- **Brows:** Short thick rounded bars sitting above eyes. Presets: `neutral`, `raised`, `angry`, `worried`.
- **Mouths:** Swappable flat shapes (scale/visibility swap per keyframe). Presets: `smile`, `flat`, `small_open`, `wide_open`, `frown`, `shout`.

---

## 3. Acting & Motion Language

- **Primary acting:** Clean keyframed poses (`pose_keyframes`), character spatial steps/slides (`location_keyframes`), head nods/mouth chatter (`talking_ranges`), and 3-frame eye blinks.
- **No rubbery scale stretching:** Keep character `body.scale` at `(1, 1, 1)` during normal acting; emphasize movement through clear pose keyframes, anticipation/overshoot rotations, and spatial translation.
- **Full XYZ camera-billboard tracking:** 2.5D cutout rigs automatically follow the camera plane across X, Y, and Z (`face_camera: true` default) so characters stay flat-on and readable even during steep high-angle swoops or diagonal pans.
- **Body animation:** Clean posed FK keyframes (`idle`, `talk`, `point`, `shock`, `shrug`, `think`, `sit`, `walk`, `wave`, `cheer`, `angry`, `sad`), with `frozen: true` for time-stop beats.

---

## 4. Environment, Lighting & Post-Processing

- **Lighting contrast:** Warm directional key light (e.g., golden/warm sunlight `#FFE4BD` streaming through windows) paired with cool ambient/fill (`#8FB8E8`) so shadows stay rich and readable rather than muddy black.
- **Shadows:** Soft shadow edges (Eevee shadow jitter / wide sun angle `4°–8°`), subtle Ambient Occlusion, and crisp contact shadows grounding feet and desk props so nothing floats.
- **Compositor / Post:**
  - Subtle **Bloom / Glare** (Fog Glow, high threshold, low mix) on window light, monitor screens, and ceiling lamps.
  - Cohesive **Color Grade** (`AgX` or `Standard` with slight warmth in highlights, cool shadows, controlled saturation so flat character skin pops cleanly).
- **Set dressing density:** Dense, lived-in spaces with **25+ distinct props** per set (desks, monitors, chairs, potted plants, books, mugs, lamps, wall calendar, corkboard with sticky notes, readable posters/signs, wall infographic screen).
- **Layering:** Almost every frame has clear **foreground**, **midground** (characters), and **background** depth layers.

---

## 5. Camera Language & Pacing

- **Aspect ratio:** Vertical `9:16` (`540x960` draft, `1080x1920` final, `30 fps`).
- **Framing:** Favor **medium close-ups, close-ups, and extreme close-ups** over static wide shots.
- **Depth of Field:** Shallow DoF (`f/2.0 – f/2.8`) focused cleanly on the speaking character's face, softening background monitors/windows and foreground occluders.
- **Foreground occluders:** Blurred foreground props (plant leaves, monitor edge, mug, desk corner) near the lens to add parallax and depth.
- **Camera moves:** Quick eased push-ins, subtle handheld/breathing drift, whip pans between speakers.
- **Shot length:** Snappy `1.0 – 3.5 seconds` per shot (`30 – 105 frames`).

---

## 6. Captions (Phase 6 Target)

- **Typography:** Bold rounded sans-serif, centered in the lower third with 9:16 platform safe margins.
- **Styling:** Thick dark outline + subtle drop shadow, high contrast white base text.
- **Animation:** Word-by-word pop synced to voiceover timestamps, with the active word highlighted in a vibrant accent color (e.g. warm yellow `#FFD84D` or cyan `#4DE1FF`).
