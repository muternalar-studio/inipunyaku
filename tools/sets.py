"""Reusable 3D cartoon sets, procedural readable textures, lighting & compositor.

Usage (verification render of 4 stills with Raka in the office):
    python tools/sets.py

Inside Blender:
    from sets import load_set, set_wall_screen_image, setup_camera
    office = load_set("office")
"""

from __future__ import annotations

import math
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# ---------------------------------------------------------------------------
# Marked character positions for each set (x, y, z, default_rot_z_deg)
# ---------------------------------------------------------------------------
OFFICE_POSITIONS: dict[str, dict] = {
    "pos_1": {"location": (-0.35, -0.35, 0.0), "rotation_z": 0.0},
    "pos_2": {"location": (0.75, -0.20, 0.0), "rotation_z": -18.0},
    "pos_3": {"location": (0.35, 1.05, 0.0), "rotation_z": 165.0},
}

MARKET_POSITIONS: dict[str, dict] = {
    "pos_1": {"location": (-0.52, -0.45, 0.0), "rotation_z": -16.0},
    "pos_2": {"location": (0.58, 0.55, 0.0), "rotation_z": 16.0},
    "pos_3": {"location": (-1.35, 1.25, 0.0), "rotation_z": -10.0},
}

HOUSE_POSITIONS: dict[str, dict] = {
    "pos_1": {"location": (-0.42, -0.35, 0.0), "rotation_z": -10.0},
    "pos_2": {"location": (0.58, -0.25, 0.0), "rotation_z": 14.0},
    "pos_3": {"location": (0.05, 0.85, 0.0), "rotation_z": 0.0},
}

BATHROOM_POSITIONS: dict[str, dict] = {
    "pos_1": {"location": (-0.42, -0.35, 0.0), "rotation_z": -10.0},
    "pos_2": {"location": (0.52, -0.30, 0.0), "rotation_z": 12.0},
    "pos_3": {"location": (0.0, 0.55, 0.0), "rotation_z": 0.0},
}

SCIENCE_POSITIONS: dict[str, dict] = {
    "pos_1": {"location": (-0.15, -0.45, 0.0), "rotation_z": 0.0},
    "pos_2": {"location": (0.55, -0.40, 0.0), "rotation_z": 14.0},
    "pos_3": {"location": (0.0, 0.30, 0.0), "rotation_z": 0.0},
}

RAIN_ROAD_POSITIONS: dict[str, dict] = {
    "pos_1": {"location": (-0.42, -0.35, 0.0), "rotation_z": -8.0},
    "pos_2": {"location": (0.48, -0.35, 0.0), "rotation_z": 10.0},
    "pos_3": {"location": (0.0, 0.40, 0.0), "rotation_z": 0.0},
}

HOUSE_YARD_POSITIONS: dict[str, dict] = {
    "pos_1": {"location": (-0.95, -0.40, 0.0), "rotation_z": -18.0},
    "pos_2": {"location": (0.55, 0.15, 0.0), "rotation_z": 10.0},
    "pos_3": {"location": (-1.35, 1.45, 0.0), "rotation_z": -12.0},
}

MINIMARKET_POSITIONS: dict[str, dict] = {
    "pos_1": {"location": (-0.48, -0.35, 0.0), "rotation_z": -12.0},
    "pos_2": {"location": (0.56, -0.25, 0.0), "rotation_z": 14.0},
    "pos_3": {"location": (0.10, 0.72, 0.0), "rotation_z": 0.0},
}

# Cohesive office palette (sRGB 0..1) — documented in docs/PALETTE.md
PALETTE = {
    "wall_cream": (0.92, 0.89, 0.84, 1.0),
    "wall_sage": (0.42, 0.52, 0.58, 1.0),
    "oak_wood": (0.72, 0.53, 0.34, 1.0),
    "walnut_wood": (0.35, 0.24, 0.17, 1.0),
    "charcoal_metal": (0.15, 0.17, 0.20, 1.0),
    "rug_teal": (0.25, 0.35, 0.40, 1.0),
    "leaf_green": (0.24, 0.49, 0.29, 1.0),
    "leaf_dark": (0.17, 0.37, 0.22, 1.0),
    "terracotta": (0.79, 0.42, 0.29, 1.0),
    "paper": (0.96, 0.95, 0.92, 1.0),
    "cork": (0.68, 0.52, 0.35, 1.0),
    "sticky_yellow": (1.00, 0.89, 0.42, 1.0),
    "sticky_pink": (1.00, 0.60, 0.64, 1.0),
    "sticky_cyan": (0.55, 0.88, 0.96, 1.0),
    "sticky_mint": (0.65, 0.91, 0.71, 1.0),
    "book_red": (0.76, 0.28, 0.26, 1.0),
    "book_blue": (0.24, 0.44, 0.68, 1.0),
    "book_ochre": (0.86, 0.66, 0.24, 1.0),
    "book_teal": (0.22, 0.56, 0.54, 1.0),
    "chair_fabric": (0.26, 0.31, 0.38, 1.0),
    "city_far": (0.48, 0.58, 0.69, 1.0),
    "city_mid": (0.37, 0.47, 0.58, 1.0),
}

# Tiny 5x7 uppercase bitmap font for readable signs/screens without external deps
_FONT_5X7: dict[str, list[str]] = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01110"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    "J": ["00111", "00010", "00010", "00010", "10010", "10010", "01100"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    "0": ["01110", "10011", "10101", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["01110", "10000", "11110", "10001", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00001", "01110"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    "!": ["00100", "00100", "00100", "00100", "00100", "00000", "00100"],
}


def _srgb_to_linear(c: float) -> float:
    if c <= 0.04045:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4


def _rgba_lin(rgba: tuple[float, ...]) -> tuple[float, float, float, float]:
    return (_srgb_to_linear(rgba[0]), _srgb_to_linear(rgba[1]), _srgb_to_linear(rgba[2]), rgba[3])


def _require_bpy():
    import bpy
    import bmesh
    from mathutils import Euler, Matrix, Vector
    return bpy, bmesh, Euler, Matrix, Vector


# ---------------------------------------------------------------------------
# Procedural readable PNG texture helpers (using Blender Image pixel buffer)
# ---------------------------------------------------------------------------
class _PixelCanvas:
    def __init__(self, width: int, height: int, bg: tuple[float, float, float, float]):
        self.w = width
        self.h = height
        self.buf = list(bg) * (width * height)

    def rect(self, x0: int, y0: int, x1: int, y1: int, col: tuple[float, float, float, float]):
        x0 = max(0, min(self.w, x0))
        x1 = max(0, min(self.w, x1))
        y0 = max(0, min(self.h, y0))
        y1 = max(0, min(self.h, y1))
        r, g, b, a = col
        for y in range(y0, y1):
            row_off = y * self.w * 4
            for x in range(x0, x1):
                i = row_off + x * 4
                self.buf[i] = r
                self.buf[i + 1] = g
                self.buf[i + 2] = b
                self.buf[i + 3] = a

    def draw_text(self, text: str, x: int, y_top: int, scale: int, col: tuple[float, float, float, float]):
        cx = x
        for ch in text.upper():
            glyph = _FONT_5X7.get(ch, _FONT_5X7[" "])
            for row_i, row_str in enumerate(glyph):
                for col_i, bit in enumerate(row_str):
                    if bit == "1":
                        py = self.h - 1 - (y_top + row_i * scale)
                        self.rect(cx + col_i * scale, py - scale + 1, cx + (col_i + 1) * scale, py + 1, col)
            cx += 6 * scale

    def to_blender_image(self, name: str, save_path: Path):
        bpy, _, _, _, _ = _require_bpy()
        img = bpy.data.images.new(name=name, width=self.w, height=self.h, alpha=True)
        img.pixels.foreach_set(self.buf)
        save_path.parent.mkdir(parents=True, exist_ok=True)
        img.filepath_raw = str(save_path.resolve())
        img.file_format = "PNG"
        img.save()
        img.pack()
        return img


def _ensure_procedural_textures() -> dict[str, Path]:
    """Generate readable infographic, calendar, poster, and monitor UI textures."""
    bpy, _, _, _, _ = _require_bpy()
    props_dir = PROJECT_ROOT / "assets" / "props"
    props_dir.mkdir(parents=True, exist_ok=True)
    paths = {
        "screen": props_dir / "screen_dispersion.png",
        "calendar": props_dir / "wall_calendar.png",
        "poster": props_dir / "poster_studio.png",
        "monitor": props_dir / "monitor_ui.png",
    }

    # 1. Wall infographic screen: Prism + Light Dispersion (Episode 1 hook!)
    c = _PixelCanvas(384, 216, (0.09, 0.12, 0.18, 1.0))
    # Header bar
    c.rect(0, 178, 384, 216, (0.14, 0.20, 0.30, 1.0))
    c.draw_text("DISPERSI CAHAYA", 34, 11, 3, (1.0, 0.94, 0.72, 1.0))
    # Incoming white beam (left)
    c.rect(18, 92, 152, 102, (0.98, 0.98, 1.0, 1.0))
    # Prism triangle (center)
    for row in range(88):
        half = int((88 - row) * 0.55)
        c.rect(184 - half, 48 + row, 184 + half, 49 + row, (0.55, 0.85, 0.98, 1.0))
    for row in range(74):
        half = int((74 - row) * 0.52)
        c.rect(184 - half, 54 + row, 184 + half, 55 + row, (0.16, 0.28, 0.42, 1.0))
    # Rainbow spectrum fan (right)
    rainbow = [
        (0.96, 0.26, 0.24, 1.0),
        (0.98, 0.56, 0.18, 1.0),
        (0.98, 0.86, 0.22, 1.0),
        (0.28, 0.84, 0.42, 1.0),
        (0.24, 0.64, 0.96, 1.0),
        (0.58, 0.34, 0.92, 1.0),
    ]
    for idx, rcol in enumerate(rainbow):
        y_start = 114 - idx * 9
        y_end = 148 - idx * 19
        for step in range(150):
            t = step / 149.0
            yy = int(y_start + (y_end - y_start) * t)
            c.rect(210 + step, yy - 3, 212 + step, yy + 3, rcol)
    c.draw_text("SPEKTRUM", 242, 184, 2, (0.85, 0.92, 1.0, 1.0))
    c.to_blender_image("Tex_WallScreen", paths["screen"])

    # 2. Wall Calendar ("DESEMBER")
    c = _PixelCanvas(224, 280, (0.96, 0.95, 0.92, 1.0))
    c.rect(0, 214, 224, 280, (0.82, 0.28, 0.26, 1.0))
    c.draw_text("DESEMBER", 28, 22, 3, (1.0, 0.98, 0.96, 1.0))
    # Grid lines & date boxes
    for gy in range(5):
        for gx in range(7):
            bx = 16 + gx * 28
            by = 22 + gy * 34
            is_mark = (gx == 4 and gy == 2)
            col = (0.98, 0.78, 0.28, 1.0) if is_mark else (0.86, 0.85, 0.82, 1.0)
            c.rect(bx, by, bx + 22, by + 26, col)
            if is_mark:
                c.rect(bx + 4, by + 4, bx + 18, by + 22, (0.88, 0.28, 0.24, 1.0))
    c.to_blender_image("Tex_Calendar", paths["calendar"])

    # 3. Framed Poster ("STUDIO 01")
    c = _PixelCanvas(200, 260, (0.16, 0.24, 0.34, 1.0))
    c.rect(14, 14, 186, 246, (0.94, 0.88, 0.76, 1.0))
    c.rect(28, 100, 172, 226, (0.86, 0.44, 0.28, 1.0))
    c.rect(54, 128, 146, 198, (0.98, 0.82, 0.34, 1.0))
    c.draw_text("IDE BESAR", 36, 194, 2, (0.15, 0.18, 0.24, 1.0))
    c.draw_text("STUDIO 01", 36, 222, 2, (0.28, 0.34, 0.42, 1.0))
    c.to_blender_image("Tex_Poster", paths["poster"])

    # 4. Desktop Monitor UI
    c = _PixelCanvas(256, 144, (0.10, 0.13, 0.18, 1.0))
    c.rect(0, 124, 256, 144, (0.16, 0.21, 0.28, 1.0))
    c.rect(12, 14, 72, 114, (0.15, 0.20, 0.26, 1.0))
    c.rect(84, 52, 242, 114, (0.14, 0.30, 0.42, 1.0))
    c.rect(84, 14, 242, 42, (0.18, 0.24, 0.32, 1.0))
    # Colorful bar chart inside monitor
    bars = [28, 44, 36, 52, 40, 48]
    for i, bh in enumerate(bars):
        c.rect(98 + i * 22, 58, 112 + i * 22, 58 + bh, (0.34, 0.82, 0.96, 1.0))
    c.to_blender_image("Tex_MonitorUI", paths["monitor"])

    return paths


# ---------------------------------------------------------------------------
# Material & geometry builders
# ---------------------------------------------------------------------------
def _make_lit_mat(name: str, rgba: tuple[float, ...], roughness: float = 0.65, metallic: float = 0.0):
    bpy, _, _, _, _ = _require_bpy()
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = _rgba_lin(rgba)
        bsdf.inputs["Roughness"].default_value = roughness
        bsdf.inputs["Metallic"].default_value = metallic
    return mat


def _make_emissive_mat(name: str, rgba: tuple[float, ...], strength: float = 2.0):
    bpy, _, _, _, _ = _require_bpy()
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = _rgba_lin(rgba)
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def _make_image_mat(name: str, img_path: Path, emissive_strength: float = 0.0, roughness: float = 0.7):
    bpy, _, _, _, _ = _require_bpy()
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(str(img_path.resolve()), check_existing=True)
    tex.image = img
    if emissive_strength > 0.0:
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Strength"].default_value = emissive_strength
        nt.links.new(tex.outputs["Color"], em.inputs["Color"])
        nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    else:
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Roughness"].default_value = roughness
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _add_box(name: str, loc, size, mat, col, rot_deg=(0, 0, 0), bevel: float = 0.0):
    bpy, bmesh, Euler, Matrix, Vector = _require_bpy()
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = size
    bmesh.ops.transform(bm, matrix=Matrix.Diagonal((sx, sy, sz, 1.0)), verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=bm.edges, offset=bevel, segments=2, affect="EDGES")
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    obj.data.materials.append(mat)
    return obj


def _add_cyl(name: str, loc, radius: float, depth: float, mat, col, rot_deg=(0, 0, 0), segs: int = 20):
    bpy, bmesh, Euler, _, Vector = _require_bpy()
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=radius, radius2=radius, depth=depth)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    obj.data.materials.append(mat)
    return obj


def _add_textured_plane(name: str, loc, width: float, height: float, mat, col, rot_deg=(90, 0, 0)):
    """Create a UV-mapped vertical plane facing -Y by default."""
    bpy, bmesh, Euler, _, Vector = _require_bpy()
    bm = bmesh.new()
    hw, hh = width * 0.5, height * 0.5
    v0 = bm.verts.new((-hw, -hh, 0.0))
    v1 = bm.verts.new((hw, -hh, 0.0))
    v2 = bm.verts.new((hw, hh, 0.0))
    v3 = bm.verts.new((-hw, hh, 0.0))
    face = bm.faces.new([v0, v1, v2, v3])
    uv_layer = bm.loops.layers.uv.new("UVMap")
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for loop, uv in zip(face.loops, uvs):
        loop[uv_layer].uv = uv
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    obj.data.materials.append(mat)
    return obj


def _add_potted_plant(prefix: str, loc, scale: float, mats: dict, col):
    bpy, bmesh, Euler, Matrix, Vector = _require_bpy()
    x, y, z = loc
    pot_h = 0.28 * scale
    pot_r = 0.14 * scale
    _add_cyl(f"{prefix}_Pot", (x, y, z + pot_h * 0.5), pot_r, pot_h, mats["terracotta"], col)
    _add_cyl(f"{prefix}_Soil", (x, y, z + pot_h * 0.92), pot_r * 0.88, 0.03 * scale, mats["walnut"], col)
    # Cluster of stylized broad leaves
    leaf_angles = [0, 52, 108, 165, 222, 285, 330]
    for i, ang in enumerate(leaf_angles):
        rad = math.radians(ang)
        h_off = (0.14 + (i % 3) * 0.09) * scale
        dist = (0.09 + (i % 2) * 0.05) * scale
        lx = x + math.cos(rad) * dist
        ly = y + math.sin(rad) * dist
        lz = z + pot_h + h_off
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=1.0)
        bmesh.ops.transform(
            bm,
            matrix=Matrix.Diagonal((0.08 * scale, 0.14 * scale, 0.025 * scale, 1.0)),
            verts=bm.verts,
        )
        mesh = bpy.data.meshes.new(f"{prefix}_Leaf_{i}")
        bm.to_mesh(mesh)
        bm.free()
        for p in mesh.polygons:
            p.use_smooth = True
        lobj = bpy.data.objects.new(f"{prefix}_Leaf_{i}", mesh)
        col.objects.link(lobj)
        lobj.location = Vector((lx, ly, lz))
        lobj.rotation_euler = Euler((math.radians(28 + (i % 3) * 8), 0.0, rad + math.pi * 0.5), "XYZ")
        lobj.data.materials.append(mats["leaf"] if i % 2 == 0 else mats["leaf_dark"])


def _add_office_chair(prefix: str, loc, rot_z_deg: float, mats: dict, col):
    x, y, z = loc
    # Pedestal & base
    _add_cyl(f"{prefix}_Stem", (x, y, z + 0.24), 0.03, 0.42, mats["metal"], col)
    _add_cyl(f"{prefix}_Base", (x, y, z + 0.04), 0.24, 0.05, mats["metal"], col)
    # Seat & backrest
    _add_box(f"{prefix}_Seat", (x, y, z + 0.47), (0.46, 0.44, 0.07), mats["chair"], col, rot_deg=(0, 0, rot_z_deg), bevel=0.02)
    rad = math.radians(rot_z_deg)
    bx = x - math.sin(rad) * (-0.21)
    by = y + math.cos(rad) * (-0.21)
    _add_box(f"{prefix}_Back", (bx, by, z + 0.78), (0.44, 0.07, 0.50), mats["chair"], col, rot_deg=(-8, 0, rot_z_deg), bevel=0.02)


def _setup_lighting_and_compositor(scene, col):
    bpy, _, Euler, _, Vector = _require_bpy()

    # World: cool-blue sky fill for rich warm/cool contrast
    world = bpy.data.worlds.new("OfficeWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = _rgba_lin((0.54, 0.71, 0.91, 1.0))
        bg.inputs[1].default_value = 0.55

    # 1. Warm afternoon Sun Key streaming through left windows (-X -> +X, slight +Y)
    sun_d = bpy.data.lights.new("WarmWindowSun", type="SUN")
    sun_d.energy = 6.2
    sun_d.color = _rgba_lin((1.0, 0.87, 0.66, 1.0))[:3]
    sun_d.angle = math.radians(5.5)  # soft shadow edges
    sun_o = bpy.data.objects.new("WarmWindowSun", sun_d)
    col.objects.link(sun_o)
    sun_o.location = (-4.0, -1.0, 3.0)
    sun_o.rotation_euler = Euler((math.radians(50), math.radians(-22), math.radians(-58)), "XYZ")

    # 2. Warm Window Area Bounce (soft broad key inside window plane)
    win_d = bpy.data.lights.new("WindowBounce", type="AREA")
    win_d.energy = 175.0
    win_d.color = _rgba_lin((1.0, 0.90, 0.74, 1.0))[:3]
    win_d.shape = "RECTANGLE"
    win_d.size = 2.8
    win_d.size_y = 2.0
    win_o = bpy.data.objects.new("WindowBounce", win_d)
    col.objects.link(win_o)
    win_o.location = (-2.9, 0.4, 1.7)
    win_o.rotation_euler = Euler((0.0, math.radians(-90), math.radians(-10)), "XYZ")

    # 3. Cool Fill Area Light from right side (+X) for warm/cool contrast
    fill_d = bpy.data.lights.new("CoolFill", type="AREA")
    fill_d.energy = 65.0
    fill_d.color = _rgba_lin((0.55, 0.76, 1.0, 1.0))[:3]
    fill_d.shape = "RECTANGLE"
    fill_d.size = 3.2
    fill_d.size_y = 2.2
    fill_o = bpy.data.objects.new("CoolFill", fill_d)
    col.objects.link(fill_o)
    fill_o.location = (2.8, -0.8, 1.9)
    fill_o.rotation_euler = Euler((math.radians(15), math.radians(78), math.radians(12)), "XYZ")

    # 4. Soft Overhead Practical Fill (casts gentle grounding shadows directly under characters)
    top_d = bpy.data.lights.new("CeilingSoft", type="AREA")
    top_d.energy = 55.0
    top_d.color = _rgba_lin((1.0, 0.95, 0.86, 1.0))[:3]
    top_d.shape = "RECTANGLE"
    top_d.size = 2.2
    top_d.size_y = 1.6
    top_o = bpy.data.objects.new("CeilingSoft", top_d)
    col.objects.link(top_o)
    top_o.location = (0.0, 0.3, 2.85)
    top_o.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")

    # Eevee AO / Raytracing & soft shadows
    if hasattr(scene.eevee, "use_raytracing"):
        scene.eevee.use_raytracing = True
    if hasattr(scene.eevee, "use_shadows"):
        scene.eevee.use_shadows = True
    if hasattr(scene.eevee, "use_shadow_jitter_viewport"):
        scene.eevee.use_shadow_jitter_viewport = True

    # Color management: AgX gives gorgeous bloom/highlight roll-off on lit 3D world
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Punchy"
    except Exception:
        scene.view_settings.view_transform = "Standard"
        scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.35

    # Compositor: subtle Fog Glow bloom (compatible with Blender 4.x and 5.x)
    try:
        scene.use_nodes = True
        nt = getattr(scene, "node_tree", None) or getattr(scene, "compositing_node_group", None)
        if nt is not None:
            nt.nodes.clear()
            rl = nt.nodes.new("CompositorNodeRLayers")
            glare = nt.nodes.new("CompositorNodeGlare")
            glare.glare_type = "FOG_GLOW"
            glare.quality = "MEDIUM"
            if hasattr(glare, "threshold"):
                glare.threshold = 1.15
            if hasattr(glare, "mix"):
                glare.mix = -0.65
            if hasattr(glare, "size"):
                glare.size = 7
            comp = nt.nodes.new("CompositorNodeComposite")
            nt.links.new(rl.outputs["Image"], glare.inputs["Image"])
            nt.links.new(glare.outputs["Image"], comp.inputs["Image"])
    except Exception:
        pass


def set_wall_screen_image(wall_screen_obj, img_path: str | Path) -> None:
    """Swap the infographic texture displayed on the office wall screen."""
    p = Path(img_path)
    if not p.is_absolute():
        p = PROJECT_ROOT / p
    mat = _make_image_mat("Office_WallScreenMat_Swapped", p, emissive_strength=1.25)
    wall_screen_obj.data.materials.clear()
    wall_screen_obj.data.materials.append(mat)


def load_set(name: str = "office") -> dict:
    """Build the requested 3D set into the current Blender scene.

    Returns a dict with: name, collection, positions, wall_screen, prop_count.
    """
    if name == "market":
        return _load_market_set()
    if name == "house_hall":
        return _load_house_hall_set()
    if name == "bathroom":
        return _load_bathroom_set()
    if name == "science_vessel":
        return _load_science_vessel_set()
    if name == "rain_road":
        return _load_rain_road_set()
    if name == "house_yard":
        return _load_house_yard_set()
    if name == "minimarket_dim":
        return _load_minimarket_set(bright=False)
    if name == "minimarket_bright":
        return _load_minimarket_set(bright=True)
    if name == "minimarket_cctv":
        return _load_minimarket_cctv_set()
    if name == "waralaba_street":
        return _load_waralaba_street_set()
    if name == "kampung_gang":
        return _load_kampung_gang_set(mode="sunset")
    if name == "kampung_gang_drop":
        return _load_kampung_gang_set(mode="drop")
    if name == "kampung_gang_splash":
        return _load_kampung_gang_set(mode="splash")
    if name == "kampung_gang_freeze":
        return _load_kampung_gang_set(mode="freeze")
    if name == "warung_kopi":
        return _load_warung_kopi_set(mode="magrib")
    if name == "warung_kopi_door_open":
        return _load_warung_kopi_set(mode="door_open")
    if name == "warung_kopi_dark":
        return _load_warung_kopi_set(mode="dark")
    if name == "warung_kopi_reveal":
        return _load_warung_kopi_set(mode="reveal")
    if name != "office":
        raise ValueError(
            f"Unknown set '{name}'. Available sets: "
            "['office', 'market', 'house_hall', 'bathroom', 'science_vessel', 'rain_road', 'house_yard', 'minimarket_dim', 'minimarket_bright', 'minimarket_cctv', 'waralaba_street', 'kampung_gang', 'kampung_gang_drop', 'kampung_gang_splash', 'kampung_gang_freeze', 'warung_kopi', 'warung_kopi_door_open', 'warung_kopi_dark', 'warung_kopi_reveal']"
        )

    bpy, _, _, _, _ = _require_bpy()
    scene = bpy.context.scene
    col = bpy.data.collections.new("Set_Office")
    scene.collection.children.link(col)

    tex_paths = _ensure_procedural_textures()

    # Unified materials from PALETTE
    mats = {
        "wall_cream": _make_lit_mat("Mat_WallCream", PALETTE["wall_cream"], roughness=0.88),
        "wall_sage": _make_lit_mat("Mat_WallSage", PALETTE["wall_sage"], roughness=0.86),
        "oak": _make_lit_mat("Mat_Oak", PALETTE["oak_wood"], roughness=0.45),
        "walnut": _make_lit_mat("Mat_Walnut", PALETTE["walnut_wood"], roughness=0.55),
        "metal": _make_lit_mat("Mat_Metal", PALETTE["charcoal_metal"], roughness=0.38, metallic=0.35),
        "rug": _make_lit_mat("Mat_Rug", PALETTE["rug_teal"], roughness=0.95),
        "leaf": _make_lit_mat("Mat_Leaf", PALETTE["leaf_green"], roughness=0.56),
        "leaf_dark": _make_lit_mat("Mat_LeafDark", PALETTE["leaf_dark"], roughness=0.58),
        "terracotta": _make_lit_mat("Mat_Terracotta", PALETTE["terracotta"], roughness=0.44),
        "paper": _make_lit_mat("Mat_Paper", PALETTE["paper"], roughness=0.82),
        "cork": _make_lit_mat("Mat_Cork", PALETTE["cork"], roughness=0.90),
        "chair": _make_lit_mat("Mat_Chair", PALETTE["chair_fabric"], roughness=0.85),
        "sticky_y": _make_lit_mat("Mat_StickyY", PALETTE["sticky_yellow"], roughness=0.82),
        "sticky_p": _make_lit_mat("Mat_StickyP", PALETTE["sticky_pink"], roughness=0.82),
        "sticky_c": _make_lit_mat("Mat_StickyC", PALETTE["sticky_cyan"], roughness=0.82),
        "sticky_m": _make_lit_mat("Mat_StickyM", PALETTE["sticky_mint"], roughness=0.82),
        "book_r": _make_lit_mat("Mat_BookR", PALETTE["book_red"], roughness=0.72),
        "book_b": _make_lit_mat("Mat_BookB", PALETTE["book_blue"], roughness=0.72),
        "book_o": _make_lit_mat("Mat_BookO", PALETTE["book_ochre"], roughness=0.72),
        "book_t": _make_lit_mat("Mat_BookT", PALETTE["book_teal"], roughness=0.72),
        "city_far": _make_lit_mat("Mat_CityFar", PALETTE["city_far"], roughness=0.92),
        "city_mid": _make_lit_mat("Mat_CityMid", PALETTE["city_mid"], roughness=0.90),
        "lamp_glow": _make_emissive_mat("Mat_LampGlow", (1.0, 0.90, 0.70, 1.0), strength=3.4),
        "sky_glow": _make_emissive_mat("Mat_SkyGlow", (0.76, 0.88, 1.0, 1.0), strength=1.5),
        "screen_tex": _make_image_mat("Mat_WallScreen", tex_paths["screen"], emissive_strength=1.25),
        "calendar_tex": _make_image_mat("Mat_Calendar", tex_paths["calendar"], emissive_strength=0.0, roughness=0.75),
        "poster_tex": _make_image_mat("Mat_Poster", tex_paths["poster"], emissive_strength=0.0, roughness=0.72),
        "monitor_tex": _make_image_mat("Mat_MonitorUI", tex_paths["monitor"], emissive_strength=1.35),
    }

    prop_count = 0

    # --- 1-5: Architecture (Floor, Rug, Walls, Baseboards, Ceiling) ---
    _add_box("Floor", (0.0, 0.0, -0.05), (8.0, 7.6, 0.10), mats["oak"], col)
    _add_box("Rug", (0.2, 0.35, 0.002), (3.8, 2.8, 0.004), mats["rug"], col)
    _add_box("BackWall", (0.0, 2.65, 1.65), (7.6, 0.15, 3.3), mats["wall_cream"], col)
    _add_box("RightWall", (3.35, 0.0, 1.65), (0.15, 7.2, 3.3), mats["wall_sage"], col)
    _add_box("Ceiling", (0.0, 0.0, 3.25), (8.0, 7.6, 0.12), mats["wall_cream"], col)
    _add_box("Baseboard_Back", (0.0, 2.56, 0.06), (7.4, 0.04, 0.12), mats["walnut"], col)
    _add_box("Baseboard_Right", (3.26, 0.0, 0.06), (0.04, 7.0, 0.12), mats["walnut"], col)
    prop_count += 5

    # --- 6-7: Left Window Wall + City Skyline Backdrop ---
    _add_box("LeftWall_Lower", (-3.25, 0.0, 0.28), (0.18, 7.2, 0.56), mats["wall_cream"], col)
    _add_box("LeftWall_Upper", (-3.25, 0.0, 3.05), (0.18, 7.2, 0.42), mats["wall_cream"], col)
    for wy in (-2.2, -0.8, 0.6, 2.0):
        _add_box(f"WindowMullion_{wy}", (-3.22, wy, 1.70), (0.09, 0.08, 2.4), mats["metal"], col)
    _add_box("WindowCrossbar", (-3.22, 0.0, 1.85), (0.08, 6.4, 0.07), mats["metal"], col)
    # City skyline outside (-X)
    _add_box("SkyBackdrop", (-15.0, 0.5, 2.5), (0.2, 24.0, 12.0), mats["sky_glow"], col)
    city_specs = [
        (-7.5, -2.5, 2.2, 1.4, 4.4, "city_mid"),
        (-8.2, -0.6, 2.8, 1.6, 5.6, "city_far"),
        (-7.2, 1.2, 1.9, 1.3, 3.8, "city_mid"),
        (-9.0, 2.8, 3.1, 1.8, 6.2, "city_far"),
        (-10.5, -1.5, 3.4, 2.0, 6.8, "city_far"),
        (-10.2, 0.8, 2.6, 1.6, 5.2, "city_far"),
    ]
    for i, (cx, cy, cz, cw, ch, mkey) in enumerate(city_specs):
        _add_box(f"CityBldg_{i}", (cx, cy, cz), (1.2, cw, ch), mats[mkey], col)
    prop_count += 2

    # --- 8: Ceiling Suspended Pendant Lights ---
    for i, px in enumerate((-1.1, 1.1)):
        _add_box(f"PendantBar_{i}", (px, 0.5, 2.86), (0.12, 1.65, 0.06), mats["metal"], col)
        _add_box(f"PendantGlow_{i}", (px, 0.5, 2.82), (0.08, 1.58, 0.03), mats["lamp_glow"], col)
    prop_count += 1

    # --- 9-10: Wall Infographic Screen (swappable plane) ---
    _add_box("WallScreen_Frame", (0.95, 2.55, 1.72), (1.76, 0.06, 1.04), mats["metal"], col, bevel=0.01)
    wall_screen = _add_textured_plane("WallScreen_Display", (0.95, 2.51, 1.72), 1.64, 0.92, mats["screen_tex"], col)
    prop_count += 1

    # --- 11: Wall Calendar ("DESEMBER") ---
    _add_box("Calendar_Back", (-2.25, 2.56, 1.76), (0.58, 0.02, 0.72), mats["paper"], col)
    _add_textured_plane("Calendar_Face", (-2.25, 2.54, 1.76), 0.56, 0.70, mats["calendar_tex"], col)
    prop_count += 1

    # --- 12: Corkboard + 12 Colorful Sticky Notes ---
    _add_box("Corkboard_Frame", (-1.05, 2.56, 1.80), (1.18, 0.04, 0.82), mats["walnut"], col, bevel=0.008)
    _add_box("Corkboard_Pad", (-1.05, 2.54, 1.80), (1.10, 0.02, 0.74), mats["cork"], col)
    sticky_mats = [mats["sticky_y"], mats["sticky_p"], mats["sticky_c"], mats["sticky_m"]]
    for idx in range(12):
        sx = -1.48 + (idx % 4) * 0.28 + ((idx * 17) % 5 - 2) * 0.015
        sz = 2.02 - (idx // 4) * 0.22 + ((idx * 13) % 5 - 2) * 0.012
        rot_y = ((idx * 23) % 15) - 7
        _add_box(f"StickyNote_{idx}", (sx, 2.52, sz), (0.14, 0.008, 0.14), sticky_mats[idx % 4], col, rot_deg=(0, rot_y, 0))
    prop_count += 2

    # --- 13-14: Framed Poster & Wall Clock ---
    _add_box("Poster_Frame", (2.38, 2.56, 1.75), (0.64, 0.03, 0.82), mats["walnut"], col, bevel=0.006)
    _add_textured_plane("Poster_Art", (2.38, 2.54, 1.75), 0.58, 0.76, mats["poster_tex"], col)
    _add_cyl("WallClock_Body", (2.38, 2.55, 2.48), 0.17, 0.04, mats["metal"], col, rot_deg=(90, 0, 0))
    _add_cyl("WallClock_Face", (2.38, 2.525, 2.48), 0.15, 0.01, mats["paper"], col, rot_deg=(90, 0, 0))
    _add_box("WallClock_Hand1", (2.38, 2.515, 2.52), (0.015, 0.01, 0.10), mats["metal"], col)
    _add_box("WallClock_Hand2", (2.43, 2.515, 2.48), (0.09, 0.01, 0.015), mats["metal"], col)
    prop_count += 2

    # --- 15-16: Back Bookshelf / Credenza + Stacks of Books & Binders ---
    _add_box("Credenza_Body", (-1.15, 2.24, 0.44), (2.20, 0.48, 0.88), mats["walnut"], col, bevel=0.01)
    _add_box("Credenza_Top", (-1.15, 2.24, 0.90), (2.26, 0.52, 0.05), mats["oak"], col, bevel=0.008)
    book_mats = [mats["book_r"], mats["book_b"], mats["book_o"], mats["book_t"]]
    for i in range(9):
        bx = -2.02 + i * 0.075
        bh = 0.24 + (i % 3) * 0.04
        _add_box(f"CredenzaBook_{i}", (bx, 2.24, 0.925 + bh * 0.5), (0.055, 0.22, bh), book_mats[i % 4], col, bevel=0.003)
    # Small storage boxes on credenza
    _add_box("StorageBox_1", (-0.60, 2.24, 1.04), (0.32, 0.28, 0.22), mats["paper"], col, bevel=0.006)
    _add_box("StorageBox_2", (-0.22, 2.24, 1.01), (0.28, 0.26, 0.16), mats["terracotta"], col, bevel=0.006)
    prop_count += 3

    # --- 17-22: Main Desk + Dual Monitors + Keyboard + Mouse + Lamp + Pen Cup + Mug + Notebook ---
    dx, dy = -1.15, 0.85
    desk_z = 0.76
    _add_box("MainDesk_Top", (dx, dy, desk_z), (1.55, 0.78, 0.05), mats["oak"], col, bevel=0.01)
    for lx in (dx - 0.70, dx + 0.70):
        for ly in (dy - 0.32, dy + 0.32):
            _add_box(f"MainDesk_Leg_{lx:.1f}_{ly:.1f}", (lx, ly, desk_z * 0.5), (0.05, 0.05, desk_z), mats["metal"], col)
    # Desk mat, keyboard, mouse
    _add_box("DeskMat", (dx, dy - 0.12, desk_z + 0.028), (0.78, 0.32, 0.006), mats["metal"], col)
    _add_box("Keyboard", (dx - 0.06, dy - 0.10, desk_z + 0.042), (0.38, 0.14, 0.022), mats["paper"], col, bevel=0.004)
    _add_box("Mouse", (dx + 0.24, dy - 0.11, desk_z + 0.040), (0.065, 0.10, 0.028), mats["paper"], col, bevel=0.01)
    # Dual Monitors
    for mi, (mx, my, rotz) in enumerate(((dx - 0.24, dy + 0.18, 12), (dx + 0.28, dy + 0.16, -16))):
        _add_cyl(f"MonStand_{mi}", (mx, my, desk_z + 0.14), 0.022, 0.24, mats["metal"], col)
        _add_box(f"MonBase_{mi}", (mx, my, desk_z + 0.032), (0.18, 0.14, 0.015), mats["metal"], col)
        _add_box(f"MonBezel_{mi}", (mx, my - 0.02, desk_z + 0.34), (0.52, 0.035, 0.32), mats["metal"], col, rot_deg=(0, 0, rotz), bevel=0.006)
        _add_textured_plane(f"MonScreen_{mi}", (mx, my - 0.04, desk_z + 0.34), 0.48, 0.28, mats["monitor_tex"], col, rot_deg=(90, 0, rotz))
    # Articulated Desk Lamp
    _add_cyl("LampBase", (dx - 0.62, dy + 0.18, desk_z + 0.04), 0.08, 0.03, mats["metal"], col)
    _add_cyl("LampArm1", (dx - 0.62, dy + 0.18, desk_z + 0.24), 0.014, 0.38, mats["metal"], col, rot_deg=(0, 18, 0))
    _add_cyl("LampHead", (dx - 0.50, dy + 0.12, desk_z + 0.42), 0.075, 0.12, mats["terracotta"], col, rot_deg=(35, 22, 0))
    _add_cyl("LampBulb", (dx - 0.48, dy + 0.09, desk_z + 0.38), 0.045, 0.04, mats["lamp_glow"], col)
    # Coffee Mug, Pen Cup, Open Notebook
    _add_cyl("DeskMug", (dx + 0.54, dy - 0.14, desk_z + 0.085), 0.045, 0.11, mats["terracotta"], col)
    _add_cyl("PenCup", (dx + 0.60, dy + 0.08, desk_z + 0.09), 0.042, 0.12, mats["book_b"], col)
    for pi, pcol in enumerate((mats["book_r"], mats["book_o"], mats["sticky_c"])):
        _add_cyl(f"Pen_{pi}", (dx + 0.59 + pi * 0.012, dy + 0.08, desk_z + 0.15), 0.007, 0.16, pcol, col, rot_deg=(8 - pi * 6, 5, 0))
    _add_box("Notebook", (dx - 0.54, dy - 0.16, desk_z + 0.038), (0.24, 0.18, 0.022), mats["paper"], col, rot_deg=(0, 0, 14))
    # Filing Cabinet & Trash Bin under desk
    _add_box("FilingCabinet", (dx - 0.52, dy + 0.02, 0.32), (0.40, 0.52, 0.64), mats["metal"], col, bevel=0.008)
    _add_cyl("TrashBin", (dx + 0.58, dy + 0.05, 0.18), 0.13, 0.36, mats["metal"], col)
    prop_count += 10

    # --- 23-26: Side Desk + Laptop + Book Stack + Second Chair ---
    sx, sy = 1.85, 0.85
    _add_box("SideDesk_Top", (sx, sy, desk_z), (1.30, 0.72, 0.05), mats["oak"], col, bevel=0.01)
    for lx in (sx - 0.58, sx + 0.58):
        for ly in (sy - 0.28, sy + 0.28):
            _add_box(f"SideDesk_Leg_{lx:.1f}_{ly:.1f}", (lx, ly, desk_z * 0.5), (0.045, 0.045, desk_z), mats["metal"], col)
    # Open Laptop
    _add_box("Laptop_Base", (sx - 0.12, sy - 0.06, desk_z + 0.035), (0.34, 0.24, 0.018), mats["metal"], col, rot_deg=(0, 0, -18))
    _add_box("Laptop_Lid", (sx - 0.16, sy + 0.06, desk_z + 0.145), (0.34, 0.015, 0.22), mats["metal"], col, rot_deg=(-18, 0, -18))
    _add_textured_plane("Laptop_Screen", (sx - 0.155, sy + 0.048, desk_z + 0.145), 0.31, 0.19, mats["monitor_tex"], col, rot_deg=(72, 0, -18))
    # Stacked books on side desk
    for bi in range(3):
        _add_box(f"SideBook_{bi}", (sx + 0.38, sy + 0.08, desk_z + 0.045 + bi * 0.042), (0.24, 0.18, 0.038), book_mats[bi], col, rot_deg=(0, 0, bi * 7 - 5))
    # Chairs
    _add_office_chair("Chair_Main", (dx + 0.05, dy - 0.62, 0.0), 162.0, mats, col)
    _add_office_chair("Chair_Side", (sx - 0.10, sy - 0.58, 0.0), 198.0, mats, col)
    prop_count += 4

    # --- 27-29: Potted Plants (Tall Corner Plant + Desk Plant + Foreground Occluder Table) ---
    _add_potted_plant("FloorPlant_Corner", (-2.55, 2.05, 0.0), 1.65, mats, col)
    _add_potted_plant("FloorPlant_Right", (2.68, 1.95, 0.0), 1.35, mats, col)
    _add_potted_plant("DeskSucculent", (sx + 0.42, sy - 0.18, desk_z + 0.025), 0.55, mats, col)
    # Foreground creator counter (Y = -1.65) providing lush foreground bokeh props for close-ups
    _add_box("FG_Counter", (0.15, -1.72, 0.52), (2.40, 0.48, 0.045), mats["oak"], col, bevel=0.008)
    _add_potted_plant("FG_Plant", (-0.64, -1.52, 0.54), 0.95, mats, col)
    _add_cyl("FG_Mug", (0.55, -1.62, 0.61), 0.05, 0.12, mats["terracotta"], col)
    prop_count += 4

    # --- 30: Right Wall Hanging Shelf + Decor ---
    _add_box("RightShelf", (3.12, 0.55, 1.68), (0.24, 1.30, 0.04), mats["oak"], col, bevel=0.006)
    _add_box("ShelfDecor_1", (3.12, 0.25, 1.82), (0.14, 0.18, 0.22), mats["book_o"], col)
    _add_box("ShelfDecor_2", (3.12, 0.78, 1.80), (0.14, 0.16, 0.18), mats["book_t"], col)
    prop_count += 1

    # Lighting & compositor
    _setup_lighting_and_compositor(scene, col)

    return {
        "name": "office",
        "collection": col,
        "positions": OFFICE_POSITIONS,
        "wall_screen": wall_screen,
        "prop_count": prop_count,
    }


def _ensure_market_textures() -> dict[str, Path]:
    """Generate readable market signs: stall banner, price board, and scale dial."""
    props_dir = PROJECT_ROOT / "assets" / "props"
    props_dir.mkdir(parents=True, exist_ok=True)
    paths = {
        "banner": props_dir / "market_banner.png",
        "price_board": props_dir / "market_price_board.png",
        "scale_dial": props_dir / "market_scale_dial.png",
    }

    # 1. Stall Banner ("TOKO BUAH SEGAR")
    c = _PixelCanvas(420, 112, (0.76, 0.20, 0.18, 1.0))
    c.rect(8, 8, 412, 104, (0.96, 0.91, 0.78, 1.0))
    c.rect(14, 14, 406, 98, (0.18, 0.42, 0.26, 1.0))
    c.draw_text("TOKO BUAH SEGAR", 46, 36, 3, (1.0, 0.92, 0.45, 1.0))
    c.to_blender_image("Tex_MarketBanner", paths["banner"])

    # 2. Price Board ("HARGA BUAH" — shockingly high prices!)
    c = _PixelCanvas(320, 260, (0.13, 0.18, 0.15, 1.0))
    c.rect(0, 208, 320, 260, (0.86, 0.56, 0.16, 1.0))
    c.draw_text("HARGA BUAH", 44, 16, 3, (1.0, 0.98, 0.92, 1.0))
    c.draw_text("APEL  95RB", 24, 72, 3, (1.0, 0.86, 0.42, 1.0))
    c.draw_text("MANGGA 85RB", 24, 126, 3, (0.68, 0.95, 0.62, 1.0))
    c.draw_text("JERUK 70RB", 24, 180, 3, (1.0, 0.72, 0.36, 1.0))
    c.to_blender_image("Tex_MarketPriceBoard", paths["price_board"])

    # 3. Weighing Scale Dial
    c = _PixelCanvas(128, 128, (0.95, 0.94, 0.90, 1.0))
    c.rect(12, 12, 116, 116, (0.88, 0.86, 0.80, 1.0))
    c.rect(20, 20, 108, 108, (0.98, 0.97, 0.94, 1.0))
    c.rect(61, 62, 67, 102, (0.82, 0.22, 0.20, 1.0))
    c.rect(58, 58, 70, 70, (0.18, 0.20, 0.24, 1.0))
    c.to_blender_image("Tex_ScaleDial", paths["scale_dial"])

    return paths


def _add_sphere_fruit(name: str, loc, radii, mat, col):
    bpy, bmesh, _, Matrix, Vector = _require_bpy()
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=1.0)
    rx, ry, rz = radii
    bmesh.ops.transform(bm, matrix=Matrix.Diagonal((rx, ry, rz, 1.0)), verts=bm.verts)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    obj.location = Vector(loc)
    obj.data.materials.append(mat)
    return obj


def _add_fruit_crate(prefix: str, loc, rot_deg, crate_mat, fruit_mat, fruit_radii, count_grid, col):
    """Wooden crate filled with stylized 3D fruits."""
    x, y, z = loc
    cw, cd, ch = 0.46, 0.34, 0.14
    _add_box(f"{prefix}_Base", (x, y, z + 0.02), (cw, cd, 0.03), crate_mat, col, rot_deg=rot_deg)
    _add_box(f"{prefix}_WallF", (x, y - cd * 0.46, z + ch * 0.5), (cw, 0.025, ch), crate_mat, col, rot_deg=rot_deg)
    _add_box(f"{prefix}_WallB", (x, y + cd * 0.46, z + ch * 0.5), (cw, 0.025, ch), crate_mat, col, rot_deg=rot_deg)
    _add_box(f"{prefix}_WallL", (x - cw * 0.46, y, z + ch * 0.5), (0.025, cd, ch), crate_mat, col, rot_deg=rot_deg)
    _add_box(f"{prefix}_WallR", (x + cw * 0.46, y, z + ch * 0.5), (0.025, cd, ch), crate_mat, col, rot_deg=rot_deg)

    nx, ny = count_grid
    for ix in range(nx):
        for iy in range(ny):
            fx = x + (ix - (nx - 1) * 0.5) * (cw * 0.72 / max(nx - 1, 1))
            fy = y + (iy - (ny - 1) * 0.5) * (cd * 0.66 / max(ny - 1, 1))
            fz = z + 0.075 + ((ix + iy) % 2) * 0.028
            _add_sphere_fruit(f"{prefix}_Fruit_{ix}_{iy}", (fx, fy, fz), fruit_radii, fruit_mat, col)


def _setup_market_lighting(scene, col):
    bpy, _, Euler, _, _ = _require_bpy()

    # Bright morning sky fill
    world = bpy.data.worlds.new("MarketWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = _rgba_lin((0.58, 0.79, 0.98, 1.0))
        bg.inputs[1].default_value = 0.72

    # 1. Warm morning sun key from front-left
    sun_d = bpy.data.lights.new("MorningSun", type="SUN")
    sun_d.energy = 5.4
    sun_d.color = _rgba_lin((1.0, 0.91, 0.74, 1.0))[:3]
    sun_d.angle = math.radians(5.0)
    sun_o = bpy.data.objects.new("MorningSun", sun_d)
    col.objects.link(sun_o)
    sun_o.location = (-3.5, -2.5, 4.0)
    sun_o.rotation_euler = Euler((math.radians(46), math.radians(-18), math.radians(-42)), "XYZ")

    # 2. Cool sky fill from right (+X)
    fill_d = bpy.data.lights.new("MorningSkyFill", type="AREA")
    fill_d.energy = 70.0
    fill_d.color = _rgba_lin((0.62, 0.82, 1.0, 1.0))[:3]
    fill_d.shape = "RECTANGLE"
    fill_d.size = 4.0
    fill_d.size_y = 2.6
    fill_o = bpy.data.objects.new("MorningSkyFill", fill_d)
    col.objects.link(fill_o)
    fill_o.location = (3.0, -1.0, 2.2)
    fill_o.rotation_euler = Euler((math.radians(15), math.radians(74), math.radians(15)), "XYZ")

    # 3. Warm stall awning bounce (soft overhead fill under canopy)
    stall_d = bpy.data.lights.new("StallWarmBounce", type="AREA")
    stall_d.energy = 42.0
    stall_d.color = _rgba_lin((1.0, 0.90, 0.72, 1.0))[:3]
    stall_d.shape = "RECTANGLE"
    stall_d.size = 2.2
    stall_d.size_y = 1.2
    stall_o = bpy.data.objects.new("StallWarmBounce", stall_d)
    col.objects.link(stall_o)
    stall_o.location = (0.55, 0.25, 2.20)
    stall_o.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")

    if hasattr(scene.eevee, "use_raytracing"):
        scene.eevee.use_raytracing = True
    if hasattr(scene.eevee, "use_shadows"):
        scene.eevee.use_shadows = True

    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Punchy"
    except Exception:
        scene.view_settings.view_transform = "Standard"
        scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.20

    try:
        scene.use_nodes = True
        nt = getattr(scene, "node_tree", None) or getattr(scene, "compositing_node_group", None)
        if nt is not None:
            nt.nodes.clear()
            rl = nt.nodes.new("CompositorNodeRLayers")
            glare = nt.nodes.new("CompositorNodeGlare")
            glare.glare_type = "FOG_GLOW"
            glare.quality = "MEDIUM"
            if hasattr(glare, "threshold"):
                glare.threshold = 1.20
            if hasattr(glare, "mix"):
                glare.mix = -0.68
            if hasattr(glare, "size"):
                glare.size = 7
            comp = nt.nodes.new("CompositorNodeComposite")
            nt.links.new(rl.outputs["Image"], glare.inputs["Image"])
            nt.links.new(glare.outputs["Image"], comp.inputs["Image"])
    except Exception:
        pass


def _load_market_set() -> dict:
    """Build a vibrant Indonesian morning fruit market ('pasar') set with 30+ props."""
    bpy, _, _, _, _ = _require_bpy()
    scene = bpy.context.scene
    col = bpy.data.collections.new("Set_Market")
    scene.collection.children.link(col)

    tex_paths = _ensure_market_textures()

    mats = {
        "paving": _make_lit_mat("Mat_MktPaving", (0.64, 0.61, 0.56, 1.0), roughness=0.88),
        "curb": _make_lit_mat("Mat_MktCurb", (0.48, 0.46, 0.43, 1.0), roughness=0.85),
        "wood_warm": _make_lit_mat("Mat_MktWood", PALETTE["oak_wood"], roughness=0.52),
        "wood_dark": _make_lit_mat("Mat_MktDarkWood", PALETTE["walnut_wood"], roughness=0.60),
        "walnut": _make_lit_mat("Mat_MktWalnut", PALETTE["walnut_wood"], roughness=0.60),
        "metal": _make_lit_mat("Mat_MktMetal", PALETTE["charcoal_metal"], roughness=0.40, metallic=0.30),
        "awning_red": _make_lit_mat("Mat_AwningRed", (0.82, 0.24, 0.22, 1.0), roughness=0.80),
        "awning_cream": _make_lit_mat("Mat_AwningCream", (0.96, 0.92, 0.82, 1.0), roughness=0.80),
        "awning_blue": _make_lit_mat("Mat_AwningBlue", (0.24, 0.48, 0.72, 1.0), roughness=0.82),
        "wall_pastel": _make_lit_mat("Mat_MktWallPastel", (0.90, 0.85, 0.74, 1.0), roughness=0.86),
        "wall_mint": _make_lit_mat("Mat_MktWallMint", (0.62, 0.78, 0.70, 1.0), roughness=0.86),
        "apple_red": _make_lit_mat("Mat_AppleRed", (0.86, 0.16, 0.16, 1.0), roughness=0.38),
        "orange": _make_lit_mat("Mat_Orange", (0.96, 0.48, 0.10, 1.0), roughness=0.45),
        "banana": _make_lit_mat("Mat_Banana", (0.96, 0.82, 0.18, 1.0), roughness=0.48),
        "mango": _make_lit_mat("Mat_Mango", (0.36, 0.68, 0.22, 1.0), roughness=0.42),
        "watermelon": _make_lit_mat("Mat_Watermelon", (0.16, 0.44, 0.20, 1.0), roughness=0.40),
        "leaf": _make_lit_mat("Mat_MktLeaf", PALETTE["leaf_green"], roughness=0.56),
        "leaf_dark": _make_lit_mat("Mat_MktLeafDark", PALETTE["leaf_dark"], roughness=0.58),
        "terracotta": _make_lit_mat("Mat_MktTerracotta", PALETTE["terracotta"], roughness=0.48),
        "paper": _make_lit_mat("Mat_MktPaper", PALETTE["paper"], roughness=0.80),
        "bulb_glow": _make_emissive_mat("Mat_MktBulbGlow", (1.0, 0.90, 0.65, 1.0), strength=3.6),
        "banner_tex": _make_image_mat("Mat_MktBanner", tex_paths["banner"], emissive_strength=0.15, roughness=0.65),
        "price_tex": _make_image_mat("Mat_MktPrice", tex_paths["price_board"], emissive_strength=0.20, roughness=0.65),
        "dial_tex": _make_image_mat("Mat_MktDial", tex_paths["scale_dial"], emissive_strength=0.0, roughness=0.5),
    }

    prop_count = 0

    # --- 1-4: Market Ground, Sidewalk Curb, Background Market Alley Buildings ---
    _add_box("Mkt_Ground", (0.0, 0.0, -0.05), (14.0, 14.0, 0.10), mats["paving"], col)
    _add_box("Mkt_Curb", (0.0, 1.45, 0.04), (10.0, 2.2, 0.08), mats["curb"], col)
    # Background shophouses across market lane (Y = 4.2..5.5)
    _add_box("Bg_Shop1", (-2.2, 4.4, 1.8), (2.8, 1.4, 3.6), mats["wall_pastel"], col)
    _add_box("Bg_Shop2", (1.0, 4.6, 2.0), (3.2, 1.4, 4.0), mats["wall_mint"], col)
    _add_box("Bg_Shop3", (3.8, 4.2, 1.7), (2.4, 1.4, 3.4), mats["wall_pastel"], col)
    # Neighboring stall awning in background
    _add_box("Bg_Awning1", (-2.1, 3.3, 2.15), (2.4, 1.1, 0.08), mats["awning_blue"], col, rot_deg=(18, 0, 0))
    _add_box("Bg_Awning2", (2.8, 3.2, 2.20), (2.2, 1.0, 0.08), mats["awning_red"], col, rot_deg=(18, 0, 0))
    prop_count += 6

    # --- 5-10: Main Fruit Stall Structure (Counter, Posts, Striped Awning, Hanging Bulbs) ---
    sx, sy = 0.58, 0.22
    # Main wooden counter (Pedagang stands behind at y=0.55, Ibu stands in front at y=-0.45)
    _add_box("Stall_CounterTop", (sx, sy, 0.78), (2.15, 0.62, 0.06), mats["wood_warm"], col, bevel=0.008)
    _add_box("Stall_FrontApron", (sx, sy - 0.26, 0.39), (2.06, 0.05, 0.74), mats["wood_dark"], col)
    _add_box("Stall_SideL", (sx - 1.02, sy, 0.39), (0.05, 0.56, 0.74), mats["wood_dark"], col)
    _add_box("Stall_SideR", (sx + 1.02, sy, 0.39), (0.05, 0.56, 0.74), mats["wood_dark"], col)
    # Stall canopy posts
    for px in (sx - 1.02, sx + 1.02):
        for py in (sy - 0.24, sy + 0.85):
            _add_box(f"Stall_Post_{px:.1f}_{py:.1f}", (px, py, 1.25), (0.06, 0.06, 2.50), mats["wood_dark"], col)
    # Striped canvas awning overhead (raised cleanly above banner)
    for si in range(9):
        ax = sx - 0.96 + si * 0.24
        amat = mats["awning_red"] if si % 2 == 0 else mats["awning_cream"]
        _add_box(f"Stall_AwningStripe_{si}", (ax, sy + 0.28, 2.52), (0.24, 1.35, 0.05), amat, col, rot_deg=(16, 0, 0))
    # Hanging warm market bulb lamps
    for bi, bx in enumerate((sx - 0.65, sx, sx + 0.65)):
        _add_cyl(f"BulbCord_{bi}", (bx, sy - 0.15, 2.24), 0.008, 0.24, mats["metal"], col)
        _add_sphere_fruit(f"Bulb_{bi}", (bx, sy - 0.15, 2.11), (0.042, 0.042, 0.055), mats["bulb_glow"], col)
    prop_count += 6

    # --- 11-12: Readable Banner & Price Board ("HARGA BUAH: APEL 95RB...") ---
    _add_box("Stall_BannerFrame", (sx, sy - 0.44, 2.18), (1.76, 0.04, 0.44), mats["wood_dark"], col, bevel=0.006)
    _add_textured_plane("Stall_BannerFace", (sx, sy - 0.465, 2.18), 1.68, 0.38, mats["banner_tex"], col)

    # Price board standing prominently on right side of stall counter (readable in wide & medium!)
    _add_box("PriceBoard_Frame", (sx + 0.78, sy - 0.02, 1.18), (0.56, 0.04, 0.46), mats["wood_dark"], col, rot_deg=(-8, 0, -14), bevel=0.006)
    _add_textured_plane("PriceBoard_Face", (sx + 0.775, sy - 0.045, 1.18), 0.50, 0.40, mats["price_tex"], col, rot_deg=(82, 0, -14))
    _add_cyl("PriceBoard_Stand", (sx + 0.78, sy + 0.04, 0.88), 0.02, 0.20, mats["wood_dark"], col)
    prop_count += 2

    # --- 13-18: Fruit Crates on Counter & Ground + Timbangan (Scale) ---
    _add_fruit_crate("Crate_Apples", (sx - 0.68, sy - 0.04, 0.81), (10, 0, 4), mats["wood_warm"], mats["apple_red"], (0.048, 0.048, 0.044), (4, 3), col)
    _add_fruit_crate("Crate_Oranges", (sx - 0.16, sy - 0.04, 0.81), (10, 0, -2), mats["wood_warm"], mats["orange"], (0.050, 0.050, 0.048), (4, 3), col)
    _add_fruit_crate("Crate_Mangoes", (sx + 0.34, sy - 0.04, 0.81), (10, 0, 3), mats["wood_warm"], mats["mango"], (0.056, 0.042, 0.042), (3, 3), col)

    # Lower crates on floor in front of stall
    _add_fruit_crate("FloorCrate_Bananas", (sx - 0.58, sy - 0.52, 0.0), (0, 0, 6), mats["wood_dark"], mats["banana"], (0.062, 0.024, 0.024), (3, 3), col)
    _add_fruit_crate("FloorCrate_Melons", (sx + 0.10, sy - 0.52, 0.0), (0, 0, -5), mats["wood_dark"], mats["watermelon"], (0.072, 0.068, 0.068), (2, 2), col)

    # Market Weighing Scale (Timbangan) on counter
    sc_x, sc_y, sc_z = sx + 0.56, sy + 0.12, 0.81
    _add_box("Scale_Base", (sc_x, sc_y, sc_z + 0.05), (0.20, 0.18, 0.10), mats["metal"], col, bevel=0.008)
    _add_cyl("Scale_Neck", (sc_x, sc_y, sc_z + 0.14), 0.025, 0.10, mats["metal"], col)
    _add_cyl("Scale_Pan", (sc_x, sc_y, sc_z + 0.21), 0.14, 0.025, mats["terracotta"], col)
    _add_cyl("Scale_DialBody", (sc_x, sc_y - 0.09, sc_z + 0.07), 0.065, 0.03, mats["metal"], col, rot_deg=(90, 0, 0))
    _add_textured_plane("Scale_DialFace", (sc_x, sc_y - 0.108, sc_z + 0.07), 0.11, 0.11, mats["dial_tex"], col)
    prop_count += 6

    # --- 19-24: Shopping Bags, Coin Box, Background Crates & Market Plants ---
    _add_box("CashBox", (sx - 0.90, sy + 0.16, 0.86), (0.22, 0.16, 0.10), mats["awning_blue"], col, bevel=0.005)
    _add_box("PaperBag_1", (sx + 0.88, sy + 0.16, 0.91), (0.14, 0.10, 0.22), mats["paper"], col, rot_deg=(0, 0, 12))
    _add_box("PaperBag_2", (sx + 0.95, sy + 0.08, 0.89), (0.12, 0.09, 0.18), mats["terracotta"], col, rot_deg=(0, 0, -18))
    _add_potted_plant("Mkt_PlantL", (-1.55, 1.35, 0.08), 1.45, mats, col)
    _add_potted_plant("Mkt_PlantR", (2.15, 1.25, 0.08), 1.25, mats, col)
    # Extra background market table on left
    _add_box("Bg_LeftTable", (-1.65, 2.25, 0.72), (1.35, 0.65, 0.06), mats["wood_warm"], col)
    _add_fruit_crate("Bg_LeftCrate", (-1.65, 2.20, 0.75), (0, 0, 8), mats["wood_dark"], mats["orange"], (0.048, 0.048, 0.046), (3, 2), col)
    prop_count += 7

    # --- 25-27: Side Market Crates (kept clear of close-up camera sightlines) ---
    _add_box("FG_MarketCrate", (-1.85, -1.10, 0.36), (0.72, 0.44, 0.72), mats["wood_dark"], col, bevel=0.008)
    _add_potted_plant("FG_MarketPlant", (-1.82, -1.02, 0.72), 0.78, mats, col)
    _add_fruit_crate("FG_BasketOranges", (0.72, -1.68, 0.48), (0, 0, -10), mats["wood_warm"], mats["orange"], (0.048, 0.048, 0.046), (3, 2), col)
    prop_count += 3

    _setup_market_lighting(scene, col)

    return {
        "name": "market",
        "collection": col,
        "positions": MARKET_POSITIONS,
        "wall_screen": None,
        "prop_count": prop_count,
    }


def _ensure_house_infographics() -> dict[str, Path]:
    """Generate 4 swappable science/story infographic screens + bathroom plaque for house_hall."""
    props_dir = PROJECT_ROOT / "assets" / "props"
    props_dir.mkdir(parents=True, exist_ok=True)
    paths = {
        "jari": props_dir / "screen_jari_keriput.png",
        "pembuluh": props_dir / "screen_pembuluh_darah.png",
        "ban": props_dir / "screen_alur_ban.png",
        "kunci": props_dir / "screen_kunci_motor.png",
        "door_sign": props_dir / "house_bathroom_sign.png",
    }

    # 1. JARI KERIPUT?
    c = _PixelCanvas(384, 216, (0.10, 0.15, 0.24, 1.0))
    c.rect(0, 174, 384, 216, (0.16, 0.28, 0.42, 1.0))
    c.draw_text("JARI KERIPUT?", 56, 12, 3, (1.0, 0.90, 0.40, 1.0))
    # Stylized finger shape with wrinkle lines & water droplets
    c.rect(146, 56, 238, 152, (0.95, 0.78, 0.64, 1.0))
    for wy in (74, 92, 110, 128):
        c.rect(158, wy, 226, wy + 5, (0.72, 0.50, 0.38, 1.0))
    for dx, dy in ((78, 115), (96, 80), (288, 122), (306, 84)):
        c.rect(dx, dy, dx + 14, dy + 18, (0.36, 0.78, 0.98, 1.0))
    c.draw_text("BUKAN SERAP AIR!", 46, 182, 2, (0.98, 0.52, 0.48, 1.0))
    c.to_blender_image("Tex_ScreenJari", paths["jari"])

    # 2. PERINTAH OTAK -> PEMBULUH MENYEMPIT
    c = _PixelCanvas(384, 216, (0.11, 0.13, 0.21, 1.0))
    c.rect(0, 174, 384, 216, (0.24, 0.16, 0.30, 1.0))
    c.draw_text("PERINTAH OTAK", 54, 12, 3, (1.0, 0.86, 0.42, 1.0))
    # Wide vessel (left) -> Narrowed vessel (right)
    c.rect(28, 86, 146, 134, (0.86, 0.24, 0.26, 1.0))
    c.rect(146, 98, 218, 122, (0.96, 0.54, 0.22, 1.0))
    c.rect(218, 102, 356, 118, (0.86, 0.24, 0.26, 1.0))
    # Nerve signal lightning bar
    c.rect(176, 132, 188, 166, (0.98, 0.90, 0.30, 1.0))
    c.draw_text("PEMBULUH MENYEMPIT", 34, 182, 2, (0.78, 0.92, 1.0, 1.0))
    c.to_blender_image("Tex_ScreenPembuluh", paths["pembuluh"])

    # 3. ALUR BAN HUJAN -> MODE ANTI SELIP
    c = _PixelCanvas(384, 216, (0.09, 0.16, 0.22, 1.0))
    c.rect(0, 174, 384, 216, (0.14, 0.30, 0.38, 1.0))
    c.draw_text("ALUR BAN HUJAN", 44, 12, 3, (0.55, 0.94, 0.98, 1.0))
    # Tire silhouette with grooves + blue water channels
    c.rect(120, 56, 264, 158, (0.18, 0.20, 0.24, 1.0))
    for gy in (68, 90, 112, 134):
        c.rect(134, gy, 184, gy + 8, (0.34, 0.78, 0.98, 1.0))
        c.rect(200, gy + 6, 250, gy + 14, (0.34, 0.78, 0.98, 1.0))
    c.draw_text("MODE ANTI SELIP!", 48, 182, 2, (1.0, 0.90, 0.42, 1.0))
    c.to_blender_image("Tex_ScreenBan", paths["ban"])

    # 4. KUNCI MOTOR NYEMPLUNG!
    c = _PixelCanvas(384, 216, (0.10, 0.17, 0.26, 1.0))
    c.rect(0, 174, 384, 216, (0.76, 0.24, 0.22, 1.0))
    c.draw_text("KUNCI MOTOR!", 68, 12, 3, (1.0, 0.96, 0.80, 1.0))
    # Blue bath water tub
    c.rect(48, 48, 336, 124, (0.24, 0.62, 0.88, 1.0))
    c.rect(48, 116, 336, 128, (0.64, 0.88, 0.98, 1.0))
    # Key silhouette splashing in
    c.rect(164, 72, 206, 108, (0.95, 0.80, 0.28, 1.0))
    c.rect(206, 84, 258, 96, (0.95, 0.80, 0.28, 1.0))
    c.rect(240, 74, 250, 84, (0.95, 0.80, 0.28, 1.0))
    c.draw_text("NYEMPLUNG DI BAK!", 42, 182, 2, (1.0, 0.92, 0.55, 1.0))
    c.to_blender_image("Tex_ScreenKunci", paths["kunci"])

    # 5. Bathroom Door Plaque ("WC")
    c = _PixelCanvas(160, 64, (0.94, 0.92, 0.86, 1.0))
    c.rect(6, 6, 154, 58, (0.20, 0.36, 0.46, 1.0))
    c.draw_text("MANDI", 34, 20, 3, (1.0, 0.96, 0.88, 1.0))
    c.to_blender_image("Tex_BathSign", paths["door_sign"])

    return paths


def _load_house_hall_set() -> dict:
    """Build a cozy Indonesian home hallway + bathroom door + swappable science TV screen."""
    bpy, _, _, _, _ = _require_bpy()
    scene = bpy.context.scene
    col = bpy.data.collections.new("Set_HouseHall")
    scene.collection.children.link(col)

    tex_paths = _ensure_house_infographics()

    mats = {
        "wall_cream": _make_lit_mat("Mat_HWallCream", (0.94, 0.91, 0.85, 1.0), roughness=0.88),
        "wall_teal": _make_lit_mat("Mat_HWallTeal", (0.48, 0.64, 0.66, 1.0), roughness=0.86),
        "oak": _make_lit_mat("Mat_HOak", PALETTE["oak_wood"], roughness=0.48),
        "walnut": _make_lit_mat("Mat_HWalnut", PALETTE["walnut_wood"], roughness=0.55),
        "metal": _make_lit_mat("Mat_HMetal", PALETTE["charcoal_metal"], roughness=0.40, metallic=0.35),
        "door_wood": _make_lit_mat("Mat_HDoor", (0.64, 0.44, 0.28, 1.0), roughness=0.52),
        "bath_mat": _make_lit_mat("Mat_HBathMat", (0.26, 0.54, 0.68, 1.0), roughness=0.95),
        "towel": _make_lit_mat("Mat_HTowel", (0.92, 0.48, 0.36, 1.0), roughness=0.90),
        "basket": _make_lit_mat("Mat_HBasket", (0.76, 0.64, 0.46, 1.0), roughness=0.88),
        "leaf": _make_lit_mat("Mat_HLeaf", PALETTE["leaf_green"], roughness=0.56),
        "leaf_dark": _make_lit_mat("Mat_HLeafDark", PALETTE["leaf_dark"], roughness=0.58),
        "terracotta": _make_lit_mat("Mat_HTerracotta", PALETTE["terracotta"], roughness=0.45),
        "paper": _make_lit_mat("Mat_HPaper", PALETTE["paper"], roughness=0.80),
        "sofa": _make_lit_mat("Mat_HSofa", (0.34, 0.42, 0.52, 1.0), roughness=0.88),
        "book_r": _make_lit_mat("Mat_HBookR", PALETTE["book_red"], roughness=0.72),
        "book_b": _make_lit_mat("Mat_HBookB", PALETTE["book_blue"], roughness=0.72),
        "book_o": _make_lit_mat("Mat_HBookO", PALETTE["book_ochre"], roughness=0.72),
        "lamp_glow": _make_emissive_mat("Mat_HLampGlow", (1.0, 0.92, 0.74, 1.0), strength=3.4),
        "sky_glow": _make_emissive_mat("Mat_HSkyGlow", (0.76, 0.89, 1.0, 1.0), strength=1.5),
        "screen_tex": _make_image_mat("Mat_HWallScreen", tex_paths["jari"], emissive_strength=1.25),
        "door_sign": _make_image_mat("Mat_HDoorSign", tex_paths["door_sign"], emissive_strength=0.0, roughness=0.7),
    }

    prop_count = 0

    # --- 1-5: Room Architecture ---
    _add_box("H_Floor", (0.0, 0.0, -0.05), (8.0, 7.6, 0.10), mats["oak"], col)
    _add_box("H_BackWall", (0.0, 2.60, 1.65), (7.6, 0.15, 3.3), mats["wall_cream"], col)
    _add_box("H_RightWall", (3.25, 0.0, 1.65), (0.15, 7.2, 3.3), mats["wall_teal"], col)
    _add_box("H_Ceiling", (0.0, 0.0, 3.25), (8.0, 7.6, 0.12), mats["wall_cream"], col)
    _add_box("H_Baseboard", (0.0, 2.51, 0.06), (7.4, 0.04, 0.12), mats["walnut"], col)
    # Left sunny window wall
    _add_box("H_LeftLower", (-3.15, 0.0, 0.30), (0.18, 7.2, 0.60), mats["wall_cream"], col)
    _add_box("H_LeftUpper", (-3.15, 0.0, 3.05), (0.18, 7.2, 0.42), mats["wall_cream"], col)
    for wy in (-1.8, 0.0, 1.8):
        _add_box(f"H_Mullion_{wy}", (-3.12, wy, 1.72), (0.08, 0.08, 2.35), mats["metal"], col)
    _add_box("H_SkyOutside", (-12.0, 0.0, 2.2), (0.2, 18.0, 10.0), mats["sky_glow"], col)
    prop_count += 6

    # --- 7-12: Bathroom Door + Plaque + Bath Mat + Towel Rack + Laundry Basket ---
    dx = -1.25
    _add_box("BathDoor_FrameL", (dx - 0.50, 2.50, 1.12), (0.08, 0.10, 2.24), mats["walnut"], col)
    _add_box("BathDoor_FrameR", (dx + 0.50, 2.50, 1.12), (0.08, 0.10, 2.24), mats["walnut"], col)
    _add_box("BathDoor_FrameT", (dx, 2.50, 2.24), (1.08, 0.10, 0.08), mats["walnut"], col)
    _add_box("BathDoor_Leaf", (dx, 2.51, 1.10), (0.92, 0.05, 2.18), mats["door_wood"], col, bevel=0.008)
    _add_cyl("BathDoor_Handle", (dx + 0.34, 2.45, 1.02), 0.032, 0.07, mats["metal"], col, rot_deg=(90, 0, 0))
    _add_textured_plane("BathDoor_Plaque", (dx, 2.47, 1.74), 0.36, 0.14, mats["door_sign"], col)
    # Bath mat on floor right in front of bathroom door
    _add_box("BathMat", (dx, 1.98, 0.008), (0.86, 0.52, 0.016), mats["bath_mat"], col, bevel=0.005)
    # Towel rack + hanging coral towel beside door
    _add_box("TowelBar", (-2.25, 2.46, 1.38), (0.58, 0.06, 0.04), mats["metal"], col)
    _add_box("HangingTowel", (-2.25, 2.44, 1.08), (0.44, 0.05, 0.58), mats["towel"], col, bevel=0.01)
    # Woven laundry basket
    _add_cyl("LaundryBasket", (-2.25, 2.15, 0.28), 0.24, 0.56, mats["basket"], col)
    prop_count += 7

    # --- 13-15: Swappable Wall Science Screen + Console Cabinet + Decor ---
    _add_box("H_ScreenFrame", (0.76, 2.51, 1.66), (1.68, 0.06, 0.98), mats["metal"], col, bevel=0.01)
    wall_screen = _add_textured_plane("H_ScreenDisplay", (0.76, 2.47, 1.66), 1.56, 0.88, mats["screen_tex"], col)
    # Console cabinet below screen
    _add_box("Console_Body", (0.76, 2.25, 0.36), (1.85, 0.46, 0.72), mats["walnut"], col, bevel=0.01)
    _add_box("Console_Top", (0.76, 2.25, 0.74), (1.92, 0.50, 0.05), mats["oak"], col, bevel=0.008)
    # Books & ceramic vase on console
    for bi, bmat in enumerate((mats["book_r"], mats["book_b"], mats["book_o"])):
        _add_box(f"H_Book_{bi}", (0.12 + bi * 0.075, 2.24, 0.88), (0.055, 0.20, 0.24), bmat, col)
    _add_cyl("Console_Vase", (1.42, 2.22, 0.88), 0.07, 0.24, mats["terracotta"], col)
    prop_count += 6

    # --- 16-22: Cozy Home Living Area (Rug, Sofa, Plants, Wall Clock, Ceiling Light) ---
    _add_box("LivingRug", (0.20, 0.15, 0.004), (3.4, 2.5, 0.008), mats["bath_mat"], col)
    _add_box("SideSofa_Seat", (2.45, 0.55, 0.34), (0.85, 1.85, 0.38), mats["sofa"], col, bevel=0.03)
    _add_box("SideSofa_Back", (2.82, 0.55, 0.68), (0.22, 1.85, 0.62), mats["sofa"], col, bevel=0.03)
    _add_potted_plant("H_PlantL", (-2.65, 1.65, 0.0), 1.55, mats, col)
    _add_potted_plant("H_PlantR", (2.35, 2.05, 0.0), 1.35, mats, col)
    # Wall clock
    _add_cyl("H_ClockBody", (2.25, 2.51, 2.25), 0.17, 0.04, mats["metal"], col, rot_deg=(90, 0, 0))
    _add_cyl("H_ClockFace", (2.25, 2.485, 2.25), 0.15, 0.01, mats["paper"], col, rot_deg=(90, 0, 0))
    # Ceiling pendant
    _add_box("H_PendantBar", (0.10, 0.40, 2.86), (1.50, 0.12, 0.06), mats["metal"], col)
    _add_box("H_PendantGlow", (0.10, 0.40, 2.82), (1.42, 0.08, 0.03), mats["lamp_glow"], col)
    prop_count += 7

    _setup_lighting_and_compositor(scene, col)

    return {
        "name": "house_hall",
        "collection": col,
        "positions": HOUSE_POSITIONS,
        "wall_screen": wall_screen,
        "prop_count": prop_count,
    }


def _ensure_bathroom_tile_tex() -> Path:
    """Generate crisp blue-and-cream ceramic bathroom tile grid texture."""
    props_dir = PROJECT_ROOT / "assets" / "props"
    props_dir.mkdir(parents=True, exist_ok=True)
    tile_path = props_dir / "bathroom_tiles.png"
    c = _PixelCanvas(320, 240, (0.88, 0.94, 0.96, 1.0))
    # Lower half soft aqua ceramic tiles, upper half warm cream tiles with grout lines
    for row in range(8):
        for col_i in range(10):
            x0, y0 = col_i * 32, row * 30
            if row < 4:
                col = (0.72, 0.87, 0.92, 1.0) if (row + col_i) % 2 == 0 else (0.78, 0.90, 0.94, 1.0)
            else:
                col = (0.95, 0.94, 0.90, 1.0)
            c.rect(x0 + 2, y0 + 2, x0 + 30, y0 + 28, col)
    # Decorative aqua border strip at mid-wall
    c.rect(0, 118, 320, 126, (0.28, 0.62, 0.76, 1.0))
    c.to_blender_image("Tex_BathTiles", tile_path)
    return tile_path


def _load_bathroom_set() -> dict:
    """Indonesian tiled bathroom & sink set: ceramic tiles, bak mandi with blue water, gayung, mirror, towel, soap."""
    bpy, _, Euler, _, _ = _require_bpy()
    scene = bpy.context.scene
    col = bpy.data.collections.new("Set_Bathroom")
    scene.collection.children.link(col)

    tile_path = _ensure_bathroom_tile_tex()
    mats = {
        "tiles": _make_image_mat("Mat_BathTiles", tile_path, emissive_strength=0.0, roughness=0.32),
        "floor_tile": _make_lit_mat("Mat_BathFloor", (0.64, 0.80, 0.86, 1.0), roughness=0.28),
        "porcelain": _make_lit_mat("Mat_Porcelain", (0.96, 0.97, 0.98, 1.0), roughness=0.22),
        "bak_tile": _make_lit_mat("Mat_BakTile", (0.34, 0.68, 0.80, 1.0), roughness=0.25),
        "water": _make_lit_mat("Mat_BathWater", (0.22, 0.68, 0.92, 1.0), roughness=0.08),
        "mirror": _make_lit_mat("Mat_Mirror", (0.78, 0.88, 0.94, 1.0), roughness=0.08, metallic=0.85),
        "chrome": _make_lit_mat("Mat_Chrome", (0.82, 0.85, 0.88, 1.0), roughness=0.18, metallic=0.85),
        "gayung": _make_lit_mat("Mat_Gayung", (0.94, 0.36, 0.28, 1.0), roughness=0.38),
        "bucket": _make_lit_mat("Mat_Bucket", (0.26, 0.62, 0.48, 1.0), roughness=0.45),
        "towel": _make_lit_mat("Mat_BathTowel", (0.98, 0.72, 0.24, 1.0), roughness=0.90),
        "shampoo": _make_lit_mat("Mat_Shampoo", (0.24, 0.48, 0.86, 1.0), roughness=0.35),
        "soap": _make_lit_mat("Mat_Soap", (0.95, 0.56, 0.68, 1.0), roughness=0.42),
        "key_gold": _make_emissive_mat("Mat_MotorKey", (1.0, 0.82, 0.20, 1.0), strength=1.4),
        "lamp_glow": _make_emissive_mat("Mat_BathLampGlow", (1.0, 0.95, 0.82, 1.0), strength=3.6),
        "wood": _make_lit_mat("Mat_BathWood", PALETTE["oak_wood"], roughness=0.50),
        "bath_mat": _make_lit_mat("Mat_BathMat2", (0.92, 0.44, 0.34, 1.0), roughness=0.92),
    }

    prop_count = 0
    # 1-4: Tiled Walls, Wet Floor, Ceiling, Warm Vanity Light
    _add_box("Bath_Floor", (0.0, 0.0, -0.05), (7.0, 6.5, 0.10), mats["floor_tile"], col)
    _add_textured_plane("Bath_BackWall", (0.0, 2.45, 1.55), 6.8, 3.1, mats["tiles"], col)
    _add_box("Bath_RightWall", (2.8, 0.0, 1.55), (0.15, 6.5, 3.1), mats["porcelain"], col)
    _add_box("Bath_LeftWall", (-2.8, 0.0, 1.55), (0.15, 6.5, 3.1), mats["porcelain"], col)
    _add_box("Bath_Ceiling", (0.0, 0.0, 3.05), (7.0, 6.5, 0.12), mats["porcelain"], col)
    _add_box("Bath_Mat", (-0.15, 0.25, 0.008), (1.15, 0.68, 0.016), mats["bath_mat"], col, bevel=0.006)
    prop_count += 5

    # 5-10: Bak Mandi (Tiled Water Tub) + Blue Water + Gayung + Kran + Kunci Motor!
    bx, by = 0.92, 1.72
    _add_box("Bak_WallF", (bx, by - 0.48, 0.44), (1.18, 0.10, 0.88), mats["bak_tile"], col, bevel=0.01)
    _add_box("Bak_WallB", (bx, by + 0.48, 0.44), (1.18, 0.10, 0.88), mats["bak_tile"], col, bevel=0.01)
    _add_box("Bak_WallL", (bx - 0.54, by, 0.44), (0.10, 1.04, 0.88), mats["bak_tile"], col, bevel=0.01)
    _add_box("Bak_WallR", (bx + 0.54, by, 0.44), (0.10, 1.04, 0.88), mats["bak_tile"], col, bevel=0.01)
    _add_box("Bak_Water", (bx, by, 0.72), (0.98, 0.86, 0.08), mats["water"], col)
    # Gayung (dipper) resting on rim of bak mandi
    _add_cyl("Gayung_Cup", (bx - 0.22, by - 0.42, 0.95), 0.10, 0.14, mats["gayung"], col)
    _add_box("Gayung_Handle", (bx - 0.38, by - 0.42, 0.98), (0.24, 0.03, 0.025), mats["gayung"], col, rot_deg=(0, -12, 0))
    # Chrome faucet above bak
    _add_cyl("Faucet_Pipe", (bx + 0.05, by + 0.36, 1.15), 0.025, 0.26, mats["chrome"], col, rot_deg=(90, 0, 0))
    _add_cyl("Faucet_Spout", (bx + 0.05, by + 0.24, 1.10), 0.022, 0.10, mats["chrome"], col)
    # Motorcycle key floating/visible on blue water!
    _add_box("MotorKey_Head", (bx + 0.14, by - 0.06, 0.77), (0.10, 0.08, 0.02), mats["key_gold"], col, rot_deg=(0, 0, 24))
    _add_box("MotorKey_Blade", (bx + 0.24, by - 0.02, 0.77), (0.14, 0.025, 0.015), mats["chrome"], col, rot_deg=(0, 0, 24))
    prop_count += 6

    # 11-17: Wastafel (Sink), Mirror, Vanity Lamp, Shampoo & Soap Bottles, Towel Rack, Bucket
    wx, wy = -0.88, 2.02
    _add_box("Sink_Basin", (wx, wy, 0.84), (0.84, 0.50, 0.16), mats["porcelain"], col, bevel=0.02)
    _add_cyl("Sink_Pedestal", (wx, wy + 0.06, 0.40), 0.12, 0.78, mats["porcelain"], col)
    _add_cyl("Sink_Faucet", (wx, wy + 0.18, 0.98), 0.02, 0.16, mats["chrome"], col)
    _add_box("Mirror_Frame", (wx, 2.41, 1.62), (0.86, 0.04, 0.96), mats["wood"], col, bevel=0.01)
    _add_box("Mirror_Glass", (wx, 2.385, 1.62), (0.76, 0.02, 0.86), mats["mirror"], col)
    # Warm mirror sconce bar above mirror
    _add_box("Vanity_LampBar", (wx, 2.38, 2.22), (0.64, 0.08, 0.08), mats["lamp_glow"], col)
    # Shampoo, Soap, Cup on sink & wall shelf
    _add_cyl("Shampoo_Bottle", (wx - 0.26, wy + 0.10, 1.03), 0.042, 0.22, mats["shampoo"], col)
    _add_box("Soap_Bottle", (wx + 0.26, wy + 0.10, 1.00), (0.08, 0.06, 0.14), mats["soap"], col, bevel=0.01)
    # Wall towel rack & bright yellow towel
    _add_box("Bath_TowelBar", (-1.92, 2.38, 1.32), (0.58, 0.06, 0.03), mats["chrome"], col)
    _add_box("Bath_TowelCloth", (-1.92, 2.36, 1.00), (0.44, 0.05, 0.60), mats["towel"], col, bevel=0.01)
    # Green plastic bucket on floor
    _add_cyl("Bath_Bucket", (-1.68, 1.62, 0.22), 0.19, 0.44, mats["bucket"], col)
    # High frosted ventilation window on back wall
    _add_box("Bath_VentWindow", (0.95, 2.42, 2.48), (1.15, 0.06, 0.42), mats["lamp_glow"], col)
    prop_count += 10

    # Lighting: bright warm bathroom vanity + crisp cool cyan bounce
    world = bpy.data.worlds.new("BathWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = _rgba_lin((0.68, 0.85, 0.96, 1.0))
        bg.inputs[1].default_value = 0.60

    sun_d = bpy.data.lights.new("BathKey", type="AREA")
    sun_d.energy = 180.0
    sun_d.color = _rgba_lin((1.0, 0.94, 0.82, 1.0))[:3]
    sun_d.size = 2.6
    sun_o = bpy.data.objects.new("BathKey", sun_d)
    col.objects.link(sun_o)
    sun_o.location = (-1.6, -1.2, 2.6)
    sun_o.rotation_euler = Euler((math.radians(28), math.radians(-22), 0.0), "XYZ")

    fill_d = bpy.data.lights.new("BathCoolFill", type="AREA")
    fill_d.energy = 90.0
    fill_d.color = _rgba_lin((0.62, 0.86, 1.0, 1.0))[:3]
    fill_d.size = 2.4
    fill_o = bpy.data.objects.new("BathCoolFill", fill_d)
    col.objects.link(fill_o)
    fill_o.location = (1.8, -0.8, 2.1)
    fill_o.rotation_euler = Euler((math.radians(20), math.radians(42), 0.0), "XYZ")

    if hasattr(scene.eevee, "use_raytracing"):
        scene.eevee.use_raytracing = True
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Punchy"
    except Exception:
        scene.view_settings.view_transform = "Standard"
    scene.view_settings.exposure = 0.25

    return {
        "name": "bathroom",
        "collection": col,
        "positions": BATHROOM_POSITIONS,
        "wall_screen": None,
        "prop_count": prop_count,
    }


def _load_science_vessel_set() -> dict:
    """Deep-blue microscopic science set with 3D narrowing blood vessel & glowing yellow nerve rings."""
    bpy, _, Euler, _, _ = _require_bpy()
    scene = bpy.context.scene
    col = bpy.data.collections.new("Set_ScienceVessel")
    scene.collection.children.link(col)

    mats = {
        "floor": _make_lit_mat("Mat_SciFloor", (0.08, 0.14, 0.26, 1.0), roughness=0.22),
        "backdrop": _make_lit_mat("Mat_SciBack", (0.06, 0.11, 0.22, 1.0), roughness=0.85),
        "vessel": _make_lit_mat("Mat_VesselRed", (0.86, 0.16, 0.20, 1.0), roughness=0.28),
        "rbc": _make_lit_mat("Mat_RBC", (0.94, 0.24, 0.26, 1.0), roughness=0.35),
        "nerve_glow": _make_emissive_mat("Mat_NerveGlow", (1.0, 0.88, 0.22, 1.0), strength=4.2),
        "cyan_glow": _make_emissive_mat("Mat_SciCyan", (0.28, 0.82, 1.0, 1.0), strength=2.6),
    }

    prop_count = 0
    _add_box("Sci_Floor", (0.0, 0.0, -0.05), (12.0, 12.0, 0.10), mats["floor"], col)
    _add_box("Sci_Back", (0.0, 4.2, 2.2), (12.0, 0.2, 6.0), mats["backdrop"], col)

    # 3D Blood Vessel Tube crossing background (wide left/right, constricted center!)
    vy, vz = 1.95, 1.62
    _add_cyl("Vessel_Left", (-1.10, vy, vz), 0.26, 1.50, mats["vessel"], col, rot_deg=(0, 90, 0))
    _add_cyl("Vessel_MidNarrow", (0.0, vy, vz), 0.10, 0.95, mats["vessel"], col, rot_deg=(0, 90, 0))
    _add_cyl("Vessel_Right", (1.10, vy, vz), 0.26, 1.50, mats["vessel"], col, rot_deg=(0, 90, 0))
    # Glowing yellow nerve constriction rings around the narrowed section
    for nx in (-0.28, 0.0, 0.28):
        _add_cyl(f"NerveRing_{nx}", (nx, vy, vz), 0.145, 0.045, mats["nerve_glow"], col, rot_deg=(0, 90, 0))
    # Nerve signal beams coming down from "brain" above
    _add_cyl("NerveSignal_1", (0.0, vy, vz + 0.58), 0.025, 0.92, mats["nerve_glow"], col, rot_deg=(0, 12, 0))
    _add_cyl("NerveSignal_2", (-0.22, vy, vz + 0.54), 0.020, 0.82, mats["nerve_glow"], col, rot_deg=(0, -18, 0))
    _add_cyl("NerveSignal_3", (0.22, vy, vz + 0.54), 0.020, 0.82, mats["nerve_glow"], col, rot_deg=(0, 18, 0))

    # Floating microscopic bokeh orbs & red blood cells
    orbs = [
        (-1.4, 2.8, 0.9, 0.10, "cyan_glow"),
        (1.3, 3.0, 2.3, 0.12, "cyan_glow"),
        (-0.9, 3.2, 2.5, 0.08, "nerve_glow"),
        (0.9, 2.6, 0.7, 0.09, "rbc"),
        (-0.5, 2.4, 1.0, 0.07, "rbc"),
        (1.5, 2.7, 1.2, 0.11, "cyan_glow"),
    ]
    for idx, (ox, oy, oz, rad, mk) in enumerate(orbs):
        _add_sphere_fruit(f"Sci_Orb_{idx}", (ox, oy, oz), (rad, rad, rad), mats[mk], col)
    prop_count += 16

    world = bpy.data.worlds.new("SciWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = _rgba_lin((0.08, 0.16, 0.34, 1.0))
        bg.inputs[1].default_value = 0.8

    key_d = bpy.data.lights.new("SciKey", type="AREA")
    key_d.energy = 160.0
    key_d.color = _rgba_lin((0.65, 0.88, 1.0, 1.0))[:3]
    key_d.size = 3.0
    key_o = bpy.data.objects.new("SciKey", key_d)
    col.objects.link(key_o)
    key_o.location = (-1.8, -1.5, 2.6)
    key_o.rotation_euler = Euler((math.radians(32), math.radians(-24), 0.0), "XYZ")

    rim_d = bpy.data.lights.new("SciWarmRim", type="AREA")
    rim_d.energy = 110.0
    rim_d.color = _rgba_lin((1.0, 0.85, 0.42, 1.0))[:3]
    rim_d.size = 2.0
    rim_o = bpy.data.objects.new("SciWarmRim", rim_d)
    col.objects.link(rim_o)
    rim_o.location = (1.2, 1.2, 2.5)
    rim_o.rotation_euler = Euler((math.radians(-20), math.radians(20), 0.0), "XYZ")

    if hasattr(scene.eevee, "use_raytracing"):
        scene.eevee.use_raytracing = True
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Punchy"
    except Exception:
        scene.view_settings.view_transform = "Standard"
    scene.view_settings.exposure = 0.25

    return {
        "name": "science_vessel",
        "collection": col,
        "positions": SCIENCE_POSITIONS,
        "wall_screen": None,
        "prop_count": prop_count,
    }


def _load_rain_road_set() -> dict:
    """Wet rainy asphalt road with glowing streetlamp reflections, 3D grooved tire, and falling rain streaks."""
    bpy, _, Euler, _, _ = _require_bpy()
    scene = bpy.context.scene
    col = bpy.data.collections.new("Set_RainRoad")
    scene.collection.children.link(col)

    mats = {
        "asphalt": _make_lit_mat("Mat_WetAsphalt", (0.10, 0.12, 0.16, 1.0), roughness=0.14),
        "lane_yellow": _make_lit_mat("Mat_LaneYellow", (0.96, 0.78, 0.18, 1.0), roughness=0.32),
        "rubber": _make_lit_mat("Mat_TireRubber", (0.12, 0.13, 0.15, 1.0), roughness=0.45),
        "rim": _make_lit_mat("Mat_TireRim", (0.76, 0.80, 0.86, 1.0), roughness=0.22, metallic=0.80),
        "pole": _make_lit_mat("Mat_RoadPole", (0.20, 0.24, 0.30, 1.0), roughness=0.40, metallic=0.5),
        "street_glow": _make_emissive_mat("Mat_StreetGlow", (1.0, 0.84, 0.45, 1.0), strength=4.5),
        "rain_glow": _make_emissive_mat("Mat_RainGlow", (0.68, 0.88, 1.0, 1.0), strength=2.0),
        "water_groove": _make_emissive_mat("Mat_WaterGroove", (0.32, 0.80, 1.0, 1.0), strength=2.2),
    }

    prop_count = 0
    # Wet reflective asphalt + yellow dashed road markings
    _add_box("Road_Surface", (0.0, 0.0, -0.05), (14.0, 16.0, 0.10), mats["asphalt"], col)
    for ry in (-1.2, 0.5, 2.2, 3.9):
        _add_box(f"Road_Dash_{ry}", (-0.1, ry, 0.004), (0.14, 0.85, 0.008), mats["lane_yellow"], col)

    # Large 3D Grooved Car Tire in midground-right showing rain water channels!
    tx, ty, tz = 0.68, 1.65, 0.68
    _add_cyl("Tire_Main", (tx, ty, tz), 0.62, 0.42, mats["rubber"], col, rot_deg=(0, 72, 18), segs=28)
    _add_cyl("Tire_Rim", (tx - 0.02, ty - 0.01, tz), 0.34, 0.45, mats["rim"], col, rot_deg=(0, 72, 18), segs=24)
    # Glowing blue water-channel rings around the tire tread (highlights the anti-slip analogy!)
    for off in (-0.11, 0.0, 0.11):
        _add_cyl(f"Tire_Groove_{off}", (tx + off * 0.9, ty + off * 0.3, tz), 0.635, 0.032, mats["water_groove"], col, rot_deg=(0, 72, 18), segs=28)

    # Distant glowing streetlamps for warm reflections on the wet asphalt
    for lx, ly in ((-1.9, 3.2), (2.2, 3.6)):
        _add_cyl(f"LampPole_{lx}", (lx, ly, 1.65), 0.05, 3.3, mats["pole"], col)
        _add_sphere_fruit(f"LampHead_{lx}", (lx, ly - 0.15, 3.15), (0.18, 0.18, 0.12), mats["street_glow"], col)

    # Falling stylized rain streaks
    rain_pts = [
        (-1.2, 0.8, 1.8), (-0.7, 1.4, 2.2), (-0.2, 1.9, 1.5), (0.3, 1.1, 2.4),
        (0.9, 0.9, 1.9), (1.4, 1.7, 2.1), (-1.0, 2.3, 1.3), (0.1, 2.5, 2.0),
        (1.1, 2.4, 1.4), (-0.4, 0.6, 2.3),
    ]
    for idx, (rx, ry, rz) in enumerate(rain_pts):
        _add_cyl(f"RainStreak_{idx}", (rx, ry, rz), 0.008, 0.34, mats["rain_glow"], col, rot_deg=(0, 14, 0), segs=6)
    prop_count += 18

    world = bpy.data.worlds.new("RainWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = _rgba_lin((0.12, 0.20, 0.34, 1.0))
        bg.inputs[1].default_value = 0.75

    key_d = bpy.data.lights.new("RainStreetKey", type="AREA")
    key_d.energy = 140.0
    key_d.color = _rgba_lin((1.0, 0.84, 0.56, 1.0))[:3]
    key_d.size = 2.6
    key_o = bpy.data.objects.new("RainStreetKey", key_d)
    col.objects.link(key_o)
    key_o.location = (-2.0, 2.4, 3.0)
    key_o.rotation_euler = Euler((math.radians(-35), math.radians(-22), 0.0), "XYZ")

    fill_d = bpy.data.lights.new("RainCoolSky", type="AREA")
    fill_d.energy = 110.0
    fill_d.color = _rgba_lin((0.46, 0.72, 1.0, 1.0))[:3]
    fill_d.size = 3.5
    fill_o = bpy.data.objects.new("RainCoolSky", fill_d)
    col.objects.link(fill_o)
    fill_o.location = (1.5, -1.2, 2.6)
    fill_o.rotation_euler = Euler((math.radians(28), math.radians(28), 0.0), "XYZ")

    if hasattr(scene.eevee, "use_raytracing"):
        scene.eevee.use_raytracing = True
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Punchy"
    except Exception:
        scene.view_settings.view_transform = "Standard"
    scene.view_settings.exposure = 0.28

    return {
        "name": "rain_road",
        "collection": col,
        "positions": RAIN_ROAD_POSITIONS,
        "wall_screen": None,
        "prop_count": prop_count,
    }


def _ensure_yard_sign_tex() -> Path:
    props_dir = PROJECT_ROOT / "assets" / "props"
    props_dir.mkdir(parents=True, exist_ok=True)
    p = props_dir / "house_yard_sign.png"
    c = _PixelCanvas(224, 96, (0.96, 0.94, 0.88, 1.0))
    c.rect(8, 8, 216, 88, (0.20, 0.36, 0.28, 1.0))
    c.draw_text("RUMAH 07", 36, 32, 3, (1.0, 0.92, 0.48, 1.0))
    c.to_blender_image("Tex_YardSign", p)
    return p


def _add_rounded_subsurf_box(name: str, loc, size, mat, col, rot_deg=(0, 0, 0), bevel_r: float = 0.12, taper_top: float = 1.0):
    """Create a smooth, cartoon-rounded car part using multi-segment bevel + smooth shading (preserves exact outer bounds)."""
    bpy, bmesh, Euler, _, Vector = _require_bpy()
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = size
    for v in bm.verts:
        if taper_top != 1.0 and v.co.z > 0:
            v.co.x *= taper_top
            v.co.y *= taper_top
        v.co.x *= sx
        v.co.y *= sy
        v.co.z *= sz
    max_bev = min(sx, sy, sz) * 0.42
    eff_bev = min(bevel_r, max_bev)
    if eff_bev > 0.002:
        bmesh.ops.bevel(bm, geom=bm.edges, offset=eff_bev, segments=4, affect="EDGES", clamp_overlap=True)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    obj.data.materials.append(mat)
    return obj


def _build_3d_car(col, mats, location=(0.65, -1.65, 0.0), rot_z_deg: float = 0.0):
    """Build a cute rounded cartoon 3D family car parented to Car_Root at ground level (Z=0)."""
    bpy, _, Euler, _, Vector = _require_bpy()
    car_root = bpy.data.objects.new("Car_Root", None)
    car_root.empty_display_type = "PLAIN_AXES"
    col.objects.link(car_root)

    parts = []
    # Smooth rounded lower body & tapered upper cabin (car faces +Y toward carport)
    parts.append(_add_rounded_subsurf_box("Car_Body", (0.0, 0.0, 0.45), (1.36, 2.52, 0.50), mats["car_paint"], col, bevel_r=0.14, taper_top=0.94))
    parts.append(_add_rounded_subsurf_box("Car_Cabin", (0.0, -0.06, 0.88), (1.12, 1.44, 0.46), mats["car_paint"], col, bevel_r=0.16, taper_top=0.78))
    # Clean angled front & rear windshields + side glass recessed cleanly into cabin
    parts.append(_add_rounded_subsurf_box("Car_WindshieldF", (0.0, 0.56, 0.88), (0.94, 0.08, 0.30), mats["car_glass"], col, rot_deg=(-24, 0, 0), bevel_r=0.02))
    parts.append(_add_rounded_subsurf_box("Car_WindshieldB", (0.0, -0.68, 0.88), (0.94, 0.08, 0.28), mats["car_glass"], col, rot_deg=(24, 0, 0), bevel_r=0.02))
    parts.append(_add_rounded_subsurf_box("Car_GlassSide", (0.0, -0.06, 0.87), (1.07, 1.06, 0.26), mats["car_glass"], col, bevel_r=0.03, taper_top=0.80))
    # Rounded front & rear bumpers
    parts.append(_add_rounded_subsurf_box("Car_BumperF", (0.0, 1.24, 0.28), (1.32, 0.16, 0.16), mats["metal"], col, bevel_r=0.05))
    parts.append(_add_rounded_subsurf_box("Car_BumperB", (0.0, -1.24, 0.28), (1.32, 0.16, 0.16), mats["metal"], col, bevel_r=0.05))
    # Side mirrors attached cleanly to cabin doors
    for sx in (-0.61, 0.61):
        parts.append(_add_rounded_subsurf_box(f"Car_Mirror_{sx}", (sx, 0.42, 0.72), (0.14, 0.08, 0.08), mats["car_paint"], col, bevel_r=0.03))
    # Rounded headlights (+Y) & taillights (-Y) seated flush on body
    for sx in (-0.42, 0.42):
        parts.append(_add_rounded_subsurf_box(f"Car_Headlight_{sx}", (sx, 1.24, 0.48), (0.22, 0.05, 0.10), mats["headlight"], col, bevel_r=0.02))
        parts.append(_add_rounded_subsurf_box(f"Car_Taillight_{sx}", (sx, -1.24, 0.48), (0.24, 0.05, 0.10), mats["taillight"], col, bevel_r=0.02))
    # Rear license plate
    parts.append(_add_rounded_subsurf_box("Car_PlateB", (0.0, -1.26, 0.44), (0.34, 0.03, 0.12), mats["fence"], col, bevel_r=0.01))
    # 4 Wheels (radius 0.25, bottom touches Z = 0.0, tucked neatly under body sides)
    for wx in (-0.63, 0.63):
        for wy in (-0.76, 0.76):
            parts.append(_add_cyl(f"Car_Tire_{wx}_{wy}", (wx, wy, 0.25), 0.25, 0.17, mats["tire"], col, rot_deg=(0, 90, 0), segs=28))
            parts.append(_add_cyl(f"Car_Rim_{wx}_{wy}", (wx * 1.04, wy, 0.25), 0.14, 0.15, mats["chrome"], col, rot_deg=(0, 90, 0), segs=22))

    for p in parts:
        p.parent = car_root

    car_root.location = Vector(location)
    car_root.rotation_euler = Euler((0.0, 0.0, math.radians(rot_z_deg)), "XYZ")
    return car_root


def _load_house_yard_set() -> dict:
    """Bright morning front yard & carport set with house facade, fence, tree, plants, and 3D car."""
    bpy, _, Euler, _, _ = _require_bpy()
    scene = bpy.context.scene
    col = bpy.data.collections.new("Set_HouseYard")
    scene.collection.children.link(col)

    sign_tex = _ensure_yard_sign_tex()

    mats = {
        "grass": _make_lit_mat("Mat_YardGrass", (0.34, 0.64, 0.30, 1.0), roughness=0.90),
        "driveway": _make_lit_mat("Mat_Driveway", (0.64, 0.63, 0.60, 1.0), roughness=0.82),
        "asphalt": _make_lit_mat("Mat_StreetAsphalt", (0.28, 0.30, 0.34, 1.0), roughness=0.85),
        "house_wall": _make_lit_mat("Mat_HouseWall", (0.96, 0.92, 0.84, 1.0), roughness=0.84),
        "roof": _make_lit_mat("Mat_HouseRoof", (0.78, 0.34, 0.24, 1.0), roughness=0.68),
        "wood": _make_lit_mat("Mat_YardWood", PALETTE["oak_wood"], roughness=0.55),
        "walnut": _make_lit_mat("Mat_YardWalnut", PALETTE["walnut_wood"], roughness=0.58),
        "fence": _make_lit_mat("Mat_WhiteFence", (0.95, 0.95, 0.93, 1.0), roughness=0.72),
        "metal": _make_lit_mat("Mat_YardMetal", PALETTE["charcoal_metal"], roughness=0.40, metallic=0.35),
        "chrome": _make_lit_mat("Mat_YardChrome", (0.84, 0.86, 0.90, 1.0), roughness=0.20, metallic=0.82),
        "leaf": _make_lit_mat("Mat_YardLeaf", PALETTE["leaf_green"], roughness=0.58),
        "leaf_dark": _make_lit_mat("Mat_YardLeafDark", PALETTE["leaf_dark"], roughness=0.60),
        "terracotta": _make_lit_mat("Mat_YardTerra", PALETTE["terracotta"], roughness=0.48),
        "car_paint": _make_lit_mat("Mat_CarPaint", (0.22, 0.56, 0.86, 1.0), roughness=0.24, metallic=0.15),
        "car_glass": _make_lit_mat("Mat_CarGlass", (0.20, 0.32, 0.42, 1.0), roughness=0.12),
        "tire": _make_lit_mat("Mat_CarTire", (0.12, 0.13, 0.15, 1.0), roughness=0.65),
        "headlight": _make_emissive_mat("Mat_CarHeadlight", (1.0, 0.96, 0.78, 1.0), strength=2.8),
        "taillight": _make_emissive_mat("Mat_CarTaillight", (0.98, 0.22, 0.18, 1.0), strength=2.4),
        "window_glow": _make_emissive_mat("Mat_HouseWinGlow", (0.86, 0.94, 1.0, 1.0), strength=0.8),
        "sign_tex": _make_image_mat("Mat_YardSign", sign_tex, emissive_strength=0.0, roughness=0.7),
    }

    prop_count = 0

    # --- 1-5: Lawn, Concrete Driveway, Street Curb, House Facade & Roof ---
    _add_box("Yard_Lawn", (-1.5, 0.0, -0.05), (9.0, 12.0, 0.10), mats["grass"], col)
    _add_box("Yard_Driveway", (0.65, 0.10, -0.02), (2.45, 7.2, 0.06), mats["driveway"], col)
    _add_box("Yard_Street", (0.0, -4.4, -0.04), (16.0, 3.2, 0.08), mats["asphalt"], col)
    # House main body (Y = 2.6..4.8)
    _add_box("House_Body", (-0.15, 3.6, 1.55), (6.4, 2.2, 3.1), mats["house_wall"], col)
    _add_box("House_PorchStep", (-1.35, 2.25, 0.08), (2.2, 0.75, 0.16), mats["driveway"], col)
    _add_box("House_Roof", (-0.15, 3.55, 3.22), (6.9, 2.65, 0.35), mats["roof"], col, rot_deg=(10, 0, 0))
    prop_count += 6

    # --- 6-11: Front Door, Windows, Carport Canopy, House Number Sign ---
    _add_box("House_Door", (-1.35, 2.48, 1.15), (0.92, 0.06, 2.05), mats["wood"], col, bevel=0.01)
    _add_cyl("House_DoorKnob", (-1.00, 2.43, 1.05), 0.035, 0.06, mats["chrome"], col, rot_deg=(90, 0, 0))
    # Front windows
    for wx in (-2.45, -0.35):
        _add_box(f"House_WinFrame_{wx}", (wx, 2.49, 1.55), (0.78, 0.06, 0.88), mats["walnut"], col)
        _add_box(f"House_WinGlass_{wx}", (wx, 2.47, 1.55), (0.64, 0.03, 0.74), mats["window_glow"], col)
    # Carport canopy over right driveway (X = 0.65, Y = 0.6..2.5)
    _add_box("Carport_Roof", (0.65, 1.45, 2.38), (2.55, 2.25, 0.08), mats["metal"], col, rot_deg=(6, 0, 0))
    for px in (-0.52, 1.82):
        _add_box(f"Carport_Post_{px}", (px, 0.45, 1.18), (0.09, 0.09, 2.36), mats["metal"], col)
    # House number plaque + Mailbox
    _add_textured_plane("House_Sign", (-0.82, 2.46, 1.95), 0.48, 0.22, mats["sign_tex"], col)
    _add_cyl("Mailbox_Post", (-1.95, -0.95, 0.48), 0.035, 0.96, mats["walnut"], col)
    _add_box("Mailbox_Box", (-1.95, -0.95, 1.02), (0.24, 0.34, 0.20), mats["roof"], col, bevel=0.02)
    prop_count += 8

    # --- 12-16: White Picket Fence, Shade Tree, Yard Plants & Traffic Cone ---
    for fi in range(7):
        fx = -3.1 + fi * 0.42
        _add_box(f"Fence_Picket_{fi}", (fx, -2.55, 0.45), (0.14, 0.04, 0.90), mats["fence"], col)
    _add_box("Fence_Rail", (-1.85, -2.55, 0.68), (2.75, 0.05, 0.08), mats["fence"], col)
    # Shade tree on left lawn
    _add_cyl("Tree_Trunk", (-2.65, 1.15, 0.95), 0.16, 1.90, mats["walnut"], col)
    _add_sphere_fruit("Tree_Canopy1", (-2.65, 1.15, 2.35), (0.92, 0.88, 0.78), mats["leaf"], col)
    _add_sphere_fruit("Tree_Canopy2", (-2.25, 0.95, 2.15), (0.62, 0.60, 0.54), mats["leaf_dark"], col)
    # Potted yard plants by porch
    _add_potted_plant("Yard_Plant1", (-1.88, 2.05, 0.16), 1.15, mats, col)
    _add_potted_plant("Yard_Plant2", (-0.65, 2.05, 0.16), 0.95, mats, col)
    # Orange parking cone beside carport post (visual target for parking!)
    _add_cyl("Parking_Cone", (-0.42, 0.62, 0.22), 0.11, 0.44, mats["terracotta"], col)
    prop_count += 7

    # --- 17: 3D Car (animatable via car_keyframes in shot JSON) ---
    car_root = _build_3d_car(col, mats, location=(0.65, -1.65, 0.0), rot_z_deg=0.0)
    prop_count += 1

    # --- Bright Morning Outdoor Lighting ---
    world = bpy.data.worlds.new("YardWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = _rgba_lin((0.58, 0.82, 1.0, 1.0))
        bg.inputs[1].default_value = 0.75

    sun_d = bpy.data.lights.new("YardMorningSun", type="SUN")
    sun_d.energy = 5.6
    sun_d.color = _rgba_lin((1.0, 0.92, 0.76, 1.0))[:3]
    sun_d.angle = math.radians(5.0)
    sun_o = bpy.data.objects.new("YardMorningSun", sun_d)
    col.objects.link(sun_o)
    sun_o.location = (-3.5, -2.5, 4.2)
    sun_o.rotation_euler = Euler((math.radians(44), math.radians(-16), math.radians(-38)), "XYZ")

    fill_d = bpy.data.lights.new("YardSkyFill", type="AREA")
    fill_d.energy = 75.0
    fill_d.color = _rgba_lin((0.62, 0.84, 1.0, 1.0))[:3]
    fill_d.size = 4.2
    fill_d.size_y = 2.8
    fill_o = bpy.data.objects.new("YardSkyFill", fill_d)
    col.objects.link(fill_o)
    fill_o.location = (3.2, -1.5, 2.5)
    fill_o.rotation_euler = Euler((math.radians(15), math.radians(72), math.radians(15)), "XYZ")

    if hasattr(scene.eevee, "use_raytracing"):
        scene.eevee.use_raytracing = True
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Punchy"
    except Exception:
        scene.view_settings.view_transform = "Standard"
    scene.view_settings.exposure = 0.22

    return {
        "name": "house_yard",
        "collection": col,
        "positions": HOUSE_YARD_POSITIONS,
        "wall_screen": None,
        "car_root": car_root,
        "prop_count": prop_count,
    }


def setup_camera(scene, location, target, lens: float = 50.0, fstop: float = 2.2, focus_distance: float | None = None, name: str = "ShotCam"):
    bpy, _, _, _, Vector = _require_bpy()
    cam_data = bpy.data.cameras.new(name)
    cam_data.lens = lens
    cam_data.dof.use_dof = True
    cam_data.dof.aperture_fstop = fstop
    loc_v = Vector(location)
    tgt_v = Vector(target)
    cam_data.dof.focus_distance = focus_distance if focus_distance is not None else (tgt_v - loc_v).length
    cam_obj = bpy.data.objects.new(name, cam_data)
    scene.collection.objects.link(cam_obj)
    cam_obj.location = loc_v
    direction = tgt_v - loc_v
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam_obj
    return cam_obj


# ---------------------------------------------------------------------------
# Phase 3 Verification: 4 stills (wide, medium, closeup_fg_blur, low_angle)
# ---------------------------------------------------------------------------
def _verify_office_blender():
    bpy, _, _, _, _ = _require_bpy()
    sys.path.insert(0, str(PROJECT_ROOT / "tools"))
    import make_character as mc

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    mc.configure_eevee(scene, width=540, height=960, samples=16)

    office = load_set("office")
    pos1 = office["positions"]["pos_1"]
    rig = mc.build_character(
        PROJECT_ROOT / "assets" / "characters" / "raka.json",
        location=pos1["location"],
        rotation_z=math.radians(pos1["rotation_z"]),
        name_prefix="Raka",
    )
    mc.apply_pose(rig, "talk")
    mc.set_expression(rig, mouth="smile", brow="raised")

    out_dir = PROJECT_ROOT / "out" / "draft"
    out_dir.mkdir(parents=True, exist_ok=True)

    shots = [
        # (filename, cam_loc, cam_target, lens, fstop, focus_dist)
        ("office_wide.png", (0.25, -3.15, 1.32), (0.05, 0.55, 1.02), 26.0, 2.8, 2.75),
        ("office_medium.png", (-0.12, -2.35, 1.15), (-0.30, -0.35, 0.96), 36.0, 2.2, 1.72),
        # Close-up with FG_Plant blurred in lower-left foreground & tack-sharp face focus
        ("office_closeup_fg.png", (-0.48, -2.42, 1.08), (-0.34, -0.35, 1.12), 48.0, 1.8, 1.76),
        ("office_low_angle.png", (0.25, -2.15, 0.62), (-0.32, -0.35, 1.06), 32.0, 2.0, 1.56),
    ]

    for fname, cloc, ctgt, lens, fstop, fdist in shots:
        cam = setup_camera(scene, cloc, ctgt, lens=lens, fstop=fstop, focus_distance=fdist, name=f"Cam_{fname}")
        scene.render.filepath = str((out_dir / fname).resolve())
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(cam, do_unlink=True)

    print(f"Office verification complete. Distinct prop groups: {office['prop_count']}")


def _verify_market_blender():
    bpy, _, _, _, _ = _require_bpy()
    sys.path.insert(0, str(PROJECT_ROOT / "tools"))
    import chibi_rig as cr
    import make_character as mc

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    mc.configure_eevee(scene, width=540, height=960, samples=16)

    mkt = load_set("market")
    p1 = mkt["positions"]["pos_1"]
    p2 = mkt["positions"]["pos_2"]

    ibu = cr.build_chibi_character(
        "ibu",
        location=p1["location"],
        rotation_z=math.radians(p1["rotation_z"]),
        hand_item="tas",
        name_prefix="Ibu",
    )
    cr.apply_chibi_pose(ibu, "shock")

    pedagang = cr.build_chibi_character(
        "pedagang",
        location=p2["location"],
        rotation_z=math.radians(p2["rotation_z"]),
        name_prefix="Pedagang",
    )
    cr.apply_chibi_pose(pedagang, "talk")

    out_dir = PROJECT_ROOT / "out" / "draft"
    out_dir.mkdir(parents=True, exist_ok=True)

    shots = [
        ("market_wide.png", (-0.15, -3.10, 1.25), (0.20, 0.20, 1.05), 26.0, 2.8, 2.95),
        ("market_ibu_cu.png", (-0.64, -2.35, 1.12), (-0.52, -0.45, 1.10), 46.0, 1.9, 1.85),
    ]
    for fname, cloc, ctgt, lens, fstop, fdist in shots:
        cam = setup_camera(scene, cloc, ctgt, lens=lens, fstop=fstop, focus_distance=fdist, name=f"Cam_{fname}")
        scene.render.filepath = str((out_dir / fname).resolve())
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(cam, do_unlink=True)

    print(f"Market verification complete. Distinct prop groups: {mkt['prop_count']}")


def _ensure_minimarket_textures() -> dict[str, Path]:
    """Generate readable signage & eerie CCTV monitor screens for Berkah Mart."""
    props_dir = PROJECT_ROOT / "assets" / "props"
    props_dir.mkdir(parents=True, exist_ok=True)
    paths = {
        "sign": props_dir / "minimarket_sign.png",
        "promo": props_dir / "minimarket_promo.png",
        "cctv_empty": props_dir / "screen_cctv_empty.png",
        "cctv_crowded": props_dir / "screen_cctv_crowded.png",
        "cctv_nenek": props_dir / "screen_cctv_nenek.png",
        "cctv_eyes": props_dir / "screen_cctv_eyes.png",
    }

    # 1. BERKAH MART neon fascia banner
    c = _PixelCanvas(384, 96, (0.10, 0.24, 0.34, 1.0))
    c.rect(0, 0, 384, 12, (0.86, 0.24, 0.20, 1.0))
    c.rect(0, 84, 384, 96, (0.96, 0.78, 0.22, 1.0))
    c.rect(10, 16, 374, 80, (0.14, 0.30, 0.42, 1.0))
    c.draw_text("BERKAH MART", 24, 28, 4, (1.0, 0.96, 0.84, 1.0))
    c.rect(308, 22, 368, 72, (0.86, 0.24, 0.20, 1.0))
    c.draw_text("24", 320, 30, 3, (1.0, 0.95, 0.70, 1.0))
    c.draw_text("JAM", 316, 54, 2, (1.0, 0.95, 0.85, 1.0))
    c.to_blender_image("Tex_MiniSign", paths["sign"])

    # 2. Minimarket promo board (rect y=0 is bottom, draw_text y=0 is top)
    c = _PixelCanvas(256, 128, (0.96, 0.92, 0.80, 1.0))
    c.rect(6, 86, 250, 122, (0.84, 0.24, 0.22, 1.0))
    c.draw_text("BERKAH MART", 34, 16, 3, (1.0, 0.96, 0.86, 1.0))
    c.draw_text("BUKA 24 JAM", 34, 58, 3, (0.16, 0.28, 0.38, 1.0))
    c.draw_text("HARGA HEMAT", 36, 92, 2, (0.76, 0.30, 0.20, 1.0))
    c.to_blender_image("Tex_MiniPromo", paths["promo"])

    # 3. CCTV Empty Aisle (01:30)
    c = _PixelCanvas(384, 216, (0.05, 0.08, 0.09, 1.0))
    for y in range(0, 216, 6):
        c.rect(0, y, 384, y + 1, (0.08, 0.13, 0.14, 1.0))
    c.rect(20, 36, 95, 168, (0.10, 0.16, 0.18, 1.0))
    c.rect(288, 36, 364, 168, (0.10, 0.16, 0.18, 1.0))
    c.rect(120, 56, 264, 132, (0.07, 0.12, 0.13, 1.0))
    c.rect(16, 190, 28, 202, (0.92, 0.18, 0.16, 1.0))
    c.draw_text("REC 01 30", 36, 14, 2, (0.72, 0.92, 0.84, 1.0))
    c.draw_text("CAM 01", 286, 14, 2, (0.72, 0.92, 0.84, 1.0))
    c.draw_text("LORONG KOSONG", 96, 186, 2, (0.55, 0.78, 0.72, 1.0))
    c.to_blender_image("Tex_CctvEmpty", paths["cctv_empty"])

    # 4. CCTV Crowded with upright floating ghostly figures (01:30)
    c = _PixelCanvas(384, 216, (0.05, 0.09, 0.10, 1.0))
    for y in range(0, 216, 6):
        c.rect(0, y, 384, y + 1, (0.08, 0.14, 0.15, 1.0))
    c.rect(14, 34, 64, 166, (0.10, 0.17, 0.18, 1.0))
    c.rect(320, 34, 370, 166, (0.10, 0.17, 0.18, 1.0))
    ghost_xs = [88, 128, 168, 208, 248, 286]
    for idx, gx in enumerate(ghost_xs):
        gy = 56 + (idx % 2) * 10  # floating above floor
        # Faint ghostly aura
        c.rect(gx - 14, gy - 4, gx + 14, gy + 84, (0.16, 0.30, 0.30, 1.0))
        # Upright dark cloak body (bottom) + hooded head (top)
        c.rect(gx - 11, gy, gx + 11, gy + 56, (0.04, 0.06, 0.07, 1.0))
        c.rect(gx - 9, gy + 56, gx + 9, gy + 78, (0.05, 0.08, 0.09, 1.0))
        # Pale glowing eyes near top of head
        c.rect(gx - 5, gy + 64, gx - 2, gy + 68, (0.88, 0.99, 0.95, 1.0))
        c.rect(gx + 2, gy + 64, gx + 5, gy + 68, (0.88, 0.99, 0.95, 1.0))
    c.rect(16, 190, 28, 202, (0.95, 0.16, 0.14, 1.0))
    c.draw_text("REC 01 30", 36, 14, 2, (0.82, 0.98, 0.90, 1.0))
    c.draw_text("CAM 01", 286, 14, 2, (0.82, 0.98, 0.90, 1.0))
    c.draw_text("ANOMALI TERDETEKSI", 62, 186, 2, (0.98, 0.42, 0.36, 1.0))
    c.to_blender_image("Tex_CctvCrowded", paths["cctv_crowded"])

    # 5. CCTV Nenek upright staring & pointing straight at camera
    c = _PixelCanvas(384, 216, (0.04, 0.07, 0.08, 1.0))
    for y in range(0, 216, 5):
        c.rect(0, y, 384, y + 1, (0.07, 0.12, 0.13, 1.0))
    # Upright dark cloak torso at bottom + hooded head at top
    c.rect(112, 8, 272, 92, (0.08, 0.13, 0.14, 1.0))
    c.rect(126, 8, 258, 86, (0.02, 0.03, 0.04, 1.0))
    c.rect(136, 86, 248, 174, (0.08, 0.14, 0.15, 1.0))
    c.rect(146, 92, 238, 166, (0.02, 0.03, 0.04, 1.0))
    # Pale face oval & piercing glowing eyes (upper half)
    c.rect(160, 100, 224, 156, (0.52, 0.62, 0.60, 1.0))
    c.rect(170, 124, 186, 136, (0.03, 0.04, 0.05, 1.0))
    c.rect(198, 124, 214, 136, (0.03, 0.04, 0.05, 1.0))
    c.rect(175, 127, 181, 133, (0.95, 1.0, 0.96, 1.0))
    c.rect(203, 127, 209, 133, (0.95, 1.0, 0.96, 1.0))
    # Pointing arm extending right
    c.rect(246, 62, 314, 80, (0.58, 0.68, 0.66, 1.0))
    c.rect(304, 68, 336, 82, (0.76, 0.88, 0.84, 1.0))
    c.rect(16, 190, 28, 202, (0.98, 0.14, 0.12, 1.0))
    c.draw_text("REC 01 31", 36, 14, 2, (0.98, 0.45, 0.40, 1.0))
    c.draw_text("ALERT!", 286, 14, 2, (0.98, 0.30, 0.25, 1.0))
    c.to_blender_image("Tex_CctvNenek", paths["cctv_nenek"])

    # 6. Monitor Off / Dark Glass Reflection with Pale Eyes
    c = _PixelCanvas(384, 216, (0.02, 0.03, 0.05, 1.0))
    # Faint diagonal glass glare
    for i in range(0, 180, 12):
        c.rect(20 + i, 20 + i // 2, 28 + i, 28 + i // 2, (0.05, 0.08, 0.12, 1.0))
    # Eerie pale eyes staring in reflection
    c.rect(126, 86, 166, 110, (0.78, 0.92, 0.96, 1.0))
    c.rect(218, 86, 258, 110, (0.78, 0.92, 0.96, 1.0))
    c.rect(142, 93, 152, 103, (0.04, 0.06, 0.09, 1.0))
    c.rect(234, 93, 244, 103, (0.04, 0.06, 0.09, 1.0))
    c.draw_text("NO SIGNAL", 122, 178, 2, (0.45, 0.55, 0.62, 1.0))
    c.to_blender_image("Tex_CctvEyes", paths["cctv_eyes"])

    return paths


def _setup_minimarket_lighting(scene, col, mode: str = "dim"):
    """Three-mode lighting for minimarket: 'dim' (moody night), 'bright' (bustling day), 'cctv' (backroom horror)."""
    bpy, _, Euler, _, _ = _require_bpy()

    world = bpy.data.worlds.new(f"MiniWorld_{mode}")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")

    if mode == "bright":
        if bg:
            bg.inputs[0].default_value = _rgba_lin((0.68, 0.84, 1.0, 1.0))
            bg.inputs[1].default_value = 0.72
        sun_d = bpy.data.lights.new("MiniDaySun", type="SUN")
        sun_d.energy = 6.5
        sun_d.color = _rgba_lin((1.0, 0.90, 0.72, 1.0))[:3]
        sun_d.angle = math.radians(5.0)
        sun_o = bpy.data.objects.new("MiniDaySun", sun_d)
        col.objects.link(sun_o)
        sun_o.location = (-4.0, -1.0, 3.0)
        sun_o.rotation_euler = Euler((math.radians(46), math.radians(-24), math.radians(-56)), "XYZ")

        key_d = bpy.data.lights.new("MiniWarmBounce", type="AREA")
        key_d.energy = 190.0
        key_d.color = _rgba_lin((1.0, 0.94, 0.82, 1.0))[:3]
        key_d.shape = "RECTANGLE"
        key_d.size = 3.0
        key_d.size_y = 2.0
        key_o = bpy.data.objects.new("MiniWarmBounce", key_d)
        col.objects.link(key_o)
        key_o.location = (-2.6, 0.2, 1.8)
        key_o.rotation_euler = Euler((0.0, math.radians(-85), math.radians(-10)), "XYZ")

        top_d = bpy.data.lights.new("MiniFluorescent", type="AREA")
        top_d.energy = 110.0
        top_d.color = _rgba_lin((0.96, 0.98, 1.0, 1.0))[:3]
        top_d.shape = "RECTANGLE"
        top_d.size = 2.8
        top_d.size_y = 1.6
        top_o = bpy.data.objects.new("MiniFluorescent", top_d)
        col.objects.link(top_o)
        top_o.location = (0.0, 0.2, 2.90)

        fill_d = bpy.data.lights.new("MiniCoolFill", type="AREA")
        fill_d.energy = 65.0
        fill_d.color = _rgba_lin((0.62, 0.80, 1.0, 1.0))[:3]
        fill_d.shape = "RECTANGLE"
        fill_d.size = 2.8
        fill_d.size_y = 2.0
        fill_o = bpy.data.objects.new("MiniCoolFill", fill_d)
        col.objects.link(fill_o)
        fill_o.location = (2.6, -0.8, 1.8)
        fill_o.rotation_euler = Euler((math.radians(15), math.radians(78), math.radians(12)), "XYZ")
        exposure = 0.35
    elif mode == "cctv":
        if bg:
            bg.inputs[0].default_value = _rgba_lin((0.06, 0.11, 0.17, 1.0))
            bg.inputs[1].default_value = 0.45
        # Eerie teal-blue CCTV monitor glow lighting Ujang's face/front
        mon_d = bpy.data.lights.new("CctvMonitorGlow", type="AREA")
        mon_d.energy = 115.0
        mon_d.color = _rgba_lin((0.42, 0.86, 0.95, 1.0))[:3]
        mon_d.shape = "RECTANGLE"
        mon_d.size = 1.8
        mon_d.size_y = 1.0
        mon_o = bpy.data.objects.new("CctvMonitorGlow", mon_d)
        col.objects.link(mon_o)
        mon_o.location = (0.0, 1.85, 1.45)
        mon_o.rotation_euler = Euler((math.radians(82), 0.0, 0.0), "XYZ")

        # Warm dim backroom ceiling bulb (warm vs eerie cool contrast!)
        top_d = bpy.data.lights.new("BackroomBulb", type="AREA")
        top_d.energy = 58.0
        top_d.color = _rgba_lin((1.0, 0.78, 0.48, 1.0))[:3]
        top_d.shape = "RECTANGLE"
        top_d.size = 1.4
        top_d.size_y = 1.4
        top_o = bpy.data.objects.new("BackroomBulb", top_d)
        col.objects.link(top_o)
        top_o.location = (-0.65, -0.45, 2.75)

        # Subtle cool rim from front/side so characters remain readable
        rim_d = bpy.data.lights.new("CctvSideFill", type="AREA")
        rim_d.energy = 42.0
        rim_d.color = _rgba_lin((0.46, 0.68, 0.96, 1.0))[:3]
        rim_d.shape = "RECTANGLE"
        rim_d.size = 2.0
        rim_d.size_y = 1.8
        rim_o = bpy.data.objects.new("CctvSideFill", rim_d)
        col.objects.link(rim_o)
        rim_o.location = (2.1, -1.2, 1.65)
        rim_o.rotation_euler = Euler((math.radians(12), math.radians(72), math.radians(24)), "XYZ")
        exposure = 0.15
    else:
        # 'dim': Moody rainy night minimarket (warm practical counter key + cool rainy blue window fill)
        if bg:
            bg.inputs[0].default_value = _rgba_lin((0.12, 0.20, 0.34, 1.0))
            bg.inputs[1].default_value = 0.55

        # Cool rainy moonlight from left storefront window
        win_d = bpy.data.lights.new("RainWindowFill", type="AREA")
        win_d.energy = 115.0
        win_d.color = _rgba_lin((0.42, 0.66, 0.98, 1.0))[:3]
        win_d.shape = "RECTANGLE"
        win_d.size = 3.0
        win_d.size_y = 2.2
        win_o = bpy.data.objects.new("RainWindowFill", win_d)
        col.objects.link(win_o)
        win_o.location = (-2.8, 0.2, 1.75)
        win_o.rotation_euler = Euler((0.0, math.radians(-88), math.radians(-8)), "XYZ")

        # Warm amber fluorescent key over checkout counter
        key_d = bpy.data.lights.new("CounterWarmKey", type="AREA")
        key_d.energy = 125.0
        key_d.color = _rgba_lin((1.0, 0.84, 0.58, 1.0))[:3]
        key_d.shape = "RECTANGLE"
        key_d.size = 2.2
        key_d.size_y = 1.2
        key_o = bpy.data.objects.new("CounterWarmKey", key_d)
        col.objects.link(key_o)
        key_o.location = (0.55, 0.45, 2.82)
        key_o.rotation_euler = Euler((math.radians(12), math.radians(10), 0.0), "XYZ")

        # Soft front-right bounce so characters stay well-lit with soft contact shadows
        fill_d = bpy.data.lights.new("MiniFrontSoft", type="AREA")
        fill_d.energy = 48.0
        fill_d.color = _rgba_lin((0.76, 0.86, 1.0, 1.0))[:3]
        fill_d.shape = "RECTANGLE"
        fill_d.size = 2.4
        fill_d.size_y = 1.8
        fill_o = bpy.data.objects.new("MiniFrontSoft", fill_d)
        col.objects.link(fill_o)
        fill_o.location = (2.2, -1.6, 1.7)
        fill_o.rotation_euler = Euler((math.radians(20), math.radians(65), math.radians(25)), "XYZ")
        exposure = 0.22

    if hasattr(scene.eevee, "use_raytracing"):
        scene.eevee.use_raytracing = True
    if hasattr(scene.eevee, "use_shadows"):
        scene.eevee.use_shadows = True
    if hasattr(scene.eevee, "use_shadow_jitter_viewport"):
        scene.eevee.use_shadow_jitter_viewport = True

    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Punchy"
    except Exception:
        scene.view_settings.view_transform = "Standard"
        scene.view_settings.look = "None"
    scene.view_settings.exposure = exposure

    scene.use_nodes = True
    nt = getattr(scene, "node_tree", None)
    if nt is None and hasattr(scene, "compositing_node_group"):
        if scene.compositing_node_group is None:
            scene.compositing_node_group = bpy.data.node_groups.new("MiniCompositor", "CompositorNodeTree")
        nt = scene.compositing_node_group
    if nt is not None:
        nt.nodes.clear()
        rl = nt.nodes.new("CompositorNodeRLayers")
        glare = nt.nodes.new("CompositorNodeGlare")
        if hasattr(glare, "glare_type"):
            glare.glare_type = "FOG_GLOW"
        if hasattr(glare, "quality"):
            glare.quality = "MEDIUM"
        if hasattr(glare, "threshold"):
            glare.threshold = 1.15
        if hasattr(glare, "mix"):
            glare.mix = -0.72
        if hasattr(glare, "size"):
            glare.size = 6
        if hasattr(nt, "interface"):
            comp = nt.nodes.new("NodeGroupOutput")
            if not any(s.name == "Image" for s in nt.interface.items_tree):
                nt.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        else:
            comp = nt.nodes.new("CompositorNodeComposite")
        nt.links.new(rl.outputs[0], glare.inputs[0])
        nt.links.new(glare.outputs[0], comp.inputs[0])


def _load_minimarket_set(bright: bool = False) -> dict:
    """Build Berkah Mart 3D minimarket interior (dim rainy night OR bright bustling day)."""
    bpy, _, _, _, _ = _require_bpy()
    scene = bpy.context.scene
    col_name = "Set_MinimarketBright" if bright else "Set_MinimarketDim"
    col = bpy.data.collections.new(col_name)
    scene.collection.children.link(col)

    tex_paths = _ensure_minimarket_textures()

    mats = {
        "floor": _make_lit_mat("Mat_MiniFloor", (0.86, 0.85, 0.82, 1.0) if bright else (0.64, 0.66, 0.70, 1.0), roughness=0.42),
        "grout": _make_lit_mat("Mat_MiniGrout", (0.68, 0.67, 0.64, 1.0) if bright else (0.40, 0.44, 0.50, 1.0), roughness=0.75),
        "wall_cream": _make_lit_mat("Mat_MiniWall", (0.94, 0.92, 0.86, 1.0) if bright else (0.72, 0.75, 0.78, 1.0), roughness=0.86),
        "wall_teal": _make_lit_mat("Mat_MiniTeal", (0.20, 0.50, 0.56, 1.0), roughness=0.72),
        "accent_red": _make_lit_mat("Mat_MiniRed", (0.84, 0.24, 0.22, 1.0), roughness=0.62),
        "accent_yellow": _make_lit_mat("Mat_MiniYellow", (0.96, 0.78, 0.24, 1.0), roughness=0.60),
        "shelf_white": _make_lit_mat("Mat_MiniShelf", (0.92, 0.93, 0.94, 1.0), roughness=0.50),
        "metal": _make_lit_mat("Mat_MiniMetal", PALETTE["charcoal_metal"], roughness=0.38, metallic=0.35),
        "wood": _make_lit_mat("Mat_MiniWood", PALETTE["oak_wood"], roughness=0.50),
        "fridge_body": _make_lit_mat("Mat_MiniFridge", (0.90, 0.93, 0.96, 1.0), roughness=0.36),
        "fridge_glow": _make_emissive_mat("Mat_MiniFridgeGlow", (0.74, 0.92, 1.0, 1.0), strength=1.8 if bright else 1.2),
        "neon_tube": _make_emissive_mat("Mat_MiniNeon", (1.0, 0.97, 0.88, 1.0), strength=4.2 if bright else 2.0),
        "neon_dim": _make_emissive_mat("Mat_MiniNeonDim", (0.62, 0.74, 0.86, 1.0), strength=3.6 if bright else 0.75),
        "rec_led": _make_emissive_mat("Mat_MiniRecLed", (1.0, 0.14, 0.12, 1.0), strength=5.0),
        "sky": _make_emissive_mat("Mat_MiniSky", (0.74, 0.90, 1.0, 1.0) if bright else (0.06, 0.11, 0.22, 1.0), strength=1.6 if bright else 0.8),
        "rain": _make_emissive_mat("Mat_MiniRain", (0.58, 0.76, 0.98, 1.0), strength=1.2),
        "sign": _make_image_mat("Mat_MiniSign", tex_paths["sign"], emissive_strength=1.5 if bright else 1.15),
        "screen": _make_image_mat("Mat_MiniScreen", tex_paths["promo"] if bright else tex_paths["cctv_empty"], emissive_strength=1.2),
        "box_r": _make_lit_mat("Mat_ProdR", (0.86, 0.28, 0.24, 1.0), roughness=0.55),
        "box_b": _make_lit_mat("Mat_ProdB", (0.24, 0.50, 0.82, 1.0), roughness=0.55),
        "box_y": _make_lit_mat("Mat_ProdY", (0.95, 0.76, 0.22, 1.0), roughness=0.55),
        "box_g": _make_lit_mat("Mat_ProdG", (0.24, 0.68, 0.38, 1.0), roughness=0.55),
        "box_o": _make_lit_mat("Mat_ProdO", (0.94, 0.52, 0.20, 1.0), roughness=0.55),
        "paper": _make_lit_mat("Mat_MiniPaper", PALETTE["paper"], roughness=0.80),
        "reg_screen": _make_emissive_mat("Mat_RegScreen", (0.32, 0.96, 0.52, 1.0), strength=2.4),
    }

    prop_count = 0

    # 1. Room Architecture + Tile Grid
    _add_box("Mini_Floor", (0.0, 0.0, -0.05), (8.2, 8.0, 0.10), mats["floor"], col)
    for gx in (-2.0, -1.0, 0.0, 1.0, 2.0):
        _add_box(f"Mini_GroutX_{gx}", (gx, 0.0, 0.002), (0.014, 7.6, 0.004), mats["grout"], col)
    for gy in (-2.0, -1.0, 0.0, 1.0, 2.0):
        _add_box(f"Mini_GroutY_{gy}", (0.0, gy, 0.002), (7.6, 0.014, 0.004), mats["grout"], col)
    _add_box("Mini_BackWall", (0.0, 2.65, 1.65), (7.8, 0.16, 3.3), mats["wall_cream"], col)
    _add_box("Mini_RightWall", (3.15, 0.0, 1.65), (0.16, 7.6, 3.3), mats["wall_cream"], col)
    _add_box("Mini_Ceiling", (0.0, 0.0, 3.22), (8.2, 8.0, 0.12), mats["wall_cream"], col)
    # Minimarket red/yellow/teal fascia stripes along back wall
    _add_box("Mini_StripeTeal", (0.0, 2.55, 2.86), (7.6, 0.05, 0.58), mats["wall_teal"], col)
    _add_box("Mini_StripeRed", (0.0, 2.54, 2.54), (7.6, 0.06, 0.09), mats["accent_red"], col)
    _add_box("Mini_StripeYellow", (0.0, 2.54, 2.45), (7.6, 0.06, 0.06), mats["accent_yellow"], col)
    # BERKAH MART glowing header sign
    _add_box("Mini_SignBox", (0.0, 2.51, 2.20), (2.48, 0.08, 0.64), mats["metal"], col, bevel=0.01)
    _add_textured_plane("Mini_SignFace", (0.0, 2.46, 2.20), 2.38, 0.56, mats["sign"], col)
    prop_count += 6

    # 2. Left Storefront Glass Wall + Rainy Night / Bright Day Sky
    _add_box("Mini_LeftLower", (-3.05, 0.0, 0.28), (0.18, 7.6, 0.56), mats["wall_teal"], col)
    _add_box("Mini_LeftUpper", (-3.05, 0.0, 3.04), (0.18, 7.6, 0.40), mats["wall_teal"], col)
    for wy in (-2.0, -0.5, 1.0, 2.2):
        _add_box(f"Mini_Mullion_{wy}", (-3.02, wy, 1.72), (0.07, 0.07, 2.38), mats["metal"], col)
    _add_box("Mini_Sky", (-10.5, 0.0, 2.0), (0.2, 18.0, 10.0), mats["sky"], col)
    if not bright:
        # Subtle diagonal rain streaks outside the storefront glass
        for ri in range(10):
            ry = -2.2 + ri * 0.52
            rz = 0.95 + (ri % 3) * 0.55
            _add_box(f"Mini_Rain_{ri}", (-3.65, ry, rz), (0.015, 0.015, 0.42), mats["rain"], col, rot_deg=(14, 0, 0))
    prop_count += 4

    # 3. Ceiling Fluorescent Lights & CCTV Camera in corner
    _add_box("Mini_LightBar1", (-0.65, 0.45, 3.12), (1.45, 0.14, 0.06), mats["neon_dim"], col)
    _add_box("Mini_LightBar2", (0.75, 0.65, 3.12), (1.45, 0.14, 0.06), mats["neon_tube"], col)
    # Ceiling-mounted CCTV camera + glowing red REC dot
    _add_box("Mini_CctvMount", (1.65, 2.38, 2.66), (0.08, 0.16, 0.08), mats["metal"], col)
    _add_box("Mini_CctvBody", (1.60, 2.24, 2.60), (0.18, 0.28, 0.14), mats["shelf_white"], col, rot_deg=(-22, 0, 28), bevel=0.01)
    _add_cyl("Mini_CctvLens", (1.53, 2.10, 2.55), 0.045, 0.08, mats["metal"], col, rot_deg=(68, 0, 28))
    _add_box("Mini_CctvLed", (1.50, 2.13, 2.62), (0.025, 0.025, 0.025), mats["rec_led"], col)
    prop_count += 3

    # 4. Left-Back Beverage Chiller / Glass Fridge
    fx, fy = -1.78, 2.22
    _add_box("Mini_FridgeBody", (fx, fy, 1.05), (1.06, 0.62, 2.10), mats["fridge_body"], col, bevel=0.015)
    _add_box("Mini_FridgeHeader", (fx, fy - 0.30, 1.98), (1.00, 0.05, 0.22), mats["accent_red"], col)
    _add_box("Mini_FridgeGlow", (fx, fy - 0.26, 0.98), (0.90, 0.04, 1.66), mats["fridge_glow"], col)
    for fz in (0.42, 0.84, 1.26, 1.64):
        _add_box(f"Mini_FridgeShelf_{fz}", (fx, fy - 0.22, fz), (0.92, 0.18, 0.03), mats["metal"], col)
        # Bottles inside chiller (sparse when dim, full when bright)
        xs = (-0.32, -0.16, 0.0, 0.16, 0.32) if bright else (-0.28, 0.18)
        b_mats = [mats["box_b"], mats["box_g"], mats["box_r"], mats["box_y"], mats["box_o"]]
        for bi, bx in enumerate(xs):
            _add_cyl(f"Mini_Bottle_{fz}_{bi}", (fx + bx, fy - 0.24, fz + 0.12), 0.038, 0.21, b_mats[(bi + int(fz * 10)) % len(b_mats)], col)
    prop_count += 4

    # 5. Center-Back Minimarket Gondola Shelf (sparse when dim -> packed when bright!)
    sx, sy = -0.35, 2.25
    _add_box("Mini_GondolaBack", (sx, sy + 0.18, 0.92), (1.42, 0.06, 1.84), mats["shelf_white"], col)
    _add_box("Mini_GondolaTop", (sx, sy, 1.84), (1.44, 0.42, 0.06), mats["wall_teal"], col)
    prod_mats = [mats["box_r"], mats["box_y"], mats["box_b"], mats["box_g"], mats["box_o"]]
    for si, sz in enumerate((0.28, 0.68, 1.08, 1.48)):
        _add_box(f"Mini_ShelfDeck_{si}", (sx, sy, sz), (1.40, 0.38, 0.04), mats["shelf_white"], col)
        _add_box(f"Mini_PriceStrip_{si}", (sx, sy - 0.195, sz), (1.40, 0.015, 0.042), mats["accent_red"], col)
        if bright:
            for pi in range(6):
                px = sx - 0.54 + pi * 0.215
                ph = 0.22 + ((pi + si) % 3) * 0.04
                _add_box(
                    f"Mini_Prod_{si}_{pi}",
                    (px, sy - 0.04, sz + 0.02 + ph / 2),
                    (0.15, 0.14, ph),
                    prod_mats[(pi + si) % len(prod_mats)],
                    col,
                    bevel=0.006,
                )
        else:
            # Nearly empty shelves — only 1-2 lonely items per shelf
            if si in (1, 3):
                px = sx - 0.42 + si * 0.28
                _add_box(
                    f"Mini_LonelyProd_{si}",
                    (px, sy - 0.04, sz + 0.13),
                    (0.14, 0.13, 0.22),
                    prod_mats[si % len(prod_mats)],
                    col,
                    bevel=0.006,
                )
    prop_count += 5

    # 6. Checkout Counter (Meja Kasir) + Cash Register + Counter Props + Wall Monitor
    cx, cy = 1.05, 1.38
    _add_box("Mini_CounterBase", (cx, cy, 0.46), (1.58, 0.64, 0.92), mats["wall_teal"], col, bevel=0.012)
    _add_box("Mini_CounterTop", (cx, cy, 0.94), (1.66, 0.70, 0.06), mats["wood"], col, bevel=0.01)
    _add_box("Mini_CounterStripe", (cx, cy - 0.33, 0.72), (1.56, 0.02, 0.08), mats["accent_yellow"], col)
    # Cash register (Laci Kasir)
    _add_box("Mini_RegDrawer", (cx - 0.25, cy - 0.04, 1.04), (0.44, 0.36, 0.14), mats["metal"], col, bevel=0.008)
    _add_box("Mini_RegBody", (cx - 0.25, cy + 0.02, 1.22), (0.36, 0.28, 0.24), mats["shelf_white"], col, bevel=0.01)
    _add_box("Mini_RegScreen", (cx - 0.25, cy - 0.12, 1.26), (0.24, 0.02, 0.10), mats["reg_screen"], col)
    # Small counter items (salt bag + matchbox + ledger book)
    _add_box("Mini_Ledger", (cx + 0.38, cy - 0.06, 0.99), (0.28, 0.22, 0.04), mats["box_r"], col, rot_deg=(0, 0, -14))
    _add_box("Mini_SaltBag", (cx + 0.10, cy - 0.12, 1.05), (0.14, 0.08, 0.16), mats["paper"], col, bevel=0.01)
    _add_box("Mini_Matchbox", (cx + 0.24, cy - 0.16, 0.99), (0.08, 0.06, 0.03), mats["box_y"], col)
    # Wall screen / monitor behind counter
    _add_box("Mini_ScreenFrame", (1.28, 2.52, 1.54), (1.24, 0.06, 0.72), mats["metal"], col, bevel=0.01)
    wall_screen = _add_textured_plane("Mini_ScreenDisplay", (1.28, 2.48, 1.54), 1.14, 0.62, mats["screen"], col)
    prop_count += 6

    # 7. Foreground Side Racks (for rich 3D depth & bokeh framing!)
    _add_box("FG_LeftRack", (-1.85, -1.30, 0.68), (0.58, 0.42, 1.36), mats["shelf_white"], col, rot_deg=(0, 0, 12))
    _add_box("FG_LeftSnack", (-1.80, -1.25, 1.48), (0.26, 0.18, 0.24), mats["box_y"], col, rot_deg=(0, 0, 16))
    _add_box("FG_RightBasket", (1.78, -1.18, 0.42), (0.52, 0.48, 0.84), mats["accent_red"], col, rot_deg=(0, 0, -14))
    prop_count += 3

    _setup_minimarket_lighting(scene, col, mode="bright" if bright else "dim")

    return {
        "name": "minimarket_bright" if bright else "minimarket_dim",
        "collection": col,
        "positions": MINIMARKET_POSITIONS,
        "wall_screen": wall_screen,
        "prop_count": prop_count,
    }


def _load_minimarket_cctv_set() -> dict:
    """Build moody backroom CCTV monitoring room for Berkah Mart climax & twist."""
    bpy, _, _, _, _ = _require_bpy()
    scene = bpy.context.scene
    col = bpy.data.collections.new("Set_MinimarketCCTV")
    scene.collection.children.link(col)

    tex_paths = _ensure_minimarket_textures()

    mats = {
        "floor": _make_lit_mat("Mat_CctvFloor", (0.34, 0.36, 0.40, 1.0), roughness=0.72),
        "wall": _make_lit_mat("Mat_CctvWall", (0.42, 0.46, 0.52, 1.0), roughness=0.88),
        "wall_dark": _make_lit_mat("Mat_CctvWallDark", (0.20, 0.24, 0.30, 1.0), roughness=0.88),
        "metal": _make_lit_mat("Mat_CctvMetal", PALETTE["charcoal_metal"], roughness=0.38, metallic=0.40),
        "wood": _make_lit_mat("Mat_CctvWood", PALETTE["walnut_wood"], roughness=0.55),
        "cardboard": _make_lit_mat("Mat_Cardboard", (0.68, 0.52, 0.34, 1.0), roughness=0.88),
        "tape": _make_lit_mat("Mat_Tape", (0.86, 0.74, 0.44, 1.0), roughness=0.65),
        "screen": _make_image_mat("Mat_CctvBigScreen", tex_paths["cctv_crowded"], emissive_strength=1.55),
        "glass_dark": _make_lit_mat("Mat_BackGlass", (0.04, 0.07, 0.11, 1.0), roughness=0.08, metallic=0.15),
        "rec_led": _make_emissive_mat("Mat_CctvLed", (1.0, 0.16, 0.14, 1.0), strength=4.5),
        "bulb_glow": _make_emissive_mat("Mat_BackBulb", (1.0, 0.84, 0.56, 1.0), strength=3.2),
        "paper": _make_lit_mat("Mat_CctvPaper", PALETTE["paper"], roughness=0.80),
        "mug": _make_lit_mat("Mat_CctvMug", (0.82, 0.30, 0.24, 1.0), roughness=0.35),
    }

    prop_count = 0

    # 1. Compact backroom architecture
    _add_box("C_Floor", (0.0, 0.0, -0.05), (6.4, 6.4, 0.10), mats["floor"], col)
    _add_box("C_BackWall", (0.0, 2.25, 1.60), (6.2, 0.16, 3.2), mats["wall"], col)
    _add_box("C_LeftWall", (-2.60, 0.0, 1.60), (0.16, 6.2, 3.2), mats["wall_dark"], col)
    _add_box("C_RightWall", (2.60, 0.0, 1.60), (0.16, 6.2, 3.2), mats["wall_dark"], col)
    _add_box("C_Ceiling", (0.0, 0.0, 3.15), (6.4, 6.4, 0.12), mats["wall_dark"], col)
    # Hanging dim ceiling bulb
    _add_cyl("C_BulbCord", (-0.65, -0.45, 2.95), 0.012, 0.38, mats["metal"], col)
    _add_cyl("C_Bulb", (-0.65, -0.45, 2.74), 0.075, 0.10, mats["bulb_glow"], col)
    prop_count += 4

    # 2. CCTV Desk + HERO LARGE WALL MONITOR (wall_screen)
    _add_box("C_DeskTop", (0.0, 1.68, 0.78), (2.15, 0.72, 0.06), mats["wood"], col, bevel=0.008)
    _add_box("C_DeskLegL", (-0.98, 1.68, 0.38), (0.08, 0.64, 0.76), mats["metal"], col)
    _add_box("C_DeskLegR", (0.98, 1.68, 0.38), (0.08, 0.64, 0.76), mats["metal"], col)
    # Big CCTV monitor on back wall right above desk (hero visual focal point!)
    _add_box("C_MonitorBezel", (0.0, 2.12, 1.48), (1.88, 0.08, 1.10), mats["metal"], col, bevel=0.012)
    wall_screen = _add_textured_plane("C_MonitorDisplay", (0.0, 2.07, 1.48), 1.76, 0.99, mats["screen"], col)
    _add_box("C_MonitorLed", (0.82, 2.07, 0.96), (0.03, 0.02, 0.03), mats["rec_led"], col)
    # DVR recorder box, keyboard, papers, coffee mug on desk
    _add_box("C_DvrBox", (-0.58, 1.66, 0.87), (0.44, 0.30, 0.12), mats["metal"], col, bevel=0.006)
    _add_box("C_DvrLed", (-0.72, 1.50, 0.87), (0.03, 0.01, 0.02), mats["rec_led"], col)
    _add_box("C_Keyboard", (0.05, 1.52, 0.82), (0.48, 0.18, 0.025), mats["metal"], col)
    _add_box("C_Papers", (0.62, 1.58, 0.82), (0.28, 0.34, 0.02), mats["paper"], col, rot_deg=(0, 0, 14))
    _add_cyl("C_Mug", (0.78, 1.46, 0.87), 0.048, 0.11, mats["mug"], col)
    prop_count += 6

    # 3. Stacked Cardboard Stock Boxes & Metal Storage Rack (left & right)
    _add_box("C_Box1", (-1.68, 1.65, 0.28), (0.58, 0.54, 0.56), mats["cardboard"], col, rot_deg=(0, 0, 8), bevel=0.008)
    _add_box("C_Box1Tape", (-1.68, 1.65, 0.562), (0.58, 0.08, 0.006), mats["tape"], col, rot_deg=(0, 0, 8))
    _add_box("C_Box2", (-1.62, 1.62, 0.80), (0.50, 0.46, 0.48), mats["cardboard"], col, rot_deg=(0, 0, -6), bevel=0.008)
    _add_box("C_Box3", (-1.75, 0.85, 0.24), (0.54, 0.52, 0.48), mats["cardboard"], col, rot_deg=(0, 0, -14), bevel=0.008)
    # Dark interior window pane on right wall (pantulan kaca gelap!)
    _add_box("C_WinFrame", (1.68, 2.14, 1.48), (1.02, 0.08, 1.12), mats["metal"], col, bevel=0.01)
    _add_box("C_WinGlass", (1.68, 2.11, 1.48), (0.92, 0.03, 1.02), mats["glass_dark"], col)
    # Foreground boxes for depth layering
    _add_box("FG_CctvBoxL", (-1.52, -1.25, 0.44), (0.56, 0.50, 0.88), mats["cardboard"], col, rot_deg=(0, 0, 15))
    _add_box("FG_CctvBoxR", (1.58, -1.18, 0.36), (0.52, 0.48, 0.72), mats["cardboard"], col, rot_deg=(0, 0, -12))
    prop_count += 7

    _setup_minimarket_lighting(scene, col, mode="cctv")

    return {
        "name": "minimarket_cctv",
        "collection": col,
        "positions": MINIMARKET_POSITIONS,
        "wall_screen": wall_screen,
        "prop_count": prop_count,
    }


def _load_waralaba_street_set() -> dict:
    """Build street view across from a huge bright rival franchise ('WARALABA') vs dim Berkah Mart."""
    bpy, _, _, _, _ = _require_bpy()
    scene = bpy.context.scene
    col = bpy.data.collections.new("Set_WaralabaStreet")
    scene.collection.children.link(col)

    props_dir = PROJECT_ROOT / "assets" / "props"
    props_dir.mkdir(parents=True, exist_ok=True)
    w_sign_path = props_dir / "waralaba_sign.png"
    c = _PixelCanvas(384, 96, (0.08, 0.22, 0.56, 1.0))
    c.rect(0, 0, 384, 14, (0.94, 0.20, 0.18, 1.0))
    c.rect(0, 82, 384, 96, (0.98, 0.82, 0.18, 1.0))
    c.draw_text("WARALABA", 34, 24, 5, (1.0, 0.98, 0.92, 1.0))
    c.draw_text("MEGA 24J", 282, 34, 2, (0.98, 0.86, 0.28, 1.0))
    c.to_blender_image("Tex_WaralabaSign", w_sign_path)

    mats = {
        "asphalt": _make_lit_mat("Mat_WAsphalt", (0.14, 0.15, 0.18, 1.0), roughness=0.85),
        "lane": _make_lit_mat("Mat_WLane", (0.86, 0.86, 0.84, 1.0), roughness=0.65),
        "sidewalk": _make_lit_mat("Mat_WSidewalk", (0.46, 0.48, 0.52, 1.0), roughness=0.78),
        "wall_w": _make_lit_mat("Mat_WWall", (0.92, 0.94, 0.98, 1.0), roughness=0.60),
        "blue_w": _make_lit_mat("Mat_WBlue", (0.10, 0.30, 0.72, 1.0), roughness=0.50),
        "red_w": _make_lit_mat("Mat_WRed", (0.90, 0.20, 0.18, 1.0), roughness=0.50),
        "yellow_w": _make_lit_mat("Mat_WYellow", (0.98, 0.80, 0.18, 1.0), roughness=0.50),
        "glass_glow": _make_emissive_mat("Mat_WGlassGlow", (0.94, 0.97, 1.0, 1.0), strength=2.6),
        "sign_w": _make_image_mat("Mat_WSign", w_sign_path, emissive_strength=2.2),
        "metal": _make_lit_mat("Mat_WMetal", PALETTE["charcoal_metal"], roughness=0.40, metallic=0.35),
        "sky": _make_emissive_mat("Mat_WSky", (0.07, 0.12, 0.24, 1.0), strength=0.9),
        "shelf_prod": _make_lit_mat("Mat_WProd", (0.94, 0.44, 0.24, 1.0), roughness=0.50),
        "shelf_prod2": _make_lit_mat("Mat_WProd2", (0.24, 0.68, 0.42, 1.0), roughness=0.50),
        "pole_lamp": _make_emissive_mat("Mat_WPoleLamp", (1.0, 0.86, 0.56, 1.0), strength=4.2),
    }

    # Street & sidewalks
    _add_box("W_Road", (0.0, 0.6, -0.05), (10.0, 9.0, 0.10), mats["asphalt"], col)
    _add_box("W_SidewalkNear", (0.0, -0.65, 0.02), (10.0, 2.2, 0.08), mats["sidewalk"], col)
    _add_box("W_SidewalkFar", (0.0, 2.35, 0.02), (10.0, 1.6, 0.08), mats["sidewalk"], col)
    for lx in (-2.4, -0.8, 0.8, 2.4):
        _add_box(f"W_Lane_{lx}", (lx, 0.95, 0.004), (0.85, 0.10, 0.008), mats["lane"], col)
    _add_box("W_Sky", (0.0, 8.5, 3.0), (20.0, 0.2, 10.0), mats["sky"], col)

    # Huge bright rival franchise building across the street (+Y)
    _add_box("W_BldgBody", (0.25, 3.35, 1.75), (4.6, 1.4, 3.5), mats["wall_w"], col)
    _add_box("W_FasciaBlue", (0.25, 2.60, 2.95), (4.7, 0.14, 0.88), mats["blue_w"], col)
    _add_box("W_FasciaRed", (0.25, 2.58, 2.48), (4.7, 0.16, 0.12), mats["red_w"], col)
    _add_box("W_FasciaYellow", (0.25, 2.58, 2.36), (4.7, 0.16, 0.08), mats["yellow_w"], col)
    _add_textured_plane("W_SignPlane", (0.25, 2.50, 2.95), 3.4, 0.82, mats["sign_w"], col)

    # Bright illuminated glass storefront + visible packed shelves inside
    _add_box("W_StoreWindow", (0.25, 2.66, 1.15), (3.8, 0.06, 2.05), mats["glass_glow"], col)
    for mx in (-1.4, -0.2, 1.0, 2.0):
        _add_box(f"W_WinMullion_{mx}", (mx, 2.62, 1.15), (0.07, 0.08, 2.10), mats["metal"], col)
    for sz in (0.55, 1.05, 1.55):
        _add_box(f"W_ShelfHint_{sz}", (0.25, 2.59, sz), (2.8, 0.04, 0.14), mats["shelf_prod" if int(sz * 10) % 2 else "shelf_prod2"], col)

    # Streetlamp on sidewalk
    _add_cyl("W_Pole", (-1.55, 1.65, 1.65), 0.045, 3.3, mats["metal"], col)
    _add_box("W_PoleArm", (-1.28, 1.65, 3.22), (0.62, 0.06, 0.06), mats["metal"], col)
    _add_box("W_PoleBulb", (-1.02, 1.65, 3.16), (0.20, 0.12, 0.05), mats["pole_lamp"], col)

    _setup_minimarket_lighting(scene, col, mode="dim")
    return {
        "name": "waralaba_street",
        "collection": col,
        "positions": MINIMARKET_POSITIONS,
        "wall_screen": None,
        "prop_count": 18,
    }


KAMPUNG_POSITIONS = {
    "pos_1": {"location": (0.0, 0.0, 0.0), "rotation_z": 0.0},
    "pos_2": {"location": (-0.65, 0.9, 0.0), "rotation_z": -14.0},
    "pos_3": {"location": (0.65, 1.2, 0.0), "rotation_z": 14.0},
}


def _ensure_kampung_textures() -> dict[str, Path]:
    props_dir = PROJECT_ROOT / "assets" / "props"
    props_dir.mkdir(parents=True, exist_ok=True)
    out: dict[str, Path] = {}

    # 1. Alley street sign: GANG MELATI RT 04
    sign_p = props_dir / "kampung_gang_sign.png"
    c = _PixelCanvas(320, 96, (0.09, 0.42, 0.24, 1.0))
    c.rect(4, 4, 316, 92, (0.09, 0.42, 0.24, 1.0))
    c.rect(8, 8, 312, 14, (0.96, 0.96, 0.94, 1.0))
    c.rect(8, 82, 312, 88, (0.96, 0.96, 0.94, 1.0))
    c.draw_text("GANG MELATI", 28, 22, 3, (1.0, 0.99, 0.95, 1.0))
    c.draw_text("RT 04 / RW 02", 64, 54, 2, (0.98, 0.88, 0.34, 1.0))
    c.to_blender_image("Tex_KampungGangSign", sign_p)
    out["gang_sign"] = sign_p

    # 2. Bakso cart sign: BAKSO MAS JOKO
    bakso_p = props_dir / "kampung_bakso_sign.png"
    c2 = _PixelCanvas(320, 112, (0.96, 0.78, 0.16, 1.0))
    c2.rect(0, 0, 320, 18, (0.86, 0.16, 0.14, 1.0))
    c2.rect(0, 94, 320, 112, (0.86, 0.16, 0.14, 1.0))
    c2.draw_text("BAKSO", 66, 26, 4, (0.82, 0.10, 0.10, 1.0))
    c2.draw_text("MAS JOKO", 76, 66, 2, (0.14, 0.14, 0.18, 1.0))
    c2.to_blender_image("Tex_KampungBaksoSign", bakso_p)
    out["bakso_sign"] = bakso_p

    return out


def _setup_kampung_lighting(scene, col, freeze: bool = False):
    bpy, _, _, _, _ = _require_bpy()
    if scene.world is None:
        scene.world = bpy.data.worlds.new("World")
    scene.world.use_nodes = True
    w_nodes = scene.world.node_tree.nodes
    w_bg = w_nodes.get("Background")
    if w_bg is not None:
        if freeze:
            w_bg.inputs[0].default_value = _rgba_lin((0.12, 0.30, 0.56, 1.0))
            w_bg.inputs[1].default_value = 0.85
        else:
            w_bg.inputs[0].default_value = _rgba_lin((0.88, 0.52, 0.32, 1.0))
            w_bg.inputs[1].default_value = 0.72

    # Key sun light (golden sunset vs cool cyan time-freeze)
    sun_data = bpy.data.lights.new("Kampung_SunKey", type="SUN")
    if freeze:
        sun_data.color = (0.58, 0.86, 1.0)
        sun_data.energy = 2.6
    else:
        sun_data.color = (1.0, 0.72, 0.42)
        sun_data.energy = 3.8
    sun_data.angle = math.radians(6.5)
    sun_obj = bpy.data.objects.new("Kampung_SunKey", sun_data)
    sun_obj.rotation_euler = (math.radians(52), math.radians(-18), math.radians(32))
    col.objects.link(sun_obj)

    # Cool sky / alley bounce fill
    fill_data = bpy.data.lights.new("Kampung_SkyFill", type="AREA")
    fill_data.shape = "RECTANGLE"
    fill_data.size = 4.5
    fill_data.size_y = 6.0
    if freeze:
        fill_data.color = (0.35, 0.78, 1.0)
        fill_data.energy = 110.0
    else:
        fill_data.color = (0.62, 0.76, 1.0)
        fill_data.energy = 95.0
    fill_obj = bpy.data.objects.new("Kampung_SkyFill", fill_data)
    fill_obj.location = (0.2, 1.5, 4.2)
    fill_obj.rotation_euler = (math.radians(10), 0.0, 0.0)
    col.objects.link(fill_obj)

    # Warm front fill so chibi faces & foreground props pop cleanly
    front_data = bpy.data.lights.new("Kampung_FrontFill", type="AREA")
    front_data.shape = "RECTANGLE"
    front_data.size = 3.2
    front_data.size_y = 2.6
    if freeze:
        front_data.color = (0.52, 0.88, 1.0)
        front_data.energy = 75.0
    else:
        front_data.color = (1.0, 0.84, 0.64)
        front_data.energy = 70.0
    front_obj = bpy.data.objects.new("Kampung_FrontFill", front_data)
    front_obj.location = (0.0, -3.0, 2.2)
    front_obj.rotation_euler = (math.radians(74), 0.0, 0.0)
    col.objects.link(front_obj)

    # Warm porch lamps along alley
    for idx, (lx, ly) in enumerate(((-1.65, 0.2), (1.65, 2.4), (-1.65, 4.6))):
        p_data = bpy.data.lights.new(f"Kampung_PorchLight_{idx}", type="POINT")
        p_data.color = (0.40, 0.86, 1.0) if freeze else (1.0, 0.74, 0.36)
        p_data.energy = 38.0 if freeze else 45.0
        p_data.shadow_soft_size = 0.25
        p_obj = bpy.data.objects.new(f"Kampung_PorchLight_{idx}", p_data)
        p_obj.location = (lx, ly, 2.35)
        col.objects.link(p_obj)

    if hasattr(scene.eevee, "use_raytracing"):
        scene.eevee.use_raytracing = True
    if hasattr(scene.eevee, "use_shadows"):
        scene.eevee.use_shadows = True
    if hasattr(scene.eevee, "use_shadow_jitter_viewport"):
        scene.eevee.use_shadow_jitter_viewport = True

    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Punchy"
    except Exception:
        scene.view_settings.view_transform = "Standard"
        scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.15 if freeze else 0.10

    # Subtle bloom compositor (Blender 4.x / 5.x compatible)
    scene.use_nodes = True
    nt = getattr(scene, "node_tree", None)
    if nt is None and hasattr(scene, "compositing_node_group"):
        if scene.compositing_node_group is None:
            scene.compositing_node_group = bpy.data.node_groups.new("KampungCompositor", "CompositorNodeTree")
        nt = scene.compositing_node_group
    if nt is not None:
        nt.nodes.clear()
        rl = nt.nodes.new("CompositorNodeRLayers")
        glare = nt.nodes.new("CompositorNodeGlare")
        if hasattr(glare, "glare_type"):
            glare.glare_type = "FOG_GLOW"
        if hasattr(glare, "quality"):
            glare.quality = "MEDIUM"
        if hasattr(glare, "threshold"):
            glare.threshold = 1.10 if freeze else 1.40
        if hasattr(glare, "mix"):
            glare.mix = -0.58 if freeze else -0.74
        if hasattr(glare, "size"):
            glare.size = 7
        comp = nt.nodes.new("CompositorNodeComposite") if "CompositorNodeComposite" in dir(bpy.types) else None
        if comp is not None:
            nt.links.new(rl.outputs["Image"], glare.inputs["Image"])
            nt.links.new(glare.outputs["Image"], comp.inputs["Image"])


def _add_kampung_cat(col, mats, loc=(1.42, 1.65, 1.18), rot_z_deg=-70.0, frozen: bool = False):
    """Add a cute stylized 3D orange-tabby cat perched on top of the fence."""
    bpy, _, _, _, _ = _require_bpy()
    root = bpy.data.objects.new("Kampung_Cat_Root", None)
    root.location = loc
    root.rotation_euler = (0.0, math.radians(-12 if frozen else 0), math.radians(rot_z_deg))
    col.objects.link(root)

    def _attach(obj):
        obj.parent = root
        return obj

    _attach(_add_sphere_fruit("Cat_Body", (0.0, 0.0, 0.08), (0.14, 0.09, 0.09), mats["cat_orange"], col))
    _attach(_add_sphere_fruit("Cat_Head", (0.13, 0.0, 0.16), (0.085, 0.08, 0.08), mats["cat_orange"], col))
    _attach(_add_box("Cat_EarL", (0.14, 0.05, 0.23), (0.03, 0.025, 0.05), mats["cat_orange"], col, rot_deg=(12, 0, 0)))
    _attach(_add_box("Cat_EarR", (0.14, -0.05, 0.23), (0.03, 0.025, 0.05), mats["cat_orange"], col, rot_deg=(-12, 0, 0)))
    _attach(_add_sphere_fruit("Cat_EyeL", (0.20, 0.032, 0.175), (0.015, 0.015, 0.018), mats["dark_ink"], col))
    _attach(_add_sphere_fruit("Cat_EyeR", (0.20, -0.032, 0.175), (0.015, 0.015, 0.018), mats["dark_ink"], col))
    _attach(_add_cyl("Cat_Tail", (-0.15, 0.0, 0.16), 0.018, 0.20, mats["cat_orange"], col, rot_deg=(0, -35, 0)))
    for i, (px, py) in enumerate(((0.08, 0.045), (0.08, -0.045), (-0.08, 0.045), (-0.08, -0.045))):
        _attach(_add_cyl(f"Cat_Leg_{i}", (px, py, 0.02), 0.02, 0.09, mats["cat_cream"], col))


def _add_kampung_kite(col, mats, loc=(0.45, 5.2, 3.65)):
    """Add a colorful Indonesian diamond kite (layang-layang) suspended in the sky."""
    bpy, _, _, _, _ = _require_bpy()
    root = bpy.data.objects.new("Kampung_Kite_Root", None)
    root.location = loc
    root.rotation_euler = (math.radians(78), math.radians(-18), math.radians(12))
    col.objects.link(root)

    def _attach(obj):
        obj.parent = root
        return obj

    _attach(_add_box("Kite_DiamondA", (0.0, 0.0, 0.0), (0.48, 0.48, 0.02), mats["kite_red"], col, rot_deg=(0, 0, 45)))
    _attach(_add_box("Kite_DiamondB", (0.0, 0.0, 0.012), (0.28, 0.28, 0.015), mats["kite_yellow"], col, rot_deg=(0, 0, 45)))
    _attach(_add_box("Kite_FrameV", (0.0, 0.0, -0.012), (0.02, 0.72, 0.02), mats["wood_dark"], col))
    _attach(_add_box("Kite_FrameH", (0.0, 0.0, -0.012), (0.68, 0.02, 0.02), mats["wood_dark"], col))
    for i in range(4):
        _attach(_add_box(f"Kite_Tail_{i}", (-0.06 * i, -0.44 - 0.16 * i, 0.0), (0.10, 0.06, 0.015), mats["kite_yellow" if i % 2 == 0 else "kite_red"], col, rot_deg=(0, 0, 18 * i)))


def _add_3d_hourglass(col, mats, loc=(0.05, 0.35, 0.12), rot_deg=(78, 12, 24), glowing: bool = True):
    """Add a detailed 3D hero hourglass (used when dropped on the road or close-up)."""
    bpy, _, _, _, _ = _require_bpy()
    root = bpy.data.objects.new("Kampung_Hourglass_Root", None)
    root.location = loc
    root.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    col.objects.link(root)

    def _attach(obj):
        obj.parent = root
        return obj

    sand_mat = mats["cyan_glow"] if glowing else mats["concrete"]
    _attach(_add_cyl("HG_CapTop", (0.0, 0.0, 0.14), 0.09, 0.026, mats["wood_warm"], col))
    _attach(_add_cyl("HG_CapBot", (0.0, 0.0, -0.14), 0.09, 0.026, mats["wood_warm"], col))
    _attach(_add_cyl("HG_GlassTop", (0.0, 0.0, 0.065), 0.072, 0.12, mats["glass_cyan"], col))
    _attach(_add_cyl("HG_GlassBot", (0.0, 0.0, -0.065), 0.072, 0.12, mats["glass_cyan"], col))
    _attach(_add_sphere_fruit("HG_SandTop", (0.0, 0.0, 0.055), (0.056, 0.056, 0.05), sand_mat, col))
    _attach(_add_sphere_fruit("HG_SandBot", (0.0, 0.0, -0.075), (0.058, 0.058, 0.052), sand_mat, col))
    for i, ang in enumerate((0, 120, 240)):
        rx = 0.078 * math.cos(math.radians(ang))
        ry = 0.078 * math.sin(math.radians(ang))
        _attach(_add_cyl(f"HG_Pillar_{i}", (rx, ry, 0.0), 0.009, 0.27, mats["wood_warm"], col))

    if glowing:
        p_data = bpy.data.lights.new("HG_BlueGlowLight", type="POINT")
        p_data.color = (0.18, 0.82, 1.0)
        p_data.energy = 32.0
        p_data.shadow_soft_size = 0.12
        p_obj = bpy.data.objects.new("HG_BlueGlowLight", p_data)
        p_obj.location = (loc[0], loc[1], loc[2] + 0.12)
        col.objects.link(p_obj)


def _load_kampung_gang_set(mode: str = "sunset") -> dict:
    """Build a rich 3D Indonesian narrow kampung alley (gang padat) at sunset or time-freeze."""
    bpy, _, _, _, _ = _require_bpy()
    scene = bpy.context.scene
    freeze = (mode == "freeze")
    col = bpy.data.collections.new(f"Set_KampungGang_{mode}")
    scene.collection.children.link(col)

    tex = _ensure_kampung_textures()

    mats = {
        "road": _make_lit_mat("Mat_KGRoad", (0.34, 0.33, 0.34, 1.0), roughness=0.88),
        "curb": _make_lit_mat("Mat_KGCurb", (0.50, 0.48, 0.46, 1.0), roughness=0.82),
        "wall_cream": _make_lit_mat("Mat_KGWallCream", (0.92, 0.85, 0.72, 1.0), roughness=0.82),
        "wall_sage": _make_lit_mat("Mat_KGWallSage", (0.64, 0.78, 0.68, 1.0), roughness=0.82),
        "wall_peach": _make_lit_mat("Mat_KGWallPeach", (0.90, 0.68, 0.56, 1.0), roughness=0.82),
        "wall_yellow": _make_lit_mat("Mat_KGWallYellow", (0.94, 0.82, 0.48, 1.0), roughness=0.82),
        "roof_tile": _make_lit_mat("Mat_KGRoof", (0.66, 0.24, 0.14, 1.0), roughness=0.72),
        "wood_warm": _make_lit_mat("Mat_KGWoodWarm", (0.52, 0.32, 0.16, 1.0), roughness=0.68),
        "wood_dark": _make_lit_mat("Mat_KGWoodDark", (0.30, 0.18, 0.10, 1.0), roughness=0.72),
        "fence_wood": _make_lit_mat("Mat_KGFence", (0.62, 0.44, 0.26, 1.0), roughness=0.74),
        "metal": _make_lit_mat("Mat_KGMetal", (0.24, 0.26, 0.30, 1.0), roughness=0.38, metallic=0.45),
        "steel": _make_lit_mat("Mat_KGSteel", (0.78, 0.80, 0.84, 1.0), roughness=0.22, metallic=0.85),
        "cart_blue": _make_lit_mat("Mat_KGCartBlue", (0.14, 0.44, 0.76, 1.0), roughness=0.52),
        "glass_clear": _make_lit_mat("Mat_KGGlass", (0.76, 0.88, 0.94, 1.0), roughness=0.14),
        "glass_cyan": _make_emissive_mat("Mat_KGGlassCyan", (0.35, 0.86, 1.0, 1.0), strength=1.4),
        "cyan_glow": _make_emissive_mat("Mat_KGCyanGlow", (0.16, 0.84, 1.0, 1.0), strength=4.2),
        "water_drop": _make_emissive_mat("Mat_KGWaterDrop", (0.58, 0.90, 1.0, 1.0), strength=2.4 if freeze else 1.4),
        "window_glow": _make_emissive_mat("Mat_KGWinGlow", (0.45, 0.82, 1.0, 1.0) if freeze else (1.0, 0.78, 0.40, 1.0), strength=1.9),
        "porch_bulb": _make_emissive_mat("Mat_KGPorchBulb", (0.50, 0.90, 1.0, 1.0) if freeze else (1.0, 0.84, 0.46, 1.0), strength=3.6),
        "sky_backdrop": _make_emissive_mat("Mat_KGSky", (0.08, 0.22, 0.48, 1.0) if freeze else (0.94, 0.50, 0.26, 1.0), strength=1.15),
        "sky_upper": _make_emissive_mat("Mat_KGSkyUp", (0.05, 0.14, 0.34, 1.0) if freeze else (0.42, 0.36, 0.62, 1.0), strength=1.0),
        "leaf": _make_lit_mat("Mat_KGLeaf", (0.22, 0.56, 0.28, 1.0), roughness=0.62),
        "pot": _make_lit_mat("Mat_KGPot", (0.72, 0.34, 0.20, 1.0), roughness=0.72),
        "cloth_red": _make_lit_mat("Mat_KGClothRed", (0.86, 0.24, 0.24, 1.0), roughness=0.80),
        "cloth_blue": _make_lit_mat("Mat_KGClothBlue", (0.24, 0.54, 0.88, 1.0), roughness=0.80),
        "cloth_yellow": _make_lit_mat("Mat_KGClothYellow", (0.95, 0.80, 0.22, 1.0), roughness=0.80),
        "cloth_white": _make_lit_mat("Mat_KGClothWhite", (0.95, 0.94, 0.90, 1.0), roughness=0.82),
        "cloth_green": _make_lit_mat("Mat_KGClothGreen", (0.26, 0.68, 0.44, 1.0), roughness=0.80),
        "cat_orange": _make_lit_mat("Mat_KGCatOrange", (0.92, 0.50, 0.16, 1.0), roughness=0.72),
        "cat_cream": _make_lit_mat("Mat_KGCatCream", (0.96, 0.88, 0.74, 1.0), roughness=0.75),
        "dark_ink": _make_emissive_mat("Mat_KGInk", (0.06, 0.06, 0.08, 1.0), strength=0.4),
        "kite_red": _make_lit_mat("Mat_KGKiteRed", (0.92, 0.20, 0.22, 1.0), roughness=0.55),
        "kite_yellow": _make_lit_mat("Mat_KGKiteYellow", (0.98, 0.84, 0.18, 1.0), roughness=0.55),
        "concrete": _make_lit_mat("Mat_KGConcrete", (0.48, 0.48, 0.50, 1.0), roughness=0.85),
        "gang_sign": _make_image_mat("Mat_KGGangSign", tex["gang_sign"], emissive_strength=0.35),
        "bakso_sign": _make_image_mat("Mat_KGBaksoSign", tex["bakso_sign"], emissive_strength=0.35),
    }

    # Alley ground & side drainage curbs
    _add_box("KG_Road", (0.0, 2.5, -0.05), (4.6, 16.0, 0.10), mats["road"], col)
    _add_box("KG_CurbL", (-1.58, 2.5, 0.04), (0.32, 15.0, 0.08), mats["curb"], col)
    _add_box("KG_CurbR", (1.58, 2.5, 0.04), (0.32, 15.0, 0.08), mats["curb"], col)

    # Sunset / time-freeze layered sky backdrop at far end of alley
    _add_box("KG_SkyHorizon", (0.0, 11.2, 2.2), (16.0, 0.2, 4.6), mats["sky_backdrop"], col)
    _add_box("KG_SkyUpper", (0.0, 11.4, 5.8), (16.0, 0.2, 4.4), mats["sky_upper"], col)
    # Far end silhouette houses closing the alley depth nicely
    _add_box("KG_FarHouseL", (-2.2, 9.2, 1.9), (3.4, 1.6, 3.8), mats["wall_peach"], col)
    _add_box("KG_FarHouseR", (2.1, 9.4, 1.8), (3.2, 1.6, 3.6), mats["wall_sage"], col)
    _add_box("KG_FarRoofL", (-2.2, 9.2, 3.95), (3.8, 2.0, 0.35), mats["roof_tile"], col, rot_deg=(12, 0, 0))
    _add_box("KG_FarRoofR", (2.1, 9.4, 3.75), (3.6, 2.0, 0.35), mats["roof_tile"], col, rot_deg=(12, 0, 0))

    # Left & Right dense Kampung Houses along the narrow alley
    house_specs = [
        ("L1", -2.75, -0.4, mats["wall_cream"], 1),
        ("L2", -2.75, 2.8, mats["wall_peach"], 1),
        ("L3", -2.75, 6.0, mats["wall_yellow"], 1),
        ("R1", 2.75, -0.4, mats["wall_sage"], -1),
        ("R2", 2.75, 2.8, mats["wall_cream"], -1),
        ("R3", 2.75, 6.0, mats["wall_peach"], -1),
    ]
    for tag, hx, hy, wmat, side in house_specs:
        # House body (give R2 a real open doorway at y=1.84..2.66 so characters walk inside without clipping!)
        if tag == "R2":
            _add_box("KG_House_R2_Front", (hx, 1.58, 1.65), (2.0, 0.52, 3.3), wmat, col)
            _add_box("KG_House_R2_Back", (hx, 3.47, 1.65), (2.0, 1.62, 3.3), wmat, col)
            _add_box("KG_House_R2_Top", (hx, 2.25, 2.62), (2.0, 0.82, 1.36), wmat, col)
            _add_box("KG_House_R2_Inner", (hx + 0.55, 2.25, 0.98), (0.9, 0.86, 1.94), mats["wood_dark"], col)
        else:
            _add_box(f"KG_House_{tag}", (hx, hy, 1.65), (2.0, 2.95, 3.3), wmat, col)
        # Sloped clay-tile roof overhang toward the alley
        _add_box(f"KG_Roof_{tag}", (hx + side * 0.28, hy, 3.42), (2.55, 3.15, 0.24), mats["roof_tile"], col, rot_deg=(0, side * 18, 0))
        # Wooden front door facing alley
        door_x = hx + side * 1.02
        _add_box(f"KG_Door_{tag}", (door_x, hy - 0.55, 0.98), (0.08, 0.82, 1.92), mats["wood_warm"], col)
        _add_box(f"KG_DoorFrame_{tag}", (door_x + side * 0.02, hy - 0.55, 1.98), (0.10, 0.92, 0.10), mats["wood_dark"], col)
        # Warm glowing window facing alley
        _add_box(f"KG_Win_{tag}", (door_x, hy + 0.58, 1.48), (0.08, 0.78, 0.88), mats["window_glow"], col)
        _add_box(f"KG_WinFrame_{tag}", (door_x + side * 0.02, hy + 0.58, 1.48), (0.10, 0.86, 0.06), mats["wood_dark"], col)
        # Front terrace step & porch lamp
        _add_box(f"KG_Teras_{tag}", (hx + side * 1.24, hy, 0.08), (0.55, 2.85, 0.16), mats["curb"], col)
        _add_sphere_fruit(f"KG_Lamp_{tag}", (door_x + side * 0.12, hy - 0.55, 2.28), (0.07, 0.07, 0.07), mats["porch_bulb"], col)

    # Wooden front fences (pagar rumah warga) on both sides
    for fy in (-1.2, 0.4, 2.0, 3.6, 5.2):
        # Right fence (where cat perches & Lira hides behind!)
        _add_box(f"KG_FencePostR_{fy}", (1.42, fy, 0.58), (0.09, 0.09, 1.16), mats["wood_dark"], col)
        # Left fence posts
        _add_box(f"KG_FencePostL_{fy}", (-1.42, fy, 0.58), (0.09, 0.09, 1.16), mats["wood_dark"], col)
    # Horizontal fence rails & slats on right side (leave gate gap at y=1.80..2.70 in front of KG_Door_R2)
    _add_box("KG_FenceRailR1_A", (1.42, 0.25, 0.98), (0.06, 3.1, 0.08), mats["fence_wood"], col)
    _add_box("KG_FenceRailR1_B", (1.42, 4.00, 0.98), (0.06, 2.6, 0.08), mats["fence_wood"], col)
    _add_box("KG_FenceRailR2_A", (1.42, 0.25, 0.42), (0.06, 3.1, 0.08), mats["fence_wood"], col)
    _add_box("KG_FenceRailR2_B", (1.42, 4.00, 0.42), (0.06, 2.6, 0.08), mats["fence_wood"], col)
    for idx in range(22):
        sy = -1.1 + idx * 0.29
        if 1.80 <= sy <= 2.70:
            continue
        _add_box(f"KG_FenceSlatR_{idx}", (1.42, sy, 0.62), (0.04, 0.16, 0.96), mats["fence_wood"], col)
    # Left fence segments (leaving gap for Gerobak Bakso)
    _add_box("KG_FenceRailL1", (-1.42, -0.4, 0.98), (0.06, 1.8, 0.08), mats["fence_wood"], col)
    _add_box("KG_FenceRailL2", (-1.42, 4.4, 0.98), (0.06, 2.2, 0.08), mats["fence_wood"], col)

    # Terrace bench & potted plants (lived-in kampung details)
    _add_box("KG_TerasBenchL", (-1.58, -0.35, 0.44), (0.36, 1.05, 0.06), mats["wood_warm"], col)
    _add_box("KG_TerasBenchLeg1", (-1.58, -0.78, 0.22), (0.30, 0.06, 0.42), mats["wood_dark"], col)
    _add_box("KG_TerasBenchLeg2", (-1.58, 0.08, 0.22), (0.30, 0.06, 0.42), mats["wood_dark"], col)
    for idx, (px, py) in enumerate(((-1.32, -1.05), (-1.32, 0.32), (1.28, -0.85), (1.28, 3.05))):
        _add_cyl(f"KG_Pot_{idx}", (px, py, 0.14), 0.14, 0.26, mats["pot"], col)
        _add_sphere_fruit(f"KG_Bush_{idx}", (px, py, 0.36), (0.19, 0.19, 0.20), mats["leaf"], col)

    # Iconic Indonesian GEROBAK BAKSO parked cleanly along the left house edge (X=-1.16, Y=2.15)
    # Right edge is X=-0.83, front edge is Y=1.57 so center alley stays completely collision-free!
    gx, gy = -1.16, 2.15
    _add_box("KG_BaksoBase", (gx, gy, 0.56), (0.64, 1.12, 0.72), mats["cart_blue"], col, bevel=0.02)
    _add_box("KG_BaksoTopWood", (gx, gy, 0.94), (0.68, 1.18, 0.06), mats["wood_warm"], col)
    _add_box("KG_BaksoGlass", (gx, gy + 0.14, 1.28), (0.58, 0.72, 0.62), mats["glass_clear"], col)
    _add_box("KG_BaksoRoof", (gx, gy, 1.78), (0.76, 1.28, 0.08), mats["cart_blue"], col)
    for px, py in ((-0.28, -0.52), (0.28, -0.52), (-0.28, 0.52), (0.28, 0.52)):
        _add_cyl(f"KG_BaksoPost_{px}_{py}", (gx + px, gy + py, 1.36), 0.020, 0.84, mats["wood_dark"], col)
    _add_cyl("KG_BaksoPot", (gx, gy - 0.34, 1.08), 0.19, 0.28, mats["steel"], col)
    _add_cyl("KG_BaksoWheel1", (gx + 0.34, gy - 0.16, 0.24), 0.24, 0.06, mats["dark_ink"], col, rot_deg=(0, 90, 0))
    _add_cyl("KG_BaksoWheel2", (gx - 0.34, gy - 0.16, 0.24), 0.24, 0.06, mats["dark_ink"], col, rot_deg=(0, 90, 0))
    _add_textured_plane("KG_BaksoSignFront", (gx, gy - 0.59, 1.62), 0.68, 0.24, mats["bakso_sign"], col, rot_deg=(90, 0, 0))
    _add_textured_plane("KG_BaksoSignSide", (gx + 0.35, gy, 1.62), 0.98, 0.26, mats["bakso_sign"], col, rot_deg=(90, 0, 90))

    # Readable Alley Street Sign: GANG MELATI RT 04
    _add_cyl("KG_SignPole", (1.28, 0.45, 1.25), 0.032, 2.50, mats["metal"], col)
    _add_box("KG_SignBoard", (1.02, 0.45, 2.28), (0.68, 0.04, 0.24), mats["metal"], col)
    _add_textured_plane("KG_SignFace", (1.02, 0.42, 2.28), 0.66, 0.22, mats["gang_sign"], col, rot_deg=(90, 0, 0))

    # Overhead JEMURAN (clotheslines strung across the alley with colorful hanging shirts)
    cloth_mats = [mats["cloth_red"], mats["cloth_blue"], mats["cloth_yellow"], mats["cloth_white"], mats["cloth_green"]]
    for line_idx, ly in enumerate((0.85, 3.25, 5.45)):
        lz = 2.75 + (line_idx % 2) * 0.22
        _add_cyl(f"KG_Clothesline_{line_idx}", (0.0, ly, lz), 0.010, 3.6, mats["dark_ink"], col, rot_deg=(0, 90, 0))
        for c_idx, cx in enumerate((-1.05, -0.42, 0.22, 0.88)):
            cm = cloth_mats[(line_idx * 3 + c_idx) % len(cloth_mats)]
            sway = 14.0 if not freeze else 22.0
            _add_box(f"KG_Cloth_{line_idx}_{c_idx}", (cx, ly, lz - 0.28), (0.40, 0.04, 0.50), cm, col, rot_deg=(sway, 0, (c_idx - 1.5) * 4))

    # Cute 3D orange cat perched on the right fence & diamond kite in the sky
    _add_kampung_cat(col, mats, loc=(1.42, 1.65, 1.10), rot_z_deg=-68.0, frozen=freeze)
    _add_kampung_kite(col, mats, loc=(0.45, 5.5, 3.55))

    # Mode-specific hero story elements
    if mode == "drop":
        _add_3d_hourglass(col, mats, loc=(0.06, 0.45, 0.11), rot_deg=(82, 14, 28), glowing=True)
        # Wall impact mark on right house/fence wall
        _add_sphere_fruit("KG_ImpactDust1", (1.35, 1.15, 1.25), (0.16, 0.18, 0.16), mats["cloth_white"], col)
        _add_sphere_fruit("KG_ImpactDust2", (1.28, 1.05, 1.42), (0.11, 0.12, 0.11), mats["cloth_white"], col)

    if mode == "splash":
        # Dynamic water splash arc flying from Lira (right) toward Dandi (center-left)
        for i in range(18):
            t = i / 17.0
            wx = 0.72 - t * 1.18
            wy = 0.62 - math.sin(t * math.pi) * 0.28 + (i % 3 - 1) * 0.06
            wz = 0.92 + math.sin(t * math.pi) * 0.46 + (i % 2) * 0.05
            rad = 0.032 + (i % 4) * 0.014
            _add_sphere_fruit(f"KG_SplashDrop_{i}", (wx, wy, wz), (rad * 1.6, rad, rad), mats["water_drop"], col)

    if mode == "freeze":
        # 32 delicate glistening 3D water droplets frozen mid-air (framed cleanly around subjects)
        for i in range(32):
            angle = i * 2.39996
            radius = 0.42 + (i % 6) * 0.16
            wx = math.cos(angle) * radius * 0.92
            wy = -0.10 + (i % 8) * 0.36
            wz = 0.48 + (i % 6) * 0.34 + ((i * 7) % 5) * 0.04
            rad = 0.013 + (i % 4) * 0.006
            _add_sphere_fruit(f"KG_FrozenDrop_{i}", (wx, wy, wz), (rad, rad, rad * 1.45), mats["water_drop"], col)

    _setup_kampung_lighting(scene, col, freeze=freeze)
    return {
        "name": f"kampung_gang_{mode}" if mode != "sunset" else "kampung_gang",
        "collection": col,
        "positions": KAMPUNG_POSITIONS,
        "wall_screen": None,
        "prop_count": 48,
    }


WARUNG_KOPI_POSITIONS = {
    "pos_1": {"location": (-0.35, 1.05, 0.0), "rotation_z": 0.0},
    "pos_2": {"location": (-0.95, 2.02, 0.0), "rotation_z": 0.0},
    "pos_3": {"location": (0.45, 1.05, 0.0), "rotation_z": 0.0},
}


def _setup_warung_kopi_lighting(scene, col, mode: str = "magrib"):
    bpy, _, _, _, _ = _require_bpy()
    dark = (mode == "dark")
    door_open = (mode == "door_open")
    reveal = (mode == "reveal")

    if scene.world is None:
        scene.world = bpy.data.worlds.new("World")
    scene.world.use_nodes = True
    w_bg = scene.world.node_tree.nodes.get("Background")
    if w_bg is not None:
        if dark:
            w_bg.inputs[0].default_value = _rgba_lin((0.04, 0.08, 0.08, 1.0))
            w_bg.inputs[1].default_value = 0.25
        else:
            w_bg.inputs[0].default_value = _rgba_lin((0.14, 0.16, 0.30, 1.0))
            w_bg.inputs[1].default_value = 0.55

    # Warm hanging tungsten warung bulb (OFF in dark mode!)
    bulb_l = bpy.data.lights.new("WK_HangingBulbLight", type="POINT")
    bulb_l.color = (1.0, 0.78, 0.44)
    bulb_l.energy = 0.0 if dark else (220.0 if reveal else 175.0)
    bulb_l.shadow_soft_size = 0.32
    bulb_o = bpy.data.objects.new("WK_HangingBulbLight", bulb_l)
    bulb_o.location = (-0.15, 0.85, 2.42)
    col.objects.link(bulb_o)

    # Secondary warm counter lamp
    cnt_l = bpy.data.lights.new("WK_CounterFill", type="POINT")
    cnt_l.color = (1.0, 0.80, 0.50)
    cnt_l.energy = 8.0 if dark else 95.0
    cnt_l.shadow_soft_size = 0.35
    cnt_o = bpy.data.objects.new("WK_CounterFill", cnt_l)
    cnt_o.location = (-1.10, 1.45, 2.20)
    col.objects.link(cnt_o)

    # Cool overcast magrib sky fill from left window / open doorway
    sky_l = bpy.data.lights.new("WK_MagribCoolFill", type="AREA")
    sky_l.shape = "RECTANGLE"
    sky_l.size = 1.8
    sky_l.size_y = 2.4
    sky_l.color = (0.42, 0.56, 1.0)
    sky_l.energy = 165.0 if door_open else (28.0 if dark else 85.0)
    sky_o = bpy.data.objects.new("WK_MagribCoolFill", sky_l)
    sky_o.location = (-2.95, 0.75, 1.65)
    sky_o.rotation_euler = (math.radians(82), 0.0, math.radians(-88))
    col.objects.link(sky_o)

    # Soft front fill so 2.5D chibi faces & outlines read clearly
    front_l = bpy.data.lights.new("WK_FrontFill", type="AREA")
    front_l.shape = "RECTANGLE"
    front_l.size = 3.4
    front_l.size_y = 2.6
    if dark:
        front_l.color = (0.34, 0.62, 0.52)
        front_l.energy = 26.0
    else:
        front_l.color = (1.0, 0.88, 0.72)
        front_l.energy = 72.0
    front_o = bpy.data.objects.new("WK_FrontFill", front_l)
    front_o.location = (0.0, -2.85, 1.95)
    front_o.rotation_euler = (math.radians(74), 0.0, 0.0)
    col.objects.link(front_o)

    # Eerie emerald glow from cracked antique mirror (strong in dark & reveal!)
    mir_l = bpy.data.lights.new("WK_MirrorGlow", type="POINT")
    mir_l.color = (0.20, 0.96, 0.46)
    mir_l.energy = 115.0 if dark else (55.0 if reveal else 14.0)
    mir_l.shadow_soft_size = 0.25
    mir_o = bpy.data.objects.new("WK_MirrorGlow", mir_l)
    mir_o.location = (0.85, 1.92, 1.48) if reveal else (1.02, 2.18, 1.48)
    col.objects.link(mir_o)

    if hasattr(scene.eevee, "use_raytracing"):
        scene.eevee.use_raytracing = True
    if hasattr(scene.eevee, "use_shadows"):
        scene.eevee.use_shadows = True
    if hasattr(scene.eevee, "use_shadow_jitter_viewport"):
        scene.eevee.use_shadow_jitter_viewport = True

    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Punchy"
    except Exception:
        scene.view_settings.view_transform = "Standard"
        scene.view_settings.look = "None"
    scene.view_settings.exposure = -0.15 if dark else 0.15

    # Subtle Fog Glow compositor
    scene.use_nodes = True
    nt = getattr(scene, "node_tree", None)
    if nt is None and hasattr(scene, "compositing_node_group"):
        if scene.compositing_node_group is None:
            scene.compositing_node_group = bpy.data.node_groups.new("WarungCompositor", "CompositorNodeTree")
        nt = scene.compositing_node_group
    if nt is not None:
        nt.nodes.clear()
        rl = nt.nodes.new("CompositorNodeRLayers")
        glare = nt.nodes.new("CompositorNodeGlare")
        if hasattr(glare, "glare_type"):
            glare.glare_type = "FOG_GLOW"
        if hasattr(glare, "quality"):
            glare.quality = "MEDIUM"
        if hasattr(glare, "threshold"):
            glare.threshold = 1.05 if dark else 1.35
        if hasattr(glare, "mix"):
            glare.mix = -0.58 if dark else -0.74
        if hasattr(glare, "size"):
            glare.size = 7
        comp = nt.nodes.new("CompositorNodeComposite") if "CompositorNodeComposite" in dir(bpy.types) else None
        if comp is not None:
            nt.links.new(rl.outputs["Image"], glare.inputs["Image"])
            nt.links.new(glare.outputs["Image"], comp.inputs["Image"])


def _load_warung_kopi_set(mode: str = "magrib") -> dict:
    """Build a richly detailed 3D Indonesian kampung coffee stall ('Warung Kopi') with cracked antique mirror."""
    bpy, _, _, _, _ = _require_bpy()
    scene = bpy.context.scene
    dark = (mode == "dark")
    door_open = (mode == "door_open")
    reveal = (mode == "reveal")

    col = bpy.data.collections.new(f"Set_WarungKopi_{mode}")
    scene.collection.children.link(col)

    props_dir = PROJECT_ROOT / "assets" / "props"
    sign_p = props_dir / "warung_kopi_sign.png"
    menu_p = props_dir / "warung_kopi_menu.png"
    default_mirror_p = props_dir / ("mirror_dark_laugh.png" if dark else "mirror_cio_lag.png")

    mats = {
        "floor": _make_lit_mat("Mat_WKFloor", (0.28, 0.21, 0.16, 1.0), roughness=0.82),
        "wall_wood": _make_lit_mat("Mat_WKWallWood", (0.46, 0.30, 0.18, 1.0), roughness=0.76),
        "wall_trim": _make_lit_mat("Mat_WKWallTrim", (0.26, 0.16, 0.10, 1.0), roughness=0.70),
        "wall_plaster": _make_lit_mat("Mat_WKPlaster", (0.68, 0.62, 0.50, 1.0), roughness=0.86),
        "wood_warm": _make_lit_mat("Mat_WKWoodWarm", (0.58, 0.36, 0.18, 1.0), roughness=0.58),
        "wood_dark": _make_lit_mat("Mat_WKWoodDark", (0.22, 0.13, 0.08, 1.0), roughness=0.62),
        "roof": _make_lit_mat("Mat_WKRoof", (0.22, 0.24, 0.28, 1.0), roughness=0.55, metallic=0.35),
        "metal": _make_lit_mat("Mat_WKMetal", (0.26, 0.28, 0.32, 1.0), roughness=0.35, metallic=0.55),
        "steel": _make_lit_mat("Mat_WKSteel", (0.76, 0.78, 0.82, 1.0), roughness=0.22, metallic=0.85),
        "gold": _make_lit_mat("Mat_WKGold", (0.82, 0.64, 0.22, 1.0), roughness=0.35, metallic=0.65),
        "glass": _make_lit_mat("Mat_WKGlass", (0.74, 0.86, 0.90, 1.0), roughness=0.14),
        "ceramic_w": _make_lit_mat("Mat_WKCeramicW", (0.94, 0.92, 0.86, 1.0), roughness=0.28),
        "ceramic_r": _make_lit_mat("Mat_WKCeramicR", (0.78, 0.22, 0.18, 1.0), roughness=0.32),
        "coffee": _make_lit_mat("Mat_WKCoffee", (0.14, 0.08, 0.05, 1.0), roughness=0.18),
        "gorengan": _make_lit_mat("Mat_WKGorengan", (0.84, 0.54, 0.18, 1.0), roughness=0.68),
        "kerupuk": _make_lit_mat("Mat_WKKerupuk", (0.95, 0.90, 0.74, 1.0), roughness=0.72),
        "thermos_red": _make_lit_mat("Mat_WKThermos", (0.82, 0.18, 0.16, 1.0), roughness=0.32),
        "tissue_green": _make_lit_mat("Mat_WKTissue", (0.20, 0.64, 0.44, 1.0), roughness=0.45),
        "sachet_r": _make_lit_mat("Mat_WKSachetR", (0.86, 0.22, 0.20, 1.0), roughness=0.42),
        "sachet_y": _make_lit_mat("Mat_WKSachetY", (0.96, 0.78, 0.18, 1.0), roughness=0.42),
        "sachet_g": _make_lit_mat("Mat_WKSachetG", (0.22, 0.66, 0.34, 1.0), roughness=0.42),
        "sachet_b": _make_lit_mat("Mat_WKSachetB", (0.26, 0.16, 0.10, 1.0), roughness=0.42),
        "leaf": _make_lit_mat("Mat_WKLeaf", PALETTE["leaf_green"], roughness=0.58),
        "leaf_dark": _make_lit_mat("Mat_WKLeafDark", PALETTE["leaf_dark"], roughness=0.60),
        "terracotta": _make_lit_mat("Mat_WKTerracotta", PALETTE["terracotta"], roughness=0.52),
        "walnut": _make_lit_mat("Mat_WKWalnut", PALETTE["walnut_wood"], roughness=0.58),
        "bulb_on": _make_emissive_mat("Mat_WKBulbOn", (1.0, 0.84, 0.46, 1.0), strength=4.2),
        "bulb_off": _make_lit_mat("Mat_WKBulbOff", (0.30, 0.32, 0.34, 1.0), roughness=0.25),
        "twilight_sky": _make_emissive_mat("Mat_WKSky", (0.14, 0.18, 0.36, 1.0), strength=1.15),
        "twilight_cloud": _make_emissive_mat("Mat_WKCloud", (0.24, 0.22, 0.42, 1.0), strength=1.0),
        "shadow_arm": _make_emissive_mat("Mat_WKShadowArm", (0.04, 0.06, 0.06, 1.0), strength=0.35),
        "shadow_glow": _make_emissive_mat("Mat_WKShadowGlow", (0.20, 0.95, 0.48, 1.0), strength=2.6),
        "sign_tex": _make_image_mat("Mat_WKSign", sign_p, emissive_strength=0.18 if not dark else 0.04),
        "menu_tex": _make_image_mat("Mat_WKMenu", menu_p, emissive_strength=0.15 if not dark else 0.04),
        "mirror_tex": _make_image_mat("Mat_WKMirror", default_mirror_p, emissive_strength=1.35 if dark else 0.95, roughness=0.18),
    }

    prop_count = 0

    # --- 1. Architecture (Open Front Y < -2.4 so cameras never clip walls!) ---
    _add_box("WK_Floor", (0.0, 0.0, -0.05), (6.6, 6.4, 0.10), mats["floor"], col)
    # Back wall with subtle plank rails
    _add_box("WK_BackWall", (0.0, 2.68, 1.65), (5.2, 0.14, 3.30), mats["wall_wood"], col)
    _add_box("WK_BackWainscot", (0.0, 2.59, 0.48), (5.1, 0.06, 0.96), mats["wall_trim"], col)
    for bz in (1.05, 2.10, 2.95):
        _add_box(f"WK_BackRail_{bz:.1f}", (0.0, 2.60, bz), (5.1, 0.04, 0.08), mats["wood_dark"], col)
    # Right wall
    _add_box("WK_RightWall", (2.52, 0.25, 1.65), (0.14, 5.2, 3.30), mats["wall_wood"], col)
    # Left wall with doorway opening at Y in [0.15, 1.15] and window opening at Y in [1.55, 2.35]
    _add_box("WK_LeftWallFront", (-2.48, -1.10, 1.65), (0.14, 2.50, 3.30), mats["wall_wood"], col)
    _add_box("WK_LeftWallHeader", (-2.48, 0.65, 2.72), (0.14, 1.10, 1.16), mats["wall_wood"], col)
    _add_box("WK_LeftWallMid", (-2.48, 1.35, 1.65), (0.14, 0.40, 3.30), mats["wall_wood"], col)
    _add_box("WK_LeftWallWinBot", (-2.48, 1.95, 0.55), (0.14, 0.90, 1.10), mats["wall_wood"], col)
    _add_box("WK_LeftWallWinTop", (-2.48, 1.95, 2.75), (0.14, 0.90, 1.10), mats["wall_wood"], col)
    _add_box("WK_LeftWallBack", (-2.48, 2.52, 1.65), (0.14, 0.35, 3.30), mats["wall_wood"], col)
    # Door frame & swinging wooden entrance door
    _add_box("WK_DoorFrameL", (-2.45, 0.14, 1.10), (0.18, 0.08, 2.20), mats["wood_dark"], col)
    _add_box("WK_DoorFrameR", (-2.45, 1.16, 1.10), (0.18, 0.08, 2.20), mats["wood_dark"], col)
    if door_open:
        # Door flung wide open outward/inward revealing twilight sky!
        _add_box("WK_DoorLeaf", (-2.05, 1.18, 1.08), (0.94, 0.07, 2.12), mats["wood_warm"], col, rot_deg=(0, 0, -14), bevel=0.008)
        _add_box("WK_DoorHandle", (-1.68, 1.10, 1.04), (0.04, 0.10, 0.12), mats["gold"], col)
    else:
        _add_box("WK_DoorLeaf", (-2.42, 0.65, 1.08), (0.07, 0.96, 2.12), mats["wood_warm"], col, bevel=0.008)
        _add_box("WK_DoorHandle", (-2.36, 0.28, 1.04), (0.06, 0.04, 0.12), mats["gold"], col)
    # Overcast magrib twilight sky backdrop outside left door & window
    _add_box("WK_TwilightSky", (-4.45, 1.25, 1.85), (0.15, 7.5, 4.8), mats["twilight_sky"], col)
    _add_box("WK_TwilightCloud", (-4.32, 1.10, 2.45), (0.10, 3.2, 0.85), mats["twilight_cloud"], col)
    # Ceiling & exposed wooden roof beams + hanging tungsten bulb
    _add_box("WK_Ceiling", (0.0, 0.25, 3.22), (5.4, 5.6, 0.12), mats["roof"], col)
    for by in (-0.65, 0.65, 1.95):
        _add_box(f"WK_Beam_{by:.1f}", (0.0, by, 3.06), (5.1, 0.14, 0.18), mats["wood_dark"], col)
    _add_cyl("WK_BulbCord", (-0.15, 0.85, 2.86), 0.012, 0.56, mats["metal"], col)
    _add_cyl("WK_BulbShade", (-0.15, 0.85, 2.60), 0.16, 0.08, mats["metal"], col)
    _add_sphere_fruit("WK_BulbGlass", (-0.15, 0.85, 2.52), (0.055, 0.055, 0.072), mats["bulb_off"] if dark else mats["bulb_on"], col)
    prop_count += 8

    # --- 2. Warung Counter (Meja Etalase, Back-Left X=-0.95, Y=1.55) ---
    cx, cy = -0.95, 1.55
    _add_box("WK_CounterBase", (cx, cy, 0.40), (1.72, 0.58, 0.80), mats["wood_dark"], col, bevel=0.01)
    _add_box("WK_CounterTop", (cx, cy, 0.82), (1.80, 0.64, 0.06), mats["wood_warm"], col, bevel=0.01)
    # Glass gorengan display box (Etalase Gorengan)
    gx, gy = cx + 0.44, cy - 0.02
    _add_box("WK_EtalaseBase", (gx, gy, 0.87), (0.62, 0.40, 0.04), mats["metal"], col)
    _add_box("WK_EtalaseGlass", (gx, gy, 1.06), (0.58, 0.36, 0.34), mats["glass"], col)
    _add_box("WK_EtalaseTop", (gx, gy, 1.24), (0.62, 0.40, 0.03), mats["metal"], col)
    for gi, (ox, oy) in enumerate(((-0.14, -0.05), (0.0, -0.06), (0.14, -0.04), (-0.08, 0.05), (0.08, 0.06))):
        _add_sphere_fruit(f"WK_Gorengan_{gi}", (gx + ox, gy + oy, 0.94), (0.062, 0.048, 0.030), mats["gorengan"], col)
    # Red Thermos + Silver Kettle + Kerupuk Jars + Stacked Mugs on counter
    _add_cyl("WK_ThermosBody", (cx - 0.56, cy + 0.04, 1.03), 0.082, 0.36, mats["thermos_red"], col)
    _add_cyl("WK_ThermosCap", (cx - 0.56, cy + 0.04, 1.24), 0.068, 0.07, mats["ceramic_w"], col)
    _add_cyl("WK_KettleBody", (cx - 0.30, cy + 0.06, 0.96), 0.095, 0.20, mats["steel"], col)
    _add_cyl("WK_KettleLid", (cx - 0.30, cy + 0.06, 1.08), 0.075, 0.04, mats["metal"], col)
    for ki, kx in enumerate((cx - 0.02, cx - 0.76)):
        _add_cyl(f"WK_KerupukJar_{ki}", (kx, cy - 0.12, 0.99), 0.095, 0.26, mats["glass"], col)
        _add_cyl(f"WK_KerupukLid_{ki}", (kx, cy - 0.12, 1.13), 0.098, 0.04, mats["ceramic_r"], col)
        _add_sphere_fruit(f"WK_KerupukFill_{ki}", (kx, cy - 0.12, 0.96), (0.075, 0.075, 0.08), mats["kerupuk"], col)
    # Hanging colorful coffee sachet strips (Renceng Kopi!)
    sachet_mats = [mats["sachet_r"], mats["sachet_y"], mats["sachet_g"], mats["sachet_b"]]
    for si in range(6):
        sx = cx - 0.68 + si * 0.26
        for sj in range(4):
            _add_box(f"WK_Sachet_{si}_{sj}", (sx, cy + 0.12, 2.30 - sj * 0.16), (0.11, 0.02, 0.13), sachet_mats[(si + sj) % 4], col, rot_deg=(0, 0, (si % 3 - 1) * 6))
    prop_count += 10

    # --- 3. Readable Warung Sign & Chalkboard Menu ---
    _add_box("WK_SignFrame", (-0.78, 2.56, 2.48), (1.76, 0.06, 0.52), mats["wood_dark"], col, bevel=0.008)
    _add_textured_plane("WK_SignFace", (-0.78, 2.52, 2.48), 1.66, 0.46, mats["sign_tex"], col)

    _add_box("WK_MenuFrame", (-2.34, 1.88, 1.56), (0.06, 0.72, 0.88), mats["wood_dark"], col, bevel=0.008)
    _add_textured_plane("WK_MenuFace", (-2.29, 1.88, 1.56), 0.66, 0.82, mats["menu_tex"], col, rot_deg=(90, 0, -90))
    prop_count += 2

    # --- 4. HERO PROP: Cracked Antique Mirror (wall_screen!) ---
    if reveal:
        mx, my, mz, mrot = 0.88, 2.02, 1.48, -24.0
    else:
        mx, my, mz, mrot = 1.05, 2.50, 1.48, 0.0

    m_root = bpy.data.objects.new("WK_Mirror_Root", None)
    m_root.location = (mx, my, mz)
    m_root.rotation_euler = (0.0, 0.0, math.radians(mrot))
    col.objects.link(m_root)

    def _m_part(obj):
        obj.parent = m_root
        return obj

    _m_part(_add_box("WK_MirrorBack", (0.0, 0.02, 0.0), (1.06, 0.06, 1.32), mats["wood_dark"], col, bevel=0.012))
    # Ornate frame bars + gold corner ornaments
    _m_part(_add_box("WK_MirrorFrameT", (0.0, -0.02, 0.62), (1.08, 0.06, 0.10), mats["walnut"], col, bevel=0.008))
    _m_part(_add_box("WK_MirrorFrameB", (0.0, -0.02, -0.62), (1.08, 0.06, 0.10), mats["walnut"], col, bevel=0.008))
    _m_part(_add_box("WK_MirrorFrameL", (-0.50, -0.02, 0.0), (0.10, 0.06, 1.24), mats["walnut"], col, bevel=0.008))
    _m_part(_add_box("WK_MirrorFrameR", (0.50, -0.02, 0.0), (0.10, 0.06, 1.24), mats["walnut"], col, bevel=0.008))
    for gcx, gcz in ((-0.49, 0.61), (0.49, 0.61), (-0.49, -0.61), (0.49, -0.61)):
        _m_part(_add_box(f"WK_MirrorCorner_{gcx:.1f}_{gcz:.1f}", (gcx, -0.045, gcz), (0.12, 0.03, 0.12), mats["gold"], col, bevel=0.004))
    wall_screen = _m_part(_add_textured_plane("WK_MirrorGlass", (0.0, -0.025, 0.0), 0.90, 1.14, mats["mirror_tex"], col))
    prop_count += 3

    # In 'reveal' mode: 3D dark smoky spectral arm & clawed hand reaching OUT of the mirror toward Pak Tatang's collar (Z~0.80)!
    if reveal:
        _add_cyl("WK_ShadowArmUpper", (0.64, 1.78, 1.12), 0.048, 0.44, mats["shadow_arm"], col, rot_deg=(64, 0, 38))
        _add_cyl("WK_ShadowArmFore", (0.36, 1.48, 0.90), 0.040, 0.44, mats["shadow_arm"], col, rot_deg=(76, 0, 46))
        _add_sphere_fruit("WK_ShadowPalm", (0.20, 1.30, 0.80), (0.068, 0.075, 0.055), mats["shadow_arm"], col)
        for fi, (fx, fz, rotz) in enumerate(((-0.04, 0.03, 18), (0.0, 0.04, 4), (0.04, 0.02, -12), (0.06, -0.02, -26))):
            _add_cyl(f"WK_ShadowClaw_{fi}", (0.14 + fx, 1.22, 0.80 + fz), 0.014, 0.15, mats["shadow_arm"], col, rot_deg=(84, 0, 44 + rotz))
        _add_sphere_fruit("WK_ShadowAura", (0.76, 1.92, 1.18), (0.16, 0.08, 0.20), mats["shadow_glow"], col)
        prop_count += 2

    # --- 5. Customer Wooden Table & Long Benches (Center X=0.25, Y=0.25) ---
    tx, ty = 0.25, 0.25
    _add_box("WK_TableTop", (tx, ty, 0.72), (1.32, 0.66, 0.055), mats["wood_warm"], col, bevel=0.01)
    for lx in (tx - 0.56, tx + 0.56):
        for ly in (ty - 0.26, ty + 0.26):
            _add_box(f"WK_TableLeg_{lx:.1f}_{ly:.1f}", (lx, ly, 0.35), (0.055, 0.055, 0.70), mats["wood_dark"], col)
    # Two rustic wooden benches (Bangku Panjang)
    for bi, by in enumerate((ty - 0.54, ty + 0.54)):
        _add_box(f"WK_BenchTop_{bi}", (tx, by, 0.42), (1.26, 0.26, 0.045), mats["wood_warm"], col, bevel=0.008)
        _add_box(f"WK_BenchLegL_{bi}", (tx - 0.50, by, 0.20), (0.05, 0.22, 0.40), mats["wood_dark"], col)
        _add_box(f"WK_BenchLegR_{bi}", (tx + 0.50, by, 0.20), (0.05, 0.22, 0.40), mats["wood_dark"], col)
    # 3 Coffee Mugs on Saucers (tilted/rattling in dark mode!), Tissue Box, Gorengan Plate
    mug_spots = [(tx - 0.38, ty - 0.10, mats["ceramic_w"]), (tx + 0.08, ty + 0.12, mats["ceramic_r"]), (tx + 0.42, ty - 0.08, mats["ceramic_w"])]
    for mi, (mxp, myp, mmat) in enumerate(mug_spots):
        tilt = (12 if mi % 2 == 0 else -10, 8, 0) if dark else (0, 0, 0)
        _add_cyl(f"WK_Saucer_{mi}", (mxp, myp, 0.755), 0.068, 0.015, mats["ceramic_w"], col)
        _add_cyl(f"WK_Mug_{mi}", (mxp, myp, 0.805), 0.044, 0.095, mmat, col, rot_deg=tilt)
        _add_cyl(f"WK_Coffee_{mi}", (mxp, myp, 0.845), 0.038, 0.012, mats["coffee"], col, rot_deg=tilt)
    _add_box("WK_TissueBox", (tx - 0.12, ty + 0.02, 0.79), (0.20, 0.12, 0.085), mats["tissue_green"], col, rot_deg=(0, 0, 12), bevel=0.006)
    _add_cyl("WK_Plate", (tx + 0.24, ty - 0.04, 0.755), 0.10, 0.018, mats["ceramic_w"], col)
    _add_sphere_fruit("WK_TableSnack1", (tx + 0.21, ty - 0.04, 0.78), (0.048, 0.04, 0.024), mats["gorengan"], col)
    _add_sphere_fruit("WK_TableSnack2", (tx + 0.28, ty - 0.02, 0.78), (0.044, 0.038, 0.024), mats["gorengan"], col)
    prop_count += 8

    # --- 6. Right Wall Shelf + Foreground Bokeh Props (Y = -1.55) ---
    _add_box("WK_RightShelf", (2.34, 1.05, 1.68), (0.24, 1.35, 0.04), mats["wood_warm"], col, bevel=0.006)
    for ti, ty_p in enumerate((0.68, 0.98, 1.30)):
        _add_cyl(f"WK_CoffeeTin_{ti}", (2.34, ty_p, 1.80), 0.07, 0.18, mats["ceramic_r" if ti % 2 == 0 else "gold"], col)
    # Foreground stools + potted plant & kerupuk jar off to sides for shallow-DoF framing
    _add_box("WK_FGStoolL", (-1.35, -1.55, 0.28), (0.42, 0.42, 0.56), mats["wood_dark"], col, bevel=0.008)
    _add_potted_plant("WK_FGPlantL", (-1.35, -1.55, 0.56), 0.92, mats, col)
    _add_box("WK_FGStoolR", (1.35, -1.55, 0.28), (0.42, 0.42, 0.56), mats["wood_dark"], col, bevel=0.008)
    _add_cyl("WK_FGKerupukR", (1.32, -1.52, 0.72), 0.10, 0.28, mats["glass"], col)
    _add_cyl("WK_FGKerupukLidR", (1.32, -1.52, 0.87), 0.102, 0.04, mats["ceramic_r"], col)
    _add_sphere_fruit("WK_FGKerupukFillR", (1.32, -1.52, 0.69), (0.08, 0.08, 0.085), mats["kerupuk"], col)
    prop_count += 6

    _setup_warung_kopi_lighting(scene, col, mode=mode)

    return {
        "name": f"warung_kopi_{mode}" if mode != "magrib" else "warung_kopi",
        "collection": col,
        "positions": WARUNG_KOPI_POSITIONS,
        "wall_screen": wall_screen,
        "prop_count": prop_count,
    }


def _verify_car_blender():
    bpy, _, _, _, _ = _require_bpy()
    sys.path.insert(0, str(PROJECT_ROOT / "tools"))
    import make_character as mc

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    mc.configure_eevee(scene, width=900, height=640, samples=16)

    yard = load_set("house_yard")
    car = yard["car_root"]
    car.location = (0.35, -0.45, 0.0)
    car.rotation_euler = (0.0, 0.0, math.radians(-32.0))

    cam = setup_camera(scene, (-1.85, -3.10, 1.38), (0.35, -0.45, 0.58), lens=38.0, fstop=2.8, focus_distance=3.45, name="CarPreviewCam")
    out_p = PROJECT_ROOT / "out" / "draft" / "car_preview.png"
    out_p.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(out_p.resolve())
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    if "bpy" in sys.modules:
        if "--market" in sys.argv:
            _verify_market_blender()
        elif "--car" in sys.argv:
            _verify_car_blender()
        else:
            _verify_office_blender()
    else:
        sys.path.insert(0, str(PROJECT_ROOT / "tools"))
        from render_shot import find_blender

        blender_bin = find_blender()
        if not blender_bin:
            raise SystemExit("Blender executable not found.")
        extra = ["--", "--market"] if "--market" in sys.argv else (["--", "--car"] if "--car" in sys.argv else [])
        cmd = [
            blender_bin,
            "--background",
            "--factory-startup",
            "--python",
            str(Path(__file__).resolve()),
            *extra,
        ]
        res = subprocess.run(cmd)
        raise SystemExit(res.returncode)
