"""
Mesh helpers for the MP4/4 build: smooth interpolation, lofts through cross-sections,
lathes (wheels), tubes (suspension) and flat extrusions (endplates).

Every object is built in world coordinates with its origin at the world origin (unless a pivot
is given), so object coordinates equal world coordinates. The livery bake relies on that.
Axes: X forward (nose at +X), Y to the car's left, Z up, metres. The ground is z = 0.
"""

import math

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector


def pchip(xs, ys, x):
    """Monotone cubic interpolation (no overshoot), so body lines stay fair between stations."""
    xs = np.asarray(xs, float)
    ys = np.asarray(ys, float)
    x = np.atleast_1d(np.asarray(x, float))
    h = np.diff(xs)
    d = np.diff(ys) / h
    m = np.zeros_like(ys)
    for i in range(1, len(xs) - 1):
        if d[i - 1] * d[i] > 0:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
    m[0], m[-1] = d[0], d[-1]
    i = np.clip(np.searchsorted(xs, x) - 1, 0, len(xs) - 2)
    t = (x - xs[i]) / h[i]
    t2, t3 = t * t, t * t * t
    return ((2 * t3 - 3 * t2 + 1) * ys[i] + (t3 - 2 * t2 + t) * h[i] * m[i]
            + (-2 * t3 + 3 * t2) * ys[i + 1] + (t3 - t2) * h[i] * m[i + 1])


def curve(stations, x):
    """stations: [(x, value), ...] sorted by x."""
    xs, ys = zip(*stations)
    return float(pchip(xs, ys, x)[0])


_collections = {}


def collection(name):
    if name not in _collections:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
        _collections[name] = col
    return _collections[name]


def new_object(name, bm, material=None, col="Car", smooth=True, origin=None):
    mesh = bpy.data.meshes.new(name)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        mesh.shade_smooth()
    obj = bpy.data.objects.new(name, mesh)
    collection(col).objects.link(obj)
    if material is not None:
        mats = material if isinstance(material, (list, tuple)) else [material]
        for m in mats:
            mesh.materials.append(m)
    if origin is not None:
        o = Vector(origin)
        mesh.transform(Matrix.Translation(-o))
        obj.location = o
    return obj


def loft(bm, rings, cap_start=True, cap_end=True, closed=True):
    """Join rings of equal length with quads. Returns (start cap face, end cap face, all verts)."""
    vs = [[bm.verts.new(p) for p in ring] for ring in rings]
    n = len(rings[0])
    seg = n if closed else n - 1
    for a, b in zip(vs[:-1], vs[1:]):
        for j in range(seg):
            k = (j + 1) % n
            bm.faces.new((a[j], a[k], b[k], b[j]))
    caps = [None, None]
    if closed and cap_start:
        caps[0] = bm.faces.new(list(reversed(vs[0])))
    if closed and cap_end:
        caps[1] = bm.faces.new(vs[-1])
    return caps, vs


def superellipse(x, hw, zb, zt, n_top=2.5, n_bot=4.0, count=40, yc=0.0):
    """A ring in the plane x = const. Counter-clockwise seen from the front (+X)."""
    zc, hh = (zb + zt) / 2, (zt - zb) / 2
    ring = []
    for i in range(count):
        t = 2 * math.pi * i / count
        c, s = math.cos(t), math.sin(t)
        n = n_top if s >= 0 else n_bot
        y = hw * math.copysign(abs(c) ** (2 / n), c)
        z = zc + hh * math.copysign(abs(s) ** (2 / n), s)
        ring.append((x, yc + y, z))
    return ring


def resample(poly, count, closed=True):
    """Resample a 2D/3D polyline to `count` points evenly spaced along its length."""
    pts = [Vector(p) for p in poly]
    if closed:
        pts.append(pts[0])
    lens = [0.0]
    for a, b in zip(pts[:-1], pts[1:]):
        lens.append(lens[-1] + (b - a).length)
    total = lens[-1]
    out = []
    n = count if closed else count - 1
    j = 0
    for i in range(count):
        d = total * i / n
        while j < len(lens) - 2 and lens[j + 1] < d:
            j += 1
        seg = lens[j + 1] - lens[j]
        t = 0 if seg == 0 else (d - lens[j]) / seg
        out.append(tuple(pts[j].lerp(pts[j + 1], t)))
    return out


def rounded_rect(y0, y1, z0, z1, r_tl, r_tr, r_br, r_bl, steps=5):
    """Rounded rectangle in the (y, z) plane, counter-clockwise from the bottom-left."""
    def arc(cy, cz, r, a0, a1):
        if r <= 0:
            return [(cy, cz)]
        return [(cy + r * math.cos(a0 + (a1 - a0) * k / steps), cz + r * math.sin(a0 + (a1 - a0) * k / steps))
                for k in range(steps + 1)]
    pts = []
    pts += arc(y0 + r_bl, z0 + r_bl, r_bl, math.pi, 1.5 * math.pi)
    pts += arc(y1 - r_br, z0 + r_br, r_br, 1.5 * math.pi, 2 * math.pi)
    pts += arc(y1 - r_tr, z1 - r_tr, r_tr, 0, 0.5 * math.pi)
    pts += arc(y0 + r_tl, z1 - r_tl, r_tl, 0.5 * math.pi, math.pi)
    return pts


def extrude_profile(bm, profile_uv, axis, t0, t1, mapping):
    """Extrude a closed 2D profile between two planes. mapping(u, v, t) -> (x, y, z)."""
    rings = [[mapping(u, v, t) for (u, v) in profile_uv] for t in (t0, t1)]
    return loft(bm, rings)


def tube(bm, a, b, r, sides=10, flat=1.0):
    """A cylinder from point a to point b. `flat` < 1 makes an oval (aero-section wishbone)."""
    a, b = Vector(a), Vector(b)
    axis = (b - a).normalized()
    side = axis.cross(Vector((0, 0, 1)))
    if side.length < 1e-3:
        side = axis.cross(Vector((1, 0, 0)))
    side.normalize()
    up = side.cross(axis).normalized()
    rings = []
    for p in (a, b):
        rings.append([tuple(p + side * (r * math.cos(2 * math.pi * i / sides))
                            + up * (r * flat * math.sin(2 * math.pi * i / sides))) for i in range(sides)])
    return loft(bm, rings)


def lathe(bm, profile_rw, center, axis='Y', segments=48):
    """Revolve a closed (radius, width) profile around an axis through `center`."""
    cx, cy, cz = center
    rings = []
    for (r, w) in profile_rw:
        ring = []
        for i in range(segments):
            a = 2 * math.pi * i / segments
            if axis == 'Y':
                ring.append((cx + r * math.cos(a), cy + w, cz + r * math.sin(a)))
            elif axis == 'X':
                ring.append((cx + w, cy + r * math.cos(a), cz + r * math.sin(a)))
            else:
                ring.append((cx + r * math.cos(a), cy + r * math.sin(a), cz + w))
        rings.append(ring)
    # Profile is closed: connect last ring back to the first.
    vs = [[bm.verts.new(p) for p in ring] for ring in rings]
    for a, b in zip(vs, vs[1:] + vs[:1]):
        for j in range(segments):
            k = (j + 1) % segments
            bm.faces.new((a[j], a[k], b[k], b[j]))
    return vs


def box(bm, center, size, rot=None):
    cx, cy, cz = center
    sx, sy, sz = (s / 2 for s in size)
    m = rot or Matrix.Identity(3)
    corners = [(-sx, -sy, -sz), (sx, -sy, -sz), (sx, sy, -sz), (-sx, sy, -sz),
               (-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz)]
    v = [bm.verts.new(Vector((cx, cy, cz)) + m @ Vector(c)) for c in corners]
    for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        bm.faces.new([v[i] for i in f])
    return v


def airfoil(chord, thickness=0.12, camber=0.04, count=24):
    """A cambered airfoil as a closed (x, z) polygon, leading edge at x = 0, trailing edge at chord."""
    up, lo = [], []
    for i in range(count + 1):
        b = (1 - math.cos(math.pi * i / count)) / 2
        t = 5 * thickness * (0.2969 * math.sqrt(b) - 0.126 * b - 0.3516 * b ** 2 + 0.2843 * b ** 3 - 0.1036 * b ** 4)
        c = camber * 4 * b * (1 - b)
        up.append((b * chord, (c + t) * chord))
        lo.append((b * chord, (c - t) * chord))
    return up + list(reversed(lo[1:-1]))


def wing(bm, le_x, z, chord, span_y0, span_y1, aoa_deg, thickness=0.12, camber=0.05):
    """A straight wing between y0 and y1. Trailing edge rises by aoa (nose-down incidence for downforce)."""
    a = math.radians(aoa_deg)
    prof = airfoil(chord, thickness, camber)
    rings = []
    for y in (span_y0, span_y1):
        ring = []
        for (px, pz) in prof:
            # Downforce wing: flip camber (pressure side up) and rotate trailing edge upward.
            pz = -pz
            rx = px * math.cos(a)
            rz = px * math.sin(a) + pz * math.cos(a)
            ring.append((le_x - rx, y, z + rz))
        rings.append(ring)
    return loft(bm, rings)
