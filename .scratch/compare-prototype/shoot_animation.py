"""PROTOTYPE, throwaway: headless screenshots of animate.html into build/shots/anim-*.png.

  python .scratch/compare-prototype/shoot_animation.py [name-prefix]

Software WebGL (swiftshader), one Chromium per shot; three.js comes from the CDN, so it needs the network.
`t=` freezes the timeline at that phase (0 = B, 1 = A); `anim=0` is the static look.
"""
import subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
SHOTS = {
    # name: query
    "diff-t0": "mode=diff&t=0",
    "diff-t05": "mode=diff&t=0.5",
    "diff-t1": "mode=diff&t=1",
    "diff-static": "mode=diff&anim=0",
    "moved-diff-t0": "mode=diff&t=0&focus=moved&view=below&changes=0",
    "moved-diff-t05-x10": "mode=diff&t=0.5&focus=moved&view=below&changes=0&x=1",
    "moved-diff-t1-x10": "mode=diff&t=1&focus=moved&view=below&changes=0&x=1",
    "moved-diff-static": "mode=diff&anim=0&focus=moved&view=below&changes=0",
    "moved-split-t05-x10": "mode=diff&t=0.5&focus=moved&view=below&changes=0&x=1&split=1",
    "moved-staged-t075": "mode=diff&t=0.75&focus=moved&view=below&variant=staged",
    "moved-onion-t1-x10": "mode=diff&t=1&focus=moved&view=below&changes=0&x=1&variant=onion",
    "moved-overlay-t05-x10": "mode=overlay&t=0.5&focus=moved&view=below&x=1",
    "moved-blink-t05": "mode=blink&t=0.5&focus=moved&view=below",
    "generic-diff-t05": "data=generic&mode=diff&t=0.5",
    "generic-onion-t1": "data=generic&mode=diff&t=1&variant=onion",
    "generic-split-t05": "data=generic&mode=diff&t=0.5&split=1",
    "generic-overlay-t05": "data=generic&mode=overlay&t=0.5",
    "generic-blink-t05": "data=generic&mode=blink&t=0.5",
    "look-solid-orange": "mode=diff&t=0.5&focus=moved&view=below&x=1&move=solid&mcol=orange",
    "look-solid-blue": "mode=diff&t=0.5&focus=moved&view=below&x=1&move=solid&mcol=blue",
    "look-solid-violet": "mode=diff&t=0.5&focus=moved&view=below&x=1&move=solid&mcol=violet",
    "look-tint-orange": "mode=diff&t=0.5&focus=moved&view=below&x=1&move=tint&mcol=orange",
    "look-tint-blue": "mode=diff&t=0.5&focus=moved&view=below&x=1&move=tint&mcol=blue",
    "look-tint-violet": "mode=diff&t=0.5&focus=moved&view=below&x=1&move=tint&mcol=violet",
    "look-edges-orange": "mode=diff&t=0.5&focus=moved&view=below&x=1&move=edges&mcol=orange",
    "look-edges-blue": "mode=diff&t=0.5&focus=moved&view=below&x=1&move=edges&mcol=blue",
    "look-edges-violet": "mode=diff&t=0.5&focus=moved&view=below&x=1&move=edges&mcol=violet",
}

out = HERE / "build" / "shots"
out.mkdir(parents=True, exist_ok=True)
only = sys.argv[1] if len(sys.argv) > 1 else ""
for name, query in SHOTS.items():
    if not name.startswith(only):
        continue
    png = out / f"anim-{name}.png"
    t = time.monotonic()
    subprocess.run(["/usr/bin/chromium-browser", "--headless=new", "--use-angle=swiftshader",
                    "--enable-unsafe-swiftshader", "--hide-scrollbars", "--window-size=1400,900",
                    "--virtual-time-budget=30000", f"--screenshot={png}",
                    f"file://{HERE / 'animate.html'}?{query}"], check=True, capture_output=True, timeout=180)
    print(f"{time.monotonic() - t:5.1f} s  {png}")
