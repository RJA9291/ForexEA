// Bandar Agent: paparan isometrik Pusat Kawalan. Setiap agent ada bangunan sendiri;
// robot berjalan dan lampu menyala hanya bila agent itu ada kerja direkod dalam 24 jam lepas.
(function () {
const D = window.BANDAR || [];
const akar = document.getElementById("bandar");
if (!akar || !D.length) return;
const cv = akar.querySelector("canvas"), cx = cv.getContext("2d");
const lapis = akar.querySelector(".bd-label"), panel = akar.querySelector(".bd-panel");
const SEHARI = 86400000;
const A = {};
D.forEach((a, i) => A[a.nama] = { ...a, no: String(i + 1).padStart(2, "0"), on: !!a.akhir && Date.now() - new Date(a.akhir) < SEHARI });

function mix(h1, h2, f) {
  const a = parseInt(h1.slice(1), 16), b = parseInt(h2.slice(1), 16);
  const c = [16, 8, 0].map(s => Math.round(((a >> s) & 255) * (1 - f) + ((b >> s) & 255) * f));
  return "#" + c.map(v => v.toString(16).padStart(2, "0")).join("");
}
function shade(hex, f) {
  const n = parseInt(hex.slice(1), 16);
  const c = [n >> 16, (n >> 8) & 255, n & 255].map(v => Math.max(0, Math.min(255, Math.round(f >= 1 ? v + (255 - v) * (f - 1) : v * f))));
  return `rgb(${c})`;
}

let TW = 40, TH = 20, TZ = 22, OX = 0, OY = 0, W = 0, H = 0;
const P = (x, y, z = 0) => [OX + (x - y) * TW / 2, OY + (x + y) * TH / 2 - z * TZ];

function poly(pts, fill, stroke, lw = 1) {
  cx.beginPath();
  pts.forEach(([a, b], i) => i ? cx.lineTo(a, b) : cx.moveTo(a, b));
  cx.closePath();
  if (fill) { cx.fillStyle = fill; cx.fill(); }
  if (stroke) { cx.strokeStyle = stroke; cx.lineWidth = lw; cx.stroke(); }
}
function kotak(x, y, z, w, d, h, warna, atas) {
  poly([P(x, y + d, z), P(x + w, y + d, z), P(x + w, y + d, z + h), P(x, y + d, z + h)], shade(warna, .74));
  poly([P(x + w, y, z), P(x + w, y + d, z), P(x + w, y + d, z + h), P(x + w, y, z + h)], shade(warna, .56));
  poly([P(x, y, z + h), P(x + w, y, z + h), P(x + w, y + d, z + h), P(x, y + d, z + h)], atas || shade(warna, 1.08));
}
function lantai(x0, y0, x1, y1, warna, stroke) {
  poly([P(x0, y0), P(x1, y0), P(x1, y1), P(x0, y1)], warna, stroke, 1.5);
}
function tingkap(b, sisi, cols, rows, nyala, t, seed) {
  const [x, y, z, w, d, h] = b, gw = sisi === "kiri" ? w : d, pad = .14;
  const cw = (gw - pad) / cols, rh = (h - .3) / rows;
  for (let i = 0; i < cols; i++) for (let j = 0; j < rows; j++) {
    const u0 = pad + i * cw, u1 = u0 + cw - pad, v0 = z + .18 + j * rh, v1 = v0 + rh * .55;
    const q = sisi === "kiri"
      ? [P(x + u0, y + d, v0), P(x + u1, y + d, v0), P(x + u1, y + d, v1), P(x + u0, y + d, v1)]
      : [P(x + w, y + u0, v0), P(x + w, y + u1, v0), P(x + w, y + u1, v1), P(x + w, y + u0, v1)];
    const hidup = nyala && ((i * 7 + j * 3 + seed + Math.floor(t / 2500)) % 6 !== 0);
    poly(q, hidup ? "rgba(253,224,140,.95)" : "rgba(15,23,42,.85)");
  }
}
function pintu(x, y, z, sisi, warna) {
  const q = sisi === "kiri" ? [P(x - .25, y, z), P(x + .25, y, z), P(x + .25, y, z + .6), P(x - .25, y, z + .6)]
    : [P(x, y - .25, z), P(x, y + .25, z), P(x, y + .25, z + .6), P(x, y - .25, z + .6)];
  poly(q, warna);
}
function cahaya(x, y, z, r, warna) {
  const [a, b] = P(x, y, z), g = cx.createRadialGradient(a, b, 0, a, b, r * TW);
  g.addColorStop(0, warna); g.addColorStop(1, "rgba(0,0,0,0)");
  cx.fillStyle = g; cx.fillRect(a - r * TW, b - r * TW, r * TW * 2, r * TW * 2);
}
function teks(s, x, y, z, saiz, warna) {
  const [a, b] = P(x, y, z);
  cx.font = `700 ${Math.max(9, saiz * TW)}px system-ui,sans-serif`; cx.textAlign = "center"; cx.textBaseline = "middle";
  cx.fillStyle = warna; cx.fillText(s, a, b);
}

const BINA = {
  Pencari: { zon: [0.6, 0.6, 5.6, 5.6], pintu: [4.15, 3, "kanan"], label: [3, 3, 5.3], badan: "#3b5b9a" },
  Pembina: { zon: [8.4, 0.6, 13.4, 5.6], pintu: [10.5, 3.85, "kiri"], label: [10.5, 2.7, 4.7], badan: "#8a6a3a" },
  Jualan: { zon: [0.6, 8.4, 5.6, 13.4], pintu: [4.25, 10.4, "kanan"], label: [2.8, 10.4, 3.4], badan: "#3f7a55" },
  Pengurus: { zon: [8.4, 8.4, 13.4, 13.4], pintu: [12.25, 11.35, "kiri"], label: [13.1, 9.0, 5.15], badan: "#5b4a8f" },
};
const LALUAN = {
  Pencari: [[4.4, 3], [7, 3], [7, 7], [10.5, 7], [10.5, 4.1]],
  Pembina: [[10.5, 4.1], [10.5, 7], [7, 7], [7, 10.4], [4.5, 10.4]],
  Jualan: [[4.5, 10.4], [7, 10.4], [7, 13.3], [12.25, 13.3], [12.25, 11.6]],
  Pengurus: [[12.25, 11.6], [12.25, 13.3], [7, 13.3], [7, 7.7]],
};
const POKOK = [[0.9, 6.2], [5.4, 6.3], [6.2, 0.9], [8.1, 5.4], [13.3, 6.2], [6.1, 13.2], [0.8, 7.9], [13.2, 7.8], [8.3, 13.3], [5.5, 7.9]];
const LAMPU = [[6.1, 6.1], [7.9, 6.1], [6.1, 7.9], [7.9, 7.9], [3, 6.1], [11, 6.1], [6.1, 11], [7.9, 3]];
const BINTANG = Array.from({ length: 90 }, (_, i) => [((i * 7919) % 997) / 997, ((i * 104729) % 991) / 991 * .55, ((i * 31) % 17) / 17]);

const Rpanjang = l => l.slice(1).reduce((s, p, i) => s + Math.hypot(p[0] - l[i][0], p[1] - l[i][1]), 0);
function titikLaluan(l, s) {
  for (let i = 1; i < l.length; i++) {
    const seg = Math.hypot(l[i][0] - l[i - 1][0], l[i][1] - l[i - 1][1]);
    if (s <= seg) { const f = seg ? s / seg : 0; return [l[i - 1][0] + (l[i][0] - l[i - 1][0]) * f, l[i - 1][1] + (l[i][1] - l[i - 1][1]) * f]; }
    s -= seg;
  }
  return l[l.length - 1];
}
function robot(x, y, warna, t, bawa, tidur) {
  const bob = tidur ? 0 : Math.abs(Math.sin(t / 140)) * .06;
  const [sa, sb] = P(x + .17, y + .17, 0);
  cx.fillStyle = "rgba(0,0,0,.35)"; cx.beginPath(); cx.ellipse(sa, sb, TW * .22, TH * .22, 0, 0, 7); cx.fill();
  kotak(x, y, bob, .34, .34, .3, warna);
  kotak(x + .02, y + .02, .3 + bob, .3, .3, .24, "#e2e8f0");
  poly([P(x + .06, y + .32, .38 + bob), P(x + .28, y + .32, .38 + bob), P(x + .28, y + .32, .47 + bob), P(x + .06, y + .32, .47 + bob)], "#0f172a");
  poly([P(x + .32, y + .06, .38 + bob), P(x + .32, y + .28, .38 + bob), P(x + .32, y + .28, .47 + bob), P(x + .32, y + .06, .47 + bob)], "#0f172a");
  kotak(x + .15, y + .15, .54 + bob, .04, .04, .12, "#94a3b8");
  if (bawa) kotak(x + .06, y + .06, .66 + bob, .22, .22, .18, "#fbbf24");
  if (tidur) {
    const f = (t / 1800) % 1;
    cx.globalAlpha = 1 - f; teks("z", x + .3, y, .9 + f * .8, .28, "#cbd5e1"); cx.globalAlpha = 1;
  }
}

function lukisBangunan(nama, t) {
  const a = A[nama], b = BINA[nama], on = a.on, w = a.warna;
  if (nama === "Pencari") {
    kotak(4.3, 3.7, 0, 1, 1.3, .9, "#334155");
    const m = [2, 2, 0, 2, 2, 3.4];
    kotak(...m, b.badan); tingkap(m, "kiri", 3, 4, on, t, 1); tingkap(m, "kanan", 3, 4, on, t, 4);
    pintu(4, 3, 0, "kanan", "#0f172a");
    kotak(2.7, 2.7, 3.4, .6, .6, .5, "#64748b");
    const sud = on ? t / 900 : .6, [dx, dy] = P(3, 3, 4.25);
    cx.save(); cx.translate(dx, dy); cx.scale(1, .55); cx.rotate(sud);
    cx.fillStyle = "#cbd5e1"; cx.beginPath(); cx.ellipse(0, 0, TW * .55, TW * .2, 0, 0, 7); cx.fill();
    cx.fillStyle = w; cx.fillRect(-2, -TW * .35, 4, TW * .35); cx.restore();
    if (on) {
      const s = Math.sin(t / 1600) * .7;
      cx.fillStyle = "rgba(147,197,253,.10)"; cx.beginPath(); cx.moveTo(dx, dy);
      cx.lineTo(dx + Math.sin(s - .12) * H, dy - Math.cos(s - .12) * H); cx.lineTo(dx + Math.sin(s + .12) * H, dy - Math.cos(s + .12) * H); cx.fill();
    }
  }
  if (nama === "Pembina") {
    const m = [9, 1.6, 0, 3, 2.25, 1.6];
    kotak(...m, b.badan); tingkap(m, "kiri", 4, 2, on, t, 2); tingkap(m, "kanan", 2, 2, on, t, 5);
    for (let i = 0; i < 3; i++) kotak(9 + i, 1.6, 1.6, 1, 1.2, .45, mix(b.badan, "#ffffff", .15));
    pintu(10.5, 3.85, 0, "kiri", "#1c1917");
    kotak(12.6, 1, 0, .25, .25, 4.3, "#f59e0b");
    const s = on ? t / 2600 : 2.4, ex = 12.72 + Math.cos(s) * 2.2, ey = 1.12 + Math.sin(s) * 2.2;
    cx.strokeStyle = "#fbbf24"; cx.lineWidth = Math.max(2, TW * .08);
    cx.beginPath(); cx.moveTo(...P(12.72, 1.12, 4.3)); cx.lineTo(...P(ex, ey, 4.3)); cx.stroke();
    cx.strokeStyle = "#94a3b8"; cx.lineWidth = 1; cx.beginPath(); cx.moveTo(...P(ex, ey, 4.3)); cx.lineTo(...P(ex, ey, 3)); cx.stroke();
    kotak(ex - .2, ey - .2, 2.6, .4, .4, .4, "#38bdf8");
    if (on) for (let i = 0; i < 6; i++) {
      const f = ((t / 600) + i / 6) % 1, [px, py] = P(10.9 + Math.cos(i * 2) * f * .5, 4.1, .3 + f * .6 - f * f * .9);
      cx.fillStyle = `rgba(253,186,116,${1 - f})`; cx.fillRect(px, py, 2.5, 2.5);
    }
  }
  if (nama === "Jualan") {
    const m = [1.4, 9.2, 0, 2.85, 2.4, 1.9];
    kotak(...m, b.badan); tingkap(m, "kiri", 3, 2, on, t, 3); tingkap(m, "kanan", 2, 2, on, t, 6);
    pintu(4.25, 10.4, 0, "kanan", "#052e16");
    for (let i = 0; i < 6; i++) {
      const y0 = 9.2 + i * .4;
      poly([P(4.25, y0, 1.55), P(4.25, y0 + .4, 1.55), P(4.65, y0 + .4, 1.2), P(4.65, y0, 1.2)], i % 2 ? "#f8fafc" : w);
    }
    kotak(2.2, 9.7, 1.9, 1.3, .15, .85, "#14532d");
    teks("💬 WA", 2.85, 9.85, 2.35, .3, "#bbf7d0");
    kotak(1.3, 12.3, 0, 1.25, .7, .55, "#e2e8f0"); kotak(2.55, 12.3, 0, .45, .7, .42, w);
  }
  if (nama === "Pengurus") {
    const f = [9, 11.4, 0, 1.5, 1.4, .9];
    kotak(...f, "#475569"); tingkap(f, "kiri", 2, 1, on, t, 2);
    kotak(9.35, 12.8, .9, .8, .08, .55, "#e2e8f0"); teks("📋", 9.75, 12.88, 1.18, .3, "#1e1b4b");
    kotak(10.9, 8.8, 0, 2.7, 2.55, .7, "#334155");
    const m = [11.3, 8.9, .7, 1.9, 1.9, 4.4];
    kotak(...m, b.badan); tingkap(m, "kiri", 3, 6, on, t, 0); tingkap(m, "kanan", 3, 6, on, t, 7);
    pintu(12.25, 11.35, 0, "kiri", "#1e1b4b");
    kotak(12.2, 9.8, 5.1, .1, .1, 1, "#94a3b8");
    if (Math.floor(t / 700) % 2) cahaya(12.25, 9.85, 6.15, .5, "rgba(248,113,113,.95)");
  }
}

let objek = [];
function sediaObjek(t) {
  objek = [];
  for (const nama of Object.keys(BINA)) {
    if (!A[nama]) continue;
    const z = BINA[nama].zon;
    objek.push({ d: (z[0] + z[2]) / 2 + (z[1] + z[3]) / 2 - .4, f: () => lukisBangunan(nama, t) });
    const l = LALUAN[nama], pj = Rpanjang(l), a = A[nama];
    if (a.on) {
      [0, .5].forEach(fasa => {
        const kit = 2 * pj + 3, s = ((t / 1000 * 1.1) + fasa * kit) % kit;
        let jarak, bawa;
        if (s < pj) { jarak = s; bawa = true; } else if (s < pj + 1.5) { jarak = pj; bawa = false; }
        else if (s < 2 * pj + 1.5) { jarak = 2 * pj + 1.5 - s; bawa = false; } else { jarak = 0; bawa = true; }
        const [x, y] = titikLaluan(l, jarak);
        objek.push({ d: x + y + .3, f: () => robot(x - .17, y - .17, a.warna, t + fasa * 300, bawa, false) });
      });
    } else {
      const [x, y] = l[0];
      objek.push({ d: x + y + .3, f: () => robot(x - .17, y - .17, a.warna, t, false, true) });
    }
  }
  for (const [x, y] of POKOK) objek.push({ d: x + y, f: () => { kotak(x, y, 0, .14, .14, .3, "#78350f"); kotak(x - .2, y - .2, .3, .54, .54, .5, "#166534"); } });
  for (const [x, y] of LAMPU) objek.push({ d: x + y, f: () => { kotak(x, y, 0, .07, .07, 1.1, "#475569"); cahaya(x, y, 1.15, .7, "rgba(254,240,138,.35)"); kotak(x - .05, y - .05, 1.1, .17, .17, .08, "#fef9c3"); } });
  const k1 = (t / 2600) % 1 * 16 - 1, k2 = (t / 3300 + .5) % 1 * 16 - 1;
  objek.push({ d: k1 + 6.5, f: () => { kotak(k1, 6.35, 0, .9, .45, .32, "#ef4444"); kotak(k1 + .15, 6.37, .32, .5, .41, .2, "#cbd5e1"); } });
  objek.push({ d: 7.65 + (14 - k2), f: () => { kotak(7.2, 14 - k2, 0, .45, .9, .32, "#e2e8f0"); kotak(7.22, 14 - k2 + .2, .32, .41, .45, .2, "#38bdf8"); } });
  objek.push({ d: 14, f: () => hologram(t) });
  objek.sort((p, q) => p.d - q.d);
}

function hologram(t) {
  const [a, b] = P(7, 7, 0), tg = 3.2 * TZ;
  cx.strokeStyle = "rgba(94,234,212,.5)"; cx.lineWidth = 2;
  cx.beginPath(); cx.ellipse(a, b, TW * .62, TH * .62, 0, 0, 7); cx.stroke();
  const g = cx.createLinearGradient(0, b, 0, b - tg);
  g.addColorStop(0, "rgba(94,234,212,.38)"); g.addColorStop(1, "rgba(94,234,212,0)");
  cx.fillStyle = g; cx.beginPath(); cx.moveTo(a - TW * .5, b); cx.lineTo(a - TW * .22, b - tg); cx.lineTo(a + TW * .22, b - tg); cx.lineTo(a + TW * .5, b); cx.fill();
  for (let i = 0; i < 10; i++) {
    const f = ((t / 2400) + i / 10) % 1, s = i * 2.4 + t / 900;
    cx.fillStyle = `rgba(153,246,228,${1 - f})`;
    cx.fillRect(a + Math.cos(s) * TW * .35 * (1 - f * .5), b - f * tg + Math.sin(s) * TH * .3, 2, 2);
  }
  const yy = b - tg * .62 + Math.sin(t / 700) * 4, r = TW * .26, s = t / 1200;
  poly([[a, yy - r], [a + r * Math.cos(s), yy], [a, yy + r], [a - r * Math.cos(s), yy]], "rgba(94,234,212,.75)", "#ccfbf1");
}

function lukisLatar(t) {
  const g = cx.createLinearGradient(0, 0, 0, H);
  g.addColorStop(0, "#03050c"); g.addColorStop(.6, "#0a1224"); g.addColorStop(1, "#0b1220");
  cx.fillStyle = g; cx.fillRect(0, 0, W, H);
  for (const [x, y, k] of BINTANG) {
    cx.globalAlpha = .35 + .65 * Math.abs(Math.sin(t / 1400 + k * 9));
    cx.fillStyle = "#e2e8f0"; cx.fillRect(x * W, y * H, k > .8 ? 2 : 1.2, k > .8 ? 2 : 1.2);
  }
  cx.globalAlpha = 1;
  const f = (t / 9000) % 1;
  if (f < .08) {
    const p = f / .08, x0 = W * .15 + p * W * .3, y0 = H * .06 + p * H * .1;
    cx.strokeStyle = `rgba(255,255,255,${1 - p})`; cx.lineWidth = 1.5;
    cx.beginPath(); cx.moveTo(x0, y0); cx.lineTo(x0 - 40, y0 - 13); cx.stroke();
  }
}
function lukisTanah() {
  kotak(0, 0, -.7, 14, 14, .7, "#1e293b", "#172033");
  lantai(0, 6.2, 14, 7.8, "#273244"); lantai(6.2, 0, 7.8, 14, "#273244");
  cx.setLineDash([6, 8]);
  cx.strokeStyle = "rgba(250,204,21,.45)"; cx.lineWidth = 1.5;
  cx.beginPath(); cx.moveTo(...P(0, 7)); cx.lineTo(...P(6.2, 7)); cx.moveTo(...P(7.8, 7)); cx.lineTo(...P(14, 7));
  cx.moveTo(...P(7, 0)); cx.lineTo(...P(7, 6.2)); cx.moveTo(...P(7, 7.8)); cx.lineTo(...P(7, 14)); cx.stroke();
  cx.setLineDash([]);
  lantai(6.2, 6.2, 7.8, 7.8, "#1f3a3a");
  for (const nama of Object.keys(BINA)) {
    if (!A[nama]) continue;
    const [x0, y0, x1, y1] = BINA[nama].zon, a = A[nama];
    lantai(x0, y0, x1, y1, mix(a.warna, "#111827", a.on ? .78 : .88), a.on ? a.warna : mix(a.warna, "#111827", .55));
  }
}

function muat() {
  const r = akar.getBoundingClientRect(), dpr = window.devicePixelRatio || 1;
  W = r.width; H = cv.clientHeight;
  cv.width = W * dpr; cv.height = H * dpr; cx.setTransform(dpr, 0, 0, dpr, 0, 0);
  const atas = 70, bawah = 20;
  TW = Math.min((W - 30) / (W < 640 ? 12 : 14), (H - atas - bawah) / (7 + 7.3 * .55));
  TH = TW / 2; TZ = TW * .55;
  OX = W / 2;
  OY = atas + 6.6 * TZ + Math.max(0, (H - atas - bawah - (7 * TW + 7.3 * TZ)) / 2);
  letakLabel();
}

function stat(nama) {
  const el = document.querySelector(`#st-${nama} div`);
  return el ? `${el.querySelector("b").textContent} ${el.querySelector("span").textContent.toLowerCase()}` : "";
}
const label = {};
function binaLabel() {
  for (const nama of Object.keys(BINA)) {
    if (!A[nama]) continue;
    const a = A[nama], b = document.createElement("button");
    b.className = "bd-tag" + (a.on ? " on" : ""); b.style.setProperty("--w", a.warna);
    b.innerHTML = `<b>${a.no} ${nama.toUpperCase()}</b><span>${stat(nama)}</span><em>${a.on ? "● Bekerja hari ini" : "Rehat"}</em>`;
    b.onclick = () => buka(nama);
    lapis.appendChild(b); label[nama] = b;
  }
  const n = window.BOS_N || 0, b = document.createElement("button");
  b.className = "bd-tag bos" + (n ? " on" : "");
  b.innerHTML = `<b>👔 BOS</b><span>${n ? n + " menunggu keputusan" : "Tiada yang menunggu"}</span>`;
  b.onclick = () => document.querySelector(".bos").scrollIntoView({ behavior: "smooth" });
  lapis.appendChild(b); label.bos = b;
}
function letakLabel() {
  for (const [k, el] of Object.entries(label)) {
    const [x, y, z] = k === "bos" ? [7, 7, 3.9] : BINA[k].label, [a, b] = P(x, y, z);
    el.style.left = a + "px"; el.style.top = b + "px";
  }
}

const e = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
function relatif(s) {
  if (!s) return ""; const d = (Date.now() - new Date(s)) / 1000;
  if (d < 60) return "baru sahaja"; if (d < 3600) return Math.floor(d / 60) + " minit lalu";
  if (d < 86400) return Math.floor(d / 3600) + " jam lalu"; return Math.floor(d / 86400) + " hari lalu";
}
function buka(nama) {
  const a = A[nama], st = document.getElementById("st-" + nama);
  panel.style.setProperty("--w", a.warna);
  panel.innerHTML = `<button class="tutup" aria-label="Tutup">✕</button>
  <h3>${a.ikon} Agent ${e(nama)} <span class="status ${a.on ? "aktif" : "rehat"}">${a.on ? "● Bekerja hari ini" : "Rehat"}</span></h3>
  <p class="muted">${e(a.peranan)}</p>
  <div class="stats">${st ? st.innerHTML : ""}</div>
  <h4>Kerja terkini</h4>
  <ul>${a.kerja.map(k => `<li><b>${e(k.tindakan)}</b>${k.pautan ? ` <a href="${e(k.pautan)}" target="_blank">buka</a>` : ""}
    <div class="muted">${e(k.butiran)}</div><span class="muted">${relatif(k.masa)}</span></li>`).join("") || "<li class='muted'>Belum ada kerja direkod.</li>"}</ul>
  <p class="muted">${a.on ? "Robot berjalan kerana ada kerja dalam 24 jam lepas." : "Tiada kerja dalam 24 jam lepas. Agent bekerja bila bos minta atau skrip dijalankan."}</p>`;
  panel.classList.add("buka");
  panel.querySelector(".tutup").onclick = () => panel.classList.remove("buka");
}
cv.addEventListener("click", ev => {
  const r = cv.getBoundingClientRect(), mx = ev.clientX - r.left, my = ev.clientY - r.top;
  let best = null, jarak = 1e9;
  for (const nama of Object.keys(BINA)) {
    if (!A[nama]) continue;
    const [x0, y0, x1, y1] = BINA[nama].zon, [a, b] = P((x0 + x1) / 2, (y0 + y1) / 2, 1.2);
    const dd = Math.hypot(a - mx, b - my);
    if (dd < jarak) { jarak = dd; best = nama; }
  }
  if (best && jarak < TW * 3) buka(best);
});

const ticker = akar.querySelector(".bd-ticker");
const semua = D.flatMap(a => a.kerja.map(k => ({ ...k, nama: a.nama, ikon: a.ikon, warna: a.warna }))).sort((p, q) => q.masa.localeCompare(p.masa)).slice(0, 8);
let ti = 0;
function putarTicker() {
  if (!semua.length) { ticker.textContent = "Belum ada aktiviti direkod."; return; }
  const k = semua[ti++ % semua.length];
  ticker.innerHTML = `<span style="color:${k.warna}">${k.ikon} ${e(k.nama)}</span> · ${e(k.tindakan)} <span class="muted">· ${relatif(k.masa)}</span>`;
  ticker.classList.remove("masuk"); void ticker.offsetWidth; ticker.classList.add("masuk");
}

function bingkai(t) {
  lukisLatar(t); lukisTanah(); sediaObjek(t);
  for (const o of objek) o.f();
  requestAnimationFrame(bingkai);
}
binaLabel(); muat(); putarTicker(); setInterval(putarTicker, 4000);
window.addEventListener("resize", muat);
requestAnimationFrame(bingkai);
})();
