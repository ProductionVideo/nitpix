#!/usr/bin/env python3
"""The project the README screenshots are taken from: generated media, a generated stage and a saved
Mapping setup, nothing from a real show.

    .venv/bin/python tools/make_showcase.py <folder>        # writes <folder>/showcase.nitpix (about 1-2 minutes)

Review shows each file's full path, so for screenshots use a folder whose path says nothing private.

Then, with throwaway preferences and state (see README, Release checks):
    NITPIX_SCREENSHOT=<folder>/shot.png NITPIX_SCREENSHOT_SHOWCASE=1 nitpix.app/Contents/MacOS/nitpix <folder>/showcase.nitpix

The clip is an ffmpeg-drawn sunset over water (1920 x 1080, 25 fps). The review media is nitpix's own
demo delivery (nitpix/demo.py: clips with deliberate problems). The stage, in metres with Y up and the
audience at +Z: a curved LED wall of three panels sharing one image across them, two portrait side
screens with their own UVs, a riser, a floor and a cyc (no UVs: the projector lights them). The saved
setup maps the clip onto every screen, has one projector aimed at the cyc, and moves the right side
screen 0.6 m outward (a placement) so the Position fields show something.
"""
import json
import math
import os
import shutil
import subprocess
import sys
import time

if len(sys.argv) == 2:                          # never the user's own recent-projects list
    os.environ.setdefault("NITPIX_STATE_DIR", os.path.join(os.path.abspath(sys.argv[1]), ".generator-state"))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from nitpix import demo, mapsave, models, service  # noqa: E402
from nitpix.probe import find_tool  # noqa: E402
from nitpix.projector import Projector  # noqa: E402

SUN = "exp(-(pow(X-W*0.62,2)+pow(Y-H*0.52,2))/(2*pow(W*0.045,2)))"
GLOW = "exp(-(pow(X-W*0.62,2)+pow(Y-H*0.55,2))/(2*pow(W*0.16,2)))"
GLINT = "exp(-pow(X-W*0.62,2)/(2*pow(W*0.03+0.04*(Y-H*0.62),2)))*(0.55+0.45*sin(Y*0.35+T*5+sin(X*0.02)))"
SKY, D, S = "lt(Y,H*0.62)", "(Y-H*0.62)/(H*0.38)", "Y/(H*0.62)"
GEQ = (f"geq=r='clip(if({SKY}, 25+215*pow({S},1.7)+120*{GLOW}+255*{SUN}, 18+50*(1-{D})+200*{GLINT}),0,255)':"
       f"g='clip(if({SKY}, 22+100*pow({S},2.4)+80*{GLOW}+235*{SUN}, 30+45*(1-{D})+150*{GLINT}),0,255)':"
       f"b='clip(if({SKY}, 95+40*(1-{S})+20*{GLOW}+180*{SUN}, 60+45*(1-{D})+60*{GLINT}),0,255)'")


def clip(path, seconds=8):
    subprocess.run([find_tool("ffmpeg"), "-v", "error", "-y", "-f", "lavfi", "-i", f"color=black:s=1920x1080:r=25:d={seconds},format=rgb24",
                    "-vf", GEQ + ",format=yuv420p", "-c:v", "libx264", "-preset", "medium", "-crf", "18", path], check=True)


def stage(path):
    out, n = ["# Generated showcase stage: metres, Y up, audience at +Z"], [0]

    def quad_strip(name, pts, uvs):
        """pts/uvs: two rows (bottom, top) of equal length."""
        out.append(f"o {name}")
        base = n[0] + 1
        for row in range(2):
            for p, t in zip(pts[row], uvs[row]):
                out.append("v {:.4f} {:.4f} {:.4f}".format(*p))
                out.append(f"vt {t[0]:.5f} {t[1]:.5f}")
        m = len(pts[0])
        for i in range(m - 1):
            a, b = base + i, base + i + 1
            c, d = base + m + i + 1, base + m + i
            out.append(f"f {a}/{a} {b}/{b} {c}/{c} {d}/{d}")
        n[0] += 2 * m

    def box(name, c, h):
        out.append(f"o {name}")
        base = n[0] + 1
        for dx in (-1, 1):
            for dy in (-1, 1):
                for dz in (-1, 1):
                    out.append(f"v {c[0] + dx * h[0]:.4f} {c[1] + dy * h[1]:.4f} {c[2] + dz * h[2]:.4f}")
        n[0] += 8
        for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
            out.append("f " + " ".join(str(base + i) for i in f))

    r, y0, y1, span = 7.0, 1.0, 4.6, math.radians(64)     # the curved wall: one image across three panels
    for p, name in enumerate(("LED_Left", "LED_Centre", "LED_Right")):
        bottom, top, ub, ut = [], [], [], []
        for j in range(13):
            u = (p * 12 + j) / 36
            a = (u - 0.5) * span
            x, z = r * math.sin(a), r * (1 - math.cos(a)) - 1.0
            bottom.append((x, y0, z)), top.append((x, y1, z))
            ub.append((u, 0.0)), ut.append((u, 1.0))
        quad_strip(name, (bottom, top), (ub, ut))
    for side, sx in (("Side_L", -1), ("Side_R", 1)):          # portrait screens, each the whole image
        x0, x1, z0, z1 = sx * 5.6, sx * 6.6, 0.6, 2.0
        pts = ([(x0, 0.8, z0), (x1, 0.8, z1)], [(x0, 4.0, z0), (x1, 4.0, z1)])
        uvs = ([(0.0, 0.0), (1.0, 0.0)], [(0.0, 1.0), (1.0, 1.0)])
        if sx < 0:                                            # the left one runs the other way: same facing, same image
            pts = tuple(list(reversed(r)) for r in pts)
        quad_strip(side, pts, uvs)
    box("Riser", (0.0, 0.25, 3.0), (2.5, 0.25, 1.2))
    out += ["o Floor", f"v -9 0 -4", f"v 9 0 -4", f"v 9 0 9", f"v -9 0 9"]
    n[0] += 4
    out.append(f"f {n[0] - 3} {n[0]} {n[0] - 1} {n[0] - 2}")
    out += ["o Cyc", f"v -9 0 -4", f"v 9 0 -4", f"v 9 7 -4", f"v -9 7 -4"]
    n[0] += 4
    out.append(f"f {n[0] - 3} {n[0] - 2} {n[0] - 1} {n[0]}")
    with open(path, "w") as f:
        f.write("\n".join(out) + "\n")


def main(out):
    out = os.path.abspath(out)
    folder = os.path.join(out, "showcase.nitpix")
    src = os.path.join(out, "showcase media")
    for p in (folder, src):
        shutil.rmtree(p, ignore_errors=True)
    os.makedirs(src)
    model = os.path.join(src, "showcase-stage.obj")
    stage(model)
    sunset = os.path.join(src, "sunset_1080p25.mp4")
    clip(sunset)
    delivery = os.path.join(out, "showcase delivery")
    if not os.path.isdir(delivery):
        demo.generate(delivery, log=lambda *_: None)
    s = service.Session()
    s.open(folder, "nitpix showcase")
    p = s.project
    p.update_settings({"client": "", "reviewer": "", "preset_id": "lhs_hd_prores_25"})   # the spec the demo delivery is made for
    s.jobs.scan_roots([sunset, delivery])
    while s.jobs.active:
        time.sleep(0.2)
    aid = p.q1("SELECT id FROM assets WHERE name='sunset_1080p25.mp4'")["id"]
    res = models.manage(model, str(p.folder))
    rid = res.pop("id")
    res.pop("created")
    screens = ["LED_Left", "LED_Centre", "LED_Right", "Side_L", "Side_R"]
    proj = Projector().placed((0.0, 6.5, 12.0), (0.0, 3.4, -4.0)).with_(throw=1.1)
    doc = {"version": mapsave.VERSION, "resources": {rid: res}, "sources": [{"id": "m1", "resource": rid, "origin": model}],
           "next_id": 2, "assignments": {f"m1:{k}": 0 for k in screens}, "placements": {"m1:Side_R": [0.6, 0.0, 0.0]},
           "clip": aid, "tab": "surfaces",
           "camera": {"yaw": 16.0, "pitch": 9.0, "dist": 17.5, "target": [0.0, 2.4, 0.5], "view": "perspective"},
           "projectors": [mapsave.projector_to(proj)]}
    mapsave.validate(json.loads(json.dumps(doc)))
    p.set_meta(mapsave.KEY, doc)
    p.x("UPDATE assets SET last_frame=60 WHERE id=?", (aid,))
    s.close()
    print(folder)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
