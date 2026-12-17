# 03: Animate moves toggle

**What to build:** `m` (and a toolbar switch) animates moved parts from B's place to A's and back until turned
off; tiny moves are exaggerated in the animation, labelled `(shown ×10)`.

**Blocked by:** 01, 02

**Status:** open

Spec: `../spec.md` (Animate moves). Prototype: `../../compare-prototype/animate.html` (`pose`, `loopPhase`, `smooth`,
the ×10 rule where `parts` are built). Page: ocp_viewer `static/js/compare-bar.js`.

- [ ] `m` turns the loop on and off; the state is the server's, so every page and a reload agree.
- [ ] Moved and moved-and-changed parts glide with their pieces and labels; red, green and grey stay put.
- [ ] Tiny moves exaggerated per the spec, only while animating; at rest everything is at its true place.
- [ ] Greyed with its reason outside diff mode and when there are no moved parts; leaving diff stops it.
- [ ] No speed control, no slider.

## Comments
