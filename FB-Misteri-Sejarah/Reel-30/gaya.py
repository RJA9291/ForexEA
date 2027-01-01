"""Adds the scene styles of Reel 30 to edit.json (run after make_reel_parts.py and the TTS). python FB-Misteri-Sejarah/Reel-30/gaya.py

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
    "serpihan": {"image": P(5), "cy": .55, "x": 1350, "y": 760, "rot": -3, "cap": "apa ini?"},
    "terbang": {"image": P(9), "cy": .52, "x": 860, "y": 1650, "rot": 4, "cap": "kapal terbang?"},
    "bot": {"image": P(10), "cy": .5, "x": 1840, "y": 1640, "rot": -4, "cap": "bot karam?"},
    "pasti": {"note": "BELUM PASTI", "size": 150, "x": 1350, "y": 2760, "rot": -6},
    "kecil": {"image": P(16), "cy": .46, "x": 860, "y": 1650, "rot": 3, "cap": "pesawat kecil"},
    "laut": {"image": P(18), "cy": .45, "x": 1840, "y": 1640, "rot": -4, "cap": "dari mana?"},
    "jumpa": {"note": "BELUM JUMPA", "size": 150, "x": 1350, "y": 2760, "rot": -6}}}
fx = lambda move, air: {"fx3d": {"move": move, "air": air}}
st = lambda **k: {"style": k}
FULL = [40, 50, 1040, 1870]
WIDE = [1350, 1700, 1980]
S = {
    1: fx("push", "dust"),
    2: fx("push", "dust"),
    3: fx("right", "dust"),
    4: fx("push", "dust"),
    5: st(style="suluh", radius=430, path=[[0, 260, 420], [w(5, "merah"), 540, 740], [w(5, "merah") + .25, 540, 740], [w(5, "biru"), 540, 1200], [9, 560, 1220]]),
    6: st(style="suluh", radius=560, path=[[0, 700, 380], [w(6, "teritip"), 400, 1050], [9, 430, 1090]]),
    7: st(style="kamera", laut=True, name="KAMERA PENYELAM", clock=0),
    8: st(style="kamera", laut=True, name="KAMERA PENYELAM", clock=754, glitch=[0]),
    9: st(style="papan", show=["serpihan"], new={"terbang": w(9, "kapal")}, strings=[["serpihan", "terbang", w(9, "kapal") + .3]],
          cam=[[0, 1350, 1000, 1250], [w(9, "kapal") - .5, 1350, 1000, 1290], [w(9, "kapal") + .2, *WIDE]]),
    10: st(style="papan", show=["serpihan", "terbang"], new={"bot": w(10, "bot"), "pasti": w(10, "belum")},
           strings=[["serpihan", "terbang", -1], ["serpihan", "bot", w(10, "bot") + .3]], cam=[[0, *WIDE], [4, 1350, 1700, 1960]]),
    11: st(style="kertas"),
    12: st(style="kertas"),
    13: st(style="komik", panels=[{"image": P(13), "box": FULL, "zoom_from": 0, "until": w(13, "terlalu") + .2},
                                  {"image": P(13), "box": [40, 50, 1040, 850], "at": w(13, "terlalu"), "cy": .14, "zoom": 1.0},
                                  {"image": P(13), "box": [40, 880, 1040, 1870], "at": w(13, "terlalu"), "cy": .6, "zoom": 1.0}]),
    14: st(style="komik", panels=[{"image": P(14), "box": FULL, "zoom_from": 0}]),
    15: fx("push", "dust"),
    16: fx("right", "dust"),
    17: fx("push", "dust"),
    18: st(style="papan", show=["serpihan", "kecil", "laut"], new={"jumpa": w(18, "belum")},
           strings=[["serpihan", "kecil", -1], ["serpihan", "laut", -1]], cam=[[0, *WIDE], [5, 1350, 1700, 1950]]),
    19: fx("push", "fog"),
    20: fx("push", "dust"),
}
for n, extra in S.items():
    sc = cfg["scenes"][n - 1]
    assert sc["image"] == P(n)
    for k in ("style", "fx3d"):
        sc.pop(k, None)
    sc.update(json.loads(json.dumps(extra)))
F.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
