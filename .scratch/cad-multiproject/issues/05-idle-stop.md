# 05: ocpview's idle stop never fires

**What to build:** the headless screenshot service stops after its idle time with no requests. On 2026-12-10 a
service started at 01:29 was still running at 10:46 though its last picture was at 01:30 (home `SESSION.md`).
Reproduce first with a short `OCPVIEW_IDLE_S` (diagnosing-bugs skill); suspects are requests that do not count as
pictures (`--list`, ping) and suspend.

**Blocked by:** None (can start immediately). It edits ocpview like 02 and 04: run it before or after them, not in
parallel.

**Status:** resolved

- [x] A reproduction shows the bug (or shows it was only suspend, which is then documented as expected).
- [x] With a short idle time the service stops on its own and the next call starts it again.
- [x] The home `SESSION.md` entry is removed once fixed.

## Comments

2026-12-10, root cause: suspend. The service waited in `accept()` with `settimeout(IDLE_S)`; a socket timeout runs
on CLOCK_MONOTONIC, which stands still while the laptop sleeps (here CLOCK_BOOTTIME was 80589 s ahead of it). The
journal shows a suspend from 01:35:03 to 10:27:46, so by 10:46 the service had been idle only about 25 min of awake
time. Requests that make no picture were not the cause: with `OCPVIEW_IDLE_S=6` and only `--list` requests, the
unfixed service stopped on its own and the next call started it again.

Fix (home repo 0f90073): `accept()` wakes every minute and stops the service when the wall-clock time since the end
of the last request reaches `OCPVIEW_IDLE_S`, so time asleep counts. Checked with a harness whose service clock
jumps 10 h after one request while CLOCK_MONOTONIC does not move: the unfixed service was still up 90 s later, the
fixed one stopped after 62 s. A real suspend was not tried.
