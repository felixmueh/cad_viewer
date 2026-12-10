# 05: ocpview's idle stop never fires

**What to build:** the headless screenshot service stops after its idle time with no requests. On 2026-12-10 a
service started at 01:29 was still running at 10:46 though its last picture was at 01:30 (home `SESSION.md`).
Reproduce first with a short `OCPVIEW_IDLE_S` (diagnosing-bugs skill); suspects are requests that do not count as
pictures (`--list`, ping) and suspend.

**Blocked by:** None (can start immediately). It edits ocpview like 02 and 04: run it before or after them, not in
parallel.

**Status:** ready-for-agent

- [ ] A reproduction shows the bug (or shows it was only suspend, which is then documented as expected).
- [ ] With a short idle time the service stops on its own and the next call starts it again.
- [ ] The home `SESSION.md` entry is removed once fixed.
