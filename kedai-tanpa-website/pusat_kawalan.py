"""Pusat Kawalan: dashboard bos untuk melihat kerja setiap agent Laman Kedai.

Jana data/pusat-kawalan.html daripada log aktiviti (data/log_agent.jsonl), fail output
setiap agent, dan progres penjejak pelanggan (dibaca dari browser, localStorage
"lk-pengurus"). Dijana semula secara automatik setiap kali agent mencatat kerja.

    python pusat_kawalan.py
"""

import csv
import html
import json
from datetime import datetime
from pathlib import Path

AKAR = Path(__file__).parent
DATA = AKAR / "data"

AGENT = {
    "Pencari": ("🔎", "#2563eb", "Cari kedai berulasan baik yang tiada website (Google Places API)", "cari_kedai.py"),
    "Pembina": ("🛠️", "#d97706", "Bina mockup website dan demo app pesanan untuk setiap kedai", "bina_mockup.py · bina_demo.py"),
    "Jualan": ("💬", "#16a34a", "Sedia draf WhatsApp dan papan jualan. Bos yang tekan hantar", "draf_mesej.py · papan.py"),
    "Pengurus": ("📋", "#7c3aed", "Jejak peringkat jualan, susulan, permintaan pemilik dan tugasan", "pengurus.py"),
}


def isi_log_awal():
    """Log kosong: rekod kerja lepas berdasarkan masa fail output, supaya sejarah tidak hilang."""
    from log_agent import FAIL_LOG, catat_mentah
    if FAIL_LOG.exists():
        return
    def masa(p):
        return datetime.fromtimestamp(p.stat().st_mtime).isoformat(timespec="seconds")
    rekod = []
    for c in sorted(c for c in DATA.glob("[0-9]*.csv")):
        with open(c, encoding="utf-8-sig") as f:
            n = sum(1 for _ in csv.DictReader(f))
        rekod.append((masa(c), "Pencari", "Cari kedai makan di Bangi", f"{n} kedai layak disimpan", c))
    mock = sorted((DATA / "mockup").glob("*.html"), key=lambda p: p.stat().st_mtime)
    if mock:
        rekod.append((masa(mock[-1]), "Pembina", f"Bina {len(mock)} mockup website", "Reka bentuk baharu, gambar hero unik setiap kedai", DATA / "mockup"))
    for d in sorted((DATA / "outreach").glob("*.md")):
        rekod.append((masa(d), "Jualan", f"Sedia draf WhatsApp ({d.name})", "Menunggu bos semak & tekan hantar", d))
    for nama, agent, t in [("papan.html", "Jualan", "Kemas kini papan jualan"), ("pengurus.html", "Pengurus", "Sedia penjejak pelanggan")]:
        if (DATA / nama).exists():
            rekod.append((masa(DATA / nama), agent, t, "", DATA / nama))
    for d in sorted((DATA / "demo").glob("*.html")):
        rekod.append((masa(d), "Pembina", f"Bina demo app ({d.stem})", "Pelanggan, pelayan, dapur, pemilik", d))
    for m, agent, t, b, f in sorted(rekod, key=lambda x: x[0]):
        catat_mentah(agent, t, (b + " (direkod dari masa fail)").strip(), f, m)


def statistik():
    csvs = sorted(c for c in DATA.glob("[0-9]*.csv"))
    kedai = []
    if csvs:
        with open(csvs[-1], encoding="utf-8-sig") as f:
            kedai = list(csv.DictReader(f))
    mobile = sum(1 for r in kedai if r.get("telefon", "").startswith("01"))
    return {
        "Pencari": [("Kedai dijumpai", len(kedai)), ("Fail carian", len(csvs)),
                    ("Purata rating", f"{sum(float(r['rating']) for r in kedai) / len(kedai):.1f}" if kedai else "-")],
        "Pembina": [("Mockup website", len(list((DATA / "mockup").glob("*.html")))),
                    ("Demo app", len(list((DATA / "demo").glob("*.html")))), ("Gambar skrin", len(list((DATA / "mockup").glob("*-depan.png"))))],
        "Jualan": [("Draf siap", len(kedai)), ("Boleh WhatsApp", mobile), ("Talian tetap", len(kedai) - mobile)],
        "Pengurus": [("Dalam saluran", len(kedai)), ("", ""), ("", "")],
    }, kedai


def pautan(f):
    if not f:
        return ""
    try:
        rel = Path(f).resolve().relative_to(DATA.resolve()).as_posix()
    except ValueError:
        return ""
    return rel if Path(f).is_file() else ""


def bina():
    from log_agent import baca
    log = baca()
    stat, kedai = statistik()
    e = html.escape
    kad = []
    for nama, (ikon, warna, peranan, skrip) in AGENT.items():
        akhir = next((x for x in reversed(log) if x["agent"] == nama), None)
        bil = sum(1 for x in log if x["agent"] == nama)
        stats = "".join(f'<div><b>{e(str(v))}</b><span>{e(k)}</span></div>' for k, v in stat[nama] if k)
        kad.append(f"""<div class="agent" style="--w:{warna}" data-agent="{nama}" data-akhir="{e(akhir['masa'] if akhir else '')}">
  <div class="atas"><span class="ikon">{ikon}</span><div><h3>Agent {nama} <span class="status"></span></h3><p>{e(peranan)}</p></div></div>
  <div class="stats" id="st-{nama}">{stats}</div>
  <div class="akhir"><span class="muted">Kerja terakhir</span><br>{e(akhir['tindakan']) if akhir else 'Belum ada'}<br>
  <span class="muted masa" data-masa="{e(akhir['masa'] if akhir else '')}"></span> · <span class="muted">{bil} kerja direkod · {e(skrip)}</span></div></div>""")

    suapan = []
    for x in reversed(log[-200:]):
        ikon, warna, *_ = AGENT.get(x["agent"], ("🤖", "#64748b", "", ""))
        p = pautan(x.get("fail"))
        suapan.append(f"""<li style="--w:{warna}" data-agent="{e(x['agent'])}"><span class="titik">{ikon}</span>
  <div><b>{e(x['agent'])}</b> · {e(x['tindakan'])}{f' <a href="{e(p)}" target="_blank">buka</a>' if p else ''}
  <div class="muted">{e(x['butiran'])}</div></div><span class="muted masa" data-masa="{e(x['masa'])}"></span></li>""")

    benih = [{"place_id": r["place_id"], "nama": r["nama"], "telefon": r["telefon"]} for r in kedai]
    halaman = (HTML.replace("__KAD__", "".join(kad)).replace("__SUAPAN__", "".join(suapan) or "<li>Belum ada aktiviti.</li>")
               .replace("__BENIH__", json.dumps(benih, ensure_ascii=False))
               .replace("__DIJANA__", datetime.now().isoformat(timespec="seconds")))
    keluar = DATA / "pusat-kawalan.html"
    keluar.parent.mkdir(parents=True, exist_ok=True)
    keluar.write_text(halaman, encoding="utf-8")
    return keluar


HTML = r"""<!DOCTYPE html>
<html lang="ms"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex"><title>Pusat Kawalan · Laman Kedai</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:system-ui,"Segoe UI",sans-serif;background:#0b1220;color:#e5e7eb;min-height:100vh}
a{color:#5eead4}.muted{color:#94a3b8;font-size:13px}
header{padding:18px 24px;display:flex;flex-wrap:wrap;gap:12px;align-items:center;justify-content:space-between;border-bottom:1px solid #1e293b}
header h1{font-size:21px;display:flex;gap:10px;align-items:center}
.hidup{display:inline-flex;align-items:center;gap:6px;font-size:13px;color:#94a3b8}
.hidup i{width:9px;height:9px;border-radius:50%;background:#22c55e;box-shadow:0 0 0 0 #22c55e;animation:nadi 2s infinite}
@keyframes nadi{0%{box-shadow:0 0 0 0 rgba(34,197,94,.6)}100%{box-shadow:0 0 0 10px rgba(34,197,94,0)}}
.wrap{max-width:1250px;margin:0 auto;padding:20px;display:grid;gap:18px}
.bos{background:linear-gradient(135deg,#134e4a,#1e293b);border:1px solid #115e59;border-radius:16px;padding:16px 18px}
.bos h2{font-size:16px;margin-bottom:10px}.bos ul{list-style:none;display:grid;gap:8px}
.bos li{display:flex;gap:10px;align-items:center;background:rgba(255,255,255,.05);padding:10px 12px;border-radius:10px;font-size:14.5px}
.bos li a{margin-left:auto;white-space:nowrap;background:#14b8a6;color:#042f2e;padding:6px 12px;border-radius:8px;text-decoration:none;font-weight:700;font-size:13px}
.agents{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:14px}
.agent{background:#111a2e;border:1px solid #1e293b;border-top:3px solid var(--w);border-radius:14px;padding:14px;display:grid;gap:12px}
.atas{display:flex;gap:10px;align-items:flex-start}.atas>div{flex:1;min-width:0}.atas h3{font-size:16px}.atas p{font-size:12.5px;color:#94a3b8;margin-top:2px}
.ikon{font-size:22px;background:#1e293b;border-radius:10px;width:42px;height:42px;display:grid;place-items:center;flex:none}
.status{margin-left:6px;vertical-align:2px;font-size:11px;font-weight:700;padding:3px 8px;border-radius:999px;white-space:nowrap}
.status.aktif{background:#14532d;color:#86efac}.status.rehat{background:#1e293b;color:#94a3b8}
.stats{display:grid;grid-template-columns:repeat(3,1fr);gap:6px}
.stats div{background:#0b1220;border-radius:8px;padding:8px;text-align:center}.stats b{display:block;font-size:19px;color:var(--w)}
.stats span{font-size:11px;color:#94a3b8}.akhir{font-size:14px;line-height:1.5}
.dua{display:grid;grid-template-columns:1.4fr 1fr;gap:18px}
.panel{background:#111a2e;border:1px solid #1e293b;border-radius:14px;padding:16px}.panel h2{font-size:16px;margin-bottom:12px;display:flex;justify-content:space-between;align-items:center}
.tapis{display:flex;gap:6px;flex-wrap:wrap}.tapis button{font:inherit;font-size:12px;background:#1e293b;color:#cbd5e1;border:0;border-radius:999px;padding:4px 10px;cursor:pointer}
.tapis button.on{background:#14b8a6;color:#042f2e;font-weight:700}
.suapan{list-style:none;display:grid;gap:2px;max-height:560px;overflow:auto}
.suapan li{display:flex;gap:10px;padding:9px 6px;border-bottom:1px solid #1e293b;font-size:14px;align-items:flex-start}
.suapan li>div{flex:1}.suapan .masa{white-space:nowrap}
.titik{width:30px;height:30px;border-radius:8px;display:grid;place-items:center;background:color-mix(in srgb,var(--w) 25%,transparent);flex:none}
.corong div{display:grid;grid-template-columns:130px 1fr 34px;gap:8px;align-items:center;font-size:13.5px;margin:6px 0}
.corong i{display:block;height:12px;border-radius:6px;background:#14b8a6;min-width:2px}
.nota{font-size:13px;color:#94a3b8;line-height:1.6}
@media(max-width:900px){.dua{grid-template-columns:1fr}}
</style></head><body>
<header><h1>🏪 Pusat Kawalan Laman Kedai</h1>
<div class="hidup"><i></i> Dijana <span class="masa" data-masa="__DIJANA__"></span> · muat semula setiap 30 saat</div></header>
<div class="wrap">
<section class="bos"><h2>👔 Menunggu keputusan bos</h2><ul id="bos"></ul></section>
<section class="agents">__KAD__</section>
<div class="dua">
<section class="panel"><h2>Aktiviti agent <span class="tapis" id="tapis"></span></h2><ul class="suapan" id="suapan">__SUAPAN__</ul></section>
<section class="panel"><h2>Saluran jualan</h2><div class="corong" id="corong"></div>
<p class="nota" style="margin-top:14px">Data saluran dibaca dari <a href="pengurus.html" target="_blank">penjejak pelanggan</a> dalam browser ini.
Agent tidak berjalan sendiri 24 jam: mereka bekerja bila bos minta Claude, atau bila skrip dijalankan. Setiap kerja direkod di sini secara automatik.
Tiada agent yang menghantar mesej; bos yang tekan hantar.</p>
<p class="nota" style="margin-top:10px">Pautan: <a href="papan.html" target="_blank">Papan jualan</a> · <a href="pengurus.html" target="_blank">Penjejak pelanggan</a> ·
<a href="demo/11-demo-app.html" target="_blank">Demo app</a> · <a href="outreach/draf_mesej_15.md" target="_blank">Draf mesej</a></p></section>
</div></div>
<script>
const BENIH = __BENIH__;
const PERINGKAT = ["Baru","Dihubungi","Berminat","Demo/Jumpa","Setuju & Deposit","Kumpul Bahan","Bina","Semakan Pemilik","Live","Langganan Aktif","Tolak/Senyap"];
function relatif(s) { if (!s) return ""; const d = (Date.now() - new Date(s)) / 1000;
  if (d < 60) return "baru sahaja"; if (d < 3600) return Math.floor(d / 60) + " minit lalu"; if (d < 86400) return Math.floor(d / 3600) + " jam lalu";
  return Math.floor(d / 86400) + " hari lalu"; }
document.querySelectorAll(".masa[data-masa]").forEach(el => { el.textContent = relatif(el.dataset.masa); el.title = el.dataset.masa; });
document.querySelectorAll(".agent").forEach(el => { const s = el.querySelector(".status"), a = el.dataset.akhir;
  const aktif = a && Date.now() - new Date(a) < 86400000; s.className = "status " + (aktif ? "aktif" : "rehat"); s.textContent = aktif ? "● Aktif hari ini" : "Rehat"; });
const tapis = document.getElementById("tapis");
tapis.innerHTML = ["Semua", "Pencari", "Pembina", "Jualan", "Pengurus"].map((a, i) => `<button class="${i ? "" : "on"}">${a}</button>`).join("");
tapis.onclick = ev => { if (ev.target.tagName !== "BUTTON") return; const a = ev.target.textContent;
  tapis.querySelectorAll("button").forEach(b => b.classList.toggle("on", b === ev.target));
  document.querySelectorAll("#suapan li").forEach(li => li.style.display = a === "Semua" || li.dataset.agent === a ? "" : "none"); };

let P = null; try { P = JSON.parse(localStorage.getItem("lk-pengurus") || "null"); } catch (e) {}
const kedai = BENIH.map(b => ({...b, peringkat: "Baru", tugas: [], susulan: "", ...(P && P.kedai[b.place_id] || {})}));
if (P) for (const k of Object.values(P.kedai)) if (!BENIH.some(b => b.place_id === k.place_id)) kedai.push(k);
const hi = new Date().toISOString().slice(0, 10);
const kira = p => kedai.filter(k => k.peringkat === p).length, maks = Math.max(1, ...PERINGKAT.map(kira));
document.getElementById("corong").innerHTML = PERINGKAT.map(p => `<div><span>${p}</span><i style="width:${kira(p) / maks * 100}%"></i><b>${kira(p)}</b></div>`).join("");
const belumWa = kedai.filter(k => k.peringkat === "Baru" && /^01/.test(k.telefon || "")).length;
const belumTetap = kedai.filter(k => k.peringkat === "Baru" && !/^01/.test(k.telefon || "")).length;
const susul = kedai.filter(k => k.susulan && k.susulan <= hi);
const tugas = kedai.flatMap(k => (k.tugas || []).filter(t => !t.siap && t.tarikh && t.tarikh <= hi).map(t => ({...t, nama: k.nama})));
const berminat = kedai.filter(k => ["Berminat", "Demo/Jumpa"].includes(k.peringkat));
const item = [];
if (belumWa) item.push(["💬", `<b>${belumWa} draf WhatsApp</b> sudah disediakan Agent Jualan. Semak dan tekan hantar sendiri (5–10 sehari).`, "papan.html", "Buka papan"]);
if (belumTetap) item.push(["☎️", `<b>${belumTetap} kedai</b> guna talian tetap. Telefon atau datang ke kedai dengan gambar mockup.`, "papan.html", "Lihat senarai"]);
for (const k of susul) item.push(["⏰", `Susulan hari ini: <b>${k.nama}</b>`, "pengurus.html", "Buka"]);
for (const t of tugas) item.push(["📌", `${t.siapa === "Pemilik" ? "Tunggu pemilik" : "Tugasan kita"}: <b>${t.teks}</b> (${t.nama}, ${t.tarikh})`, "pengurus.html", "Buka"]);
for (const k of berminat) item.push(["🔥", `<b>${k.nama}</b> berminat. Sedia demo app dengan nama kedai mereka.`, "pengurus.html", "Buka"]);
if (!P) item.push(["ℹ️", "Penjejak pelanggan belum dibuka dalam browser ini, jadi semua kedai dianggap peringkat Baru.", "pengurus.html", "Buka penjejak"]);
document.getElementById("bos").innerHTML = item.map(([i, t, h, b]) => `<li><span>${i}</span><span>${t}</span><a href="${h}" target="_blank">${b}</a></li>`).join("")
  || "<li>Tiada apa-apa menunggu. Semua beres.</li>";
const st = document.getElementById("st-Pengurus");
const aktif = kedai.filter(k => !["Baru", "Tolak/Senyap"].includes(k.peringkat)).length;
const live = kedai.filter(k => ["Live", "Langganan Aktif"].includes(k.peringkat)).length;
st.innerHTML = [["Dalam saluran", kedai.length], ["Dalam proses", aktif], ["Live", live]].map(([a, b]) => `<div><b>${b}</b><span>${a}</span></div>`).join("");
setInterval(() => { if (!document.hidden) location.reload(); }, 30000);
</script></body></html>"""


if __name__ == "__main__":
    isi_log_awal()
    print(bina())
