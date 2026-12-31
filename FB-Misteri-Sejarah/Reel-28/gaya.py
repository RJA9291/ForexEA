"""Adds the scene styles of Reel 28 to edit.json (run after make_reel_parts.py). python FB-Misteri-Sejarah/Reel-28/gaya.py"""
import json
from pathlib import Path

F = Path(__file__).with_name("edit.json")
cfg = json.loads(F.read_text(encoding="utf-8"))
P = lambda n: f"scene{n:02d}.png"
cfg["board"] = {"image": P(18), "crop": [.07, .25, .93, .62], "bright": 1.05, "items": {
    "tapak": {"image": P(2), "cy": .42, "x": 520, "y": 800, "rot": 4, "cap": "45 cm!"},
    "makhluk": {"image": P(4), "cy": .45, "zoom": 1.05, "x": 1370, "y": 640, "rot": -3, "cap": "3 makhluk?"},
    "bulu": {"image": P(5), "cy": .45, "x": 2190, "y": 850, "rot": 5, "cap": "bulu siapa?"},
    "dahan": {"image": P(9), "cy": .4, "x": 500, "y": 1950, "rot": -5, "cap": "dahan patah"},
    "pokok": {"image": P(10), "cy": .62, "x": 2200, "y": 2010, "rot": 4, "cap": "setinggi mana?"},
    "siasat": {"image": P(11), "cy": .55, "x": 520, "y": 3150, "rot": 3, "cap": "siasatan rasmi"},
    "mata": {"image": P(15), "cy": .5, "zoom": 1.05, "x": 1370, "y": 3420, "rot": -4, "cap": "betul ke?"},
    "laman": {"image": P(16), "cy": .45, "x": 2190, "y": 3200, "rot": 5, "cap": "laman web"},
    "tutup": {"note": "DITUTUP", "size": 130, "x": 2170, "y": 3130, "rot": -12},
    "bukti": {"empty": "BUKTI?", "x": 1350, "y": 2060, "rot": -2}}}
A = [["tapak", "makhluk", -1], ["makhluk", "bulu", -1]]
B = A + [["tapak", "dahan", -1], ["bulu", "pokok", -1]]
C = B + [["dahan", "siasat", -1]]
D = C + [["siasat", "mata", -1], ["mata", "laman", -1]]
fx = lambda move, air: {"fx3d": {"move": move, "air": air}}
st = lambda **k: {"style": k}
S = {
    1: (0, fx("push", "fog")),
    2: (.50, st(style="suluh", path=[[0, 150, 1650], [.45, 420, 1200], [1.1, 520, 700], [4, 540, 900]], radius=520, at=1.3)),
    3: (0, st(style="komik", panels=[{"image": P(3), "box": [40, 50, 1040, 1870], "zoom_from": 0}])),
    4: (.40, st(style="komik", panels=[{"image": P(3), "box": [40, 50, 1040, 900], "cy": .66},
                                       {"image": P(4), "box": [40, 930, 1040, 1870], "at": .45, "cy": .45, "zoom": 1.05}],
                bubbles=[{"text": "Apa tu?!", "box": [80, 90, 440, 270], "tail": [400, 400], "at": .1}])),
    5: (0, st(style="suluh", path=[[0, 150, 500], [.9, 640, 900], [3, 600, 1050]], radius=430)),
    6: (.5, st(style="suluh", path=[[0, 1000, 1500], [.8, 300, 1230], [2.4, 720, 1130]], radius=430)),
    7: (0, st(style="kertas")),
    8: (.22, st(style="kertas")),
    9: (0, st(style="papan", show=["tapak", "makhluk", "bulu"], new={"dahan": 1.1}, strings=A + [["tapak", "dahan", 1.5]],
              cam=[[0, 1350, 1000, 2650], [1.3, 640, 2090, 1250], [4, 620, 2090, 1150]])),
    10: (.68, st(style="papan", show=["tapak", "makhluk", "bulu", "dahan"], new={"pokok": .05}, strings=A + [B[2], ["bulu", "pokok", .5]],
                 cam=[[0, 2050, 1800, 1300], [2, 2100, 1820, 1200]])),
    11: (0, st(style="papan", show=["tapak", "makhluk", "bulu", "dahan", "pokok"], new={"siasat": .1}, strings=B + [["dahan", "siasat", .6]],
               cam=[[0, 680, 2850, 1400], [3.5, 620, 2980, 1200]])),
    12: (.53, fx("push", "dust")),
    13: (0, st(style="kamera", clock=11, glitch=[0, 2.1])),
    14: (.515, st(style="kamera", clock=74, glitch=[0, 2.75], figure={"x0": 60, "x1": 1050, "y": 800, "h": 620, "t0": .4, "t1": 2.8, "depth": .30})),
    15: (0, st(style="papan", show=["tapak", "makhluk", "bulu", "dahan", "pokok", "siasat"], new={"mata": .35}, strings=C + [["siasat", "mata", .9]],
               cam=[[0, 900, 3150, 2000], [1.2, 1360, 3260, 1150], [4, 1370, 3280, 1000]])),
    16: (.6, st(style="papan", show=["tapak", "makhluk", "bulu", "dahan", "pokok", "siasat", "mata"], new={"laman": .05, "tutup": .95},
                strings=C + [["siasat", "mata", -1], ["mata", "laman", .4]], cam=[[0, 2050, 3370, 1300], [2.5, 2080, 3370, 1150]])),
    17: (0, fx("right", "fog")),
    18: (.555, st(style="papan", show=["tapak", "makhluk", "bulu", "dahan", "pokok", "siasat", "mata", "laman", "tutup"], new={"bukti": .55},
                  strings=D + [[k, "bukti", 1.0 + .12 * i] for i, k in enumerate(["makhluk", "dahan", "pokok", "siasat", "mata", "laman"])],
                  cam=[[0, 1350, 2190, 1250], [.9, 1350, 2190, 1250], [2.4, 1350, 2400, 2700]])),
    19: (0, fx("push", "fog")),
    20: (.33, st(style="suluh", path=[[0, 540, 1500], [.7, 540, 900]], radius=620, at=2.9, zoom=2.0, cx=.516, cy=.40, blink={"at": [1.25, 1.55, 4.6], "x": 540, "y": 960, "rx": 190, "ry": 90})),
}
for n, (off, extra) in S.items():
    sc = cfg["scenes"][n - 1]
    assert sc["image"] == P(n)
    for k in ("style", "fx3d"):
        sc.pop(k, None)
    sc["offset_frac"] = off
    extra = json.loads(json.dumps(extra))
    if "style" in extra and sc.get("info"):
        sc["info"]["at"] = extra["style"].pop("at", 0)
    sc.update(extra)
F.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
