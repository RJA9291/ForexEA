"""Adds the scene styles of Reel 31 to edit.json (run after make_reel_parts.py and the TTS). python FB-Misteri-Sejarah/Reel-31/gaya.py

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
    "ribut": {"image": P(2), "cy": .38, "x": 1350, "y": 760, "rot": -3, "cap": "bunyi apa?"},
    "petir": {"image": P(9), "cy": .42, "x": 860, "y": 1650, "rot": 4, "cap": "petir?"},
    "mercun": {"image": P(10), "cy": .48, "x": 1840, "y": 1640, "rot": -4, "cap": "mercun?"},
    "lain": {"note": "BUNYI LAIN", "size": 150, "x": 1350, "y": 2760, "rot": -6},
    "muda": {"image": P(17), "cy": .36, "x": 860, "y": 1650, "rot": 3, "cap": "mitos?"},
    "lama": {"image": P(18), "cy": .44, "x": 1840, "y": 1640, "rot": -4, "cap": "amaran?"}}}
fx = lambda move, air: {"fx3d": {"move": move, "air": air}}
st = lambda **k: {"style": k}
FULL = [40, 50, 1040, 1870]
WIDE = [1350, 1700, 1980]
S = {
    1: fx("push", "none"),
    2: fx("push", "fog"),
    3: fx("right", "none"),
    4: fx("push", "none"),
    5: fx("push", "fog"),
    6: fx("right", "dust"),
    7: st(style="komik", panels=[{"image": P(7), "box": FULL, "zoom_from": 0}]),
    8: st(style="komik", panels=[{"image": P(8), "box": FULL, "zoom_from": 0, "until": w(8, "dinaiki") + .2},
                                 {"image": P(8), "box": [40, 50, 1040, 850], "at": w(8, "dinaiki"), "cy": .3, "zoom": 1.0},
                                 {"image": P(8), "box": [40, 880, 1040, 1870], "at": w(8, "dinaiki"), "cy": .72, "zoom": 1.0}]),
    9: st(style="papan", show=["ribut"], new={"petir": .1}, strings=[["ribut", "petir", .4]], cam=[[0, *WIDE], [3, 1350, 1700, 1960]]),
    10: st(style="papan", show=["ribut", "petir"], new={"mercun": .1, "lain": w(10, "bunyinya")},
           strings=[["ribut", "petir", -1], ["ribut", "mercun", .4]], cam=[[0, *WIDE], [4, 1350, 1700, 1960]]),
    11: st(style="filem"),
    12: fx("push", "fog"),
    13: st(style="kertas"),
    14: st(style="kertas"),
    15: st(style="suluh", radius=560, path=[[0, 200, 420], [w(15, "maksudnya"), 560, 780], [9, 620, 820]]),
    16: fx("push", "fog"),
    17: st(style="papan", show=["ribut"], new={"muda": .1}, strings=[["ribut", "muda", .4]],
           cam=[[0, 1120, 1450, 1800], [3, 1090, 1480, 1700]]),
    18: st(style="papan", show=["ribut", "muda"], new={"lama": .1}, strings=[["ribut", "muda", -1], ["ribut", "lama", .4]],
           cam=[[0, 1580, 1450, 1800], [3, 1610, 1480, 1700]]),
    19: fx("push", "fog"),
    20: fx("push", "none"),
}
for n, extra in S.items():
    sc = cfg["scenes"][n - 1]
    assert sc["image"] == P(n)
    for k in ("style", "fx3d"):
        sc.pop(k, None)
    sc.update(json.loads(json.dumps(extra)))
F.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
