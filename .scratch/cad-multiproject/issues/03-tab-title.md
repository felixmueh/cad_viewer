# 03: Project name in the viewer's tab title

**What to build:** the standalone viewer server takes an option that sets the page title, so Felix can tell two
project viewers apart by their browser tabs. A small fork patch on its own feature branch in the fork that owns the
page template, merged into `combined` and installed into the shared venv with ticket 01's command.

**Blocked by:** 01

**Status:** ready-for-agent

- [ ] A viewer started with a name shows that name in its tab title; without the option the title is unchanged.
- [ ] The change lives on its own branch and is merged into `combined`; the branch list in AGENTS.md names it.
- [ ] The shared venv has the rebuilt viewer.
