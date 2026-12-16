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
