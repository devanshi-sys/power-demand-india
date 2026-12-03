"""Build the 3D view (world/power-3d.html) and add a plain-language "How to read this scene" panel.

Steps: world/power_rows.csv + world/power.spec.json -> data-world-3d build_world.py -> inject the help panel
       -> copy to betadoc/power-3d.html (the public copy; deploy the betadoc to publish it).
The data-world-3d skill (not in git) is expected at data-world-3d/data-world-3d.
Run:  .venv/Scripts/python scripts/build_world_page.py
"""
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "data-world-3d" / "data-world-3d" / "scripts" / "build_world.py"
OUT = ROOT / "world" / "power-3d.html"
PUBLIC = ROOT / "betadoc" / "power-3d.html"
MARK = "<!-- how-to-read panel -->"

PANEL = MARK + """
<style>
  #howto { position: fixed; right: 16px; top: 96px; z-index: 30; max-width: 340px; padding: 16px 18px;
           background: rgba(255,255,255,.94); color: #1f2933; border-radius: 14px; font: 14px/1.5 system-ui, sans-serif;
           box-shadow: 0 6px 24px rgba(0,0,0,.15); }
  #howto h2 { margin: 0 0 8px; font-size: 16px; }
  #howto ul { margin: 0; padding-left: 18px; }
  #howto li { margin: 4px 0; }
  #howto button.x { position: absolute; top: 8px; right: 10px; border: 0; background: none; font-size: 20px;
                    cursor: pointer; color: #52606d; }
  #howtoOpen { position: fixed; right: 16px; top: 96px; z-index: 30; display: none; border: 0; border-radius: 999px;
               padding: 8px 14px; background: rgba(255,255,255,.94); font: 600 13px system-ui, sans-serif;
               box-shadow: 0 4px 16px rgba(0,0,0,.15); cursor: pointer; color: #1f2933; }
  .sw { display: inline-block; width: 10px; height: 10px; border-radius: 2px; vertical-align: middle; }
  @media (max-width: 700px) { #howto { left: 16px; right: 16px; top: auto; bottom: 16px; max-width: none;
                                       max-height: 45vh; overflow: auto; } #howtoOpen { top: auto; bottom: 16px; }
                              #hSub { display: none; } }
</style>
<div id="howto" role="dialog" aria-label="How to read this scene">
  <button class="x" aria-label="Close" onclick="howto.style.display='none';howtoOpen.style.display='block'">×</button>
  <h2>How to read this scene</h2>
  <ul>
    <li><b>Wind turbines</b> = the 8 states that need the most power. Taller = needs more power at its busiest moment.</li>
    <li><b>Trucks on the road</b> = the 5 regions of India. Bigger = needs more power.</li>
    <li><b>Transformer boxes</b> = 4 time periods, from 2013-16 to 2024-27.</li>
    <li><b>Workers</b> = the outlook for summer 2027. Their colour shows the group (see the box at the bottom left).</li>
    <li><b>Colour of turbines and trucks</b>: <span class="sw" style="background:#2a78d6"></span> blue = almost no
        power cuts, <span class="sw" style="background:#bdbcb6"></span> grey = India's average (1.2%),
        <span class="sw" style="background:#d03b3b"></span> red = more power cuts.</li>
    <li><b>Click</b> anything to read its numbers. <b>Drag</b> to turn the view, <b>scroll</b> to zoom (on a phone: swipe and pinch).</li>
  </ul>
</div>
<button id="howtoOpen" onclick="howtoOpen.style.display='none';howto.style.display='block'">How to read this</button>
"""


def main() -> int:
    if not SKILL.exists():
        print(f"missing {SKILL.relative_to(ROOT)}: put the data-world-3d skill there first")
        return 1
    r = subprocess.run([sys.executable, str(SKILL), "--data", str(ROOT / "world" / "power_rows.csv"),
                        "--spec", str(ROOT / "world" / "power.spec.json"), "--out", str(OUT)], cwd=ROOT)
    if r.returncode:
        return r.returncode
    html = OUT.read_text(encoding="utf-8")
    if MARK not in html:
        if html.count("</body>") != 1:
            print("expected exactly one </body> in the built page")
            return 1
        html = html.replace("</body>", PANEL + "</body>")
        OUT.write_text(html, encoding="utf-8")
    shutil.copyfile(OUT, PUBLIC)
    print(f"added the how-to-read panel; copied to {PUBLIC.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
