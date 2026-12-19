"""Log aktiviti agent: setiap skrip agent memanggil catat() selepas siap kerja.

Log disimpan dalam data/log_agent.jsonl (gitignored), kemudian Pusat Kawalan
(data/pusat-kawalan.html) dijana semula supaya dashboard sentiasa terkini.
"""

import json
from datetime import datetime
from pathlib import Path

AKAR = Path(__file__).parent
FAIL_LOG = AKAR / "data" / "log_agent.jsonl"


def catat_mentah(agent, tindakan, butiran="", fail=None, masa=None):
    FAIL_LOG.parent.mkdir(parents=True, exist_ok=True)
    rekod = {"masa": masa or datetime.now().isoformat(timespec="seconds"), "agent": agent,
             "tindakan": tindakan, "butiran": butiran, "fail": str(fail) if fail else ""}
    with open(FAIL_LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(rekod, ensure_ascii=False) + "\n")


def catat(agent, tindakan, butiran="", fail=None, masa=None):
    try:
        import pusat_kawalan
        pusat_kawalan.isi_log_awal()
    except Exception:
        pass
    catat_mentah(agent, tindakan, butiran, fail, masa)
    try:
        import pusat_kawalan
        pusat_kawalan.bina()
    except Exception as e:  # dashboard gagal tidak boleh menggagalkan kerja agent
        print(f"(Pusat Kawalan tidak dikemas kini: {e})")


def baca():
    if not FAIL_LOG.exists():
        return []
    return [json.loads(x) for x in FAIL_LOG.read_text(encoding="utf-8").splitlines() if x.strip()]
