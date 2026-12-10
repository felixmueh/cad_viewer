# 04: Per-project live viewers, started on demand

**What to build:** the first ocpview call in a project (picture, `--list` or `--live`) starts that project's live
viewer if it is not running: detached from the agent's session, on the project's fixed port, titled with the project
name, from the shared venv, with no idle stop. It prints the viewer's URL once, when it starts it. Ports come from a
small registry: caro_tisch keeps 3940, 3941 stays the headless screenshot viewer, new projects get 3942 and up. A
project is the Git top-level folder of the working directory; a worktree is its own project (title like
`caro_tisch:x`). `--live` shows in the current project's viewer; a new option stops it. A viewer already listening on
the project's port (Felix's hand-started one) counts as running.

**Blocked by:** 02, 03

**Status:** ready-for-agent

- [ ] Shots in two projects start two live viewers on their registry ports, each printing its URL once.
- [ ] `--live` in each project shows only in that project's viewer; the other's scene and camera are untouched.
- [ ] The viewers survive the agent session that started them; the stop option ends one.
- [ ] The existing caro_tisch viewer on 3940 is adopted, not restarted.
- [ ] The cad skill tells agents about the live viewers in one or two short lines.
