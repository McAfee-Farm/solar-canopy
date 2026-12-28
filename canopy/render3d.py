"""A small software renderer for the build guide pictures.

Parallel projection, depth buffer, flat tones and outlines, in numpy only: the same input gives the same
pixels on every run, which the OpenSCAD renders are not asked to do. Every solid is convex (a box, a prism,
or one of those cut by planes); a part that is not convex is given as several solids with one `key`, so
that no line is drawn between them.

Units are inches, in the canopy's coordinates (x east, y north, z up).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

EPS = 1e-9


# ---- solids ---------------------------------------------------------------------------------------------

@dataclass
class Solid:
    key: str  # outline group: solids with the same key read as one part
    faces: list  # list of (n, 3) arrays, each a convex polygon
    tone: str = "built"  # palette entry
    # a prism standing for a cylinder: no lines between its side faces. A side face exactly square to x or y is
    # taken as a flat cut through the cylinder and keeps its edges (so do not use 6, 10, 14... sides).
    smooth: bool = False


def box(center, x_dir, z_dir, size) -> list:
    """Faces of an oriented box. size = (along x_dir, along y = z_dir x x_dir, along z_dir)."""
    c = np.asarray(center, float)
    x = np.asarray(x_dir, float)
    x = x / np.linalg.norm(x)
    z = np.asarray(z_dir, float)
    z = z - x * z.dot(x)
    z = z / np.linalg.norm(z)
    y = np.cross(z, x)
    hx, hy, hz = (s / 2 for s in size)

    def v(sx, sy, sz):
        return c + sx * hx * x + sy * hy * y + sz * hz * z

    return [
        np.array([v(-1, -1, -1), v(-1, 1, -1), v(-1, 1, 1), v(-1, -1, 1)]), np.array([v(1, -1, -1), v(1, -1, 1), v(1, 1, 1), v(1, 1, -1)]),
        np.array([v(-1, -1, -1), v(-1, -1, 1), v(1, -1, 1), v(1, -1, -1)]), np.array([v(-1, 1, -1), v(1, 1, -1), v(1, 1, 1), v(-1, 1, 1)]),
        np.array([v(-1, -1, -1), v(1, -1, -1), v(1, 1, -1), v(-1, 1, -1)]), np.array([v(-1, -1, 1), v(-1, 1, 1), v(1, 1, 1), v(1, -1, 1)]),
    ]


def prism(p0, p1, radius, n=16, start_deg=0.0) -> list:
    """Faces of a regular prism (a cylinder when n is large) from p0 to p1."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    ax = (p1 - p0) / np.linalg.norm(p1 - p0)
    ref = np.array([0.0, 0.0, 1.0]) if abs(ax[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    u = np.cross(ax, ref)
    u /= np.linalg.norm(u)
    w = np.cross(ax, u)
    ring = [radius * (math.cos(a) * u + math.sin(a) * w) for a in (math.radians(start_deg) + 2 * math.pi * k / n for k in range(n))]
    faces = [np.array([p0 + r for r in ring]), np.array([p1 + r for r in ring])]
    for a, b in zip(ring, ring[1:] + ring[:1]):
        faces.append(np.array([p0 + a, p0 + b, p1 + b, p1 + a]))
    return faces


def clip(faces: list, point, normal) -> list:
    """Cut a convex solid with a plane: keep the side the normal points away from."""
    pt, n = np.asarray(point, float), np.asarray(normal, float)
    n = n / np.linalg.norm(n)
    out, cut = [], []
    removed = flush = False
    for f in faces:
        d = (f - pt) @ n
        removed |= bool((d > EPS).any())
        flush |= bool((np.abs(d) <= EPS).all())  # a face already lying in the cutting plane
        keep = []
        for i in range(len(f)):
            a, b, da, db = f[i], f[(i + 1) % len(f)], d[i], d[(i + 1) % len(f)]
            if da <= EPS:
                keep.append(a)
                if da >= -EPS:
                    cut.append(a)  # a corner exactly on the plane is part of the new face
            if (da < -EPS and db > EPS) or (da > EPS and db < -EPS):
                q = a + (b - a) * (da / (da - db))
                keep.append(q)
                cut.append(q)
        if len(keep) >= 3:
            out.append(np.array(keep))
    if removed and not flush and len(cut) >= 3:
        pts = np.unique(np.round(np.array(cut), 6), axis=0)
        if len(pts) >= 3:
            c = pts.mean(axis=0)
            u = pts[0] - c
            u /= np.linalg.norm(u)
            w = np.cross(n, u)
            ang = np.arctan2((pts - c) @ w, (pts - c) @ u)
            out.append(pts[np.argsort(ang)])
    return out


# ---- camera ---------------------------------------------------------------------------------------------

class Camera:
    """Parallel projection. `az` is the compass bearing the viewer stands at, seen from the model
    (0 = north of it, 90 = east, 180 = south, 270 = west); `el` is the viewer's height angle."""

    def __init__(self, az: float, el: float):
        a, e = math.radians(az), math.radians(el)
        to_viewer = np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)])
        self.fwd = -to_viewer
        up = np.array([0.0, 0.0, 1.0]) if abs(el) < 89.9 else np.array([0.0, 1.0, 0.0])
        self.right = np.cross(self.fwd, up)
        self.right /= np.linalg.norm(self.right)
        self.up = np.cross(self.right, self.fwd)

    def uvd(self, pts) -> np.ndarray:
        """(u to the right, v up, depth away from the viewer), inches."""
        pts = np.atleast_2d(np.asarray(pts, float))
        return np.stack([pts @ self.right, pts @ self.up, pts @ self.fwd], axis=1)


PALETTE = {
    # tone: (fill RGB, outline RGB)
    "built": ((236, 236, 232), (120, 120, 116)),
    "new": ((255, 196, 62), (60, 44, 0)),
    "ghost": ((247, 247, 245), (190, 190, 186)),
    "steel": ((176, 186, 198), (58, 66, 78)),
    "steel_new": ((226, 92, 60), (96, 22, 8)),
    "concrete": ((208, 208, 204), (112, 112, 108)),
    "soil": ((214, 196, 168), (134, 112, 82)),
    "stone": ((182, 182, 176), (104, 104, 98)),
    "panel": ((70, 92, 142), (22, 32, 60)),
    "panel_new": ((54, 122, 214), (10, 40, 100)),
    "rail": ((200, 206, 214), (84, 92, 104)),
    "rail_new": ((255, 196, 62), (60, 44, 0)),
    "temp": ((198, 226, 198), (70, 120, 70)),
    "mark": ((214, 40, 40), (120, 0, 0)),
}


@dataclass
class Image:
    rgb: np.ndarray  # (h, w, 3) uint8
    cam: Camera
    scale: float  # pixels per inch
    u0: float  # u at the left edge
    v1: float  # v at the top edge

    def px(self, pt) -> tuple[float, float]:
        """Pixel position (x right, y down) of a 3D point."""
        u, v, _ = self.cam.uvd(pt)[0]
        return ((u - self.u0) * self.scale, (self.v1 - v) * self.scale)


def window(cam: Camera, pts, margin: float = 0.0) -> tuple[float, float, float, float]:
    """(u_min, u_max, v_min, v_max) of a set of points, with a margin in inches."""
    q = cam.uvd(np.asarray(pts, float).reshape(-1, 3))
    return (q[:, 0].min() - margin, q[:, 0].max() + margin, q[:, 1].min() - margin, q[:, 1].max() + margin)


def render(solids: list[Solid], cam: Camera, win, width: int, height: int, ss: int = 3) -> Image:
    """Render into width x height pixels, fitting the window (u_min, u_max, v_min, v_max) and centring it."""
    u_min, u_max, v_min, v_max = win
    scale = min(width / (u_max - u_min), height / (v_max - v_min))
    u0 = (u_min + u_max) / 2 - width / 2 / scale
    v1 = (v_min + v_max) / 2 + height / 2 / scale
    w, h, k = width * ss, height * ss, scale * ss
    depth = np.full((h, w), np.inf)
    part = np.full((h, w), -1, dtype=np.int32)  # outline group
    plane = np.full((h, w), -1, dtype=np.int32)  # face plane within the picture
    shade = np.zeros((h, w), dtype=np.float32)
    light = -cam.fwd + 0.6 * cam.up - 0.45 * cam.right  # from over the viewer's left shoulder: a face seen square-on is bright
    light = light / np.linalg.norm(light)
    keys: dict[str, int] = {}
    planes: dict[tuple, int] = {}
    tone_of: list[str] = []
    for s in solids:
        if s.key not in keys:
            keys[s.key] = len(keys)
            tone_of.append(s.tone)
        kid = keys[s.key]
        centre = np.mean(np.vstack(s.faces), axis=0)
        cap = None
        for f in s.faces:
            n = np.cross(f[1] - f[0], f[2] - f[0])
            ln = np.linalg.norm(n)
            if ln < EPS:
                continue
            n = n / ln
            if n.dot(f.mean(axis=0) - centre) < 0:
                n = -n
            if cap is None:
                cap = n  # the first face of a prism is an end
            side = s.smooth and abs(float(n.dot(cap))) < 0.99 and max(abs(float(n[0])), abs(float(n[1]))) < 1 - 1e-9
            if n.dot(cam.fwd) >= -1e-6:  # faces away from the viewer
                continue
            q = cam.uvd(f)
            xs, ys, zs = (q[:, 0] - u0) * k, (v1 - q[:, 1]) * k, q[:, 2]
            x_lo, x_hi = max(math.floor(xs.min()), 0), min(math.ceil(xs.max()) + 1, w)
            y_lo, y_hi = max(math.floor(ys.min()), 0), min(math.ceil(ys.max()) + 1, h)
            if x_lo >= x_hi or y_lo >= y_hi:
                continue
            gx, gy = np.meshgrid(np.arange(x_lo, x_hi) + 0.5, np.arange(y_lo, y_hi) + 0.5)
            inside = np.ones(gx.shape, dtype=bool)
            area = 0.0
            m = len(xs)
            for i in range(m):
                j = (i + 1) % m
                area += xs[i] * ys[j] - xs[j] * ys[i]
            sgn = 1.0 if area > 0 else -1.0
            for i in range(m):
                j = (i + 1) % m
                inside &= sgn * ((xs[j] - xs[i]) * (gy - ys[i]) - (ys[j] - ys[i]) * (gx - xs[i])) >= -1e-7
            if not inside.any():
                continue
            # depth is linear in screen position for a plane under parallel projection
            a = np.column_stack([xs, ys, np.ones(m)])
            coef, *_ = np.linalg.lstsq(a, zs, rcond=None)
            z = coef[0] * gx + coef[1] * gy + coef[2]
            sub = (slice(y_lo, y_hi), slice(x_lo, x_hi))
            win_ = inside & (z < depth[sub] - 1e-4)
            if not win_.any():
                continue
            off = round(float(n.dot(f[0])), 3)
            pid = planes.setdefault((kid, "side") if side else (kid, *(round(float(c), 4) + 0.0 for c in n), off + 0.0), len(planes))
            depth[sub][win_] = z[win_]
            part[sub][win_] = kid
            plane[sub][win_] = pid
            shade[sub][win_] = 0.70 + 0.30 * max(0.0, float(n.dot(light)))

    fills = np.array([PALETTE[t][0] for t in tone_of] + [(255, 255, 255)], dtype=np.float32)
    lines = np.array([PALETTE[t][1] for t in tone_of] + [(255, 255, 255)], dtype=np.float32)
    rgb = fills[part] * np.where(part >= 0, shade, 1.0)[..., None]

    # outlines: where the part changes (strong) or the face changes within a part (light)
    edge_part = np.zeros((h, w), dtype=bool)
    edge_face = np.zeros((h, w), dtype=bool)
    owner = part.copy()
    near = depth.copy()
    for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1)):
        sl_a = (slice(max(dy, 0), h + min(dy, 0)), slice(max(dx, 0), w + min(dx, 0)))
        sl_b = (slice(max(-dy, 0), h + min(-dy, 0)), slice(max(-dx, 0), w + min(-dx, 0)))
        diff = part[sl_a] != part[sl_b]
        edge_part[sl_a] |= diff
        edge_face[sl_a] |= (~diff) & (plane[sl_a] != plane[sl_b])
        closer = diff & (depth[sl_b] < near[sl_a])
        near[sl_a] = np.where(closer, depth[sl_b], near[sl_a])
        owner[sl_a] = np.where(closer, part[sl_b], owner[sl_a])
    rgb[edge_face] = (0.45 * rgb + 0.55 * lines[part])[edge_face]
    rgb[edge_part] = lines[owner][edge_part]
    rgb = rgb.reshape(height, ss, width, ss, 3).mean(axis=(1, 3))
    return Image(rgb=np.clip(rgb + 0.5, 0, 255).astype(np.uint8), cam=cam, scale=scale, u0=u0, v1=v1)
