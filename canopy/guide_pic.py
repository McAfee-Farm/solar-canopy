"""One picture of the build guide: rendered views of the model with step number, part badges, measurements,
magnified details and a parts box drawn over them.

Positions on the canvas are in pixels, x to the right and y down.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, FancyBboxPatch

from . import render3d as r3

W, H = 1600, 1000
BLUE, INK, RED, GREY = "#1f4e9c", "#1c1c1c", "#c0281c", "#6a6a66"
BADGE_LUMBER, BADGE_HARDWARE = "#ffc43e", "#ffffff"


@dataclass
class View:
    img: r3.Image
    x: float
    y: float

    def px(self, pt) -> tuple[float, float]:
        u, v = self.img.px(pt)
        return (self.x + u, self.y + v)

    @property
    def scale(self) -> float:
        return self.img.scale


class Pic:
    def __init__(self):
        self.rgb = np.full((H, W, 3), 255, dtype=np.uint8)
        self.ops = []  # drawn over the rendered views, in order
        self.box_ops = set()  # indexes of the ops that make up a parts box or a warning
        self.faults = []  # layout faults found when the picture is written (see save)

    # ---- rendered views -----------------------------------------------------------------------------------
    def view(self, solids, cam: r3.Camera, focus, rect, margin: float = 6.0) -> View:
        """Render `solids` into rect = (x, y, w, h), fitted to the 3D points `focus`."""
        x, y, w, h = (round(v) for v in rect)
        img = r3.render(solids, cam, r3.window(cam, focus, margin), w, h)
        self.rgb[y:y + h, x:x + w] = np.minimum(self.rgb[y:y + h, x:x + w], img.rgb)
        return View(img, x, y)

    def magnify(self, parent: View, target, solids, cam: r3.Camera, radius_in: float, centre, r_px: float) -> View:
        """A round enlarged view of the region within radius_in of `target`, joined by a line to that spot in the parent view."""
        cx, cy = centre
        r_px = round(r_px)
        t = np.asarray(target, float)
        u, v, _ = cam.uvd(t)[0]
        win = (u - radius_in, u + radius_in, v - radius_in, v + radius_in)
        img = r3.render(solids, cam, win, 2 * r_px, 2 * r_px)
        yy, xx = np.mgrid[0:2 * r_px, 0:2 * r_px]
        inside = (xx - r_px + 0.5) ** 2 + (yy - r_px + 0.5) ** 2 <= r_px**2
        x0, y0 = round(cx - r_px), round(cy - r_px)
        region = self.rgb[y0:y0 + 2 * r_px, x0:x0 + 2 * r_px]
        region[inside] = img.rgb[inside]
        tx, ty = parent.px(t)
        small = max(radius_in * parent.scale, 9.0)
        ang = math.atan2(cy - ty, cx - tx)
        a = (tx + small * math.cos(ang), ty + small * math.sin(ang))
        b = (cx - r_px * math.cos(ang), cy - r_px * math.sin(ang))
        self.ops.append(("circle", (tx, ty), small, INK, 1.6, None))
        self.ops.append(("line", a, b, INK, 1.6, "-"))
        self.ops.append(("circle", (cx, cy), r_px, INK, 3.0, None))
        return View(img, x0, y0)

    # ---- annotations --------------------------------------------------------------------------------------
    def text(self, xy, s, size=13, ha="left", va="center", color=INK, weight="normal", box=False, rot=0.0):
        self.ops.append(("text", xy, s, size, ha, va, color, weight, box, rot))

    def line(self, a, b, color=INK, lw=1.2, style="-"):
        self.ops.append(("line", a, b, color, lw, style))

    def arrow(self, a, b, color=INK, lw=2.2):
        self.ops.append(("arrow", a, b, color, lw))

    def dot(self, xy, r=3.0, color=INK):
        self.ops.append(("circle", xy, r, color, 0.0, color))

    def badge(self, xy, code: str, size=15):
        self.ops.append(("badge", xy, code, size))

    def tag(self, view: View, pt, code: str, off=(40, -40), size=15):
        """A part badge with a leader to a point of the model."""
        a = view.px(pt)
        b = (a[0] + off[0], a[1] + off[1])
        self.dot(a, 3.0)
        self.line(a, b, INK, 1.1)
        self.badge(b, code, size)

    def note(self, view: View, pt, s: str, off=(40, -40), size=12, ha="left", color=INK):
        """A short text with a leader to a point of the model."""
        a = view.px(pt)
        b = (a[0] + off[0], a[1] + off[1])
        self.dot(a, 2.5, color)
        self.line(a, b, color, 1.0)
        self.text((b[0] + (5 if ha == "left" else -5), b[1]), s, size, ha=ha, color=color, box=True)

    def dim(self, view: View, a, b, off=(0, 30), label: str = "", color=BLUE, size=12, text_off=None):
        """A measurement between two points of the model, drawn `off` pixels away from them. `text_off` moves the
        figure off the line (and sets it level), for a measurement too short to hold it."""
        pa, pb = view.px(a), view.px(b)
        self.dim_px(pa, pb, off, label, color, size, text_off)

    def dim_px(self, pa, pb, off=(0, 30), label: str = "", color=BLUE, size=12, text_off=None):
        qa, qb = (pa[0] + off[0], pa[1] + off[1]), (pb[0] + off[0], pb[1] + off[1])
        ext = 6.0 / max(math.hypot(*off), 1e-6)
        for p0, q in ((pa, qa), (pb, qb)):
            self.line(p0, (q[0] + off[0] * ext, q[1] + off[1] * ext), color, 0.8)
        self.ops.append(("dimline", qa, qb, color))
        ang = math.degrees(math.atan2(-(qb[1] - qa[1]), qb[0] - qa[0]))
        if ang > 90 or ang <= -90:
            ang += 180
        mid = ((qa[0] + qb[0]) / 2, (qa[1] + qb[1]) / 2)
        if text_off:
            self.text((mid[0] + text_off[0], mid[1] + text_off[1]), label, size, ha="center", color=color, box=True, weight="bold")
        else:
            self.text(mid, label, size, ha="center", color=color, box=True, rot=ang, weight="bold")

    def header(self, number: str, title: str):
        self.text((28, 50), number, 46, weight="bold")
        self.text((38 + 46 * len(number), 54), title, 21, weight="bold")

    def parts_box(self, rows, x=None, y=20, width=400, title="For this step"):
        """rows: (quantity text, code or '', description). Returns the y of the box's bottom edge."""
        x = W - width - 16 if x is None else x
        line_h, pad = 36, 14
        heights = [line_h + 17 * s.count("\n") for _, _, s in rows]
        h = pad * 2 + 30 + sum(heights)
        first = len(self.ops)
        self.ops.append(("box", (x, y), width, h))
        self.text((x + pad, y + pad + 10), title, 13, weight="bold", color=GREY)
        yy = y + pad + 30
        for (qty, code, s), hh in zip(rows, heights):
            mid = yy + line_h / 2
            self.text((x + pad + 58, mid), qty, 15, ha="right", weight="bold")
            if code:
                self.badge((x + pad + 82, mid), code, 13)
            self.text((x + pad + (106 if code else 68), yy + hh / 2), s, 11.5)
            yy += hh
        self.box_ops.update(range(first, len(self.ops)))
        return y + h

    def warning(self, xy, s: str, size=12.5, width=None):
        self.ops.append(("warn", xy, s, size))

    # ---- output -------------------------------------------------------------------------------------------
    def save(self, path: Path) -> None:
        fig = plt.figure(figsize=(W / 100, H / 100), dpi=100)
        ax = fig.add_axes((0, 0, 1, 1))
        ax.imshow(self.rgb, extent=(0, W, H, 0), interpolation="none")
        ax.set_xlim(0, W)
        ax.set_ylim(H, 0)
        ax.axis("off")
        z = 5
        texts, boxes = [], []  # for the layout check below: (op index, artist), and (op index, x0, y0, x1, y1)
        for i_op, op in enumerate(self.ops):
            z += 1
            kind = op[0]
            if kind == "line":
                _, a, b, color, lw, style = op
                ax.plot([a[0], b[0]], [a[1], b[1]], style, color=color, linewidth=lw, zorder=z, solid_capstyle="round")
            elif kind == "arrow":
                _, a, b, color, lw = op
                ax.annotate("", xy=b, xytext=a, zorder=z, arrowprops={"arrowstyle": "-|>,head_length=0.7,head_width=0.35", "color": color, "linewidth": lw, "shrinkA": 0, "shrinkB": 0})
            elif kind == "dimline":
                _, a, b, color = op
                ax.annotate("", xy=b, xytext=a, zorder=z, arrowprops={"arrowstyle": "<|-|>,head_length=0.5,head_width=0.2", "color": color, "linewidth": 1.1, "shrinkA": 0, "shrinkB": 0})
            elif kind == "circle":
                _, c, r, color, lw, fill = op
                ax.add_patch(Circle(c, r, facecolor=fill or "none", edgecolor=color, linewidth=lw, zorder=z))
            elif kind == "text":
                _, xy, s, size, ha, va, color, weight, box, rot = op
                art = ax.text(xy[0], xy[1], s, fontsize=size, ha=ha, va=va, color=color, fontweight=weight, rotation=rot, rotation_mode="anchor", zorder=z, linespacing=1.25,
                              bbox={"facecolor": "white", "edgecolor": "none", "pad": 1.5, "alpha": 0.88} if box else None)
                texts.append((i_op, art, s))
            elif kind == "badge":
                _, xy, code, size = op
                r = size * 0.95
                if code[0].isdigit():
                    ax.add_patch(Circle(xy, r, facecolor=BADGE_HARDWARE, edgecolor=RED, linewidth=2.0, zorder=z))
                else:
                    ax.add_patch(FancyBboxPatch((xy[0] - r * 0.8, xy[1] - r * 0.8), 1.6 * r, 1.6 * r, boxstyle=f"round,pad={r * 0.2:.2f},rounding_size={r * 0.3:.2f}",
                                                facecolor=BADGE_LUMBER, edgecolor=INK, linewidth=1.4, zorder=z))
                ax.text(xy[0], xy[1] + 0.5, code, fontsize=size * 0.8, ha="center", va="center", color=INK, fontweight="bold", zorder=z + 0.5)
            elif kind == "box":
                _, xy, w, h = op
                ax.add_patch(FancyBboxPatch(xy, w, h, boxstyle="round,pad=0,rounding_size=10", facecolor="#fbfbf8", edgecolor=GREY, linewidth=1.2, zorder=z))
                boxes.append((xy[0], xy[1], xy[0] + w, xy[1] + h))
            elif kind == "warn":
                _, xy, s, size = op
                art = ax.text(xy[0], xy[1], s, fontsize=size, ha="left", va="center", color=INK, zorder=z, linespacing=1.3,
                              bbox={"facecolor": "#fff3d6", "edgecolor": RED, "linewidth": 1.6, "boxstyle": "round,pad=0.5"})
                texts.append((i_op, art, s))
                self.box_ops.add(i_op)
        # layout check: no lettering may run off the picture, and none may lie across a parts box or a warning
        fig.canvas.draw()
        rend = fig.canvas.get_renderer()
        self.faults = []
        ext = {}
        for i_op, art, s in texts:
            bb = art.get_window_extent(rend)
            ext[i_op] = (bb.x0, H - bb.y1, bb.x1, H - bb.y0, s)  # pixels from the top left
        for i_op, (x0, y0, x1, y1, s) in ext.items():
            name = " ".join(s.split())[:40]
            if x0 < -1 or y0 < -1 or x1 > W + 1 or y1 > H + 1:
                self.faults.append(f"'{name}' runs off the picture ({x0:.0f}, {y0:.0f}, {x1:.0f}, {y1:.0f})")
            if i_op in self.box_ops:
                continue
            fixed = boxes + [ext[j][:4] for j in self.box_ops if j in ext and self.ops[j][0] == "warn"]
            for bx0, by0, bx1, by1 in fixed:
                if x0 < bx1 and x1 > bx0 and y0 < by1 and y1 > by0:
                    self.faults.append(f"'{name}' lies across a parts box or warning")
        path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(path, dpi=100)
        plt.close(fig)
