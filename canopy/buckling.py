"""Buckling lengths of the open frame's posts (comparison study, canopy/open_frame.py), from a plane frame.

The rule 2.1 x the height to the brace takes the post as held upright by its brace and the frame above as rigid. Neither is
true of a slim frame, so the critical load is calculated: an elastic plane frame with the geometric stiffness of its loaded
posts, every post carrying the same load at its head. That load is on the safe side: a post beside less loaded ones buckles later."""

from __future__ import annotations

import itertools
import math

import numpy as np

from . import timber
from .params import P


class Plane:
    """Plane frame: nodes (x, z), members with optional hinges at their ends, supports, unit loads."""

    def __init__(self):
        self.nodes: dict[str, tuple[float, float]] = {}
        self.members, self.loads, self.held = [], {}, set()

    def node(self, name, x, z):
        self.nodes[name] = (float(x), float(z))
        return name

    def member(self, a, b, ea, ei, hinge_a=False, hinge_b=False, parts=1):
        (xa, za), (xb, zb) = self.nodes[a], self.nodes[b]
        names = [a, *(self.node(f"{a}>{b}:{k}", xa + (xb - xa) * k / parts, za + (zb - za) * k / parts) for k in range(1, parts)), b]
        for k, (i, j) in enumerate(itertools.pairwise(names)):
            self.members.append((i, j, ea, ei, hinge_a and k == 0, hinge_b and k == parts - 1))

    def critical_factor(self) -> float:
        """Factor on the loads at which the frame buckles."""
        at = {n: 3 * k for k, n in enumerate(self.nodes)}
        size, rows = 3 * len(at), []
        for i, j, *_rest, ha, hb in self.members:
            dof = [at[i], at[i] + 1, at[i] + 2, at[j], at[j] + 1, at[j] + 2]
            for hinge, where in ((ha, 2), (hb, 5)):
                if hinge:  # a hinged end turns on its own
                    dof[where], size = size, size + 1
            rows.append(dof)
        k, geo, f = np.zeros((size, size)), np.zeros((size, size)), np.zeros(size)
        local = []
        for (i, j, ea, ei, *_), dof in zip(self.members, rows):
            (xa, za), (xb, zb) = self.nodes[i], self.nodes[j]
            ln = math.hypot(xb - xa, zb - za)
            c, s = (xb - xa) / ln, (zb - za) / ln
            turn = np.kron(np.eye(2), [[c, s, 0], [-s, c, 0], [0, 0, 1]])
            b = ei / ln**3
            bend = b * np.array([[12, 6 * ln, -12, 6 * ln], [6 * ln, 4 * ln**2, -6 * ln, 2 * ln**2], [-12, -6 * ln, 12, -6 * ln], [6 * ln, 2 * ln**2, -6 * ln, 4 * ln**2]])
            ke = np.zeros((6, 6))
            ke[np.ix_([1, 2, 4, 5], [1, 2, 4, 5])] = bend
            ke[np.ix_([0, 3], [0, 3])] = ea / ln * np.array([[1, -1], [-1, 1]])
            k[np.ix_(dof, dof)] += turn.T @ ke @ turn
            local.append((ke, turn, ln))
        for n, (fx, fz) in self.loads.items():
            f[at[n]] += fx
            f[at[n] + 1] += fz
        used = {d for dof in rows for d in dof}
        free = [d for d in range(size) if d in used and d not in {at[n] + q for n, q in self.held}]
        u = np.zeros(size)
        u[free] = np.linalg.solve(k[np.ix_(free, free)], f[free])
        for (ke, turn, ln), dof in zip(local, rows):
            push = (ke @ turn @ u[dof])[0]  # compression +
            g = np.zeros((6, 6))
            g[np.ix_([1, 2, 4, 5], [1, 2, 4, 5])] = push / (30 * ln) * np.array([[36, 3 * ln, -36, 3 * ln], [3 * ln, 4 * ln**2, -3 * ln, -(ln**2)], [-36, -3 * ln, 36, -3 * ln], [3 * ln, -(ln**2), -3 * ln, 4 * ln**2]])
            geo[np.ix_(dof, dof)] += turn.T @ g @ turn
        inverse = np.linalg.eigvals(np.linalg.solve(k[np.ix_(free, free)], geo[np.ix_(free, free)]))
        return 1.0 / float(max(inverse.real))


def _stiff(section: str, plies: int = 1) -> tuple[float, float]:
    q, e = timber.section(section, plies), timber.adjusted(section, 1.0).e
    return e * q.a, e * q.ix


def post_lengths(p: P, g: P) -> dict[str, tuple[float, float]]:
    """Buckling length (in) of the posts of each line: for sway east-west and for sway north-south."""
    f, pier = p.frame, g.z_pier_top
    post, beam = _stiff(f.post), _stiff(f.beam, f.beam_plies)
    rafter = _stiff(f.rafter, p.model.bent_rafter_plies)
    kns, kew = _stiff(f.brace_ns), _stiff(f.brace_ew)

    bent = Plane()  # one bent, seen from the side
    lines = {"S": g.y_post_s, "N": g.y_post_n}
    for ln, y in lines.items():
        bent.node(f"0{ln}", y, pier)
        bent.node(f"K{ln}", y, g.brace_ns[ln].z_post)
        bent.node(f"T{ln}", y, g.zc(y))
        bent.node(f"R{ln}", *g.brace_ns[ln].b)
        bent.member(f"0{ln}", f"K{ln}", *post, parts=8)
        bent.member(f"K{ln}", f"T{ln}", *post, hinge_b=True, parts=4)
        bent.member(f"K{ln}", f"R{ln}", *kns, hinge_a=True, hinge_b=True)
        bent.held |= {(f"0{ln}", 0), (f"0{ln}", 1)}
        bent.loads[f"T{ln}"] = (0.0, -1.0)
    for a, b in itertools.pairwise(("TS", "RS", "RN", "TN")):
        bent.member(a, b, *rafter, parts=2)
    ei = post[1]

    def length(factor):
        return math.pi * math.sqrt(ei / factor)

    ns = length(bent.critical_factor())
    out = {}
    for ln, y in lines.items():  # one line of four posts, seen from the south
        row, ke = Plane(), g.brace_ew[ln]
        n = len(g.post_x)
        for i, x in enumerate(g.post_x):
            row.node(f"0{i}", x, pier)
            row.node(f"K{i}", x, ke.z_post)
            row.node(f"B{i}", x, ke.z_beam)
            row.node(f"T{i}", x, g.zc(y))
            row.member(f"0{i}", f"K{i}", *post, parts=8)
            row.member(f"K{i}", f"B{i}", *post, parts=3)
            row.member(f"B{i}", f"T{i}", *post)
            row.held |= {(f"0{i}", 0), (f"0{i}", 1)}
            row.loads[f"T{i}"] = (0.0, -1.0)
        for j in range(n - 1):
            row.node(f"L{j}", g.post_x[j] + ke.drop, ke.z_beam)
            row.node(f"M{j}", g.post_x[j + 1] - ke.drop, ke.z_beam)
            row.member(f"B{j}", f"L{j}", *beam, hinge_a=True)
            row.member(f"L{j}", f"M{j}", *beam, parts=2)
            row.member(f"M{j}", f"B{j + 1}", *beam, hinge_b=True)
            row.member(f"K{j}", f"L{j}", *kew, hinge_a=True, hinge_b=True)
            row.member(f"K{j + 1}", f"M{j}", *kew, hinge_a=True, hinge_b=True)
        out[ln] = (length(row.critical_factor()), ns)
    return out
