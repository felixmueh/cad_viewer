"""PROTOTYPE, throwaway: data for animate.html, the animated compare of two versions of an assembly.

  cd cad_viewer && .venv/bin/python .scratch/compare-prototype/build_animation.py [--data real|generic]

Pairs the parts of the old version (B) and the new version (A) by name and classes each pair:
  identical       same shape, same placement
  moved           same shape, other placement: a rigid transform (rotation included) maps B's part onto A's
  moved+changed   the placement changed (the part's Location) and the shape too
  changed         same placement, other shape
  added / removed only in A / only in B
The rigid transform is looked for in this order: the change of the part's Location (what an assembly node
carries); a pure translation of the centre of mass (a move baked into the geometry); the principal axes of
inertia (a baked rotation). A candidate counts when it maps B's vertices onto A's (and volume and area agree).

For changed and moved+changed parts, the boolean pieces are computed in B's frame (A brought back by the inverse
transform), so every piece of a part travels with one transform: removed = B - A', added = A' - B, common = B & A'.

Writes build/anim[-generic]/data.js (one manifest plus base64 float32/uint32 arrays: triangle meshes and edge
polylines per piece), which animate.html loads with a <script> tag, so the page opens from file:// as well.

Test data: build/sources.json (gitignored, a real project's Git history, see README.md) through
render_variants.build_version; --data generic uses generic_models.py, with the block also turned 15 degrees about Z
so the rotation path is exercised.
"""
import argparse, base64, json, math, sys, time
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree
from build123d import Location, Pos, Rot, Box, Align
from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.BRepGProp import BRepGProp
from OCP.GCPnts import GCPnts_QuasiUniformDeflection
from OCP.GProp import GProp_GProps
from OCP.gp import gp_Trsf

HERE = Path(__file__).resolve().parent
BUILD = HERE / "build"


# ==============================================================================
# Test data: [(name, shape, rgba)] for the old and the new version
# ==============================================================================

def load(which):
    if which == "real":
        sys.path.insert(0, str(HERE))
        import render_variants as rv           # owns the git archive + cached build of each commit
        src = json.loads((BUILD / "sources.json").read_text())
        old, new = rv.build_version(src, src["rev_a"]), rv.build_version(src, src["rev_b"])
        return old, new, src.get("label_a", src["rev_a"]), src.get("label_b", src["rev_b"]), "anim"
    sys.path.insert(0, str(HERE))
    import generic_models as g
    rgba = lambda items: [(n, s, tuple(c)) for n, s, c in items]
    old, new = rgba(g.parts(1)), rgba(g.parts(2))
    # the block: moved 12 mm along x in version 2; here also turned 15 degrees about its vertical axis
    new = [(n, Pos(67, 0, 0) * Rot(0, 0, 15) * Box(16, 16, 20, align=(Align.CENTER, Align.CENTER, Align.MIN)), c)
           if n == "block" else (n, s, c) for n, s, c in new]
    return old, new, "v1", "v2", "anim-generic"


# ==============================================================================
# Rigid transforms (4x4 numpy) and shape fingerprints
# ==============================================================================

def trsf_to_np(t):
    m = np.eye(4)
    for i in range(3):
        for j in range(4):
            m[i, j] = t.Value(i + 1, j + 1)
    return m


def np_to_loc(m):
    t = gp_Trsf()
    t.SetValues(*[float(m[i, j]) for i in range(3) for j in range(4)])
    return Location(t)


def props(shape):
    """Volume, area, centre of mass, inertia matrix about it, vertex array."""
    g = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape.wrapped, g)
    ga = GProp_GProps()
    BRepGProp.SurfaceProperties_s(shape.wrapped, ga)
    c = g.CentreOfMass()
    mi = g.MatrixOfInertia()
    inertia = np.array([[mi.Value(i, j) for j in (1, 2, 3)] for i in (1, 2, 3)])
    verts = np.array([tuple(v) for v in shape.vertices()]) if shape.vertices() else np.zeros((0, 3))
    return dict(V=g.Mass(), A=ga.Mass(), c=np.array([c.X(), c.Y(), c.Z()]), I=inertia, verts=verts)


def maps_onto(m, pb, pa, tol=1e-3):
    """Does transform m map B's vertices onto A's (one to one within tol mm)?"""
    vb, va = pb["verts"], pa["verts"]
    if len(vb) != len(va) or not len(vb):
        return False
    moved = vb @ m[:3, :3].T + m[:3, 3]
    d1, _ = cKDTree(va).query(moved)
    d2, _ = cKDTree(moved).query(va)
    return max(d1.max(), d2.max()) < tol


def same_invariants(pb, pa):
    rel = lambda x, y: abs(x - y) <= 1e-6 * max(abs(x), abs(y), 1.0)
    return rel(pb["V"], pa["V"]) and rel(pb["A"], pa["A"])


def candidate_transforms(b, a, pb, pa):
    """[(how, 4x4)] that might map B onto A, cheapest and most likely first."""
    out = [("location", trsf_to_np(a.location.wrapped.Transformation())
            @ np.linalg.inv(trsf_to_np(b.location.wrapped.Transformation())))]
    t = np.eye(4)
    t[:3, 3] = pa["c"] - pb["c"]
    out.append(("centre of mass", t))
    eb, Eb = np.linalg.eigh(pb["I"])
    ea, Ea = np.linalg.eigh(pa["I"])
    gaps = np.diff(ea) / max(ea.max(), 1e-9)
    if np.allclose(eb, ea, rtol=1e-6) and gaps.min() > 1e-4:        # distinct moments: axes are defined up to sign
        for s in ((1, 1, 1), (1, -1, -1), (-1, 1, -1), (-1, -1, 1)):
            r = Ea @ np.diag(s) @ Eb.T
            if np.linalg.det(r) < 0:
                r = Ea @ np.diag((-s[0], s[1], s[2])) @ Eb.T
            m = np.eye(4)
            m[:3, :3], m[:3, 3] = r, pa["c"] - r @ pb["c"]
            out.append(("principal axes", m))
    return out


def is_identity(m, tol=1e-6):
    return np.abs(m - np.eye(4)).max() < tol


def motion(m, centre):
    """The transform as a turn about `centre` plus a shift of it: {c, d, axis, angle (deg)} for the page."""
    r = m[:3, :3]
    angle = math.degrees(math.acos(max(-1.0, min(1.0, (np.trace(r) - 1) / 2))))
    if angle < 1e-6:
        axis = np.array([0.0, 0.0, 1.0])
    else:
        axis = np.array([r[2, 1] - r[1, 2], r[0, 2] - r[2, 0], r[1, 0] - r[0, 1]])
        if np.linalg.norm(axis) < 1e-9:               # 180 degrees: axis from r + I
            w, v = np.linalg.eigh((r + np.eye(3)) / 2)
            axis = v[:, w.argmax()]
        axis = axis / np.linalg.norm(axis)
    d = (r @ centre + m[:3, 3]) - centre
    return dict(c=centre.tolist(), d=d.tolist(), axis=axis.tolist(), angle=angle)


def delta_text(mo):
    """'Δz −1.00', 'Δ x +2.00 z −1.00', '15.0° about Z', combined with ', '."""
    parts = []
    d = np.array(mo["d"])
    nz = [(k, v) for k, v in zip("xyz", d) if abs(v) >= 0.005]
    num = lambda v: f"{v:+.2f}".replace("-", "−")
    if len(nz) == 1:
        parts.append(f"Δ{nz[0][0]} {num(nz[0][1])}")
    elif nz:
        parts.append("Δ " + " ".join(f"{k} {num(v)}" for k, v in nz) + f" (|{np.linalg.norm(d):.2f}|)")
    if mo["angle"] >= 0.05:
        ax = np.array(mo["axis"])
        k = int(np.abs(ax).argmax())
        if abs(abs(ax[k]) - 1) < 1e-4:
            parts.append(f"{mo['angle'] * np.sign(ax[k]):.1f}° about {'XYZ'[k]}")
        else:
            parts.append(f"{mo['angle']:.1f}° about ({ax[0]:.2f}, {ax[1]:.2f}, {ax[2]:.2f})")
    return ", ".join(parts)


# ==============================================================================
# Meshes: triangle soups and edge polylines, packed into one binary blob
# ==============================================================================

class Blob:
    def __init__(self):
        self.chunks, self.size = [], 0

    def add(self, arr):
        arr = np.ascontiguousarray(arr)
        off = self.size
        self.chunks.append(arr.tobytes())
        self.size += arr.nbytes
        return [off, int(arr.size)]


def mesh_of(shape, blob, tol, edge_tol):
    v, t = shape.tessellate(tol, 0.3)
    pos = np.array([tuple(p) for p in v], dtype=np.float32).reshape(-1, 3)
    idx = np.array(t, dtype=np.uint32).reshape(-1)
    segs = []
    for e in shape.edges():
        try:
            curve = BRepAdaptor_Curve(e.wrapped)
            disc = GCPnts_QuasiUniformDeflection(curve, edge_tol)
            pts = [disc.Value(i) for i in range(1, disc.NbPoints() + 1)]
        except Exception:
            continue
        pts = [(p.X(), p.Y(), p.Z()) for p in pts]
        segs += [c for p, q in zip(pts, pts[1:]) for c in (p, q)]     # LineSegments: pairs of points
    lines = np.array(segs, dtype=np.float32).reshape(-1)
    return dict(pos=blob.add(pos.reshape(-1)), idx=blob.add(idx), lines=blob.add(lines), tris=len(idx) // 3)


# ==============================================================================

def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--data", choices=["real", "generic"],
                    default="real" if (BUILD / "sources.json").exists() else "generic")
    args = ap.parse_args()

    t0 = time.monotonic()
    old, new, label_old, label_new, outname = load(args.data)
    t_load = time.monotonic() - t0
    skip = set()
    if args.data == "real":
        skip = set(json.loads((BUILD / "sources.json").read_text()).get("skip", []))
    by_old = {n: (s, c) for n, s, c in old if n not in skip}
    by_new = {n: (s, c) for n, s, c in new if n not in skip}
    names = list(by_old) + [n for n in by_new if n not in by_old]

    allpts = np.array([tuple(v) for n in names for s in (by_old.get(n, (None,))[0], by_new.get(n, (None,))[0])
                       if s is not None for v in (s.bounding_box().min, s.bounding_box().max)])
    lo, hi = allpts.min(0), allpts.max(0)
    diag = float(np.linalg.norm(hi - lo))
    tol, edge_tol = max(0.02, diag * 2e-4), max(0.02, diag * 1e-4)

    blob, parts, timings = Blob(), [], {"classify": 0.0, "booleans": 0.0, "mesh": 0.0}
    boolean_log = []
    for name in names:
        b, cb = by_old.get(name, (None, None))
        a, ca = by_new.get(name, (None, None))
        colour = list((cb or ca or (0.7, 0.7, 0.7, 1.0)))[:3]
        part = dict(name=name, colour=colour, cls=None, motion=None, label=None, how=None, pieces={})
        t = time.monotonic()
        m = np.eye(4)
        if a is None or b is None:
            part["cls"] = "removed" if a is None else "added"
        else:
            pb, pa = props(b), props(a)
            cands = candidate_transforms(b, a, pb, pa)
            m = cands[0][1]                             # the placement change, used when the shape changed too
            ok = [(how, mm) for how, mm in cands if same_invariants(pb, pa) and maps_onto(mm, pb, pa)]
            # the placement change when it fits; else the smallest turn (a symmetric part fits several)
            match = ok[0] if ok and ok[0][0] == "location" else min(
                ok, key=lambda c: (round(motion(c[1], pb["c"])["angle"], 3), np.linalg.norm(c[1][:3, 3])), default=None)
            if match:
                part["how"], m = match
                part["cls"] = "identical" if is_identity(m, 1e-5) else "moved"
            else:
                part["cls"] = "changed" if is_identity(m, 1e-5) else "moved+changed"
                part["how"] = None if part["cls"] == "changed" else "location"
            if part["cls"] in ("moved", "moved+changed"):
                part["motion"] = motion(m, pb["c"])
                part["label"] = delta_text(part["motion"])
        timings["classify"] += time.monotonic() - t

        # every piece in B's frame; the page carries a part's pieces with its motion
        a_back = a.moved(np_to_loc(np.linalg.inv(m))) if a is not None and not is_identity(m) else a
        shapes = {}
        if b is not None:
            shapes["old"] = b
        if a is not None and part["cls"] not in ("identical", "moved"):
            shapes["new"] = a_back
        if part["cls"] in ("changed", "moved+changed"):
            for key, op in (("removed", lambda: b - a_back), ("added", lambda: a_back - b),
                            ("common", lambda: b & a_back)):
                t = time.monotonic()
                try:
                    s = op()
                    ok = s is not None and s.volume > 1e-6
                except Exception as e:
                    print(f"  BOOLEAN FAILED {name} {key}: {e}")
                    s, ok = None, False
                dt = time.monotonic() - t
                timings["booleans"] += dt
                boolean_log.append((dt, name, key))
                if ok:
                    shapes[key] = s
        t = time.monotonic()
        for key, s in shapes.items():
            part["pieces"][key] = mesh_of(s, blob, tol, edge_tol)
        timings["mesh"] += time.monotonic() - t
        parts.append(part)
        print(f"  {part['cls']:14s} {name}" + (f"  [{part['label']}, via {part['how']}]" if part["label"] else ""))

    counts = {}
    for p in parts:
        counts[p["cls"]] = counts.get(p["cls"], 0) + 1
    manifest = dict(old=label_old, new=label_new, bbox=[lo.tolist(), hi.tolist()], parts=parts, counts=counts,
                    timings={k: round(v, 2) for k, v in timings.items()}, load_s=round(t_load, 2),
                    tris=sum(pc["tris"] for p in parts for pc in p["pieces"].values()))
    out = BUILD / outname
    out.mkdir(parents=True, exist_ok=True)
    data = base64.b64encode(b"".join(blob.chunks)).decode()
    (out / "data.js").write_text("window.COMPARE_DATA = " + json.dumps(dict(manifest=manifest, bin=data)) + ";\n")
    print(f"counts: {counts}")
    print(f"timings: load {t_load:.1f} s, " + ", ".join(f"{k} {v:.2f} s" for k, v in timings.items()))
    print("slowest booleans: " + ", ".join(f"{n} {k} {dt:.2f} s" for dt, n, k in sorted(boolean_log)[::-1][:5]))
    print(f"{manifest['tris']} triangles, {len(data) / 1e6:.1f} MB -> {out / 'data.js'}")


if __name__ == "__main__":
    main()
