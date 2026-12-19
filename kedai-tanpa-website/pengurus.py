"""Agent Pengurus: jana data/pengurus.html, penjejak pelanggan Laman Kedai.

Halaman itu menyimpan progres dalam browser (localStorage) dan boleh eksport/import
JSON sebagai sandaran. Kedai dari CSV dimasukkan sekali; kedai baharu dalam CSV akan
ditambah tanpa memadam progres sedia ada.

Contoh:
    python pengurus.py data/2026-12-19_bangi-kedai-makan-20.csv
"""

import argparse
import csv
import json
from pathlib import Path

PERINGKAT = ["Baru", "Dihubungi", "Berminat", "Demo/Jumpa", "Setuju & Deposit", "Kumpul Bahan",
             "Bina", "Semakan Pemilik", "Live", "Langganan Aktif", "Tolak/Senyap"]

PAKEJ = [
    {"nama": "Laman", "setup": 299, "bulan": 39, "isi": "Website, menu & harga, butang WhatsApp, peta dan borang tempahan"},
    {"nama": "Laman + Pesanan", "setup": 599, "bulan": 99, "isi": "Semua di atas, tambah pesanan QR di meja & bungkus, app pelayan, skrin dapur dan laporan jualan"},
    {"nama": "Kedai Penuh", "setup": 999, "bulan": 199, "isi": "Semua di atas, tambah pelanggan setia, promosi WhatsApp, katering, stok dan resit"},
]

SENARAI_SEMAK = {
    "Jualan": ["Hantar mesej pertama", "Follow-up (3 hari selepas)", "Demo/jumpa pemilik",
               "Setuju pakej & harga", "Terima deposit 50%"],
    "Bahan dari pemilik": ["Senarai menu & kategori", "Harga setiap menu", "Gambar makanan (atau kita ambil)",
                           "Logo (jika ada)", "Waktu operasi & cuti", "Nombor WhatsApp untuk pesanan",
                           "Bilangan meja", "Cara bayaran (tunai / DuitNow QR)", "Pakej katering (jika ada)",
                           "Akaun pelayan & dapur (nama staf)"],
    "Bina & lancar": ["Daftar domain", "Bina laman & masukkan menu", "Cetak kod QR meja",
                      "Latih pelayan & dapur (30 min)", "Semakan & kelulusan pemilik", "Live",
                      "Terima baki bayaran", "Pautkan laman di Google Business Profile"],
    "Selepas live": ["Laporan bulanan pertama", "Tanya kepuasan pemilik (1 bulan)"],
}

HTML = r"""<!DOCTYPE html>
<html lang="ms"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex"><title>Pengurus Laman Kedai</title>
<style>
*{box-sizing:border-box;margin:0;padding:0} body{font-family:system-ui,"Segoe UI",sans-serif;background:#f4f1ec;color:#1f2937}
header{background:#0b1f1d;color:#fff;padding:14px 18px;display:flex;flex-wrap:wrap;gap:10px;align-items:center;justify-content:space-between}
header h1{font-size:19px;display:flex;align-items:center;gap:8px} header .alat{display:flex;gap:6px;flex-wrap:wrap}
button{font:inherit;cursor:pointer;border:0;border-radius:8px;padding:7px 12px;font-weight:700;background:#e5e7eb}
button.u{background:#0f766e;color:#fff} input,select,textarea{font:inherit;padding:7px 9px;border:1px solid #d1d5db;border-radius:8px;width:100%;background:#fff}
.wrap{max-width:1200px;margin:0 auto;padding:16px}
.ringkas{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin-bottom:14px}
.kad{background:#fff;border-radius:12px;box-shadow:0 2px 10px rgba(0,0,0,.05);padding:12px}
.ringkas b{display:block;font-size:24px;color:#0f766e}.muted{color:#6b7280;font-size:13px}
.saluran{display:flex;gap:6px;overflow-x:auto;padding-bottom:6px;margin-bottom:12px}
.saluran button{white-space:nowrap;background:#fff;border:1px solid #e5e7eb}.saluran button.on{background:#0f766e;color:#fff}
.dua{display:grid;grid-template-columns:1fr 1.3fr;gap:14px}
.senarai .k{display:flex;justify-content:space-between;gap:8px;align-items:center;padding:10px;border-radius:10px;cursor:pointer;border:1px solid transparent}
.senarai .k:hover{background:#f9fafb}.senarai .k.on{border-color:#0f766e;background:#ecfdf5}
.pill{font-size:11.5px;font-weight:700;padding:3px 8px;border-radius:999px;background:#e5e7eb;white-space:nowrap}
.lewat{color:#dc2626;font-weight:700}
h2{font-size:20px;margin-bottom:4px}h3{font-size:15px;margin:14px 0 6px}
.semak label{display:flex;gap:8px;align-items:center;padding:3px 0;font-size:14px}.semak input{width:auto}
.tugas{display:grid;grid-template-columns:1fr 110px 120px 100px 30px;gap:6px;align-items:center;padding:4px 0;font-size:14px}
.log div{border-left:3px solid #0f766e;padding:4px 8px;margin:6px 0;font-size:14px;background:#f9fafb}
.pembantu{background:#f0fdfa;border:1px solid #99f6e4;border-radius:12px;padding:12px;margin-top:14px}
.cip{font-size:12px;padding:4px 10px;border-radius:999px;background:#fff;border:1px solid #d1d5db;margin:2px}.cip.on{background:#0f766e;color:#fff;border-color:#0f766e}
.amaran{background:#fef3c7;color:#92400e;border-radius:8px;padding:6px 10px;font-size:13px;margin-top:6px}
.bar{height:8px;background:#e5e7eb;border-radius:99px;overflow:hidden;margin-top:4px}.bar i{display:block;height:100%;background:#0f766e}
@media(max-width:860px){.dua{grid-template-columns:1fr}.tugas{grid-template-columns:1fr 1fr}}
</style></head><body>
<header><h1>🏪 Pengurus Laman Kedai</h1>
<div class="alat"><button onclick="paparan='hari';render()">📅 Hari ini</button><button onclick="eksport()">⬇ Sandaran JSON</button>
<label style="display:inline-block"><button onclick="this.nextElementSibling.click()">⬆ Import</button><input type="file" accept=".json" style="display:none" onchange="importFail(this)"></label></div></header>
<div class="wrap">
<div class="ringkas" id="ringkas"></div>
<div class="saluran" id="saluran"></div>
<div class="dua"><div class="kad senarai" id="senarai"></div><div class="kad" id="butiran"></div></div>
</div>
<script>
const PERINGKAT = __PERINGKAT__, SEMAK = __SEMAK__, BENIH = __BENIH__, PAKEJ = __PAKEJ__, PENGIRIM = __PENGIRIM__;
const KUNCI = "lk-pengurus";
let D = JSON.parse(localStorage.getItem(KUNCI) || "null") || {kedai: {}};
for (const b of BENIH) if (D.kedai[b.place_id]) D.kedai[b.place_id].ulasan = b.ulasan; else D.kedai[b.place_id] = {...b, peringkat: "Baru", semak: {}, tugas: [], log: [], pakej: "", harga: "", susulan: ""};
let tapis = "Semua", pilih = null, paparan = "senarai";
const hariIni = () => { const d = new Date(); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`; };
function simpan() { localStorage.setItem(KUNCI, JSON.stringify(D)); render(); }
function semua() { return Object.values(D.kedai); }
function peratus(k) { const t = Object.values(SEMAK).flat(); return Math.round(t.filter(x => k.semak[x]).length / t.length * 100); }
function tugasTerbuka(k) { return k.tugas.filter(t => !t.siap); }
function esc(s) { return String(s ?? "").replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c])); }

function render() {
  const ks = semua(), hi = hariIni();
  const aktif = ks.filter(k => !["Baru", "Tolak/Senyap"].includes(k.peringkat)).length;
  const live = ks.filter(k => ["Live", "Langganan Aktif"].includes(k.peringkat));
  const mrr = live.reduce((a, k) => a + (parseFloat(k.harga) || 0), 0);
  const lewat = ks.flatMap(k => tugasTerbuka(k)).filter(t => t.tarikh && t.tarikh < hi).length;
  const susul = ks.filter(k => k.susulan && k.susulan <= hi).length;
  document.getElementById("ringkas").innerHTML = [["Jumlah kedai", ks.length], ["Dalam proses", aktif], ["Live / langganan", live.length],
    ["Hasil bulanan (RM)", mrr.toFixed(0)], ["Susulan hari ini", susul], ["Tugasan lewat", lewat]]
    .map(([a, b]) => `<div class="kad"><span class="muted">${a}</span><b>${b}</b></div>`).join("");
  document.getElementById("saluran").innerHTML = ["Semua", ...PERINGKAT].map(p =>
    `<button class="${p === tapis ? "on" : ""}" onclick="tapis='${p}';paparan='senarai';render()">${p} (${p === "Semua" ? ks.length : ks.filter(k => k.peringkat === p).length})</button>`).join("");
  let senarai = ks.filter(k => tapis === "Semua" || k.peringkat === tapis);
  let tajuk = "";
  if (paparan === "hari") {
    senarai = ks.filter(k => (k.susulan && k.susulan <= hi) || tugasTerbuka(k).some(t => t.tarikh && t.tarikh <= hi));
    tajuk = `<h3 style="margin-top:0">📅 Perlu tindakan hari ini (${senarai.length})</h3>`;
  }
  document.getElementById("senarai").innerHTML = tajuk + (senarai.map(k => {
    const t = tugasTerbuka(k).length;
    return `<div class="k ${k.place_id === pilih ? "on" : ""}" onclick="pilih='${k.place_id}';render()">
      <div><b>${esc(k.nama)}</b><div class="muted">★${k.rating} · ${esc(k.telefon)}${k.susulan ? ` · susulan <span class="${k.susulan <= hi ? "lewat" : ""}">${k.susulan}</span>` : ""}${t ? ` · ${t} tugasan` : ""}</div>
      <div class="bar"><i style="width:${peratus(k)}%"></i></div></div><span class="pill">${k.peringkat}</span></div>`;
  }).join("") || '<p class="muted">Tiada.</p>');
  renderButiran();
}

function renderButiran() {
  const el = document.getElementById("butiran"), k = D.kedai[pilih];
  if (!k) { el.innerHTML = '<p class="muted">Pilih kedai di kiri untuk lihat progres, senarai semak dan permintaan pemilik.</p>'; return; }
  const hi = hariIni();
  el.innerHTML = `<h2>${esc(k.nama)}</h2><p class="muted">${esc(k.alamat)} · <a href="${esc(k.maps)}" target="_blank">Maps</a></p>
  <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:8px;margin-top:10px">
    <div><span class="muted">Peringkat</span><select onchange="tukar('peringkat',this.value)">${PERINGKAT.map(p => `<option ${p === k.peringkat ? "selected" : ""}>${p}</option>`).join("")}</select></div>
    <div><span class="muted">Pakej</span><select onchange="tukar('pakej',this.value)">${["", "Laman", "Laman + Pesanan", "Laman + Kedai Penuh"].map(p => `<option ${p === k.pakej ? "selected" : ""}>${p}</option>`).join("")}</select></div>
    <div><span class="muted">Yuran bulanan (RM)</span><input value="${esc(k.harga)}" onchange="tukar('harga',this.value)"></div>
    <div><span class="muted">Tarikh susulan</span><input type="date" value="${esc(k.susulan)}" onchange="tukar('susulan',this.value)"></div>
  </div>
  <div class="pembantu"><h3 style="margin-top:0">💬 Pembantu balasan (Agent Jualan)</h3>
  <p class="muted">Langkah closing seterusnya: <b>${LANGKAH[k.peringkat] || "-"}</b></p>
  <textarea id="b-masuk" rows="3" placeholder="Tampal balasan pemilik dari WhatsApp di sini, cth: &quot;Berapa harga? Tapi minggu ni sibuk, isnin pukul 3 boleh&quot;" style="margin-top:6px"></textarea>
  <button class="u" style="margin-top:6px" onclick="analisis()">Cadangkan jawapan</button>
  <div id="b-hasil"></div></div>
  <h3>Permintaan & tugasan</h3>
  ${k.tugas.map((t, i) => `<div class="tugas"><span style="${t.siap ? "text-decoration:line-through;color:#9ca3af" : ""}">${esc(t.teks)}</span>
    <span class="pill">${t.siapa}</span><span class="${!t.siap && t.tarikh && t.tarikh < hi ? "lewat" : "muted"}">${t.tarikh || "-"}</span>
    <button onclick="D.kedai[pilih].tugas[${i}].siap=!D.kedai[pilih].tugas[${i}].siap;simpan()">${t.siap ? "Buka" : "Siap"}</button>
    <button onclick="D.kedai[pilih].tugas.splice(${i},1);simpan()">✕</button></div>`).join("") || '<p class="muted">Tiada tugasan.</p>'}
  <div class="tugas" style="margin-top:6px"><input id="t-teks" placeholder="cth: Pemilik minta tambah menu sarapan"><select id="t-siapa"><option>Kita</option><option>Pemilik</option></select>
    <input type="date" id="t-tarikh"><button class="u" onclick="tambahTugas()">Tambah</button><span></span></div>
  <h3>Senarai semak (${peratus(k)}%)</h3>
  <div class="semak" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:4px 16px">${Object.entries(SEMAK).map(([kum, xs]) =>
    `<div><b class="muted">${kum}</b>${xs.map(x => `<label><input type="checkbox" ${k.semak[x] ? "checked" : ""} onchange="D.kedai[pilih].semak['${x}']=this.checked;simpan()">${x}</label>`).join("")}</div>`).join("")}</div>
  <h3>Log perbualan</h3>
  <div style="display:flex;gap:6px"><input id="l-teks" placeholder="cth: Pemilik balas, minta datang Isnin pukul 3"><button class="u" onclick="tambahLog()">Simpan</button></div>
  <div class="log">${k.log.slice().reverse().map(l => `<div><span class="muted">${l.tarikh}</span> · ${esc(l.teks)}</div>`).join("")}</div>`;
}
function tukar(f, v) { const k = D.kedai[pilih]; if (f === "peringkat" && v !== k.peringkat) k.log.push({tarikh: hariIni(), teks: `Peringkat: ${k.peringkat} → ${v}`}); k[f] = v; simpan(); }
function tambahTugas() { const t = document.getElementById("t-teks").value.trim(); if (!t) return;
  D.kedai[pilih].tugas.push({teks: t, siapa: document.getElementById("t-siapa").value, tarikh: document.getElementById("t-tarikh").value, siap: false}); simpan(); }
function tambahLog() { const t = document.getElementById("l-teks").value.trim(); if (!t) return; D.kedai[pilih].log.push({tarikh: hariIni(), teks: t}); simpan(); }
function eksport() { const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([JSON.stringify(D, null, 1)], {type: "application/json"}));
  a.download = `pengurus-laman-kedai-${hariIni()}.json`; a.click(); }
function importFail(inp) { const f = inp.files[0]; if (!f) return; f.text().then(t => { try { const d = JSON.parse(t); if (!d.kedai) throw 0; D = d; simpan(); alert("Diimport"); } catch (e) { alert("Fail tidak sah"); } }); }
__BALAS__
render();
</script></body></html>"""


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("csv", type=Path)
    ap.add_argument("--nama", default="Rahman", help="Nama anda dalam jawapan")
    ap.add_argument("--syarikat", default="Laman Kedai")
    a = ap.parse_args(argv)
    with open(a.csv, encoding="utf-8-sig") as f:
        benih = [{"place_id": r["place_id"], "nama": r["nama"], "rating": r["rating"], "telefon": r["telefon"], "ulasan": r["bil_ulasan"],
                  "alamat": r["alamat"], "maps": r["pautan_maps"]} for r in csv.DictReader(f)]
    html = (HTML.replace("__PERINGKAT__", json.dumps(PERINGKAT, ensure_ascii=False))
                .replace("__SEMAK__", json.dumps(SENARAI_SEMAK, ensure_ascii=False))
                .replace("__BENIH__", json.dumps(benih, ensure_ascii=False))
                .replace("__PAKEJ__", json.dumps(PAKEJ, ensure_ascii=False))
                .replace("__PENGIRIM__", json.dumps({"nama": a.nama, "syarikat": a.syarikat}, ensure_ascii=False))
                .replace("__BALAS__", (Path(__file__).parent / "pembantu_balasan.js").read_text(encoding="utf-8")))
    keluar = Path(__file__).parent / "data" / "pengurus.html"
    keluar.write_text(html, encoding="utf-8")
    print(keluar)
    from log_agent import catat
    catat("Pengurus", "Kemas kini penjejak pelanggan", f"{len(benih)} kedai dalam saluran jualan", keluar)


if __name__ == "__main__":
    main()
