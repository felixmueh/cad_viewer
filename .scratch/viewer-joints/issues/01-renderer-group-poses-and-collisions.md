# Renderer: group poses and the collision check

Status: resolved
Type: task
Repo: three-cad-viewer, worktree `three-cad-viewer/.worktrees/joints` (branch `joints`)

The "Renderer" section of `../spec.md`: a persistent rigid transform per tree group, set and cleared through the
`Viewer` API (reuse `GroupMove` and the transform code of `src/scene/moves.ts`), and a collision check that tints
colliding leaf parts and returns the pairs, with the "now but not as built, only parts that moved relative to
each other" rule.

Done when: the API is typed and documented in the style of `moves.ts`; vitest covers the transform composition,
the interplay with the moves loop, explode and a new model, and the collision rule (a seated pair ignored, a
moving pair found, parts on one joint ignored); a timing on a ~10⁵-triangle model is reported; the bundle
builds (`dist/three-cad-viewer.esm.js`).

## Comments

Done on three-cad-viewer branch `joints` (worktree `three-cad-viewer/.worktrees/joints`), commit 6a78797. New
files `src/scene/poses.ts`, `src/scene/collisions.ts`, tests `tests/integration/group-poses.test.js` (16 tests);
the full suite passes (72 files, 1918 tests). Bundle: `yarn build` in the worktree writes
`dist/three-cad-viewer.esm.js` (and `.css`, gitignored).

**API** (all on `Viewer`, types exported from `src/index.ts`):

- `setGroupPoses(poses: GroupMove[] | null): void`. Each `GroupMove` maps a group's as-built place to its drawn
  place, in model coordinates: turned by `angle` degrees about `axis` through `center`, then shifted by `offset`
  (`labelNote` unused). Moves with the same `path` compose in list order (first applied first); a posed group
  inside a posed group gets its parent's pose after its own. So a part on the chain root … j is
  `[M_j, …, M_root]` for its path, or one move per tree group. Groups not named go back to as built; null or `[]`
  means everything as built; paths not in the model are skipped. Each call sets the transforms and draws one
  frame (well under 1 ms for the transforms), so it can run on every slider input.
- `getGroupPoses(): GroupMove[] | null`: as last set, also while held back.
- `groupPosesPausedBy(): "explode" | "animation" | "moves" | null` and
  `setGroupPosesPauseListener(cb: ((reason | null) => void) | null)`.
- `checkCollisions(options?: { ignore?: string[]; tint?: boolean }): [string, string][]`: leaf-path pairs
  (each sorted) whose faces cross now but not as built, among parts whose moves from as built differ (parts on
  one joint, or both unposed, are never paired). `ignore` takes leaf or group paths (pose-dependent parts).
  Tints the colliding parts red (0xe00000) unless `tint: false`, and untints parts from the last check that no
  longer collide. With no poses drawn (none set, or held back) it returns `[]`.
- `clearCollisionTint(): void`.

**Interplay (decided: hold back, not end).** Explode, the model's own animation once played or scrubbed, and a
move loop (`startMoves`) move the same groups from their as-built places, so the poses step aside: the groups
go back to as built before that starts, and return to the poses when it ends (explode off, animation Stop,
`stopMoves`). Poses set meanwhile are stored and drawn then. The listener hears the reason, then null. A check
before each frame catches ways out that don't say so. A new model (`clear()`) drops the poses, the collision
index and the tint without telling the host; the host sets the pose again on the new model.

**What sees the drawn place:** hover and click picking (the pick buffer is marked stale), the selection box,
group-attached labels, the measure tools, Copy for agent. A pose is *not* a displacement: `pointsOnModel()`
stays true and Copy for agent gives the click point in drawn coordinates; the page adds `| pose: …`. A face's
signature in that line still comes from its as-built mesh data. Clipping stencils hang under their solids, so
section caps should follow a posed part. I did not check that on screen.

**Collision timing** (generated model: 40 UV spheres of 2 500 triangles = 100 000, top row sliding on one joint
into near misses and then into 39 crossing pairs; three runs on this laptop, happy-dom): first check 32–44 ms
(builds the BVHs and as-built answers it needs); then median 2.6–3.3 ms and max 14–17 ms over 31 poses. The
test prints the line `[collisions] …`.

**How it works:** world boxes first. Then, per pair, a triangle-vs-triangle `bvhcast` through one three-mesh-bvh
`MeshBVH` per geometry, built `indirect` so the render geometry's index, which picking maps to faces, is
untouched. A pair's as-built answer is computed on first need (`W0 = D⁻¹·W`) and kept for the model. Parts are
walked all against all (TODO in the code for thousand-part assemblies). `addPart`/`removePart`/`updatePart`
drop the index.

**Known gaps (documented in code):** a pair touching as built is never reported, however it moves later; a part
wholly inside another without crossing faces is not found; the tint is not handled in Studio mode (TODO).

**For ticket 03:** after each pose change call `setGroupPoses` with all posed parts (one call, the whole list;
it replaces the last one). Then, with the collisions toggle on, call `checkCollisions({ ignore: pose_dependent })`
(throttled). On toggle off call `clearCollisionTint()`. Re-send poses after each new model; they don't survive
`clear()`. Grey the sliders, or say "paused", from the pause listener while explode, an animation or the
compare moves loop runs. Copy the new `dist/three-cad-viewer.esm.js` (and `.css`) into ocp_viewer's `static/`.


**Follow-up: contact is not collision, and the look** (three-cad-viewer `joints`, commit 9e9fa6e; ocp_viewer
`joints` bd77a67 makes the demo's neck flush on the beam).

- **Rule:** every part is tested *shrunk* by a contact tolerance: the copies of a vertex at one place (ocp gives
  each face its own) move inward together by the offset of the corner their faces make, along the mean m of
  their distinct normals by tol / minᵢ(m·nᵢ), exact for a face, an edge and a box corner, so the mesh stays
  closed. Touching parts then lie 2·tol apart; only overlaps deeper than 2·tol cross. Chosen over a depth per
  triangle pair because that depth is bounded by the triangles' size (a deep overlap of a fine mesh reads
  shallow). Side effect: a pair that only *touches* as built is now tested, so a shaft pushed sideways into the
  wall of its same-radius bore is reported; only pairs that overlap as built (press fits) stay silent.
- **Tolerance:** `max(0.05, 5e-4 · model diagonal)` model units (0.05 mm up to a 100 mm model, 0.2 mm at 400
  mm), so 2·tol covers ocp's chord sag at the default deviation (~diagonal / 1700); override with
  `checkCollisions({ tolerance })`. Documented gaps added: an inward-pointing (flipped) face grows; features
  thinner than 2·tol turn inside out; a wedge sharper than ~25° moves its edge in by at most 5·tol.
- **Look:** thick red lines (4 px, 0xe00000) where the shrunk faces cross, from the triangle tests, drawn with
  the annotations' `edgeHighlight` (faint copy through the model, full copy where visible, pulled toward the
  camera by max(annotation bias, 3·tol)); the parts get only a 20 % tint toward red. `tint: false` draws
  neither; `clearCollisionTint()` takes both off. API otherwise unchanged. Screenshot:
  `../collision-lines-demo.png` (pitch 50, yaw −20: the lamp's outline in the plate; yaw alone, 10–90°, with the
  neck flush on the beam: no pairs).
- **Tests:** 6 new vitest cases on fixtures tilted off the axes and flush to a float rounding (as real models
  are; axis-aligned coplanar faces hide the bug): flush faces sliding (turned 0.001–90° and slid off the edge),
  a seated washer turning with a shaft through it, a shaft turning in a same-radius bore (half a facet: chord
  sag 0.024), a true penetration found while a 0.026 dip is not, the shaft pushed into its bore wall, the
  tolerance option. All but the last fail with the tolerance at 0 (the old rule). Full suite 72 files, 1924
  passed, 1 skipped; `yarn build` fine; ocp_viewer `tests/test_joints_panel.py` 17 passed with the new bundle.
- **Timing** (same 10⁵-triangle, 40-sphere sweep, three runs): first check 66–70 ms (now also builds the shrunk
  copies); pairs only (`tint: false`) median 1.7–1.9 ms, max ~17 ms; with the marks (every crossing visited,
  capped at 4000 segments a pair, lines rebuilt) median 3.7–4.4 ms, max ~36 ms at 39 deep pairs.
