# Prototype: comparing two versions of a model in the viewer

**Question:** what should comparing two versions of a CAD model look like in the live viewer? The planned compare
keys work on a pair, A (the tab on screen) and B (the tab viewed before it): `q` swaps A and B keeping the camera
(blink), `o` overlays them, `O` puts them side by side, `d` shows a boolean diff. This prototype only answers how the
composed scenes should look; a separate prototype tries the keys. Throwaway code: no tests, reuses ocpview's
internals.

## Run

```sh
.venv/bin/python -m ocp_viewer --port 3951 --title "compare prototype" &    # once, from cad_viewer/
.venv/bin/python .scratch/compare-prototype/render_variants.py            # fills the tabs, screenshots to build/shots/
```

Open http://127.0.0.1:3951/viewer and flip through the tabs. `--only "6"` redraws only tabs starting with 6,
`--no-shots` skips the screenshots. Never point `--port` at Felix's live viewer (3940).

## Test data

- Without `build/sources.json`: `generic_models.py`, a bracket in two versions (hole moved 2 mm, wall 0.5 mm thicker,
  rib added, fillet r 3 -> 6) and a three-part assembly where the block only moved 12 mm.
- With `build/sources.json` (gitignored, so a private project's paths and names stay out of this public repo): two
  commits of a real build123d project. Each is extracted with `git archive` to a temporary folder (deleted
  afterwards), built in a process of its own by `load_version.py` to `build/cache/<commit>/` (BREP per part, once
  per commit), and the two are paired by part label:

  ```json
  {"repo": "/path/to/project", "dir": "cad", "module": "assembly_module", "function": "assembly_parts",
   "rev_a": "<old commit>", "rev_b": "<new commit>", "label_a": "old", "label_b": "new",
   "part": "<label of the part for the single-part tabs>", "skip": ["<labels to leave out>"]}
  ```

## Variants (one tab each)

| tab | what |
| --- | --- |
| `1 A`, `1 B` | the two versions plain, same camera: flip between them (blink) |
| `2 overlay: B ghost` | A solid in its colours, B a cyan ghost (35 %) |
| `2b overlay: B edges` | A at 50 % in its colours, B as blue edges only |
| `3 overlay: A blue, B orange` | both tinted and 50 % transparent |
| `3b overlay: edges A blue, B orange` | both as coloured edges only over a faint grey face |
| `4 side by side` | B moved along +x by A's width plus a gap, a label over each |
| `5 diff` | A−B red (removed), B−A green (added), A∩B grey 18 % |
| `5b diff: common as edges` | the same, A∩B as edges only |
| `6 asm A`, `6 asm B` | the assemblies plain, to flip |
| `6 asm diff per part` | per part paired by name: unchanged faint grey; only moved: ghost at the old place, solid at the new, an arrow and a label; changed: red/green/grey diff; only in A or B: all red or green |
| `7 heatmap` | B's surface coloured by signed distance to A (blue inside A = removed, red outside = added, grey < 0.05 mm), colour bar beside the part |

Findings are in the report that came with this prototype; the code comments say what show() could not do.

## Animated compare (`animate.html`)

**Question:** what should an "animate" toggle look like across the compare modes, for an assembly whose parts moved
and changed? Here B is the old version (t = 0) and A the new one (t = 1), as in the shipped compare (note:
`render_variants.py` names them the other way round).

```sh
.venv/bin/python .scratch/compare-prototype/build_animation.py              # from cad_viewer/; --data generic forces the fallback
xdg-open .scratch/compare-prototype/animate.html                             # or ?data=generic for the generic models
python3 .scratch/compare-prototype/shoot_animation.py                       # headless screenshots -> build/shots/anim-*.png
```

`build_animation.py` pairs parts by name and classes them identical / moved / moved+changed / changed / added /
removed. A move is a rigid transform, rotation included, looked for as the change of the part's Location, then a
centre-of-mass shift, then a principal-axes fit (smallest turn wins for symmetric parts); it counts when it maps B's
vertices onto A's. Changed parts get booleans (removed = B − A', added = A' − B, common = B ∩ A', A brought into B's
frame), so a moved+changed part's pieces travel together. Everything is meshed into `build/anim/data.js` (data
only, gitignored), which the page loads with a script tag, so it opens from `file://`; three.js comes from the CDN.
With `build/sources.json` it uses the real project's cached versions (like `render_variants.py`); without it, the
generic assembly, with the block also turned 15° so the rotation path shows.

The page: `q` blink (own colours; without animation `q` flips B/A), `o` overlay (A at 50 %, B's edges in blue travel
with moved parts), `d` diff (common grey 18 %, removed red fades out, added green fades in, moved parts one orange
copy sliding/turning from B's pose to A's with a faint ghost at B's pose, one small label per moved part with the
true delta, equal labels close together merged). `m` animation on/off (off = the static look), space play/pause,
slider scrubs, `x` exaggerates tiny moves ×10 in the animation only (capped at 5 % of the model, 30°), `s` shows the
static look alongside, `g` hides shape changes so only moves stand out, `c` tint in blink, `f`/`a` frame moved/all.
The bottom bar (←/→, `?variant=`) switches the choreography: `together`, `staged` (move, then shape change),
`onion` (a trail of faint copies). URL parameters for screenshots are listed at the top of `animate.html`.

`k` switches how a moved part shows in diff (`?move=`): `solid` (opaque body), `tint` (its body translucent in the
move colour, edges in the move colour; the default), `edges` (grey body like common, edges in the move colour); `n`
switches the move colour (`?mcol=` orange, blue, violet). With `tint` and `edges` the ghost at B's pose is edges only.

**Felix's verdict (2026-12-17):** looks good. A move is shown apart from the red/green diff, not by morphing
colours (a moved part may also have changed). He likes the labels and the switch that hides shape changes (`g`).
The final version has an animation toggle only: no speed control, no scrubbing. Open: how the move colour sits
with red and green (`k`, `n`).
