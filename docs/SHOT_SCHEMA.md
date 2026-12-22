# Shot JSON Schema (`docs/SHOT_SCHEMA.md`)

A scene/episode JSON file describes one or more shots to be rendered by `tools/render_shot.py` and assembled by `tools/assemble.py`. Validate any file before rendering with:

```powershell
python tools/validate_shot.py shots/<file>.json
```

## Top-Level Fields

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `name` | string | Yes | Episode or scene identifier (used for output MP4 name). |
| `set` | string | Yes | Set name supported by `tools/sets.py` (currently `"office"`). |
| `fps` | integer | No (default `30`) | Frame rate (`30` recommended). |
| `audio` | string \| null | No | Path to voiceover audio file (`.wav` / `.mp3`), or `null` for silent placeholder. |
| `music` | string \| null | No | Optional background music path (auto-ducked under voiceover in `tools/assemble.py`). |
| `timestamps` | string \| null | No | Path to word-level timestamps JSON (Phase 6) for word-synced shots & ASS captions. |
| `wall_screen` | string \| null | No | Default infographic PNG path mapped to the office wall screen. |
| `shots` | array | Yes | Ordered list of shot objects (at least 1). |

## Shot Object Fields

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `name` | string | Yes | Unique shot filename stem (e.g. `ep01_s01`). |
| `description` | string | No | Human-readable beat note. |
| `duration_frames` | integer | Yes* | Shot duration in frames (`>= 15`). *Optional if `start_word` + `end_word` are provided with `timestamps`. |
| `start_word` | integer | No | 0-based word index in `timestamps` where this shot starts (Phase 6 audio sync). |
| `end_word` | integer | No | Exclusive word index where this shot ends. |
| `transition` | string | No | Transition into the next shot: `"hard_cut"` (default), `"whip_cut"`, or `"quick_fade"`. |
| `wall_screen` | string | No | Per-shot override for the wall screen infographic PNG. |
| `camera` | object | Yes | Camera preset and/or explicit keyframes (see below). |
| `characters` | array | Yes | List of characters placed in the shot (at least 1). |

## Camera Object

Short preset form (recommended):
```json
{
  "preset": "close_up",
  "subject": "Raka",
  "foreground_occluder": true
}
```
Supported `preset` values:
`wide`, `medium`, `close_up`, `extreme_close_up`, `over_the_shoulder`, `low_angle`, `push_in`, `pull_out`, `whip_pan` (hyphen/space variants accepted).

For continuous multi-beat takes (Si Ronyoo + Konon baseline), pass `"keyframes"` directly inside `"camera"`:
```json
{
  "fstop": 2.4,
  "keyframes": [
    {"frame": 1, "location": [-0.9, -2.4, 2.4], "target": [0.1, 0.8, 0.9], "lens": 26.0},
    {"frame": 30, "location": [0.4, -0.8, 1.0], "target": [0.5, 1.3, 1.1], "lens": 36.0}
  ]
}
```
Optional overrides: `lens`, `fstop`, `distance`, `end_distance`, `cam_z`, `target_z`, `lateral`, `end_lateral`, `focus_target_offset`, `foreground_occluder` (`false` | `true` | `"plant"` | `"mug"`), or full explicit `start_location`, `end_location`, `start_target`, `end_target`.

## Character Object

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `name` | string | Yes | Unique character instance name in the shot. |
| `chibi_skin` | string | Conditional | Baseline chibi cutout skin in `assets/characters/chibi_pack/rig/parts/<skin>/` (`"bapak"`, `"boy"`, `"girl"`, `"ibu"`, `"ibu_hijab"`, `"ibu_daster"`, `"ibu_ungu"`, `"kakek"`, `"nenek"`, `"ujang"`, `"dandi"`). Required unless `config` is given. |
| `face_camera` | boolean \| string | No (default `true`) | Full XYZ camera-billboard tracking (`true`), `"z_only"`, or `false`. |
| `location_keyframes` | array | No | `[{"frame": 1, "location": [x, y, z]}, ...]` for walking/stepping across the 3D set. |
| `frozen` | boolean | No | If `true`, locks character completely still (ideal for time-freeze beats). |
| `hand_item` | string | No | Optional hand prop for chibi rigs (`"hp"`, `"tas"`, `"tongkat"`). |
| `scale` | number | No | Scale multiplier for chibi rigs (default `0.78` ≈ `1.55 m` tall). |
| `config` | string | Conditional | Path to procedural 3D character JSON (fallback if `chibi_skin` is omitted). |
| `position` | string | Conditional | Named set marker (`"pos_1"`, `"pos_2"`, `"pos_3"`). Required unless `location` is given. |
| `location` | `[x, y, z]` | Conditional | Explicit world position. |
| `rotation_z` | number | No | Facing rotation in degrees (`0` = facing `-Y` toward camera). |
| `outline_width` | number | No | Per-shot inverted-hull outline thickness override. |
| `talking_ranges` | `[[start_f, end_f], ...]` | No | Frame ranges for lively head nods/tilts while talking. |
| `blinks` | `[frame, ...]` | No | Frame numbers for 3-frame eye blinks. |
| `pose_keyframes` | array | Yes | `[{"frame": 1, "pose": "idle", "anticipation": false}, ...]`. Valid poses: `idle`, `talk`, `point`, `shock`, `shrug`, `think`, `sit`, `walk`. |
| `expression_keyframes` | array | No | `[{"frame": 1, "mouth": "smile", "brow": "neutral"}, ...]`. Valid mouths: `smile`, `flat`, `small_open`, `wide_open`, `frown`, `shout`. Valid brows: `neutral`, `raised`, `angry`, `worried`. |
