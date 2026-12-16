"""Prototype: what should comparing two versions of a CAD model look like in the live viewer?

  cd cad_viewer && .venv/bin/python .scratch/compare-prototype/render_variants.py [--port 3951] [--no-shots]

Fills one viewer tab per way of composing versions A (old) and B (new) into one scene, so the looks can be flipped
through and compared, and saves a headless screenshot of each in build/shots/. The viewer on --port must already
run (`.venv/bin/python -m ocp_viewer --port 3951 --title "compare prototype"`). See README.md for the variants.

Test data: build/sources.json, if present, names a build123d project's Git history (see README.md); every file of
that project stays outside this public repository: each version is extracted to a temporary folder, built,
and only its parts are kept, as BREP files in build/cache/. Without it, generic_models.py's bracket and assembly are used.
"""
import argparse, json, math, subprocess, sys, tempfile, time
from pathlib import Path

import numpy as np
from build123d import Compound, Pos, Vector, import_brep
from ocp_viewer import Dim, Label, Render

HERE = Path(__file__).resolve().parent
BUILD = HERE / "build"
# ocpview (home repo, cad skill) owns the headless viewer that takes the screenshots and knows how to frame a
# camera; the prototype reuses its internals rather than copying them (throwaway code, not an API it may rely on).
sys.path.insert(0, str(HERE.parents[2] / ".agentic" / "skills" / "cad" / "scripts"))
import ocpview  # noqa: E402

# Compare colours, as RGBA. Removed/added follow the diff convention (red = only in A, green = only in B).
GREY_COMMON = (0.62, 0.62, 0.62, 0.18)
RED_REMOVED = (0.85, 0.15, 0.12, 1.0)
GREEN_ADDED = (0.15, 0.7, 0.25, 1.0)
BLUE_A = (0.2, 0.45, 0.9, 0.5)
ORANGE_B = (1.0, 0.55, 0.1, 0.5)
CYAN_GHOST = (0.1, 0.75, 0.95, 0.35)


# ==============================================================================
# Test data: two versions of a part and of an assembly
# ==============================================================================
#
# Each version is a list of (label, shape, rgba); the part is one entry of the assembly (sources.json "part"), or
# the generic bracket. Labels are unique, so the two versions pair by name.

def git(repo, *args):
    return subprocess.run(["git", "-C", repo, *args], check=True, capture_output=True, text=True).stdout.strip()


def build_version(src, rev):
    """Build `rev` of the project in `src` (once per commit hash) and load its parts."""
    sha = git(src["repo"], "rev-parse", rev)
    cache = BUILD / "cache" / sha[:12]
    if not (cache / "parts.json").exists():
        # The source goes to a temporary folder outside this (public, synced) repository and is deleted after the
        # build; only the built parts stay, as BREP files in the gitignored cache.
        with tempfile.TemporaryDirectory(prefix="compare-prototype-") as tree:
            archive = subprocess.run(["git", "-C", src["repo"], "archive", sha, src["dir"]], check=True,
                                     capture_output=True).stdout
            subprocess.run(["tar", "-x", "-C", tree], input=archive, check=True)
            t = time.monotonic()
            subprocess.run([sys.executable, str(HERE / "load_version.py"), str(Path(tree) / src["dir"]),
                            src["module"], src["function"], str(cache)], check=True)
        print(f"  built {rev} ({sha[:8]}) in {time.monotonic() - t:.1f} s")
    skip = set(src.get("skip", []))
    return [(name, import_brep(str(cache / f)), tuple(rgba) if rgba else None)
            for name, f, rgba in json.loads((cache / "parts.json").read_text()) if name not in skip]


def load_test_data():
    """(part_a, part_b, asm_a, asm_b, label_a, label_b)."""
    sources = BUILD / "sources.json"
    if sources.exists():
        src = json.loads(sources.read_text())
        asm_a, asm_b = build_version(src, src["rev_a"]), build_version(src, src["rev_b"])
        pick = lambda asm: [p for p in asm if p[0] == src["part"]]
        return pick(asm_a), pick(asm_b), asm_a, asm_b, src.get("label_a", src["rev_a"]), \
            src.get("label_b", src["rev_b"])
    import generic_models as g
    rgba = lambda items: [(n, s, tuple(c)) for n, s, c in items]
    asm_a, asm_b = rgba(g.parts(1)), rgba(g.parts(2))
    return [p for p in asm_a if p[0] == "bracket"], [p for p in asm_b if p[0] == "bracket"], asm_a, asm_b, \
        "v1", "v2"


# ==============================================================================
# Geometry helpers
# ==============================================================================

def bbox(shapes):
    lo, hi = ocpview._box(shapes)
    return np.array(lo), np.array(hi)


def with_alpha(rgba, alpha):
    return (*(rgba or (0.7, 0.7, 0.7))[:3], alpha)


def timed_boolean(name, op, timings):
    """Run one boolean; a failure or an empty result returns None (and is reported, never hidden)."""
    t = time.monotonic()
    try:
        result = op()
        ok = result is not None and result.volume > 1e-6
    except Exception as e:                                  # OCCT raises on a failed boolean
        print(f"  BOOLEAN FAILED {name}: {e}")
        result, ok = None, False
    timings.append((name, time.monotonic() - t))
    return result if ok else None


def boolean_diff(a, b, label, timings):
    """(removed = A - B, added = B - A, common = A & B), each None when empty or failed."""
    return (timed_boolean(f"{label} A-B", lambda: a - b, timings),
            timed_boolean(f"{label} B-A", lambda: b - a, timings),
            timed_boolean(f"{label} A&B", lambda: a & b, timings))


def classify_pair(a, b):
    """How part B relates to part A of the same name: identical, moved (the offset), or changed.

    A rigid move is tested as a pure translation: equal volume and bounding-box size, and B equals A shifted by the
    move of the box centre (the XOR's volume is near zero). Rotations count as changed. TODO: a real implementation
    would compare placements (Location of the assembly node) when both versions have them, before any geometry.
    """
    va, vb = a.volume, b.volume
    (la, ha), (lb, hb) = bbox([a]), bbox([b])
    tol = 1e-4 * max(va, 1.0) + 1e-3
    if abs(va - vb) > tol or np.abs((ha - la) - (hb - lb)).max() > 1e-3:
        return "changed", None
    d = (lb + hb) / 2 - (la + ha) / 2
    shifted = Pos(*d) * a if np.linalg.norm(d) > 1e-6 else a
    try:
        xor = (shifted - b).volume + (b - shifted).volume
    except Exception:
        return "changed", None
    if xor > tol:
        return "changed", None
    return ("identical", None) if np.linalg.norm(d) < 1e-3 else ("moved", d)


# ==============================================================================
# Deviation heatmap: B's surface coloured by its signed distance to A
# ==============================================================================
#
# show() cannot carry per-vertex colours (ocp_tessellate gives an object one colour), so the heatmap is per-triangle
# colour BANDS: B is tessellated, its triangles are split until no edge is longer than HEAT_EDGE mm, each triangle
# gets the distance of its centroid to A's surface, and the triangles of each band become one mesh face (ocpview's
# triangulation-only faces) in that band's colour. Sign: negative where B's surface lies inside A (material
# removed), positive outside A (added), taken from the normal of A's closest triangle.

HEAT_EDGE = 1.0              # mm, longest triangle edge on B: the heatmap's resolution
HEAT_BANDS = [0.05, 0.25, 0.5, 1.0, 2.0]     # mm, band edges of |distance|; < 0.05 is "unchanged"
HEAT_ZERO = (0.78, 0.78, 0.78, 1.0)
# blue (removed) to red (added), darker with distance; index 0 is the 0.05-0.25 band
HEAT_NEG = [(0.62, 0.78, 0.95), (0.4, 0.62, 0.92), (0.2, 0.45, 0.85), (0.1, 0.25, 0.7), (0.05, 0.1, 0.45)]
HEAT_POS = [(0.98, 0.8, 0.55), (0.98, 0.62, 0.3), (0.93, 0.4, 0.15), (0.8, 0.18, 0.08), (0.5, 0.05, 0.05)]


def tessellate(shape, tol=0.01):
    v, t = shape.tessellate(tol, 0.1)
    return np.array([tuple(p) for p in v], dtype=float), np.array(t, dtype=np.int64)


def split_long_triangles(v, t, max_edge):
    """Triangle soup (m x 3 x 3) with every edge <= max_edge: bisect each triangle's longest edge until done.

    Bisecting (not 4-way splitting) keeps long thin triangles from multiplying in both directions.
    """
    tri = v[t]
    done = []
    while len(tri):
        e = np.stack([np.linalg.norm(tri[:, (i + 1) % 3] - tri[:, i], axis=1) for i in range(3)], axis=1)
        long_ = e.max(axis=1) > max_edge
        done.append(tri[~long_])
        tri, e = tri[long_], e[long_]
        k = e.argmax(axis=1)                               # edge k runs from corner k to corner k+1
        rows = np.arange(len(tri))
        p0, p1, p2 = tri[rows, k], tri[rows, (k + 1) % 3], tri[rows, (k + 2) % 3]
        mid = (p0 + p1) / 2
        tri = np.concatenate([np.stack([p0, mid, p2], axis=1), np.stack([mid, p1, p2], axis=1)])
    return np.concatenate(done)


def closest_on_triangles(p, a, b, c):
    """Closest points on triangles (a, b, c) to points p, all n x 3 (Ericson, Real-Time Collision Detection 5.1.5)."""
    ab, ac, ap = b - a, c - a, p - a
    d1, d2 = (ab * ap).sum(1), (ac * ap).sum(1)
    bp = p - b
    d3, d4 = (ab * bp).sum(1), (ac * bp).sum(1)
    cp = p - c
    d5, d6 = (ab * cp).sum(1), (ac * cp).sum(1)
    va, vb, vc = d3 * d6 - d5 * d4, d5 * d2 - d1 * d6, d1 * d4 - d3 * d2
    denom = va + vb + vc
    denom = np.where(np.abs(denom) < 1e-30, 1e-30, denom)
    out = a + ab * (vb / denom)[:, None] + ac * (vc / denom)[:, None]       # inside the face
    with np.errstate(divide="ignore", invalid="ignore"):
        # edges, then vertices (later assignments win: vertex regions are checked last)
        m = (va <= 0) & (d4 - d3 >= 0) & (d5 - d6 >= 0)
        w = (d4 - d3) / ((d4 - d3) + (d5 - d6))
        out[m] = (b + (c - b) * w[:, None])[m]
        m = (vb <= 0) & (d2 >= 0) & (d6 <= 0)
        w = d2 / (d2 - d6)
        out[m] = (a + ac * w[:, None])[m]
        m = (vc <= 0) & (d1 >= 0) & (d3 <= 0)
        w = d1 / (d1 - d3)
        out[m] = (a + ab * w[:, None])[m]
    out[(d6 >= 0) & (d5 <= d6)] = c[(d6 >= 0) & (d5 <= d6)]
    out[(d3 >= 0) & (d4 <= d3)] = b[(d3 >= 0) & (d4 <= d3)]
    out[(d1 <= 0) & (d2 <= 0)] = a[(d1 <= 0) & (d2 <= 0)]
    return out


A_EDGE = 2.0                 # mm, longest triangle edge on A: a point of a triangle is <= 2/3 of it from the centroid


def signed_distance_to(points, shape_a, k=8):
    """Signed distance of each point to shape A's surface (mm; negative inside A), from A's fine mesh.

    Pass 1 takes the closest of the k nearest triangle centroids: an upper bound d1, right wherever triangles are
    even. Near dense patches (a hole's rim tessellates into many tiny triangles) those k can all be rim triangles
    while the true closest is a big face's, which showed as false 0.05-0.25 mm speckles on flat faces. Pass 2, for
    point with 0.03 < d1 < 0.3 mm (where the speckles were) checks every triangle whose centroid lies within
    d1 + 2/3 A_EDGE: that ball must hold the closest triangle, so those points are exact up to A's tessellation.
    Points further out keep d1 (an overestimate only where triangles crowd; run over all points < 2.5 mm, pass 2
    took minutes on a 160 mm part). TODO: a real implementation wants a BVH (or OCCT's BRepExtrema on B-rep faces).
    """
    from scipy.spatial import cKDTree
    va, ta = tessellate(shape_a)
    tri = split_long_triangles(va, ta, A_EDGE)
    tree = cKDTree(tri.mean(axis=1))

    def closest(pidx, tidx):
        """Per point in pidx (pairs with tidx), the signed distance to triangle tidx."""
        t, p = tri[tidx], points[pidx]
        q = closest_on_triangles(p, t[:, 0], t[:, 1], t[:, 2])
        d = np.linalg.norm(p - q, axis=1)
        s = np.sign(((p - q) * np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])).sum(1))
        return d, np.where(s == 0, 1, s)

    def group_min(d, s, counts):
        """The smallest d of each consecutive group of pairs, and its sign (no sort: groups are contiguous)."""
        starts = np.concatenate([[0], np.cumsum(counts)[:-1]])
        best = np.minimum.reduceat(d, starts)
        is_min = d == np.repeat(best, counts)
        return best, np.maximum.reduceat(np.where(is_min, s, -2.0), starts)

    _, idx = tree.query(points, k=k)
    best, sign = np.full(len(points), np.inf), np.ones(len(points))
    every = np.arange(len(points))
    for j in range(k):                          # k passes over all points: a running minimum, no pair arrays
        d, s = closest(every, idx[:, j])
        better = d < best
        best[better], sign[better] = d[better], s[better]

    redo = np.flatnonzero((best > 0.03) & (best < 0.3))
    for chunk in np.array_split(redo, max(1, len(redo) // 20000)):
        if not len(chunk):
            continue
        balls = tree.query_ball_point(points[chunk], best[chunk] + A_EDGE * 2 / 3 + 1e-6)
        counts = np.array([len(b) for b in balls])
        d, s = closest(np.repeat(chunk, counts), np.concatenate(balls).astype(np.int64))
        b2, s2 = group_min(d, s, counts)
        better = b2 < best[chunk]
        best[chunk[better]], sign[chunk[better]] = b2[better], s2[better]
    return best * sign


def heatmap_items(shape_b, shape_a):
    """[(label, mesh face, rgba)]: B's surface in distance bands; the triangle count and the largest distance."""
    v, t = tessellate(shape_b, 0.02)
    lo, hi = bbox([shape_b])
    tri = split_long_triangles(v, t, max(HEAT_EDGE, (hi - lo).max() / 50))
    dist = signed_distance_to(tri.mean(axis=1), shape_a)
    band = np.searchsorted(HEAT_BANDS, np.abs(dist), side="right")        # 0 = unchanged, 1..5
    band = np.minimum(band, len(HEAT_BANDS))
    items = []
    for sgn, colours, word in ((-1, HEAT_NEG, "inside A"), (1, HEAT_POS, "outside A")):
        for i in range(1, len(HEAT_BANDS) + 1):
            sel = (band == i) & (np.sign(dist) == sgn)
            if sel.any():
                lo = HEAT_BANDS[i - 1]
                hi = HEAT_BANDS[i] if i < len(HEAT_BANDS) else math.inf
                face = ocpview._mesh_face(tri[sel].reshape(-1, 3), np.arange(3 * sel.sum()).reshape(-1, 3))
                items.append((f"{word} {lo}-{hi} mm", face, (*colours[i - 1], 1.0)))
    zero = band == 0
    if zero.any():
        face = ocpview._mesh_face(tri[zero].reshape(-1, 3), np.arange(3 * zero.sum()).reshape(-1, 3))
        items.insert(0, ("unchanged", face, HEAT_ZERO))
    return items, len(tri), float(np.abs(dist).max())


# ==============================================================================
# The variants: one scene per tab
# ==============================================================================
#
# A scene is (items, annotations): items are (label, shape, rgba); annotations go to ocpview._scene (labels, dims,
# caption) plus `modes` per item where an item is drawn as edges only. Every tab of one model shares one camera
# (`frame`), so flipping tabs keeps the part where it was, as the planned compare keys would.

def tab_name_part(prefix, items):
    return [(f"{prefix}{n}", s, c) for n, s, c in items]


def variants(part_a, part_b, asm_a, asm_b, label_a, label_b, want=lambda tab: True):
    """[(tab, items, options)]; the slow scenes (assembly diff, heatmap) only when want(tab)."""
    timings = []
    a, b = part_a[0][1], part_b[0][1]
    lo, hi = bbox([a, b])
    size = hi - lo
    frame = dict(center=tuple((lo + hi) / 2), width=None)
    scenes = []

    # ---- 1: A and B plain, to flip between (the blink compare)
    scenes.append(("1 A", part_a, dict(frame, caption=f"A = {label_a}  (flip to tab '1 B')")))
    scenes.append(("1 B", part_b, dict(frame, caption=f"B = {label_b}  (flip to tab '1 A')")))

    # ---- 2: B as a transparent tinted ghost over A in its own colours
    scenes.append(("2 overlay: B ghost", tab_name_part("A ", part_a) + [("B ghost", b, CYAN_GHOST)],
                   dict(frame, caption=f"A {label_a} solid, own colours  |  B {label_b} cyan ghost 35 %")))

    # ---- 2b: A solid, B's edges on top in blue: no transparency, so no z-fighting where faces coincide.
    # The edges go in as a Compound of edges with black_edges off: Render.EDGES on a solid draws them in the default
    # edge colour (grey), and black_edges=True paints edge objects black too (both tried first).
    scenes.append(("2b overlay: B edges", tab_name_part("A ", part_a)
                   + [("B edges", Compound(b.edges()), (0.0, 0.45, 1.0, 1.0))],
                   dict(frame, show=dict(black_edges=False),
                        caption=f"A {label_a} solid in its colours  |  B {label_b} as blue edges")))

    # ---- 3: both tinted and semi-transparent
    scenes.append(("3 overlay: A blue, B orange", [("A", a, BLUE_A), ("B", b, ORANGE_B)],
                   dict(frame, caption=f"A {label_a} blue 50 %  |  B {label_b} orange 50 %")))

    # ---- 3b: both as coloured edges over B's faint faces: every outline that differs shows, nothing is hidden
    scenes.append(("3b overlay: edges A blue, B orange",
                   [("B faces", b, (0.6, 0.6, 0.6, 0.15)),
                    ("A edges", Compound(a.edges()), (0.1, 0.35, 1.0, 1.0)),
                    ("B edges", Compound(b.edges()), (1.0, 0.45, 0.0, 1.0))],
                   dict(frame, modes={"B faces": Render.FACES}, show=dict(black_edges=False), caption=(
                       f"edges: A {label_a} blue, B {label_b} orange (where both coincide, the one drawn last)"))))

    # ---- 4: side by side along X, gap from the bounding boxes, a label over each
    (la, ha), (lb, hb) = bbox([a]), bbox([b])
    gap = 0.25 * max(size[0], size[1])
    dx = ha[0] + gap - lb[0]
    b_moved = Pos(dx, 0, 0) * b
    top = max(ha[2], hb[2]) + 0.06 * max(size)
    labels = [Label(((la[0] + ha[0]) / 2, (la[1] + ha[1]) / 2, top), f"A  {label_a}"),
              Label(((lb[0] + hb[0]) / 2 + dx, (lb[1] + hb[1]) / 2, top), f"B  {label_b}")]
    scenes.append(("4 side by side", tab_name_part("A ", part_a) + [("B " + part_b[0][0], b_moved, part_b[0][2])],
                   dict(labels=labels, caption=f"A {label_a} left  |  B {label_b} right, {dx:.1f} mm along +x")))

    # ---- 5: boolean diff
    removed, added, common = boolean_diff(a, b, "part", timings)
    items = [(n, s, c) for n, s, c in (("A∩B common", common, GREY_COMMON), ("A−B removed", removed, RED_REMOVED),
                                       ("B−A added", added, GREEN_ADDED)) if s is not None]
    vol = lambda s: s.volume / 1000 if s is not None else 0.0
    scenes.append(("5 diff", items, dict(frame, caption=(
        f"red: only in A {label_a} ({vol(removed):.2f} cm³)  |  green: only in B {label_b} ({vol(added):.2f} cm³)"
        f"  |  grey 18 %: both"))))

    # ---- 5b: the same diff, common part as edges only (the changes are not behind a grey veil)
    if common is not None:
        scenes.append(("5b diff: common as edges", [("A∩B common", common, (0.35, 0.35, 0.35, 1.0))] + items[1:],
                       dict(frame, modes={"A∩B common": Render.EDGES}, caption=(
                           f"red: only in A {label_a}  |  green: only in B {label_b}  |  grey edges: both"))))

    # ---- 6: assembly, A and B plain, then a per-part diff paired by name
    alo, ahi = bbox([s for _, s, _ in asm_a + asm_b])
    asm_frame = dict(center=tuple((alo + ahi) / 2), width=None)
    scenes.append(("6 asm A", asm_a, dict(asm_frame, caption=f"assembly A = {label_a}")))
    scenes.append(("6 asm B", asm_b, dict(asm_frame, caption=f"assembly B = {label_b}")))
    if want("6 asm diff per part"):
        scenes.append(("6 asm diff per part", *assembly_diff(asm_a, asm_b, asm_frame, label_a, label_b, timings)))

    # ---- 7: deviation heatmap on B
    if not want("7 heatmap"):
        return scenes, timings
    t = time.monotonic()
    heat, n_tri, worst = heatmap_items(b, a)
    timings.append((f"heatmap ({n_tri} triangles)", time.monotonic() - t))
    scale, scale_labels = heat_legend(lo, hi)
    scenes.append(("7 heatmap", heat + scale + [("B edges", Compound(b.edges()), (0.1, 0.1, 0.1, 1.0))],
                   dict(frame, labels=scale_labels, caption=(
                       f"B {label_b} coloured by distance to A {label_a}: blue = B inside A (removed), "
                       f"red = B outside A (added), grey < 0.05 mm; bands 0.05/0.25/0.5/1/2 mm; max {worst:.2f} mm"))))
    return scenes, timings


def heat_legend(lo, hi):
    """The colour scale as a bar of coloured blocks standing right of the part, with labels at the band edges.

    Geometry, because no annotation has several colours (the caption is one text); coloured labels in a column
    were tried first and the label layout shuffled them out of order to avoid overlaps.
    """
    from build123d import Box, Align
    size = hi - lo
    w = 0.05 * size.max()
    seg = (hi[2] - lo[2]) / 11
    x, y = hi[0] + 0.15 * size[0], hi[1]
    rows = [(HEAT_POS[i], f"+{e}") for i, e in reversed(list(enumerate(HEAT_BANDS)))]
    rows += [(HEAT_ZERO[:3], "±0.05")] + [(HEAT_NEG[i], f"−{e}") for i, e in enumerate(HEAT_BANDS)]
    items, labels = [], []
    for i, (colour, text) in enumerate(rows):
        z = hi[2] - (i + 1) * seg
        items.append((f"scale {text}", Pos(x, y, z) * Box(w, w, seg, align=(Align.CENTER, Align.CENTER, Align.MIN)),
                      (*colour, 1.0)))
        # a label per block's lower (|d| growing outward) edge; the ±0.05 block is labelled at its middle
        at_z = z + seg / 2 if text.startswith("±") else (z if i < 5 else z + seg)
        if text in ("+2.0", "+0.5", "±0.05", "−0.5", "−2.0"):      # every block labelled overlapped
            labels.append(Label((x + w / 2, y, at_z), text + " mm", leader=(50, 0)))
    return items, labels


def assembly_diff(asm_a, asm_b, frame, label_a, label_b, timings):
    """Per part, paired by name: identical -> faint grey; moved only -> ghost at the old place, solid at the new one,
    an arrow and a label; changed -> red/green/grey boolean diff; only in one version -> all red or all green."""
    by_a, by_b = {n: (s, c) for n, s, c in asm_a}, {n: (s, c) for n, s, c in asm_b}
    items, dims, labels, counts = [], [], [], {"identical": 0, "moved": 0, "changed": 0, "added": 0, "removed": 0}
    t0 = time.monotonic()
    for name in list(by_a) + [n for n in by_b if n not in by_a]:
        if name not in by_b:
            items.append((f"{name} (removed)", by_a[name][0], RED_REMOVED))
            counts["removed"] += 1
            continue
        if name not in by_a:
            items.append((f"{name} (added)", by_b[name][0], GREEN_ADDED))
            counts["added"] += 1
            continue
        (a, ca), (b, cb) = by_a[name], by_b[name]
        kind, d = classify_pair(a, b)
        counts[kind] += 1
        if kind == "identical":
            items.append((name, b, GREY_COMMON))
        elif kind == "moved":
            items.append((f"{name} (old place)", a, with_alpha(ca, 0.25)))
            items.append((name, b, with_alpha(cb, 1.0)))
            (lo, hi) = bbox([a])
            old = np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, hi[2]])     # top centre: not hidden inside
            new = old + d
            dims.append(Dim(tuple(old), tuple(new), f"{np.linalg.norm(d):.2f}", color="#d06000"))
            axis = "".join(f" {'xyz'[i]}{v:+.2f}" for i, v in enumerate(d) if abs(v) > 1e-3)
            labels.append(Label(tuple(new), f"{name} moved{axis}", color="#d06000", leader=True))
        else:
            removed, added, common = boolean_diff(a, b, name, timings)
            items += [(f"{name} {w}", s, c) for w, s, c in (("common", common, GREY_COMMON),
                                                            ("removed", removed, RED_REMOVED),
                                                            ("added", added, GREEN_ADDED)) if s is not None]
    timings.append(("assembly classify + diff total", time.monotonic() - t0))
    summary = ", ".join(f"{v} {k}" for k, v in counts.items() if v)
    return items, dict(frame, dims=dims, labels=labels, caption=(
        f"per part, A {label_a} -> B {label_b}: {summary}  |  red only in A, green only in B, faint grey unchanged, "
        f"orange arrow + label: moved only (ghost at the old place)"))


# ==============================================================================
# Show every scene in its tab and take its screenshot
# ==============================================================================

def show_scene(tab, items, opts, view, port, out):
    modes, overrides = opts.pop("modes", {}), opts.pop("show", {})
    objs, kw, _ = ocpview._scene(items, view=view, **opts)
    kw.update(overrides)
    kw["modes"] = [modes.get(n, Render.ALL) for n, _, _ in items]
    kw["names"] = [n for n, _, _ in items]
    ocpview._show_and_save(objs, kw, out, port, None, tab)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--port", type=int, default=3951)
    ap.add_argument("--view", default="iso-right")
    ap.add_argument("--no-shots", action="store_true", help="fill the tabs only, no screenshots")
    ap.add_argument("--only", help="only tabs whose name starts with this")
    args = ap.parse_args()
    if args.port in (3940, 3941):
        sys.exit("refusing to draw into Felix's live viewer (3940) or ocpview's headless one (3941)")
    ocpview._request({"cmd": "ping"}, sys.executable)     # starts ocpview's headless viewer for the screenshots

    t = time.monotonic()
    data = load_test_data()
    print(f"test data loaded in {time.monotonic() - t:.1f} s: part {data[0][0][0]}, assembly of {len(data[2])} / "
          f"{len(data[3])} parts")
    scenes, timings = variants(*data, want=lambda tab: not args.only or tab.startswith(args.only))
    shots = BUILD / "shots"
    for tab, items, opts in scenes:
        if args.only and not tab.startswith(args.only):
            continue
        slug = "".join(ch if ch.isalnum() else "-" for ch in tab).strip("-").lower()
        out = None if args.no_shots else shots / f"{slug}.png"
        t = time.monotonic()
        show_scene(tab, items, dict(opts), args.view, args.port, out)
        print(f"  tab {tab!r}: {len(items)} objects, {time.monotonic() - t:.1f} s" + (f" -> {out}" if out else ""))
    if not args.only:            # a show() makes its tab the active one: end on the first, so the strip reads from the left
        tab, items, opts = scenes[0]
        show_scene(tab, items, dict(opts), args.view, args.port, None)
    print("timings:")
    for name, s in timings:
        print(f"  {s:6.2f} s  {name}")
    print(f"http://127.0.0.1:{args.port}/viewer")


if __name__ == "__main__":
    main()
