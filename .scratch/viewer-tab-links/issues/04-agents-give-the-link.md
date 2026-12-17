# 04: ocpview prints the tab's link; the cad skill says to give it

**What to build:** every `ocpview --live`, `--tab` and `--open` call prints the `/go` link of the tab it showed into,
and the `cad` skill tells agents to give Felix that link.

**Blocked by:** 03 (the link must work once agents print it: ocpview is live as soon as it changes)

**Status:** resolved

Spec: `../spec.md` (Agents give the link). Code: home repo `.agentic/skills/cad/scripts/ocpview.py` (`LIVE_PORT`, the
`viewer` dict with `url` and `note`), `.agentic/skills/cad/SKILL.md` (Felix's live view).

- [ ] The link is printed on every call, for the tab that call used (project and tab name, or the file's path),
      URL-encoded.
- [ ] SKILL.md tells agents to pass the link on whenever they tell Felix what they showed.

## Comments

2026-12-17: resolved in the home repo, `ccca10d` (landed after the viewer side was installed). `ocpview` prints `tab link: …` after every `--live`, `--tab`, `--open` call and `shot(live=True)`.
