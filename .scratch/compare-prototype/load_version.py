"""Build one version of a build123d model and write its parts as BREP files (run by render_variants.py).

  python load_version.py SRC_DIR MODULE FUNCTION OUT_DIR

Runs in a separate process per version: two versions of a project have modules of the same names, and Python can
import a module only once. SRC_DIR is a checked-out copy of the project's model folder at that version (the caller
extracts it with `git archive`, so the project's working tree is never touched). FUNCTION returns
[(label, shape, Color)], the CAD skill's assembly_parts() convention. Repeated labels get a _2, _3 suffix, so the
two versions can be paired by name. Writes OUT_DIR/<n>.brep and OUT_DIR/parts.json ([label, file, rgba]).
"""
import contextlib, importlib, io, json, os, sys
from build123d import export_brep
from pathlib import Path

src, module, function, out = sys.argv[1:5]
out = Path(out)
out.mkdir(parents=True, exist_ok=True)
os.chdir(src)
sys.path.insert(0, src)
# The model scripts print their checks and warnings; keep them out of the prototype's output.
with contextlib.redirect_stdout(io.StringIO()):
    items = getattr(importlib.import_module(module), function)()

seen, manifest = {}, []
for i, (label, shape, colour) in enumerate(items):
    n = seen.get(label, 0) + 1
    seen[label] = n
    name = label if n == 1 else f"{label}_{n}"
    rgba = list(tuple(colour)) if colour is not None else None
    export_brep(shape, str(out / f"{i}.brep"))
    manifest.append([name, f"{i}.brep", rgba])
(out / "parts.json").write_text(json.dumps(manifest, indent=1))
print(f"{len(manifest)} parts -> {out}")
