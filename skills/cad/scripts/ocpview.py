#!/usr/bin/env python3
"""ocpview: a picture of a build123d model through the OCP CAD Viewer, in one line.

  ocpview.py MODULE[:FUNC] [FILE ...] -o out.png [options]
  ocpview.py lamp_vertical -o x.png                      # lamp_vertical.assembly_parts() from this folder
  ocpview.py lamp_vertical -o x.png --view right --cut x=0 --focus slider --holes slider:4.95
  ocpview.py lamp_vertical --list                        # part names and their extents (mm), no picture
  ocpview.py bed1.3mf -o x.png                           # a file: .step/.stp, .stl, .3mf, .glb/.gltf
  ocpview.py --stop                                      # stop the background service
  ocpview.py lamp_vertical --live --tab "option B"       # the user's live viewer, in a tab of its own
  ocpview.py lamp_vertical --live --new-version="thicker wall"   # keep the tab's model so far as an earlier version
  ocpview.py --open assembly.step                        # a file in a live viewer tab that reloads on change
  ocpview.py --stop-live                                 # stop the live viewer (every project's tabs)
  ocpview.py gimbal --pose reach -o x.png                # the module's assembly_joints(), at its pose "reach"
  ocpview.py gimbal --live --pose pitch=30,yaw=-20       # ... at these joint values
  ocpview.py --poses                                     # the configurations the user saved in the tab, as JSON
  ocpview.py gimbal --live --watch                       # explain each pose the user leaves the tab in

MODULE is imported from the current folder, or, in a folder with an __init__.py, as a package module (pytest's
rule: the first parent without __init__.py goes on sys.path), so a design's variants can share a module by
relative import (`from .common import ...`); FUNC (default assembly_parts) returns [(label, shape, color)],
shapes, or one shape; a non-callable attribute works too. A 3MF or GLB shows each object as a part with its
name (a slicer project's object names too). The project's venv (.venv here or in a parent folder, else the
shared CAD venv) runs it. A background service keeps the headless viewer, the browser and the built parts; it
starts on first use, rebuilds when a .py file in the folder (from that base, for a package) or the file given changes, and stops after 3 h
idle or with --stop.

The user's live view: one viewer (port 3940), a row of projects over a row of the project's tabs. --live shows the
scene there, in this project's tab "main" (a worktree's tab is the worktree's name; outside Git the folder's name,
under "other"), or with --tab NAME in the tab NAME (in a worktree "worktree: NAME"), so two scenes can sit side by
side. A scene for a project the user is not looking at does not take the screen: its tab and project get a dot. --open
FILE opens files (STEP, STL, GLB, 3MF) in tabs the viewer reloads whenever the file changes, in the project of the
file's Git repository. The first call starts the viewer and prints its URL; it keeps running until --stop-live.
Every --live and --open call prints its tab's link, which gets the user to that tab, open or closed. A --live link
is a recipe link where it can be (one module or file inside a project beside cad_viewer): it says where the scene
comes from (&from=FOLDER/MODULE:FUNC, the worktree, the scene options), so a viewer that does not hold the tab, on
another machine or weeks later, builds it by running this script there. Put that link in documents.
A tab holds versions that the user steps through (`[` and `]`): --new-version keeps what the tab showed so far as an
earlier version and puts the new scene on top, named by --new-version=NAME if given (with the `=`: a bare
--new-version takes no name); without it a scene replaces the newest version.
Use it for a new iteration the user may want to compare with the last, not for every re-show while working.

A module with moving parts declares its joints in assembly_joints() (see "joints and configurations" in this
file): the live viewer then has sliders for them, the module's poses and the user's saved configurations, and a
row for each of the module's choices (options that are not a position, which the module's own script rebuilds for).

Views name where the CAMERA is: front (-y), back (+y), top (+z), bottom, right (+x), left, iso-right
(+x -y +z, default), iso-left, iso-back-right, iso-back-left, iso-right-below, iso-left-below, or "dx,dy,dz".

Options:
  --view NAME             camera direction (default iso-right)
  --focus PAT             fit the picture to these parts (globs on part names, comma-separated)
  --width MM / --center x,y,z    mm across the picture / its centre (default: fit --focus, or everything)
  --cut x=0               section plane x=, y= or z= (model mm); removes the half toward the camera and hatches
                          the cut faces (of a mesh only if it is closed: an open one shows the grey inside)
  --only PAT / --hide PAT show only / hide parts (globs, comma-separated)
  --dim x1,y1,z1:x2,y2,z2[:text]    a dimension arrow, labelled with its length unless text is given (repeatable);
                          an end written x,y,z@PART rides on that part as it moves (joints), and the length is
                          then measured where the ends are drawn
  --label x,y,z:text      a note at a point (repeatable); the viewer places it beside the model with a line to the
                          point. x,y,z,SIDE:text: where it would rather go (up, up-right, right, ... up-left);
                          x,y,z@PART:text: the note rides on that part as it moves; both: x,y,z,left@arm:text
  --holes [PAT:]D         highlight full circles of diameter D mm (on parts matching PAT)
  --caption TEXT          text in the top-left corner (default: view and cut)
  --transparent[=PAT]     bare: the viewer's transparency on, for all parts; =PAT: these parts start see-through
                          (globs, comma-separated), as right-click > "Make transparent" leaves them, so the user can
                          switch them back. Use it, not an alpha in a part's colour. PAT only with the `=`
  --live                  also show the scene in the user's live viewer, in this project's tab "main"
  --tab NAME              with --live: this project's tab NAME instead (one per thing to show side by side)
  --new-version[=NAME]    with --live: keep the tab's scene so far as an earlier version, this one on top (max 10);
                          NAME only with the `=`, so a module or file after a bare --new-version stays one
  --open                  open the given files in live viewer tabs that reload on change (no picture)
  --pose NAME|j=v,...     show the parts at a pose: one of the module's, one the user saved in the tab, or joint
                          values (degrees, mm); the picture and the live view both
  --poses                 print the configurations the user saved in this project's tab (--tab NAME: that tab)
                          as JSON: [{"name", "values": {joint: value}, "note", "time"}]
  --watch                 with --live: keep running; when the user lets go of a joint, explain the new pose
                          (the module's assembly_explain(pose), see "explanations that follow the pose" in this
                          file) without sending the model again, and show the scene again when a .py file changes

More than this (other annotations, any ocp_viewer.show option, shapes built in your own script): call
shot() from Python, see its docstring:  sys.path.insert(0, "<this folder>"); from ocpview import shot
A face, edge or vertex from the viewer's right-click > Copy for agent: find(parts, line), see its docstring.
"""
import argparse, contextlib, fnmatch, json, math, os, socket, subprocess, sys, time
from pathlib import Path

# The headless viewer this tool owns. OCPVIEW_PORT and OCPVIEW_LIVE_PORT (below) run a second, separate ocpview,
# e.g. to try a viewer from a worktree end to end: its service, browser and state then live beside the usual ones.
PORT = int(os.environ.get("OCPVIEW_PORT", 3941))
STATE = Path.home() / ".cache" / ("ocpview" if PORT == 3941 else f"ocpview-{PORT}")
CAD_VIEWER = Path(__file__).resolve().parents[3]                # the cad_viewer repo, at skills/cad/scripts/
# The shared CAD venv (patched viewer, build123d), built by cad_viewer/install-cad-venv. A project's .venv
# is a symlink to it; folders without a .venv (a fresh worktree, a loose STEP or mesh file) use it directly.
SHARED_VENV = CAD_VIEWER / ".venv"
SOCK = STATE / "service.sock"
LOG = STATE / "service.log"
IDLE_S = float(os.environ.get("OCPVIEW_IDLE_S", 3 * 3600))
WINDOW = (1600, 1000)            # browser window; the canvas in it is about 1584 x 853
BROWSER = os.environ.get("OCPVIEW_BROWSER", "chromium-browser")
# GPU rendering (Vulkan through ANGLE) takes a screenshot in ~0.1 s; software rendering (swiftshader) 5-7 s.
# OCPVIEW_SOFTWARE=1 falls back to software, for a machine where the GPU does not work headless.
GPU_FLAGS = ["--enable-gpu", "--ignore-gpu-blocklist", "--use-angle=vulkan", "--enable-features=Vulkan"]
SOFT_FLAGS = ["--use-angle=swiftshader", "--enable-unsafe-swiftshader"]

VIEWS = {"front": (0, -1, 0), "back": (0, 1, 0), "top": (0, 0, 1), "bottom": (0, 0, -1), "right": (1, 0, 0),
         "left": (-1, 0, 0), "iso-right": (1, -1, 1), "iso-left": (-1, -1, 1), "iso-back-right": (1, 1, 1),
         "iso-back-left": (-1, 1, 1), "iso-right-below": (1, -1, -1), "iso-left-below": (-1, -1, -1)}
PALETTE = [(0.85, 0.65, 0.15), (0.25, 0.5, 0.85), (0.8, 0.3, 0.3), (0.3, 0.7, 0.4), (0.6, 0.45, 0.75)]


# ------------------------------------------------------------------ Python API (runs in the project's venv)

def shot(parts, out=None, view="iso-right", *, cut=None, focus=None, width=None, center=None, dims=None,
         labels=None, highlight=None, caption=None, transparent=None, live=False, tab=None, new_version=False,
         joints=None, poses=None, pose=None, pose_dependent=None, choices=None, hud=None, drawings=None,
         **show_options):
    """Show `parts` in the headless OCP CAD Viewer and save a PNG; return its path.

    Uses the same background service as the command line (started if needed), so a picture takes well
    under a second once your own script has built the shapes.

    parts:      a shape, a list of shapes or of (label, shape[, color]) tuples, or a {label: shape} dict;
                labelled Compounds (assemblies, STEP imports) are split into their children.
    out:        PNG path; None shows the scene only (useful with live=True).
    view:       a name from VIEWS ("iso-right", "top", ...) or a direction (dx, dy, dz) to the camera.
    cut:        "x=0" / "y=-12.5" / "z=3": a section plane; the half toward the camera is removed.
    focus:      labels or globs of the parts to fit the picture to (default: all).
    width:      mm across the picture; center: (x, y, z) of its middle (defaults: fit the focus parts).
    dims, labels, highlight, caption: passed to ocp_viewer.show (help(ocp_viewer.show)): dims=[(a, b),
                (a, b, "text")], labels=[((x, y, z), "text")], highlight=[edge_or_face, (face, "red")].
                Dim, Label and Highlight take on="glob": the part the annotation rides on when it moves (joints),
                matched on the labels as `focus` is. A Label's text may be a function of joints, shown live as
                the user moves them: Label(at, lambda pitch: f"{pitch:.0f}°").
    hud:        pictures and texts pinned to the view (ocp_viewer.Hud): a matplotlib Figure, an SVG or PNG, or
                text=; Hud(figure, cursor="pitch") marks the joint's value on a plot of it as the slider moves.
    drawings:   2D explanations on a plane of the model (ocp_viewer.Drawing(plane, items, on=)): Line, Arrow, Distance,
                Angle, CentreMark, Text, Hatch, ... in the plane's (u, v), drawn over the model; items may be a
                function of joints. Over a cut seen square (cut=, view=) they read as a section drawing.
    transparent: True turns the viewer's transparency on, for all parts; a glob or a list of globs on the labels
                makes those parts start see-through, as right-click > "Make transparent" leaves them, so the user can
                switch them back. Use this, not an alpha in a part's colour, which he cannot undo.
    live:       also show the scene in the user's live viewer, in the current folder's project, tab "main", and print
                its tab's link.
    tab:        with live: the project's tab `tab` instead, to show several things side by side.
    new_version: with live: True or a name keeps what the tab showed so far as an earlier version, which the user
                can step back to, and puts this scene on top; False (default) replaces the newest version.
    joints, poses, pose_dependent: as ocp_viewer.show takes them (Joint, Pose, globs), or joints= the dict a module's
                assembly_joints() returns. Globs match the labels as `focus` does. The joints describe `parts` as
                given: each joint's `at` is its value there.
    pose:       a pose's name (one of `poses`, or one the user saved in the live tab) or {joint: value}: the picture
                and the live view show the parts there.
    choices:    as ocp_viewer.show takes them (Choice): options the user picks in the live viewer's Joints panel.
                `parts` are built for each choice's `at`; the viewer changes no geometry for another option.
    show_options: any other ocp_viewer.show keyword; it overrides what shot() computed (camera, clip, ...).
    """
    viewer = _live_viewer(Path.cwd(), tab)
    if viewer["note"]:
        print(viewer["note"])
    if live and not viewer["port"]:
        raise ValueError("live=True: the live viewer is not running")
    _request({"cmd": "ping"}, sys.executable)            # the viewer and browser are the service's
    items = _parts(parts)
    if focus is not None and isinstance(focus, str):
        focus = [focus]
    mechanism, live_kw = {}, {}
    if isinstance(joints, dict):
        joints, poses, pose_dependent, choices = (joints.get("joints"), joints.get("poses", poses),
                                                  joints.get("pose_dependent", pose_dependent),
                                                  joints.get("choices", choices))
    if joints is not None or choices is not None:
        if not _viewer_has_joints():
            raise ValueError("joints=: this venv's ocp_viewer has no joints; update the viewer "
                             "(cad_viewer/install-cad-venv)")
        if choices is not None and not _viewer_has_choices():
            raise ValueError("choices=: this venv's ocp_viewer has no choices; update the viewer "
                             "(cad_viewer/install-cad-venv)")
        if joints is None and (pose is not None or poses is not None):
            raise ValueError("pose= and poses= need joints=")
        spec = {"joints": _as_list(joints), "poses": _as_list(poses), "pose_dependent": _as_list(pose_dependent),
                "choices": _as_list(choices)}
        all_labels = [label for label, _, _ in items]
        mechanism = _mechanism(spec, all_labels, all_labels, pose)
        mechanism, live_kw = _resolve_saved_pose(mechanism, viewer["project"], viewer["scene"])
    elif pose is not None or poses is not None or pose_dependent is not None:
        raise ValueError("pose=, poses= and pose_dependent= need joints=")
    objs, kw, section = _scene(items, view=view, cut=cut, focus=focus, width=width, center=center, dims=dims,
                               labels=labels, highlight=highlight, caption=caption, framed=_posed(items, mechanism))
    if hud is not None:
        kw["hud"] = _attached(hud, [label for label, _, _ in items])
    if drawings is not None:
        kw["drawings"] = _attached(drawings, [label for label, _, _ in items])
    kw.update(_transparency(transparent, [label for label, _, _ in items]))
    kw.update(mechanism)
    kw.update(show_options)
    if "clip_slider_0" in show_options:              # the caller's slider, in the viewer's own terms, wins
        section = None
    path = _show_and_save(objs, kw, out, viewer["port"] if live else None, section, viewer["scene"],
                          viewer["project"], new_version, live_kw)
    if live:
        print(_tab_link_line(viewer))
    return path


# The viewer's names of OCCT's GeomAbs surface and curve types, by their enum value (three-cad-viewer mesh-measure.ts)
_SURFACES = ["Plane", "Cylinder", "Cone", "Sphere", "Torus", "BezierSurface", "BSplineSurface",
             "SurfaceOfRevolution", "SurfaceOfExtrusion", "OffsetSurface", "OtherSurface"]
_CURVES = ["Line", "Circle", "Ellipse", "Hyperbola", "Parabola", "BezierCurve", "BSplineCurve", "OffsetCurve",
           "OtherCurve"]


def find(parts, line):
    """The face, edge or vertex that a viewer's "Copy for agent" line names (right-click in the user's viewer).

    parts: the part's shape, or anything shot() takes (a module's assembly_parts()); the part is then the one
           whose label ends the line's tree path.
    line:  the pasted line, e.g. "[lamp] /Group/slider face#246 Cylinder centre=(-29.67,-60.46,-150.84)
           axis=(1,0,0)@(-29.67,-59.7,-151.6) r=1.2 area≈12.53 | click=(...) | view: --view ... --center ...";
           its "view:" part is ocpview options for the same picture.

    The viewer numbers faces, edges and vertices in OCCT's map order (TopExp.MapShapes, what ocp_tessellate
    tessellates): part.faces()[i] and part.vertices()[i] are the same, part.edges() leaves out degenerated edges
    (sphere and cone poles), so edge numbers past one differ. The index is taken while the line's signature
    (type, centre, radius, area or length) still fits; after a rebuild has renumbered, the best fit of the same
    type is returned, with a note.
    """
    import re
    from build123d import CenterOf, Compound, Edge, Face, Shape, Vertex
    from ocp_tessellate.ocp_utils import get_edge_type, get_edges, get_face_type, get_faces, get_vertices

    m = re.search(r"(/\S*) (face|edge|vertex)#(\d+) (\w+)", line)
    if m is None:
        raise ValueError("not a face, edge or vertex line of the viewer's Copy for agent")
    path, kind, index, gtype = m.group(1), m.group(2), int(m.group(3)), m.group(4)
    sig = line.split(" | ")[0]

    def vec(key):
        v = re.search(rf"(?<![\w-]){key}=\(([^)]*)\)", sig)
        return tuple(float(x) for x in v.group(1).split(",")) if v else None

    def val(key):
        v = re.search(rf"(?<![\w-]){key}[=≈](-?[\d.]+)", sig)
        return float(v.group(1)) if v else None

    shape = parts
    if not isinstance(parts, Shape) or (isinstance(parts, Compound) and parts.children):
        items = {label: s for label, s, _ in _parts(parts)}
        segs = path.replace("\u2215", "/").strip("/").split("/")
        label = next((x for x in ("/".join(segs[i:]) for i in range(len(segs))) if x in items), None)
        if label is None:
            raise ValueError(f"no part labelled like {path}: {', '.join(items)}")
        shape = items[label]

    if kind == "face":
        subs = [Face(f) for f in get_faces(shape.wrapped)]
        types = [_SURFACES[get_face_type(f.wrapped)] for f in subs]
    elif kind == "edge":
        subs = [Edge(e) for e in get_edges(shape.wrapped)]
        types = [_CURVES[get_edge_type(e.wrapped)] for e in subs]
    else:
        subs = [Vertex(v) for v in get_vertices(shape.wrapped)]
        types = ["Vertex"] * len(subs)

    def misfit(i):
        """How far sub-shape i is from the line's signature, in mm."""
        s, d = subs[i], 0.0
        if kind == "vertex":
            v = re.search(r"Vertex \(([^)]*)\)", sig)
            return math.dist((s.X, s.Y, s.Z), [float(x) for x in v.group(1).split(",")]) if v else 0.0
        if kind == "face":
            c = vec("centre")
            d += math.dist(tuple(s.center(CenterOf.MASS)), c) if c else 0.0
            a = val("area")
            d += abs(math.sqrt(s.area) - math.sqrt(a)) if a else 0.0
        else:
            ends = sig.split("ends=")[1].split()[0] if "ends=" in sig else None
            if ends:
                p, q = [tuple(float(x) for x in e.strip("()").split(",")) for e in ends.split(")-(")]
                a, b = tuple(s.position_at(0)), tuple(s.position_at(1))
                d += min(math.dist(a, p) + math.dist(b, q), math.dist(a, q) + math.dist(b, p))
            c = vec("centre")
            if c and types[i] == "Circle":
                d += math.dist(tuple(s.arc_center), c)
            n = val("len")
            d += abs(s.length - n) if n else 0.0
        r = val("r")
        if r is not None:
            try:
                d += abs(s.radius - r)
            except Exception:  # a face or edge without one radius
                d += r
        return d

    def tolerance(i):
        size = math.sqrt(subs[i].area) if kind == "face" else subs[i].length if kind == "edge" else 1.0
        return max(0.1, 0.02 * size)

    if index < len(subs) and types[index] == gtype and misfit(index) <= tolerance(index):
        return subs[index]
    same = [i for i, t in enumerate(types) if t == gtype]
    if not same:
        raise ValueError(f"{path} has no {gtype} {kind} any more")
    best = min(same, key=misfit)
    print(f"ocpview.find: {kind}#{index} of {path} no longer fits; the closest {gtype} is {kind}#{best} "
          f"({misfit(best):.3g} mm off)")
    return subs[best]


def _parts(parts):
    """[(label, shape, (r, g, b, a) or None)] from the forms shot() and module functions accept."""
    from build123d import Compound, Shape
    if isinstance(parts, dict):
        parts = list(parts.items())
    elif isinstance(parts, Shape) or (isinstance(parts, tuple) and parts and isinstance(parts[0], str)):
        parts = [parts]
    out = []

    def add(label, shape, color):
        if isinstance(shape, Compound) and shape.children:
            for i, ch in enumerate(shape.children):
                add(f"{label}/{ch.label or i}" if label else (ch.label or f"part{len(out)}"), ch,
                    ch.color if ch.color is not None else color)
            return
        if color is not None and not isinstance(color, str):
            color = tuple(float(c) for c in tuple(color))
        out.append((label or getattr(shape, "label", "") or f"part{len(out)}", shape, color))

    for p in parts:
        if isinstance(p, tuple):
            label, shape, color = (list(p) + [None])[:3]
            add(label, shape, color if color is not None else getattr(shape, "color", None))
        else:
            add(getattr(p, "label", "") or "", p, getattr(p, "color", None))
    return out


def _vec(s):
    return tuple(float(v) for v in (s.split(",") if isinstance(s, str) else s))


def _norm(v):
    n = math.sqrt(sum(c * c for c in v))
    return tuple(c / n for c in v)


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def _basis(view):
    """Camera right, up and back (target -> camera) axes for a view name or direction."""
    back = _norm(VIEWS[view] if isinstance(view, str) and view in VIEWS else _vec(view))
    hint = (0, 1, 0) if abs(back[2]) > 0.99 else (0, 0, 1)
    right = _norm(_cross(hint, back))
    return right, _cross(back, right), back


def _quaternion(right, up, back):
    """(x, y, z, w) of the rotation whose columns are right, up, back (three.js camera axes)."""
    m = [[right[i], up[i], back[i]] for i in range(3)]
    t = m[0][0] + m[1][1] + m[2][2]
    if t > 0:
        s = math.sqrt(t + 1) * 2
        q = ((m[2][1] - m[1][2]) / s, (m[0][2] - m[2][0]) / s, (m[1][0] - m[0][1]) / s, s / 4)
    elif m[0][0] >= m[1][1] and m[0][0] >= m[2][2]:
        s = math.sqrt(1 + m[0][0] - m[1][1] - m[2][2]) * 2
        q = (s / 4, (m[0][1] + m[1][0]) / s, (m[0][2] + m[2][0]) / s, (m[2][1] - m[1][2]) / s)
    elif m[1][1] >= m[2][2]:
        s = math.sqrt(1 + m[1][1] - m[0][0] - m[2][2]) * 2
        q = ((m[0][1] + m[1][0]) / s, s / 4, (m[1][2] + m[2][1]) / s, (m[0][2] - m[2][0]) / s)
    else:
        s = math.sqrt(1 + m[2][2] - m[0][0] - m[1][1]) * 2
        q = ((m[0][2] + m[2][0]) / s, (m[1][2] + m[2][1]) / s, s / 4, (m[1][0] - m[0][1]) / s)
    return [float(c) for c in q]


def _box(shapes):
    lo, hi = [math.inf] * 3, [-math.inf] * 3
    for s in shapes:
        b = s.bounding_box()
        for i, (a, z) in enumerate(zip(b.min, b.max)):
            lo[i], hi[i] = min(lo[i], a), max(hi[i], z)
    return lo, hi


def _shown(label):
    """The name the viewer shows a part by: its label with `/` as `∕` (division slash, U+2215).

    A label is `parent/child` for a child of a Compound (`_parts`), and the viewer splits its tree paths at `/`:
    a name holding one is a path that leads nowhere (the tree logs "Node not found" and misses the part's state).
    `find` turns it back.
    """
    return label.replace("/", "\u2215")


def _match(label, pats):
    return any(fnmatch.fnmatchcase(label, p) or fnmatch.fnmatchcase(label.split("/")[0], p) for p in pats)


def _transparency(transparent, labels):
    """The ocp_viewer.show keywords for shot(transparent=): True is the viewer's transparency for all parts; globs
    name the parts that start see-through. The globs match labels as --only/--hide do, and the matched labels go to
    show(see_through=) by name, so show() matches parts the same way."""
    if not transparent:
        return {}
    if transparent is True:
        return {"transparent": True}
    pats = [transparent] if isinstance(transparent, str) else list(transparent)
    names = [label for label in labels if _match(label, pats)]
    if not names:
        raise ValueError(f"--transparent {','.join(pats)} matches no part")
    return {"see_through": [_shown(name) for name in names]}


# ------------------------------------------------------------------ joints and configurations
#
# A module with moving parts declares its joints once, in `assembly_joints()` beside `assembly_parts()`, and the
# viewer lets the user move them, step through named poses and save their own (ocp_viewer's Joint and Pose,
# `show(joints=, poses=, pose=, pose_dependent=)`). The convention:
#
#   def assembly_joints():
#       return {"joints": [Joint(...), ...], "poses": [Pose(...), ...], "pose_dependent": ["cable*"],
#               "choices": [Choice("drum", ["outside", "inside"], at="outside"), ...]}
#
# "poses", "pose_dependent" and "choices" may be left out, and so may "joints" when there are choices. A choice is
# an option that is not a position (which side a motor sits on, which of two arrangements): the function builds the
# parts for its `at`, the viewer shows a row to pick another option and changes no geometry, and the module's own
# script reads what the user picked (ocp_viewer.current_pose) and builds again. ocpview only passes choices on.
#
# The joints describe the parts as the function builds them: each
# joint's `at` is its value in that geometry ("as built"). A part belongs to one joint; one that moves two ways
# (a slide across a slide) sits on the second of two joints, the first with `parts=[]` and the second's `parent`. Every function of the module that builds its parts at
# that pose (variants such as baseline and reach) shares `assembly_joints()`; a function that builds them at another
# pose has its own `<function>_joints()`, which ocpview takes instead. One function per pose is what joints replace:
# such a module keeps one as-built function and names the other poses.
#
# ocpview splits labelled Compounds into parts named `parent/child`, flat under the viewer's root, so a joint's globs
# match ocpview's labels as --only and --transparent do (a label, or the first segment of a child's), and go to the
# viewer as the matched parts' exact names.

JOINTS_KEYS = ("joints", "poses", "pose_dependent", "choices")


def _joints_of(module, function):
    """The joints of `module` for the parts `function` builds: {"joints", "poses", "pose_dependent", "choices"} as
    lists, or None when the module declares none (see the section comment for the convention)."""
    names = ["assembly_joints"] if function == "assembly_parts" else [f"{function}_joints", "assembly_joints"]
    name = next((n for n in names if callable(getattr(module, n, None))), None)
    if name is None:
        return None
    spec = getattr(module, name)()
    if not isinstance(spec, dict) or not {"joints", "choices"} & set(spec) or set(spec) - set(JOINTS_KEYS):
        raise ValueError(f"{name}() returns {{'joints': [Joint, ...], 'poses': [Pose, ...], 'pose_dependent': "
                         f"[glob, ...], 'choices': [Choice, ...]}} ('poses', 'pose_dependent' and 'choices' "
                         f"optional, 'joints' too with choices), not {spec!r}")
    return {key: _as_list(spec.get(key)) for key in JOINTS_KEYS}


# ------------------------------------------------------------------ explanations that follow the pose
#
# A module that explains its design declares the explanation beside its parts, as a function of the pose:
#
#   def assembly_explain(pose):
#       pitch = pose["values"]["pitch"]
#       return {"labels": [Label(TIP, f"{torque(pitch):.1f} N·m at the motor", on="arm")],
#               "hud": [Hud(plot(), cursor="pitch")], "caption": "why the spring"}
#
# `pose` is {"values": {joint: degrees or mm}, "choices": {name: option}}, as ocp_viewer.current_pose gives it:
# the pose the scene is shown at (as built, or --pose). The keys are show()'s annotation keywords (EXPLAIN_KEYS),
# with `on=` globs matched as --focus matches; the command line's --label, --dim and --caption come on top. A text
# the page can tabulate (Label(at, lambda pitch: ...), a HUD cursor) follows a slider at once; for the rest,
# `--live --watch` keeps running, calls the function again whenever the user lets go of a joint in the tab, and
# replaces the tab's annotations without sending the model again; it shows the scene again when a .py file of the
# folder changes. A function with its own pose has `<function>_explain()`, as `<function>_joints()`.

EXPLAIN_KEYS = ("labels", "dims", "highlight", "caption", "hud", "drawings")


def _explainer_of(module, function):
    """The module's explanation function for the parts `function` builds, or None (see the section comment)."""
    names = ["assembly_explain"] if function == "assembly_parts" else [f"{function}_explain", "assembly_explain"]
    return next((getattr(module, n) for n in names if callable(getattr(module, n, None))), None)


def _built_pose(joints, pose=None):
    """The pose a scene of `joints` is shown at, as _explained takes it: {"values", "choices"}.

    As built, with `pose` (a name of the module's poses, or {joint: value}) over it; a configuration the user saved
    in the tab, which only the viewer knows, explains as built.
    """
    values = {j.name: j.at for j in (joints or {}).get("joints", [])}
    choices = {c.name: c.at for c in (joints or {}).get("choices", [])}
    if isinstance(pose, dict):
        values.update(pose)
    elif isinstance(pose, str):
        named = next((p for p in (joints or {}).get("poses", []) if p.name == pose), None)
        values.update(named.values if named is not None else {})
    return {"values": values, "choices": choices}


def _explained(explainers, pose):
    """The annotations of `explainers` at `pose`, as {key: [annotations]} (caption: the last one given)."""
    merged = {}
    for explain in explainers:
        given = explain(pose) or {}
        if not isinstance(given, dict) or set(given) - set(EXPLAIN_KEYS):
            raise ValueError(f"{explain.__name__}(pose) returns a dict with keys from {', '.join(EXPLAIN_KEYS)}, "
                             f"not {given!r}")
        for key, value in given.items():
            if key == "caption":
                merged["caption"] = value
            elif value is not None:
                merged.setdefault(key, []).extend(value if isinstance(value, list) else [value])
    return merged


def _as_list(value):
    """A list from None, one item (a glob, a Joint, a Choice) or a list of them."""
    return [] if value is None else list(value) if isinstance(value, (list, tuple)) else [value]


def _merge_joints(specs):
    """One joints spec from those of several inputs (None for none); show() refuses names that clash."""
    specs = [s for s in specs if s]
    return {key: [x for s in specs for x in s[key]] for key in JOINTS_KEYS} if specs else None


def _pose_arg(text):
    """--pose: a pose's name, or joint values `pitch=80,yaw=40` as {joint: degrees or mm}."""
    if "=" not in text:
        return text.strip()
    values = {}
    for item in filter(None, (i.strip() for i in text.split(","))):
        joint, sep, value = item.partition("=")
        try:
            values[joint.strip()] = float(value)
        except ValueError:
            raise ValueError(f"--pose {text}: {item!r} is not joint=number") from None
        if not sep or not joint.strip():
            raise ValueError(f"--pose {text}: {item!r} is not joint=number")
    return values


def _exact(name):
    """A part's name as a glob that matches only that name (show() reads joint parts as globs)."""
    import re
    return re.sub(r"([*?[])", r"[\1]", name)


def _leaders(joint):
    """The names of the joints `joint` follows: none, one (`follows=(leader, ratio)`) or several
    (`follows=(leaders, function)`)."""
    if not joint.follows:
        return []
    return [joint.follows[0]] if isinstance(joint.follows[0], str) else list(joint.follows[0])


def _mechanism(spec, labels, shown, pose=None):
    """The ocp_viewer.show keywords for joints `spec` (from _joints_of) on the parts `shown` of `labels`.

    labels: every part's label the inputs built; shown: those left after --only/--hide. A glob that names none of
    `labels` raises. A joint whose parts are all hidden is left out with its values in the poses, unless a shown
    joint hangs on it (parent or follows): its motion would be missing from theirs, so that raises. A joint
    declared without parts (it only carries the joints on it) stays while one of those is shown.
    The choices are passed on as they are, also when no joint is left or none was declared: they are the model's,
    not a part's.
    pose: None, a pose's name, or {joint: value}.
    """
    import dataclasses
    hidden = set(labels) - set(shown)

    def resolve(globs, what):
        matched = [label for label in labels if _match(label, globs)]
        for glob in globs:
            if not any(_match(label, [glob]) for label in labels):
                raise ValueError(f"{what}: no part is named {glob!r} (parts: {', '.join(labels)})")
        return [_exact(_shown(label)) for label in matched if label not in hidden]

    joints, dropped = [], set()
    for joint in spec["joints"]:
        if not dataclasses.is_dataclass(joint) or isinstance(joint, type):
            raise ValueError(f"assembly_joints: joints are ocp_viewer.Joint(...), not {joint!r}")
        globs = [joint.parts] if isinstance(joint.parts, str) else list(joint.parts)
        if not globs and not any(other.parent == joint.name for other in spec["joints"]):
            raise ValueError(f"joint {joint.name!r} has no parts and is no joint's parent: it would move nothing")
        parts = resolve(globs, f"joint {joint.name!r}")
        if parts or not globs:
            joints.append(dataclasses.replace(joint, parts=parts))
        else:
            dropped.add(joint.name)
    # A joint without parts is there for the joints on it: with all of those hidden, it goes too.
    while True:
        parents = {joint.parent for joint in joints}
        idle = {joint.name for joint in joints if not joint.parts and joint.name not in parents}
        if not idle:
            break
        joints = [joint for joint in joints if joint.name not in idle]
        dropped |= idle
    for joint in joints:
        for name in {joint.parent, *_leaders(joint)} & dropped:
            raise ValueError(f"--only/--hide hide every part of joint {name!r}, which joint {joint.name!r} hangs on; "
                             "frame the parts with --focus instead")
    choices = list(spec.get("choices") or [])
    if not joints and not choices:
        return {}
    kw = {"choices": choices} if choices else {}
    pose_dependent = resolve(spec["pose_dependent"], "pose_dependent") if spec["pose_dependent"] else []
    if pose_dependent:
        kw["pose_dependent"] = pose_dependent
    if not joints:
        return kw                                    # poses and a pose are joint values: nothing to show them on
    from ocp_viewer import Pose
    kw["joints"] = joints
    kw["poses"] = [Pose(p.name, p.note, **{j: v for j, v in p.values.items() if j not in dropped})
                   for p in spec["poses"]]
    if isinstance(pose, dict):
        pose = {j: v for j, v in pose.items() if j not in dropped}
    if pose is not None:
        kw["pose"] = pose
    return kw


def _saved_values(name, saved, joints):
    """The joint values of the configuration `name` the user saved (`saved`: ocp_viewer.saved_poses()), fitted to
    `joints` as the page fits them: joints these parts lack are left out, followers too, values clamped to the
    limits. None when no configuration has that name."""
    found = next((p for p in saved if p["name"] == name), None)
    if found is None:
        return None
    values = {}
    for joint in joints:
        if joint.name in found["values"] and not joint.follows:
            lo, hi = joint.limits
            values[joint.name] = min(max(float(found["values"][joint.name]), lo), hi)
    return values


def _resolve_saved_pose(kw, project, scene):
    """(headless kw, live kw) for show keywords `kw` from _mechanism: a `pose` naming a configuration the user saved
    in the live viewer's tab `scene` of `project` becomes its values for the headless viewer, which does not know
    the tab; the live viewer resolves the name itself, so its configuration stays named there."""
    pose = kw.get("pose")
    if not isinstance(pose, str) or any(p.name == pose for p in kw.get("poses", [])):
        return kw, {}
    agents = [p.name for p in kw.get("poses", [])]
    if not _listening(LIVE_PORT):
        raise ValueError(f"--pose {pose!r} names none of the module's poses {agents}, and no live viewer is running "
                         "to ask for the user's saved ones")
    from ocp_viewer import saved_poses
    try:
        saved = saved_poses(project=project, scene=scene, port=LIVE_PORT)
    except RuntimeError:
        saved = []                                   # the tab does not exist (yet): nothing saved in it
    values = _saved_values(pose, saved, kw["joints"])
    if values is None:
        raise ValueError(f"--pose {pose!r} names no pose: the module's are {agents}, the ones saved in tab "
                         f"{scene!r} {[p['name'] for p in saved]}")
    return dict(kw, pose=values), {"pose": pose}


def _posed(items, kw):
    """The shapes of `items` where the page draws them at the pose in show keywords `kw` (from _mechanism, a saved
    name already resolved to values), for framing the picture only: the viewer gets the as-built shapes and poses
    them itself. A part far from where it was built (an arm raised) would otherwise leave the picture.

    The page's placement rule: a part on joint j with chain root ... j is moved by M_j first, then by each parent's
    motion, every axis as built; a joint's motion turns by `value - at` degrees about its axis through its origin,
    or shifts by `value - at` mm along it. A configuration is a whole pose: joints it leaves out are at `at`.
    A follower is at `at + ratio x (leader - leader's at)`, or where its function says for its leaders' values
    (the page reads the function from a table; here it is called).
    """
    import fnmatch
    from build123d import Axis, Vector
    pose = kw.get("pose")
    if pose is None:
        return [shape for _, shape, _ in items]
    values = pose if isinstance(pose, dict) else next(p.values for p in kw["poses"] if p.name == pose)
    joints = {j.name: j for j in kw["joints"]}

    def value(joint):
        if joint.follows and callable(joint.follows[1]):
            v = float(joint.follows[1](*(value(joints[name]) for name in _leaders(joint))))
        elif joint.follows:
            leader = joints[joint.follows[0]]
            v = joint.at + joint.follows[1] * (value(leader) - leader.at)
        else:
            v = values.get(joint.name, joint.at)
        return min(max(v, joint.limits[0]), joint.limits[1])

    posed = []
    for label, shape, _ in items:
        joint = next((j for j in kw["joints"] if any(fnmatch.fnmatchcase(_shown(label), p) for p in j.parts)), None)
        while joint is not None:
            offset = value(joint) - joint.at
            if offset:
                axis = Vector(*joint.axis).normalized()
                shape = (shape.translate(axis * offset) if joint.kind == "prismatic" else
                         shape.rotate(Axis(tuple(joint.origin), tuple(axis)), offset))
            joint = joints.get(joint.parent)
        posed.append(shape)
    return posed


def _listing(items, spec):
    """--list: a line per part with its extents, then per joint, pose and choice of `spec` (from _joints_of, or
    None)."""
    labels = [n for n, _, _ in items]
    lines = []
    for n, s, _ in items:
        b = s.bounding_box()
        lines.append(f"{n:28s} " + "  ".join(f"{a} {lo:8.2f} .. {hi:8.2f}" for a, lo, hi in
                                             zip("xyz", b.min, b.max)))
    for j in (spec or {}).get("joints", []):
        globs = [j.parts] if isinstance(j.parts, str) else list(j.parts)
        how = (f"limits {j.limits[0]:g}..{j.limits[1]:g}" if not j.follows else
               f"follows {', '.join(_leaders(j))} by a function" if callable(j.follows[1]) else
               f"follows {j.follows[0]} x{j.follows[1]:g}")
        lines.append(f"joint {j.name} ({j.kind}" + (f", under {j.parent}" if j.parent else "")
                     + f"): at {j.at:g}, {how}; "
                     + (f"parts {', '.join(l for l in labels if _match(l, globs))}" if globs else
                        "no parts of its own, carries the joints under it"))
    for p in (spec or {}).get("poses", []):
        lines.append(f"pose {p.name}: " + " ".join(f"{k}={v:g}" for k, v in p.values.items()))
    for c in (spec or {}).get("choices", []):
        lines.append(f"choice {c.name}: at {c.at}, options {', '.join(c.options)}")
    return lines


def _viewer_has_joints():
    """Whether this venv's ocp_viewer takes joints (`show(joints=)`, ocp_viewer.Joint)."""
    import inspect, ocp_viewer
    return "joints" in inspect.signature(ocp_viewer.show).parameters


def _viewer_has_choices():
    """Whether this venv's ocp_viewer takes choices (`show(choices=)`, ocp_viewer.Choice), which came after joints."""
    import inspect, ocp_viewer
    return "choices" in inspect.signature(ocp_viewer.show).parameters


def _viewer_has_on():
    """Whether this venv's ocp_viewer attaches annotations to parts (`Label(on=)`), which came after choices."""
    import dataclasses, ocp_viewer
    return "on" in {f.name for f in dataclasses.fields(ocp_viewer.Label)}


def _label_point(text):
    """The point of --label: `x,y,z[,SIDE][@PART]` -> ((x, y, z), SIDE or None, PART or None)."""
    point, _, part = text.partition("@")
    fields = point.split(",")
    side = fields[3].strip() or None if len(fields) == 4 else None
    return _vec(",".join(fields[:3])), side, part.strip() or None


def _point_on(text):
    """A point of --dim or --label with the part it rides on: `x,y,z` or `x,y,z@PART` -> ((x, y, z), PART or None)."""
    point, _, part = text.partition("@")
    return _vec(point), part.strip() or None


def _attached(annotations, labels):
    """dims, labels or highlights with each `on=` glob as the exact viewer name of the first part it matches.

    ocpview's labels are flat under the viewer's root (`parent∕child` for a Compound's child), so a glob is matched
    on them as `focus` matches (a label, or the first segment of a child's) and goes to the viewer as one name.
    """
    import dataclasses

    def name(glob):
        if glob is None:
            return None
        matched = [label for label in labels if _match(label, [glob])]
        if not matched:
            raise ValueError(f"on={glob!r}: no part is named so (parts: {', '.join(labels)})")
        return _exact(_shown(matched[0]))

    def one(a):
        on = getattr(a, "on", None) if dataclasses.is_dataclass(a) else None
        if on is None:
            return a
        return dataclasses.replace(a, on=[name(end) for end in on] if isinstance(on, (list, tuple)) else name(on))

    # One annotation may be given without a list ((a, b), (at, text), (shape, colour)): only a list is a list.
    return [one(a) for a in annotations] if isinstance(annotations, list) else one(annotations)


def _points(annotations):
    """The 3D points of dims or labels, as tuples or Dim/Label objects."""
    pts = []
    for a in annotations or []:
        for v in (a if isinstance(a, (tuple, list)) else [getattr(a, k, None) for k in ("a", "b", "at")]):
            try:
                if len(v) == 3 and not isinstance(v, str):
                    pts.append(tuple(float(x) for x in v))
            except (TypeError, ValueError):
                pass
    return pts


_aspect = [1584 / 853]           # canvas width / height, updated from each screenshot


def _scene(items, view="iso-right", cut=None, focus=None, width=None, center=None, dims=None, labels=None,
           highlight=None, caption=None, framed=None):
    """The objects, the ocp_viewer.show keywords and the section plane (or None) for one picture.

    The section plane is (normal, point) in model coordinates; _show_and_save turns it into the viewer's clip slider.
    framed: the shapes of `items` where the picture shows them (posed, _posed), to fit the picture to; default the
    shapes themselves. The camera's distance stays the viewer's own, from the shapes as sent.
    """
    if not items:
        raise ValueError("nothing to show (no parts left after --only/--hide?)")
    right, up, back = _basis(view)
    shapes = [s for _, s, _ in items]
    lo, hi = _box(shapes)
    mid = [(a + b) / 2 for a, b in zip(lo, hi)]
    # three-cad-viewer's orthographic frustum at zoom 1 is 2R high, R = max(bounding sphere, |bbox centre|)
    R = max(math.dist(lo, hi) / 2, math.sqrt(_dot(mid, mid)), 1e-3)
    framed = shapes if framed is None else framed
    fshapes = [f for (n, _, _), f in zip(items, framed) if _match(n, focus)] if focus else framed
    if not fshapes:
        raise ValueError(f"--focus {','.join(focus)} matches no part")
    flo, fhi = _box(fshapes)
    for p in _points(dims) + _points(labels):          # keep the annotations inside the picture
        flo, fhi = [min(a, b) for a, b in zip(flo, p)], [max(a, b) for a, b in zip(fhi, p)]
    c = _vec(center) if center is not None else tuple((a + b) / 2 for a, b in zip(flo, fhi))
    if width is None:
        corners = [(x, y, z) for x in (flo[0], fhi[0]) for y in (flo[1], fhi[1]) for z in (flo[2], fhi[2])]
        rel = [tuple(p - q for p, q in zip(k, c)) for k in corners]
        width = 1.15 * max(max(2 * abs(_dot(r, right)) for r in rel),
                          max(2 * abs(_dot(r, up)) for r in rel) * _aspect[0], 1e-3)
    kw = dict(names=[_shown(n) for n, _, _ in items],
              colors=[(col[:3] if isinstance(col, tuple) else col) or PALETTE[i % len(PALETTE)]
                      for i, (_, _, col) in enumerate(items)],
              alphas=[col[3] if isinstance(col, tuple) and len(col) > 3 else 1.0 for _, _, col in items],
              ortho=True, up="Z", black_edges=True, reset_camera="reset", progress=None,
              target=list(c), position=[c[i] + back[i] * 6 * R for i in range(3)],
              quaternion=_quaternion(right, up, back), zoom=2 * R * _aspect[0] / float(width),
              scale_bar=True, tab="tree")
    section = None
    if cut:
        axis, val = cut.replace(" ", "").split("=")
        i, v = "xyz".index(axis.lower()), float(val)
        sign = -1.0 if back[i] >= -1e-9 else 1.0   # keep the side away from the camera
        normal = [0.0, 0.0, 0.0]
        normal[i] = sign
        point = [0.0, 0.0, 0.0]
        point[i] = v
        section = (normal, point)
        # clip_slider_0 is set by _show_and_save, once the viewer's bounding box is known. tab="clip": an
        # older viewer cuts only on its Clip tab; a newer one, whose sections are a tool, lands on the tree
        # and cuts there anyway.
        kw.update(tab="clip", clip_normal_0=normal, clip_object_colors=True, clip_intersection=False)
    names = [n for n, _, _ in items]
    if dims:
        kw["dims"] = _attached(dims, names)
    if labels:
        kw["labels"] = _attached(labels, names)
    if highlight:
        kw["highlight"] = _attached(highlight, names)
    kw["caption"] = caption if caption is not None else (
        (view if isinstance(view, str) else "view " + ",".join(f"{x:g}" for x in view)) + (f", cut {cut}" if cut else ""))
    return shapes, kw, section


@contextlib.contextmanager
def _section_slider(section):
    """Set clip slider 0 for a plane in model coordinates while ocp_viewer.show runs.

    three-cad-viewer's clip slider is not the plane's position: it keeps the points p with
    normal . (p - c) + slider >= 0, where c is the centre of the bounding box the viewer gets with the model (its
    CenteredPlane). A slider of -normal . point is right only for models centred on the origin; a part 100 mm away
    was cut 100 mm off, i.e. not at all or entirely. c is the box of the tessellated vertices, which ocp_viewer
    computes in Viewer._tessellate and sends as shapes["bb"]; build123d's exact box differs from it by up to a
    tessellation deviation (0.01-0.02 mm on round parts), so the slider is computed from the very box sent.
    _tessellate returns (instances, shapes, params, ...), as ocp_viewer's own AnnotatingViewer relies on.
    """
    if section is None:
        yield
        return
    from ocp_viewer.show import viewer
    normal, point = section

    def tessellate(*cad_objs, **kwargs):
        result = type(viewer)._tessellate(viewer, *cad_objs, **kwargs)
        bb, params = result[1]["bb"], result[2]
        centre = [(bb[a + "min"] + bb[a + "max"]) / 2 for a in "xyz"]
        params["clip_slider_0"] = _dot(normal, [c - p for c, p in zip(centre, point)])
        return result

    viewer._tessellate = tessellate                  # the instance's, ahead of the class method
    try:
        yield
    finally:
        del viewer._tessellate


def _show_and_save(objs, kw, out, live_port, section=None, scene=None, project=None, new_version=False,
                   live_kw=None):
    """Show on the headless viewer, save the PNG, and show on the live viewer on `live_port` if one is given,
    in its tab `scene` of `project`, as a new version of that tab if `new_version` (True or its name) says so.

    section: (normal, point) of a clip plane in model coordinates, kept side where the normal points; or None.
    live_kw: show keywords for the live viewer only, over `kw` (a saved configuration's name, _resolve_saved_pose).
    The screenshot shows the model at the `pose` in `kw`: the page holds the screenshot until it has posed it.
    """
    import fcntl, io
    import ocp_viewer
    _patch_mesh_tessellation()
    STATE.mkdir(parents=True, exist_ok=True)
    path = None
    with open(STATE / "shot.lock", "w") as lock, contextlib.redirect_stdout(io.StringIO()), \
            _section_slider(section):
        fcntl.flock(lock, fcntl.LOCK_EX)             # the CLI service and shot() calls share the viewer
        if out:
            path = str(Path(out).resolve())
            Path(path).parent.mkdir(parents=True, exist_ok=True)
            seq = ocp_viewer.status(port=PORT).get("model_seq")
            ocp_viewer.show(*objs, port=PORT, **kw)
            t = time.monotonic()
            while ocp_viewer.status(port=PORT).get("model_seq") == seq and time.monotonic() - t < 20:
                time.sleep(0.03)
            old = os.stat(path).st_mtime if os.path.exists(path) else 0
            ocp_viewer.save_screenshot(path, port=PORT, timeout_s=30)
            if not os.path.exists(path) or os.stat(path).st_mtime == old:
                raise RuntimeError(f"the viewer wrote no screenshot (see {LOG})")
            with open(path, "rb") as f:
                head = f.read(24)
            w, h = int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")
            if w and h:
                _aspect[0] = w / h
        if live_port:
            import inspect
            if "project" in inspect.signature(ocp_viewer.show).parameters:
                # Versions only in the live viewer: the headless one's tabs are nobody's to step through.
                versions = {"new_version": new_version} if new_version and _viewer_has_versions() else {}
                ocp_viewer.show(*objs, port=live_port, scene=scene, project=project, **versions,
                                **dict(kw, **(live_kw or {})))
            else:
                # TODO: drop once every venv ocpview runs in has the fork with show(project=) (2026-12-13).
                # An older viewer has no projects: the project goes into the tab's name, as before.
                ocp_viewer.show(*objs, port=live_port, scene=f"{project}: {scene}" if project else scene, **kw)
    return path


def _viewer_has_versions():
    """Whether this venv's ocp_viewer keeps versions in a tab (`show(new_version=)`); an older one replaces the
    tab's scene instead.

    TODO: drop once every venv ocpview runs in has the fork with tab versions (2026-12-13).
    """
    import inspect, ocp_viewer
    return "new_version" in inspect.signature(ocp_viewer.show).parameters


# ------------------------------------------------------------------ mesh files (STL, 3MF, glTF)
#
# A mesh part becomes build123d faces that carry only a triangulation (no surface, no edges), as build123d's
# import_stl makes them: one face per STL or 3MF object, one per glTF primitive. The viewer shows such faces as
# they are, and bounding_box() reads the triangulation, so the rest of ocpview treats a mesh part like a B-rep one. The alternative, a B-rep face per
# triangle (build123d's Mesher), takes minutes for a print-sized mesh and is not needed for a picture.
#
# A part whose triangles close up is wrapped in a Solid, since the viewer caps (hatches) the cut faces of solids
# only; a cut face of an open mesh shows the grey back of its walls instead.

MESH_SUFFIXES = (".stl", ".3mf", ".glb", ".gltf")
FILE_SUFFIXES = (".step", ".stp") + MESH_SUFFIXES


def _read_mesh(path):
    """[(label, shape, color or None)] of a mesh file, one entry per object, in mm."""
    stem, suffix = Path(path).stem, Path(path).suffix.lower()
    if suffix == ".stl":
        from build123d import import_stl                 # OCCT's reader: 0.3 s for 900k triangles
        parts = [(stem, import_stl(path), None)]
    else:
        parts = _read_3mf(path) if suffix == ".3mf" else _read_gltf(path)
    parts = [p for p in parts if p[1] is not None]
    if not parts:
        raise ValueError(f"{path} holds no triangles (a Draco-compressed glTF is not supported)")
    # Name unnamed objects after the file, and keep names unique: --only and --focus select by name
    seen, out = {}, []
    for i, (name, face, color) in enumerate(parts):
        name = name or (stem if len(parts) == 1 else f"{stem}_{i + 1}")
        seen[name] = seen.get(name, 0) + 1
        out.append((name if seen[name] == 1 else f"{name}_{seen[name]}", _as_solid_if_closed(face), color))
    return out


def _as_solid_if_closed(shape):
    """`shape` (mesh faces) as a Solid when its triangles form a closed, outward-oriented surface, else as it is.

    three-cad-viewer draws a cut's cap with the stencil buffer, counting the front and back faces behind each pixel:
    that is right for any watertight, consistently oriented mesh, B-rep or not, but the viewer only does it for
    solids. The test: with coincident vertices merged (glTF splits them at sharp edges), every directed edge
    appears once and its reverse once. The enclosed volume must be positive too: the viewer draws only the front
    of a solid's faces, so an inside-out mesh would show its far walls from the inside. It costs about 2 s per
    million triangles, once per file (the service keeps the parts). The Solid is for the viewer only: it has no
    surfaces, and OCCT's booleans crash on it.
    """
    import numpy as np
    from build123d import Solid
    from OCP.BRep import BRep_Builder, BRep_Tool
    from OCP.TopAbs import TopAbs_Orientation
    from OCP.TopLoc import TopLoc_Location
    from OCP.TopoDS import TopoDS_Shell, TopoDS_Solid
    vertices, triangles = [], []
    for face in shape.faces():
        loc = TopLoc_Location()
        poly = BRep_Tool.Triangulation_s(face.wrapped, loc)
        if poly is None:
            return shape
        trsf = loc.Transformation()
        v = [poly.Node(i).Transformed(trsf).Coord() for i in range(1, poly.NbNodes() + 1)]
        t = np.array([poly.Triangle(i).Get() for i in range(1, poly.NbTriangles() + 1)], dtype=np.int64) - 1
        if face.wrapped.Orientation() == TopAbs_Orientation.TopAbs_REVERSED:
            t = t[:, ::-1]
        triangles.append(t + sum(len(x) for x in vertices))
        vertices.append(np.array(v, dtype=float).reshape(-1, 3))
    if not triangles:
        return shape
    points, index = np.unique(np.concatenate(vertices), axis=0, return_inverse=True)
    tri = index.reshape(-1)[np.concatenate(triangles)]
    tri = tri[(tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 2] != tri[:, 0])]   # merged to slivers
    n = len(points)
    directed = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]])
    keys = np.sort(directed[:, 0] * n + directed[:, 1])
    reverse = np.sort(directed[:, 1] * n + directed[:, 0])
    if not np.array_equal(keys, reverse) or not (np.diff(keys) != 0).all():   # sorting: 1 s less than np.unique
        return shape
    a, b, c = points[tri[:, 0]], points[tri[:, 1]], points[tri[:, 2]]
    if np.einsum("ij,ij->i", a, np.cross(b, c)).sum() <= 0:
        return shape
    builder = BRep_Builder()
    shell = TopoDS_Shell()
    builder.MakeShell(shell)
    for face in shape.faces():
        builder.Add(shell, face.wrapped)
    solid = TopoDS_Solid()
    builder.MakeSolid(solid)
    builder.Add(solid, shell)
    return Solid(solid)


def _mesh_face(vertices, triangles):
    """A Face holding only the triangulation of `vertices` (n x 3, mm) and `triangles` (m x 3, 0-based)."""
    from build123d import Face
    from OCP.BRep import BRep_Builder
    from OCP.Poly import Poly_Triangle, Poly_Triangulation
    from OCP.TopoDS import TopoDS_Face
    from OCP.gp import gp_Pnt
    if not len(triangles):
        return None
    # Filling node by node costs about 1 s per million triangles; OCP has no bulk setter from arrays.
    poly = Poly_Triangulation(len(vertices), len(triangles), False)
    for i, (x, y, z) in enumerate(vertices.tolist(), 1):
        poly.SetNode(i, gp_Pnt(x, y, z))
    for i, (a, b, c) in enumerate(triangles.tolist(), 1):
        poly.SetTriangle(i, Poly_Triangle(a + 1, b + 1, c + 1))
    face = TopoDS_Face()
    BRep_Builder().MakeFace(face, poly)
    return Face.cast(face)


def _read_3mf(path):
    """The build items of a 3MF, each placed by its transform, through lib3mf (a build123d dependency).

    Slicers (PrusaSlicer, Bambu Studio, OrcaSlicer) keep the object names their user sees in a config file beside
    the model; the model's own names are missing (PrusaSlicer) or generic, so the config's win. Colours are left
    out: slicer projects have none, and the palette tells the objects apart.
    """
    import re, zipfile
    import lib3mf
    import numpy as np
    wrapper = lib3mf.get_wrapper()
    model = wrapper.CreateModel()
    model.QueryReader("3mf").ReadFromFile(path)
    to_mm = {0: 0.001, 1: 1.0, 2: 10.0, 3: 25.4, 4: 304.8, 5: 1000.0}[int(model.GetUnit())]

    slicer_names = {}
    with zipfile.ZipFile(path) as z:
        for cfg in ("Metadata/Slic3r_PE_model.config", "Metadata/model_settings.config"):
            if cfg in z.namelist():
                text = z.read(cfg).decode("utf-8", "replace")
                for oid, body in re.findall(r'<object id="(\d+)"(.*?)</object>', text, re.S):
                    m = re.search(r'<metadata[^>]*key="name"[^>]*value="([^"]*)"', body)
                    if m:
                        slicer_names.setdefault(int(oid), m.group(1))

    def matrix(transform):
        """A 3MF transform as a 4 x 4 matrix acting on row vectors (x, y, z, 1), its own convention."""
        m = np.eye(4)
        m[:, :3] = np.array([list(row) for row in transform.Fields], dtype=float)
        return m

    def meshes(obj, placement):
        """(vertices, triangles) of every mesh in `obj`, components resolved, in build coordinates."""
        if obj.IsMeshObject():
            mesh = model.GetMeshObjectByID(obj.GetUniqueResourceID())
            pos, tri = mesh.GetVertices(), mesh.GetTriangleIndices()
            if not tri:
                return []
            # lib3mf returns a list of ctypes structs viewing one buffer: read the buffer, not 10^6 structs
            v = np.frombuffer(pos[0]._b_base_, dtype=np.float32).reshape(-1, 3).astype(float)
            t = np.frombuffer(tri[0]._b_base_, dtype=np.uint32).reshape(-1, 3)
            return [((np.c_[v, np.ones(len(v))] @ placement)[:, :3], t)]
        found = []
        if obj.IsComponentsObject():
            comps = model.GetComponentsObjectByID(obj.GetUniqueResourceID())
            for i in range(comps.GetComponentCount()):
                comp = comps.GetComponent(i)
                found += meshes(comp.GetObjectResource(), matrix(comp.GetTransform()) @ placement)
        return found

    parts = []
    items = model.GetBuildItems()
    while items.MoveNext():
        item = items.GetCurrent()
        obj = item.GetObjectResource()
        found = meshes(obj, matrix(item.GetObjectTransform()) @ np.diag([to_mm, to_mm, to_mm, 1.0]))
        # one part per object: its meshes (volumes) merged into one triangulation
        vertices = np.concatenate([v for v, _ in found]) if found else np.zeros((0, 3))
        offsets = np.cumsum([0] + [len(v) for v, _ in found[:-1]])
        triangles = (np.concatenate([t.astype(np.int64) + o for (_, t), o in zip(found, offsets)])
                     if found else np.zeros((0, 3), dtype=np.int64))
        name = slicer_names.get(obj.GetModelResourceID()) or obj.GetName()
        parts.append((name, _mesh_face(vertices, triangles), None))
    return parts


def _read_gltf(path):
    """The leaf nodes of a glTF/GLB with their names and colours, through OCCT's reader.

    glTF is Y-up in metres; the reader converts to Z-up mm, which gives build123d's GLBs back in the CAD frame.
    """
    from build123d import Shape
    from OCP.BRep import BRep_Tool
    from OCP.Message import Message_ProgressRange
    from OCP.Quantity import Quantity_TOC_sRGB
    from OCP.RWGltf import RWGltf_CafReader
    from OCP.RWMesh import RWMesh_CoordinateSystem_Zup
    from OCP.TCollection import TCollection_ExtendedString
    from OCP.TDataStd import TDataStd_Name
    from OCP.TDocStd import TDocStd_Document
    from OCP.TopLoc import TopLoc_Location
    from OCP.XCAFDoc import XCAFDoc_DocumentTool
    from OCP.XCAFPrs import XCAFPrs_DocumentExplorer, XCAFPrs_DocumentExplorerFlags_OnlyLeafNodes
    doc = TDocStd_Document(TCollection_ExtendedString("XCAF"))
    reader = RWGltf_CafReader()
    reader.SetSystemLengthUnit(0.001)
    reader.SetSystemCoordinateSystem(RWMesh_CoordinateSystem_Zup)
    reader.SetDocument(doc)
    if not reader.Perform(path, Message_ProgressRange()):
        raise ValueError(f"OCCT could not read {path}")
    shapes = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    materials = XCAFDoc_DocumentTool.VisMaterialTool_s(doc.Main())

    def name(label):
        attr = TDataStd_Name()
        return attr.Get().ToExtString() if label.FindAttribute(TDataStd_Name.GetID_s(), attr) else ""

    parts = []
    nodes = XCAFPrs_DocumentExplorer(doc, XCAFPrs_DocumentExplorerFlags_OnlyLeafNodes)
    while nodes.More():
        node = nodes.Current()
        shape = shapes.GetShape_s(node.RefLabel)
        faces = Shape.cast(shape).faces()
        # The colour is a material on the faces (one per glTF primitive); the first face's stands for the part
        material = materials.GetShapeMaterial(faces[0].wrapped) if faces else None
        color = None
        if material is not None:
            rgba = material.BaseColor()
            color = (*rgba.GetRGB().Values(Quantity_TOC_sRGB), rgba.Alpha())
        tris = [t for t in (BRep_Tool.Triangulation_s(f.wrapped, TopLoc_Location()) for f in faces) if t]
        for t in tris:
            # ocp_tessellate takes UV nodes for a sign of a surface to evaluate normals on, and crashes the
            # process on a face that has none
            t.RemoveUVNodes()
        # No triangles: data OCCT can't decode (Draco compression); the faces exist but stay empty
        empty = not any(t.NbTriangles() for t in tris)
        part = None if empty else Shape.cast(shape.Located(node.Location))
        parts.append((name(node.Label) or name(node.RefLabel), part, color))
        nodes.Next()
    return parts


_mesh_patch = []


def _patch_mesh_tessellation():
    """Make ocp_tessellate fast for faces without a surface, i.e. meshes.

    ocp_tessellate computes the normals of such a face in a Python loop per triangle (15 s for 900k triangles)
    and, finding no edges, outlines every triangle (2 s and ~65 MB more to send; the viewer draws none of it).
    Vectorised normals give the same result in a fraction of a second; a mesh part gets no edges.
    TODO: offer the vectorised normals to ocp_tessellate upstream, then drop this patch.
    """
    if _mesh_patch:
        return
    import numpy as np
    from ocp_tessellate.tessellator import Tessellator

    def compute_missing_normals(self):
        vertices = np.asarray(self.vertices, dtype=float).reshape(-1, 3)
        triangles = np.asarray(self.triangles, dtype=np.int64).reshape(-1, 3)
        normals = np.asarray(self.normals, dtype=np.float32).reshape(-1, 3)
        for v_offset, v_count, t_offset, t_count in self.faces_without_normals:
            tri = triangles[t_offset:t_offset + t_count]
            c = vertices[tri]
            n = np.cross(c[:, 2] - c[:, 1], c[:, 0] - c[:, 1])     # area-weighted, as the loop it replaces
            idx = (tri - v_offset).ravel()
            summed = np.stack([np.bincount(idx, np.repeat(n[:, k], 3), v_count) for k in range(3)], axis=1)
            length = np.linalg.norm(summed, axis=1, keepdims=True)
            normals[v_offset:v_offset + v_count] = summed / np.where(length > 0, length, 1)
        return normals.ravel()

    Tessellator._compute_missing_normals = compute_missing_normals
    Tessellator._compute_missing_edges = lambda self: None
    _mesh_patch.append(True)


# ------------------------------------------------------------------ the background service

def _import_base(folder):
    """(the folder put on sys.path, the package prefix of the modules in `folder`) for a scene in `folder`.

    As pytest does: a folder with an __init__.py is a package, and so is each parent with one; the first parent
    without is the base, and a scene in the package is imported by its dotted name from there. So a design's
    variants can share its `common.py` (`from .common import ...`), and two designs can each have one. A folder
    without __init__.py is its own base, as before.
    """
    base, prefix = Path(folder), ""
    while (base / "__init__.py").exists() and base.name.isidentifier() and base.parent != base:
        prefix = base.name + "." + prefix
        base = base.parent
    return str(base), prefix


class _Service:
    """Runs in the project's venv: owns the headless viewer, the browser and the built parts."""

    def __init__(self):
        self.models = {}                 # (folder, spec) -> (source signature, parts, joints or None)
        self.explainers = {}             # (folder, spec) -> its explanation function or None (_explainer_of)
        self.folders = set()             # project folders imported from, for purging their modules
        self.procs = []

    # -- processes
    def _kill_stale(self):
        for name in ("viewer.pid", "browser.pid"):
            f = STATE / name
            if f.exists():
                try:
                    os.killpg(int(f.read_text()), 15)
                except (ProcessLookupError, ValueError, PermissionError):
                    pass
                f.unlink()

    def _spawn(self, name, cmd):
        log = open(STATE / f"{name}.log", "w")
        p = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                             start_new_session=True, env=dict(os.environ, PYTHONUNBUFFERED="1"))
        (STATE / f"{name}.pid").write_text(str(p.pid))
        self.procs.append((name, p))
        return p

    def start(self):
        self._kill_stale()
        self._spawn("viewer", [sys.executable, "-m", "ocp_viewer", "--host", "127.0.0.1", "--port", str(PORT),
                               "--theme", "light"])
        t = time.monotonic()
        while True:
            try:
                socket.create_connection(("127.0.0.1", PORT), timeout=0.5).close()
                break
            except OSError:
                if time.monotonic() - t > 30:
                    raise RuntimeError(f"the viewer did not start on port {PORT} (see {STATE / 'viewer.log'})")
                time.sleep(0.1)
        flags = SOFT_FLAGS if os.environ.get("OCPVIEW_SOFTWARE") else GPU_FLAGS
        self._spawn("browser", [BROWSER, "--headless=new", *flags, f"--window-size={WINDOW[0]},{WINDOW[1]}",
                                f"--user-data-dir={STATE / 'browser-profile'}", "--no-first-run",
                                f"http://127.0.0.1:{PORT}/viewer?spacemouse=0&tabs=0"])
        self.wait_browser()

    def wait_browser(self, timeout=60):
        """Wait until the page has registered with the viewer server: status() stays {} until a first show."""
        t = time.monotonic()
        while "Browser as viewer client registered" not in (STATE / "viewer.log").read_text():
            for name, p in self.procs:
                if p.poll() is not None:
                    raise RuntimeError(f"the {name} exited (see {STATE / (name + '.log')})")
            if time.monotonic() - t > timeout:
                raise RuntimeError(f"the headless browser did not connect (see {STATE / 'browser.log'})")
            time.sleep(0.1)

    def stop(self):
        for name, p in self.procs:
            try:
                os.killpg(p.pid, 15)
                p.wait(10)
            except (ProcessLookupError, subprocess.TimeoutExpired):
                pass
            (STATE / f"{name}.pid").unlink(missing_ok=True)
        _prune_viewer_registry()                     # SIGTERM left the headless viewer's port there

    # -- models
    @staticmethod
    def _signature(folder):
        sig = []
        for root, dirs, files in os.walk(folder):
            dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ("__pycache__", "build", "target", "out")]
            sig += [(os.path.join(root, f), os.stat(os.path.join(root, f)).st_mtime_ns)
                    for f in files if f.endswith(".py")]
        return sorted(sig)

    def load(self, folder, spec):
        """(parts, joints, seconds spent building or None when cached) for one input; joints as _joints_of gives
        them, None for a file or a module without any."""
        import importlib, io
        is_file = spec.lower().endswith(FILE_SUFFIXES)
        if is_file:
            path = os.path.join(folder, spec)
            sig = os.stat(path).st_mtime_ns
        else:
            sig = self._signature(_import_base(folder)[0])
        key = (folder, spec)
        if key in self.models and self.models[key][0] == sig:
            return self.models[key][1], self.models[key][2], None
        t = time.monotonic()
        buf = io.StringIO()
        joints = explain = None
        try:
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
                if spec.lower().endswith(MESH_SUFFIXES):
                    raw = _read_mesh(path)
                elif is_file:
                    from build123d import import_step
                    shape = import_step(path)
                    if not shape.label:
                        shape.label = Path(spec).stem
                    raw = [shape]
                else:
                    raw, joints, explain = self._build(folder, spec, importlib)
            parts = _parts(raw)
        except BaseException as e:
            out = buf.getvalue().strip()
            hint = ""
            if isinstance(e, ImportError) and "ocp_viewer" in str(e):
                hint = " (this venv's ocp_viewer may predate it: update the viewer, cad_viewer/install-cad-venv)"
            raise RuntimeError(f"building {spec} failed: {type(e).__name__}: {e}{hint}"
                               + (f"\n--- its output (last lines) ---\n{out[-3000:]}" if out else "")) from e
        if not is_file:                                  # parts from older code of this folder are stale
            for k in [k for k in self.models if k[0] == folder and not k[1].lower().endswith(FILE_SUFFIXES)]:
                if self.models[k][0] != sig:
                    del self.models[k]
        self.models[key] = (sig, parts, joints)
        self.explainers[key] = explain
        return parts, joints, time.monotonic() - t

    def _build(self, folder, spec, importlib):
        mod, _, fn = spec.partition(":")
        mod = mod[:-3] if mod.endswith(".py") else mod
        base, prefix = _import_base(folder)
        self.folders.add(base)
        for name, m in list(sys.modules.items()):     # re-import every module of any project folder
            f = getattr(m, "__file__", None) or ""
            if any(f.startswith(d + os.sep) for d in self.folders) and not f.startswith(sys.prefix + os.sep):
                del sys.modules[name]
        sys.path[:] = [base] + [p for p in sys.path if p not in self.folders]
        os.chdir(folder)
        module = importlib.import_module(prefix + mod)
        obj = getattr(module, fn or "assembly_parts")
        function = fn or "assembly_parts"
        return (obj() if callable(obj) else obj), _joints_of(module, function), _explainer_of(module, function)

    # -- requests
    def handle(self, req):
        if req.get("cmd") == "ping":
            return "ok"
        for name, p in self.procs:
            if p.poll() is not None:                 # the browser or viewer died: start both again
                self.stop()
                self.procs = []
                self.start()
                break
        if req.get("cmd") == "explain":
            return self.explain(req)
        t0 = time.monotonic()
        scene = self.scene(req)
        if isinstance(scene, str):
            return scene
        items, mechanism, live_kw, objs, kw, section, notes, pose = scene
        new_version = req.get("new_version") or False
        path = _show_and_save(objs, kw, req.get("out"), req.get("live"), section, req.get("scene"),
                              req.get("project"), new_version, live_kw)
        where = f"tab {req.get('scene')!r}" + (f" of {req['project']}" if req.get("project") else "")
        if new_version and req.get("live"):
            if _viewer_has_versions():
                where += ", a new version" + (f" {new_version!r}" if isinstance(new_version, str) else "")
            else:
                notes.append("--new-version: this venv's ocp_viewer has no tab versions; the scene replaced the tab's")
        if mechanism.get("pose") is not None:
            notes.append("pose " + (pose if isinstance(pose, str) else ",".join(f"{k}={v:g}" for k, v in pose.items())))
        shown = [f"-> {path}" if path else None, f"live viewer :{req['live']}, {where}" if req.get("live") else None]
        what = " + ".join(filter(None, shown)) or "nothing shown"
        return f"{what} ({'; '.join([f'{time.monotonic() - t0:.1f} s'] + notes)})"

    def explain(self, req):
        """--watch, once: when the user left the live tab in another pose since `req["since"]`, its annotations
        from the module's explanation at that pose (and the command line's), sent in place of the tab's.

        Answers {"text", "time": the pose's time, "rebuilt": whether a .py file changed, so the scene is shown
        again instead, "values": the joint values the user left the tab at, for that show, or None; "time" is then
        that pose's}.
        """
        import ocp_viewer
        port, project, scene_name = req["live"], req.get("project"), req.get("scene")
        stale = any(self._stale(req["cwd"], spec) for spec in req["inputs"])
        current = ocp_viewer.current_pose(project=project, scene=scene_name, port=port)
        if stale:
            values, at = (current["values"], current["time"]) if current is not None else (None, "start")
            return {"text": "", "time": at, "rebuilt": True, "values": values}
        if req.get("since") == "start":
            # A pose the tab was left in before this show is not the one on screen now: the show put the joints
            # back to --pose or as built.
            return {"text": "", "time": current["time"] if current is not None else None, "rebuilt": False}
        if current is None or current["time"] == req.get("since"):
            return {"text": "", "time": req.get("since"), "rebuilt": False}
        scene = self.scene(req, current)
        _items, _mechanism, _live_kw, _objs, kw, _section, notes, _pose = scene
        annotations = {key: kw[key] for key in ("dims", "labels", "highlight", "caption", "hud", "drawings") if key in kw}
        ocp_viewer.annotate(project=project, scene=scene_name, port=port, **annotations)
        values = ",".join(f"{k}={v:g}" for k, v in current["values"].items())
        choices = ",".join(f"{k}={v}" for k, v in current["choices"].items())
        text = f"explained the pose {', '.join(filter(None, [values, choices])) or 'as built'}"
        return {"text": text + (f" ({'; '.join(notes)})" if notes else ""), "time": current["time"],
                "rebuilt": False}

    def _stale(self, folder, spec):
        """Whether input `spec`'s source changed since it was built (a module's .py files, or the file)."""
        key = (folder, spec)
        if key not in self.models:
            return True
        if spec.lower().endswith(FILE_SUFFIXES):
            return os.stat(os.path.join(folder, spec)).st_mtime_ns != self.models[key][0]
        return self._signature(_import_base(folder)[0]) != self.models[key][0]

    def scene(self, req, current=None):
        """What `req` shows: (items, mechanism, live_kw, objs, kw, section, notes, pose), or --list's text.

        current: the pose the user left the live tab in ({"values", "choices"}), to explain the scene at, in place
        of the pose it is shown at.
        """
        folder, notes, items, specs, explainers = req["cwd"], [], [], [], []
        for spec in req["inputs"]:
            parts, joints, built = self.load(folder, spec)
            if built is not None:
                notes.append(f"built {spec} in {built:.1f} s")
            items += parts
            specs.append(joints)
            if self.explainers.get((folder, spec)) is not None:
                explainers.append(self.explainers[(folder, spec)])
        joints = _merge_joints(specs)
        labels = [n for n, _, _ in items]
        if req.get("list"):
            return "\n".join(_listing(items, joints) + notes)
        only, hide = req.get("only") or [], req.get("hide") or []
        items = [p for p in items if (not only or _match(p[0], only)) and not _match(p[0], hide)]
        pose = req.get("pose")
        if pose is not None and not (joints or {}).get("joints"):
            raise ValueError(f"--pose: {', '.join(req['inputs'])} declares no joints (assembly_joints())")
        mechanism, live_kw = {}, {}
        if joints and not _viewer_has_joints():
            if pose is not None:
                raise ValueError("--pose: this venv's ocp_viewer has no joints; update the viewer "
                                 "(cad_viewer/install-cad-venv)")
            notes.append("this venv's ocp_viewer has no joints: shown as built, without them")
        elif joints:
            if joints["choices"] and not _viewer_has_choices():
                joints = dict(joints, choices=[])
                notes.append("this venv's ocp_viewer has no choices: shown without them")
            mechanism = _mechanism(joints, labels, [n for n, _, _ in items], pose)
            mechanism, live_kw = _resolve_saved_pose(mechanism, req.get("project"), req.get("scene"))
        highlight = []
        for h in req.get("holes") or []:
            from build123d import GeomType
            pat, _, d = h.rpartition(":")
            found = [e for n, s, _ in items if not pat or _match(n, [pat]) for e in s.edges()
                     if e.geom_type == GeomType.CIRCLE and e.is_closed and abs(2 * e.radius - float(d)) < 0.05]
            if not found:
                notes.append(f"--holes {h}: no circular edge of that diameter")
            highlight += found
        dims, labels = [], []
        attached = any("@" in x.split(":")[0] for x in req.get("label") or []) or any(
            "@" in ":".join(x.split(":")[:2]) for x in req.get("dim") or [])
        if attached and not _viewer_has_on():
            raise ValueError("--dim/--label @PART: this venv's ocp_viewer cannot attach annotations to parts; "
                             "update the viewer (cad_viewer/install-cad-venv)")
        import ocp_viewer
        for d in req.get("dim") or []:
            a, b, *text = d.split(":")
            (a, on_a), (b, on_b) = _point_on(a), _point_on(b)
            if on_a or on_b:
                dims.append(ocp_viewer.Dim(a, b, ":".join(text) if text else None, on=(on_a, on_b)))
            else:
                dims.append((a, b, ":".join(text)) if text else (a, b))
        for x in req.get("label") or []:
            point, text = x.split(":", 1)
            at, side, on = _label_point(point)
            if side and "side" not in {f.name for f in __import__("dataclasses").fields(ocp_viewer.Label)}:
                raise ValueError("--label x,y,z,SIDE: this venv's ocp_viewer cannot place labels; update the viewer "
                                 "(cad_viewer/install-cad-venv)")
            labels.append(ocp_viewer.Label(at, text, on=on, side=side) if on or side else (at, text))
        explained = _explained(explainers, current or _built_pose(joints, pose)) if explainers else {}
        if explained and not _viewer_has_on():
            raise ValueError("assembly_explain: this venv's ocp_viewer cannot explain a pose; update the viewer "
                             "(cad_viewer/install-cad-venv)")
        caption = req.get("caption") if req.get("caption") is not None else explained.get("caption")
        objs, kw, section = _scene(items, view=req.get("view") or "iso-right", cut=req.get("cut"), focus=req.get("focus"),
                          width=req.get("width"), center=req.get("center"), dims=explained.get("dims", []) + dims,
                          labels=explained.get("labels", []) + labels,
                          highlight=explained.get("highlight", []) + highlight, caption=caption,
                          framed=_posed(items, mechanism))
        for key in ("hud", "drawings"):
            if explained.get(key):
                kw[key] = _attached(explained[key], [n for n, _, _ in items])
        kw.update(_transparency(req.get("transparent"), [n for n, _, _ in items]))
        kw.update(mechanism)
        return items, mechanism, live_kw, objs, kw, section, notes, pose


def serve():
    import signal
    STATE.mkdir(parents=True, exist_ok=True)
    svc = _Service()
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    try:
        svc.start()
        SOCK.unlink(missing_ok=True)
        srv.bind(str(SOCK))
        srv.listen(8)
        # Idle time is wall-clock time, so hours of suspend count. A socket timeout alone runs on
        # CLOCK_MONOTONIC, which stands still while the laptop sleeps: a service left overnight outlived its
        # idle time by the whole night. accept() wakes every minute to look at the clock instead.
        srv.settimeout(min(IDLE_S, 60))
        last_request = time.time()
        own_venv = os.path.realpath(sys.prefix)
        # A request from a newer ocpview.py may carry keys this service's code does not know (new_version, pose),
        # which it would silently ignore: a request from another version of the file restarts it, as another venv
        # does.
        own_script = _script_stamp()
        print(f"ocpview service ready, python {sys.executable}", flush=True)
        while True:
            try:
                conn, _ = srv.accept()
            except socket.timeout:
                if time.time() - last_request < IDLE_S:
                    continue
                print("idle, stopping", flush=True)
                break
            with conn:
                data = b""
                while not data.endswith(b"\n"):
                    chunk = conn.recv(65536)
                    if not chunk:
                        break
                    data += chunk
                req = json.loads(data or b"{}")
                if req.get("cmd") == "stop":
                    conn.sendall(json.dumps({"ok": True, "text": "stopped"}).encode())
                    break
                if req.get("cmd") != "ping" and ((req.get("python") and _venv(req["python"]) != own_venv)
                                                 or req.get("script", own_script) != own_script):
                    conn.sendall(json.dumps({"restart": True}).encode())
                    break
                try:
                    answer = svc.handle(req)
                    resp = {"ok": True, **(answer if isinstance(answer, dict) else {"text": answer})}
                except Exception as e:  # report it to the caller, keep serving
                    import traceback
                    traceback.print_exc()
                    resp = {"ok": False, "text": str(e)}
                conn.sendall(json.dumps(resp).encode())
            last_request = time.time()               # idle from the end of a request, not its start
    finally:
        srv.close()
        SOCK.unlink(missing_ok=True)
        svc.stop()


def _script_stamp():
    """This ocpview.py's version, as the service compares it: its path and modification time."""
    me = Path(__file__).resolve()
    return f"{me}@{me.stat().st_mtime_ns}"


def _venv(python):
    """The real folder of the environment `python` belongs to: projects whose .venv links to one venv share it.

    Not the resolved interpreter: every venv's bin/python links to the same base Python, so two venvs would match.
    """
    return os.path.realpath(os.path.dirname(os.path.dirname(python)))


# ------------------------------------------------------------------ the user's live viewer, a tab per scene
#
# The user watches one viewer server, on LIVE_PORT, which holds a tab per scene (cad_viewer's tabs; the page has a row
# of projects over a row of the project's tabs). ocpview shows a project's scene in that project's tab "main", so one
# project's scene never replaces another's; with --tab NAME in the tab NAME, so an agent can show two things side by
# side. A project is the Git repository of the working directory, named after its main checkout: a worktree's tabs
# sit in the main project, named after the worktree ("wt", "wt: NAME"), as the viewer files a worktree's files too.
# Outside Git there is no project (the viewer's "other") and the tab is the folder's name. A show into a project
# other than the one on screen does not switch the view; the viewer marks the tab instead. The first ocpview call starts the viewer as a transient systemd user unit,
# ocp-viewer-LIVE_PORT: detached from the agent's session, its output in the journal, and left running, with no
# idle stop, since the user's tabs and camera live in it. A viewer already listening on the port (one the user started by
# hand) counts as running and is left alone.

LIVE_PORT = int(os.environ.get("OCPVIEW_LIVE_PORT", 3940))
LIVE_TITLE = "CAD"


def _checkout(cwd):
    """(main, top) of the Git repository `cwd` is in: its main checkout's folder and the folder of the checkout
    `cwd` is in (the same, or a worktree's). None outside Git."""
    try:
        r = subprocess.run(["git", "-C", str(cwd), "rev-parse", "--path-format=absolute", "--show-toplevel",
                            "--git-common-dir"], capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if r.returncode:
        return None
    top, common = (Path(line) for line in r.stdout.splitlines())
    main = common.parent if common.name == ".git" else top     # a worktree shares its main checkout's .git
    return main, top


def _project(cwd):
    """(project, worktree) of the Git repository `cwd` is in: the main checkout's folder name, and the worktree's
    folder name or None in the main checkout. None outside Git."""
    found = _checkout(cwd)
    if found is None:
        return None
    main, top = found
    return main.name, (None if top == main else top.name)


def _listening(port):
    """Whether a process listens on `port`, read from the kernel's tables: a test connection would show up in
    the viewer's log as a failed websocket handshake, on every call."""
    for table in ("/proc/net/tcp", "/proc/net/tcp6"):
        with open(table) as f:
            next(f)
            for line in f:
                local, state = line.split()[1], line.split()[3]
                if state == "0A" and int(local.rsplit(":", 1)[1], 16) == port:     # 0A: LISTEN
                    return True
    return False


def _unit(port):
    return f"ocp-viewer-{port}"


def _systemctl(*args):
    return subprocess.run(["systemctl", "--user", *args], capture_output=True, text=True, timeout=120)


def _live_tab(cwd, tab=None):
    """(project, scene) of the live viewer tab for `cwd` and `tab`; project is None outside Git."""
    found = _project(cwd)
    if found is None:
        name = Path(cwd).resolve().name
        return None, (f"{name}: {tab}" if tab else name)
    project, worktree = found
    if worktree:
        return project, (f"{worktree}: {tab}" if tab else worktree)
    return project, tab or "main"


def _tab_link(port, *, project=None, tab=None, file=None, recipe=None):
    """The link that puts a live viewer tab on screen, open or closed (the viewer's `/go`): the shown tab `tab` of
    `project` (None: the project None, outside Git), or the file tab of `file` (an absolute path). With `recipe`
    (from _recipe) it is a recipe link: it also says where the scene comes from, and a viewer that does not hold
    the tab builds it. The values are URL-encoded, but a path keeps its slashes, so the user can read it."""
    from urllib.parse import urlencode
    if file is not None:
        query = {"file": str(file)}
    else:
        query = {"project": project, "tab": tab} if project is not None else {"tab": tab}
    link = f"http://127.0.0.1:{port}/go?{urlencode(query, safe='/')}"
    return link + "&" + urlencode(recipe, safe="/:,=") if recipe else link


def _tab_link_line(viewer, file=None, recipe=None):
    """The line every --live and --open call prints: `tab link: …` for `viewer`'s tab (from _live_viewer), or for
    the file tab of `file`."""
    if file is not None:
        return f"tab link: {_tab_link(viewer['port'], file=file)}"
    return f"tab link: {_tab_link(viewer['port'], project=viewer['project'], tab=viewer['scene'], recipe=recipe)}"


# The folder whose subfolders are the projects a recipe link may build from: where cad_viewer is cloned, beside
# the projects that use it. The live viewer is started with it (_live_viewer).
PROJECTS = CAD_VIEWER.parent
# The options that say what the scene is, which a recipe link carries; and what its names may look like. Both as
# the viewer's recipes.py has them: it shows nothing else from a link.
RECIPE_OPTIONS = ("view", "focus", "width", "center", "cut", "only", "hide", "dim", "label", "holes", "caption",
                  "transparent", "pose")
_RECIPE_NAME = r"[A-Za-z0-9_][A-Za-z0-9_.+-]*"
_RECIPE_MODULE = r"[A-Za-z_][A-Za-z0-9_]*(:[A-Za-z_][A-Za-z0-9_]*)?"


def _recipe(cwd, inputs, options, projects=None):
    """What a recipe link adds to the tab link of `ocpview.py INPUTS --live OPTIONS` run in `cwd`: the pairs
    (`worktree`, `from`, then the scene options given) that let a viewer show the scene again. None when a link
    cannot say it: several inputs, outside a project in `projects` (default PROJECTS), a file outside the
    checkout, or names the viewer would not take.

    options: {name: value} of RECIPE_OPTIONS as given on the command line; a list for an option given several
    times; None and the default view are left out.
    """
    import re
    found = _checkout(cwd)
    if found is None or len(inputs) != 1:
        return None
    main, top = found
    if main.parent != Path(projects or PROJECTS).resolve():
        return None
    worktree = None if top == main else top.name
    if worktree is not None and top.parent != main / ".worktrees":
        return None
    spec = inputs[0]
    is_file = Path(spec).suffix.lower() in FILE_SUFFIXES
    target = (Path(cwd) / spec).resolve() if is_file else Path(cwd).resolve() / spec
    try:
        source = target.relative_to(top)
    except ValueError:
        return None
    names = [main.name, *([worktree] if worktree else []), *source.parts[:-1], *([source.name] if is_file else [])]
    if not all(re.fullmatch(_RECIPE_NAME, name) for name in names):
        return None
    if not is_file and not re.fullmatch(_RECIPE_MODULE, source.name):
        return None
    pairs = [("worktree", worktree)] if worktree else []
    pairs.append(("from", source.as_posix()))
    for name in RECIPE_OPTIONS:
        value = options.get(name)
        if value is None or (name == "view" and value == "iso-right"):
            continue
        pairs += [(name, v) for v in (value if isinstance(value, list) else [value])]
    return pairs


def _viewer_builds_recipes():
    """Whether the shared venv's ocp_viewer takes --projects and --ocpview (recipe links); an older one would not
    start with them."""
    return any((SHARED_VENV / "lib").glob("python*/site-packages/ocp_viewer/server/recipes.py"))


def _live_viewer(cwd, tab=None):
    """the user's live viewer, started if it is not running, and the tab for `cwd` (and `tab`) in it.

    A dict: project and scene (the tab's), port, url, note (a line for the caller to print: the URL of a viewer started
    just now, or why none could start; None otherwise). port is None when the viewer could not start. A scene
    shown before the user opens the URL is not lost: the viewer keeps every tab and sends them to a page that opens.
    """
    import fcntl
    port = LIVE_PORT
    project, scene = _live_tab(cwd, tab)
    viewer = dict(project=project, scene=scene, port=port, url=f"http://127.0.0.1:{port}/viewer", note=None)
    STATE.mkdir(parents=True, exist_ok=True)
    with open(STATE / "live.lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)             # two calls never start the viewer twice
        # A unit that has started but not yet bound its port is running too
        if _listening(port) or _systemctl("is-active", "--quiet", _unit(port)).returncode == 0:
            return viewer
        _prune_viewer_registry()
        python = SHARED_VENV / "bin" / "python"      # the patched viewer (SpaceMouse, tabs), whatever the project runs
        # Recipe links: the viewer builds a tab it does not hold from the projects beside cad_viewer, with this script.
        recipes = (["--projects", str(PROJECTS), "--ocpview", str(Path(__file__).resolve())]
                   if _viewer_builds_recipes() else [])
        try:
            r = subprocess.run(["systemd-run", "--user", f"--unit={_unit(port)}", "--collect", "--quiet",
                                f"--working-directory={Path.home()}", "--setenv=PYTHONUNBUFFERED=1", str(python),
                                "-m", "ocp_viewer", "--host", "127.0.0.1", "--port", str(port),
                                "--title", LIVE_TITLE, *recipes],
                               capture_output=True, text=True, timeout=30)
            error = r.stderr.strip() if r.returncode else None
        except (OSError, subprocess.TimeoutExpired) as e:
            error = str(e)
        # Wait for the port, so a --live scene sent right after this does not find the viewer still starting
        t = time.monotonic()
        while not error and not _listening(port):
            if time.monotonic() - t > 30 or _systemctl("is-active", "--quiet", _unit(port)).returncode:
                error = f"it is not listening on port {port} (journalctl --user -u {_unit(port)})"
            time.sleep(0.1)
    if error:
        return dict(viewer, port=None, note=f"ocpview: could not start the live viewer: {error}")
    return dict(viewer, note=f"live viewer started: {viewer['url']}")


def _stop_live_viewer():
    """Stop the live viewer; a line saying what happened."""
    port = LIVE_PORT
    if not (_listening(port) or _systemctl("is-active", "--quiet", _unit(port)).returncode == 0):
        return "the live viewer is not running"
    r = _systemctl("stop", _unit(port))                # waits until the viewer has exited
    if r.returncode:
        return f"port {port} is held by a viewer ocpview did not start (no unit {_unit(port)}); stop it by hand"
    _prune_viewer_registry()
    return f"stopped the live viewer (port {port}); its file tabs come back when it starts again"


def _open_live(cwd, files):
    """Open `files` in live viewer tabs; the lines to print, and whether all opened."""
    viewer = _live_viewer(cwd)
    lines = [viewer["note"]] if viewer["note"] else []
    if not viewer["port"]:
        return lines, False
    ok = True
    for f in files:
        path = (cwd / f).resolve()
        r = subprocess.run([str(SHARED_VENV / "bin" / "python"), "-m", "ocp_viewer", "--open", str(path),
                            "--port", str(viewer["port"])], capture_output=True, text=True, timeout=600)
        if r.returncode:
            ok = False
            lines.append(f"ocpview: could not open {f}: {(r.stderr or r.stdout).strip().splitlines()[-1]}")
        else:
            lines.append(f"opened {f} in the live viewer :{viewer['port']} (reloads when the file changes; "
                         "on screen only if the user is looking at its project)")
            lines.append(_tab_link_line(viewer, file=path))
    return lines, ok


def _prune_viewer_registry():
    """Drop the ports nobody listens on from ocp_viewer's registry ~/.ocpvscode.

    A viewer removes its port there only when it exits normally; SIGTERM (systemctl stop, ocpview's own stop) skips
    that, and a bare ocp_viewer.show() then asks which of the dead viewers to use. The lock is ocp_viewer_core's: a
    directory beside the file.
    """
    registry = Path.home() / ".ocpvscode"
    lock = Path(f"{registry}.lock")
    for _ in range(50):
        try:
            lock.mkdir()
            break
        except FileExistsError:
            time.sleep(0.1)
    else:
        return                                       # held for 5 s: leave it to the next start or stop
    try:
        config = json.loads(registry.read_text())
        services = config.get("services") or {}
        alive = {p: v for p, v in services.items() if not p.isdigit() or _listening(int(p))}
        if alive != services:
            config["services"] = alive
            registry.write_text(json.dumps(config, indent=2))
    except (FileNotFoundError, ValueError):
        pass
    finally:
        lock.rmdir()


# ------------------------------------------------------------------ the command line (any python3)

def _print_saved_poses(cwd, tab=None):
    """--poses: print the configurations the user saved in the live viewer tab for `cwd` (and `tab`) as JSON, a list
    of {"name", "values", "note", "time"}; the exit status. Asked from the project's python, which has ocp_viewer
    (this one may not)."""
    if not _listening(LIVE_PORT):
        print(f"ocpview: --poses: no live viewer on port {LIVE_PORT}", file=sys.stderr)
        return 1
    project, scene = _live_tab(cwd, tab)
    ask = ("import json, sys\n"
           "try:\n"
           "    from ocp_viewer import saved_poses\n"
           "except ImportError:\n"
           "    sys.exit('ocpview: --poses: this venv\\'s ocp_viewer has no saved configurations; update the viewer "
           "(cad_viewer/install-cad-venv)')\n"
           "project, scene, port = json.loads(sys.argv[1])\n"
           "try:\n"
           "    print(json.dumps(saved_poses(project=project, scene=scene, port=port), indent=1))\n"
           "except RuntimeError as e:\n"
           "    sys.exit(f'ocpview: --poses: {e}')\n")
    return subprocess.run([_find_python(cwd), "-c", ask, json.dumps([project, scene, LIVE_PORT])]).returncode


def _find_python(cwd):
    if os.environ.get("OCPVIEW_PYTHON"):
        return os.environ["OCPVIEW_PYTHON"]
    for d in [cwd, *cwd.parents]:
        for venv in (".venv", "venv"):
            p = d / venv / "bin" / "python"
            if p.exists():
                return str(p)
    if (SHARED_VENV / "bin" / "python").exists():
        return str(SHARED_VENV / "bin" / "python")
    sys.exit(f"ocpview: no .venv in {cwd} or its parents, and no shared CAD venv at {SHARED_VENV} "
             "(set OCPVIEW_PYTHON to the project's python)")


def _send(req, timeout):
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.settimeout(timeout)
    s.connect(str(SOCK))
    with s:
        s.sendall(json.dumps(req).encode() + b"\n")
        data = b""
        while chunk := s.recv(65536):
            data += chunk
    return json.loads(data)


def _request(req, python, timeout=900):
    """Send a request to the service, starting it (in `python`'s venv) when none is running."""
    req = dict(req, python=python, script=_script_stamp())
    for _ in range(2):
        try:
            resp = _send(req, timeout)
        except (FileNotFoundError, ConnectionRefusedError):
            resp = None
        if resp is not None and not resp.get("restart"):
            return resp
        if resp is not None:                         # a service from another venv: it has stopped
            for _ in range(100):
                if not SOCK.exists():
                    break
                time.sleep(0.1)
        STATE.mkdir(parents=True, exist_ok=True)
        with open(LOG, "a") as log:
            p = subprocess.Popen([python, str(Path(__file__).resolve()), "--serve"], stdout=log,
                                 stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True)
        t = time.monotonic()
        while not SOCK.exists():
            if p.poll() is not None or time.monotonic() - t > 90:
                tail = LOG.read_text()[-2000:] if LOG.exists() else ""
                raise RuntimeError(f"ocpview: the service did not start; {LOG}:\n{tail}")
            time.sleep(0.1)
    raise RuntimeError("ocpview: could not reach the service")


def main():
    if sys.argv[1:] == ["--serve"]:
        return serve()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                                 usage=argparse.SUPPRESS)
    ap.add_argument("inputs", nargs="*")
    ap.add_argument("-o", "--out")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--stop", action="store_true")
    ap.add_argument("--stop-live", action="store_true")
    ap.add_argument("--view", default="iso-right")
    ap.add_argument("--focus")
    ap.add_argument("--width", type=float)
    ap.add_argument("--center")
    ap.add_argument("--cut")
    ap.add_argument("--only")
    ap.add_argument("--hide")
    ap.add_argument("--dim", action="append")
    ap.add_argument("--label", action="append")
    ap.add_argument("--holes", action="append")
    ap.add_argument("--caption")
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--tab")
    ap.add_argument("--new-version", metavar="NAME")
    ap.add_argument("--open", action="store_true")
    ap.add_argument("--transparent", metavar="PAT")
    ap.add_argument("--pose")
    ap.add_argument("--poses", action="store_true")
    ap.add_argument("--watch", action="store_true")
    # A bare --new-version or --transparent takes no value, so a module or file after it stays one: the value
    # comes only after a `=`, and the bare flag is read as an empty value, which means "unnamed" or "all parts".
    bare = {"--new-version", "--transparent"}
    a = ap.parse_args([arg + "=" if arg in bare else arg for arg in sys.argv[1:]])
    if a.new_version == "":
        a.new_version = True
    pats = lambda s: [p.strip() for p in s.split(",") if p.strip()] if s else None
    transparent = True if a.transparent == "" else pats(a.transparent)
    if a.stop:
        try:
            print(_send({"cmd": "stop"}, 10)["text"])
        except (FileNotFoundError, ConnectionRefusedError):
            print("not running")
        return
    cwd = Path.cwd()
    if a.stop_live:
        return print(_stop_live_viewer())
    if a.poses:
        sys.exit(_print_saved_poses(cwd, a.tab))
    try:
        pose = _pose_arg(a.pose) if a.pose is not None else None
    except ValueError as e:
        ap.error(str(e))
    if not a.inputs:
        ap.error("give a MODULE[:FUNC] or a file (STEP, STL, 3MF, GLB)")
    if a.open:
        lines, ok = _open_live(cwd, a.inputs)
        print("\n".join(lines))
        sys.exit(0 if ok else 1)
    if a.tab and not a.live:
        ap.error("--tab names a live viewer tab: give --live too")
    if a.watch and not a.live:
        ap.error("--watch follows the user's live viewer tab: give --live too")
    if a.watch and a.new_version is not None:
        ap.error("--watch shows the scene again in place: leave out --new-version")
    if a.new_version is not None and not a.live:
        ap.error("--new-version keeps a version in a live viewer tab: give --live too")
    if not (a.out or a.list or a.live):
        ap.error("-o OUT.png is required (or --list / --live)")
    if a.cut and not (len(a.cut.split("=")) == 2 and a.cut.split("=")[0].strip().lower() in ("x", "y", "z")):
        ap.error("--cut takes x=, y= or z= and a position in mm, e.g. --cut x=0")
    if a.view not in VIEWS and len(a.view.split(",")) != 3:
        ap.error(f"--view: one of {', '.join(VIEWS)} or dx,dy,dz")
    viewer = _live_viewer(cwd, a.tab)
    if viewer["note"]:
        print(viewer["note"])
    if a.live and not viewer["port"]:
        sys.exit("ocpview: --live: the live viewer is not running")
    req = dict(cmd="render", cwd=str(cwd), inputs=a.inputs, out=str(Path(a.out).resolve()) if a.out else None,
               list=a.list, view=a.view, focus=pats(a.focus), width=a.width, center=a.center, cut=a.cut,
               only=pats(a.only), hide=pats(a.hide), dim=a.dim, label=a.label, holes=a.holes,
               caption=a.caption, live=viewer["port"] if a.live else None, scene=viewer["scene"],
               project=viewer["project"], new_version=a.new_version, transparent=transparent, pose=pose)
    try:
        resp = _request(req, _find_python(cwd))
    except RuntimeError as e:
        sys.exit(str(e))
    print(resp["text"])
    if not resp.get("ok"):
        sys.exit(1)
    if a.live:
        # A new version is one more scene in the tab, which a link cannot rebuild: that tab's link stays plain.
        given = {name: getattr(a, name) for name in RECIPE_OPTIONS}
        print(_tab_link_line(viewer, recipe=None if a.new_version else _recipe(cwd, a.inputs, given)))
    if a.watch:
        try:
            _watch(req, _find_python(cwd))
        except KeyboardInterrupt:
            pass


def _watch(req, python, every_s=0.5):
    """--watch: until interrupted, explain the live tab's pose whenever the user leaves it in another one, and show
    the scene again when a .py file of the folder changes (the service's explain request)."""
    print("watching the tab: move a joint in the Joints panel, or save a .py file (Ctrl+C ends)", flush=True)
    since, said = "start", None
    while True:
        time.sleep(every_s)
        resp = _request(dict(req, cmd="explain", since=since, out=None), python)
        if resp.get("ok") and resp.get("rebuilt"):
            # At the pose the user left the tab in: a show without one puts the joints back to --pose or as built.
            since = resp["time"]                 # that pose is shown and explained; a later one is explained next
            resp = _request(dict(req, out=None, pose=resp.get("values") or req.get("pose")), python)
        elif resp.get("ok"):
            since = resp["time"]
        text = resp.get("text") or ""
        if text and (resp.get("ok") or text != said):  # an error that stays is said once
            print(text, flush=True)
        said = text


if __name__ == "__main__":
    main()
