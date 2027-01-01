"""Adds the scene styles of Reel 29 to edit.json (run after make_reel_parts.py and the TTS). python FB-Misteri-Sejarah/Reel-29/gaya.py

Times come from the spoken words: w(image, word) is the moment that word is heard, counted from the start of that picture.
"""
import json
import re
from pathlib import Path

F = Path(__file__).with_name("edit.json")
cfg = json.loads(F.read_text(encoding="utf-8"))
P = lambda n: f"scene{n:02d}.png"


def w(n, word):
    sc = cfg["scenes"][n - 1]
    ws = json.loads((F.parent / "audio" / f"part{sc['part']:02d}.json").read_text(encoding="utf-8"))
    k0 = sc.get("word", 0)
    t0 = ws[k0][1] - .06 if k0 else 0
    return round(next(a for t, a, _ in ws[k0:] if re.sub(r"\W", "", t.lower()) == word) - t0, 2)


cfg["board"] = {"image": "papan.png", "crop": [.07, .25, .93, .62], "bright": 1.05, "items": {
    "api": {"image": P(1), "cy": .38, "zoom": 1.5, "x": 640, "y": 830, "rot": -4, "cap": "api 1905"},
    "bandar": {"image": P(12), "cy": .48, "x": 2060, "y": 850, "rot": 4, "cap": "bandar 1958"},
    "dulu": {"image": P(17), "x": 900, "y": 1900, "rot": -3, "cap": "dulu"},
    "kini": {"image": P(18), "x": 1800, "y": 1920, "rot": 3, "cap": "sekarang?"},
    "kajian": {"empty": "KAJIAN?", "x": 1350, "y": 2970, "rot": -2},
    "tiada": {"note": "BELUM JUMPA", "size": 120, "x": 1390, "y": 2900, "rot": -11}}}
fx = lambda move, air: {"fx3d": {"move": move, "air": air}}
st = lambda **k: {"style": k}
FULL = [40, 50, 1040, 1870]
S = {
    1: fx("push", "dust"),
    2: fx("push", "dust"),
    3: st(style="filem", zoom=1.1),
    4: st(style="filem", zoom=1.1),
    5: st(style="kertas"),
    6: st(style="kertas"),
    7: st(style="komik", panels=[{"image": P(7), "box": FULL, "zoom_from": 0}]),
    8: st(style="komik", panels=[{"image": P(8), "box": FULL, "zoom_from": 0, "until": w(8, "nampak") + .2},
                                 {"image": P(8), "box": [40, 50, 1040, 1080], "at": w(8, "nampak"), "cy": .3, "zoom": 1.0},
                                 {"image": P(8), "box": [40, 1110, 1040, 1870], "at": w(8, "nampak"), "cx": .93, "cy": .6, "zoom": 2.3}],
          bubbles=[{"text": "Api!", "box": [690, 110, 980, 320], "tail": [650, 690], "at": w(8, "nampak"), "size": 84}]),
    9: fx("push", "fog"),
    10: fx("right", "dust"),
    11: fx("push", "dust"),
    12: fx("push", "fog"),
    13: st(style="komik", panels=[{"image": P(13), "box": FULL, "zoom_from": 0}],
           bubbles=[{"text": "Wak! Wak!", "box": [560, 560, 980, 780], "tail": [560, 900], "at": w(13, "mencari")}]),
    14: st(style="komik", panels=[{"image": P(14), "box": FULL, "zoom_from": 0, "until": w(14, "memegang") + .2},
                                  {"image": P(14), "box": [40, 50, 1040, 1080], "at": w(14, "memegang"), "cy": .34, "zoom": 1.0},
                                  {"image": P(14), "box": [40, 1110, 1040, 1870], "at": w(14, "memegang"), "cx": .5, "cy": .78, "zoom": 1.25}]),
    15: st(style="suluh", zoom=1.25, radius=430,
           path=[[0, 900, 1050], [w(15, "anak"), 513, 1540], [w(15, "malamnya") - .2, 513, 1540], [w(15, "badan"), 580, 440], [9, 580, 470]]),
    16: st(style="suluh", radius=560, path=[[0, 820, 700], [.6, 505, 1120], [4, 520, 1140]]),
    17: st(style="papan", show=["api", "bandar", "dulu"], new={"kini": w(17, "beranak")}, strings=[["api", "dulu", -1], ["dulu", "kini", w(17, "beranak") + .3]],
           cam=[[0, 950, 2060, 1250], [w(17, "itu"), 980, 2060, 1250], [w(17, "beranak") + .5, 1350, 1930, 1950]]),
    18: st(style="papan", show=["api", "bandar", "dulu", "kini"], new={"kajian": w(18, "kajian"), "tiada": w(18, "belum")},
           strings=[["api", "dulu", -1], ["dulu", "kini", -1], ["dulu", "kajian", .5], ["kini", "kajian", .7]],
           cam=[[0, 1350, 3010, 1700], [.8, 1350, 3090, 1450], [4, 1350, 3110, 1350]]),
    19: fx("push", "fog"),
    20: st(style="suluh", radius=640, path=[[0, 330, 1150], [w(20, "berani"), 640, 930], [9, 660, 950]]),
}
for n, extra in S.items():
    sc = cfg["scenes"][n - 1]
    assert sc["image"] == P(n)
    for k in ("style", "fx3d"):
        sc.pop(k, None)
    sc.update(json.loads(json.dumps(extra)))
F.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
