
// ---- Pembantu balasan: cadang jawapan, bos semak & tekan hantar sendiri ----
const HARI = ["Ahad", "Isnin", "Selasa", "Rabu", "Khamis", "Jumaat", "Sabtu"];
function tarikh(n) { const d = new Date(); d.setDate(d.getDate() + n); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`; }
function namaHari(n) { const d = new Date(); d.setDate(d.getDate() + n); if (d.getDay() === 0) d.setDate(d.getDate() + 1); return HARI[d.getDay()]; }
const RM = n => "RM" + (Number.isInteger(n) ? n : n.toFixed(2));
// Kesan hari/masa yang pemilik pilih, cth "isnin pukul 3 petang", "esok 10 pagi", "minggu depan"
function kesanMasa(teks) {
  let hari = null, label = "";
  const hs = ["ahad", "isnin", "selasa", "rabu", "khamis", "jumaat", "sabtu"];
  const h = hs.findIndex(x => new RegExp("\\b" + x).test(teks));
  if (/\blusa\b/.test(teks)) { hari = 2; label = "lusa"; }
  else if (/\besok\b|\bbesok\b|\btomorrow\b/.test(teks)) { hari = 1; label = "esok"; }
  else if (h >= 0) { hari = (h - new Date().getDay() + 7) % 7 || 7; if (/minggu depan/.test(teks)) hari += hari < 7 ? 7 : 0; label = HARI[h]; }
  else if (/hujung minggu|weekend/.test(teks)) { hari = (6 - new Date().getDay() + 7) % 7 || 7; label = "hujung minggu"; }
  else if (/minggu depan|next week/.test(teks)) { hari = 7; label = "minggu depan"; }
  else if (/bulan depan|next month/.test(teks)) { hari = 30; label = "bulan depan"; }
  else if (/\bhari ni\b|\bharini\b|\bhari ini\b|\btoday\b/.test(teks)) { hari = 0; label = "hari ini"; }
  const m = teks.match(/(?:pukul|jam|pkl)\s*(\d{1,2})(?:[:.](\d{2}))?\s*(pagi|tengah ?hari|petang|ptg|malam|pm|am)?|(\d{1,2})(?:[:.](\d{2}))?\s*(pagi|tengah ?hari|petang|ptg|malam|pm|am)\b/);
  let jam = "";
  if (m) { const j = m[1] || m[4], min = m[2] || m[5] || "00", w = m[3] || m[6] || ""; jam = `${j}:${min}${w ? " " + w.replace("ptg", "petang") : ""}`; }
  if (hari == null && !jam) return null;
  if (hari == null) hari = 0;
  return {hari, jam, label: `${label || namaHari(hari)} (${tarikh(hari)})${jam ? ", pukul " + jam : ""}`};
}
const SAYA = `${PENGIRIM.nama}, ${PENGIRIM.syarikat}`;
function pakejCadang(k) { return k.pakej || (parseInt(k.ulasan) >= 500 ? "Laman + Pesanan" : "Laman"); }
function senaraiPakej() { return PAKEJ.map((p, i) => `${i + 1}) ${p.nama}: ${RM(p.setup)} sekali + ${RM(p.bulan)}/bulan. ${p.isi}.`).join("\n"); }

const NIAT = [
  {id: "tolak", label: "Minta berhenti", re: /\b(stop|berhenti|tak berminat|tidak berminat|x berminat|xberminat|no thanks|not interested|jangan (mesej|hubungi|kacau|ganggu))/,
   peringkat: "Tolak/Senyap", susulan: null,
   balas: k => `Baik Tuan/Puan, terima kasih kerana memaklumkan. Saya tidak akan menghubungi lagi, dan contoh website ${k.nama} akan saya padam. Semoga kedai terus maju! 🙏\n\n${SAYA}`,
   nota: "Hormati permintaan ini (PDPA). Jangan hubungi lagi."},
  {id: "masa", label: "Beri masa / tarikh", uji: teks => !!kesanMasa(teks) && /(boleh|datang|jumpa|free|lapang|senang|ok|call|telefon|pitch|demo|tunjuk|bincang|mesej|contact|hubungi|nanti|lepas|selepas|after)/.test(teks),
   peringkat: "Demo/Jumpa", susulan: teks => kesanMasa(teks).hari, tugas: teks => [[`Hubungi semula seperti dijanji: ${kesanMasa(teks).label}`, "Kita", kesanMasa(teks).hari]],
   balas: (k, p, teks) => `Baik Tuan/Puan, terima kasih! Saya catat: ${kesanMasa(teks).label}.\n\nSaya akan bawa contoh website dan sistem pesanan ${k.nama}, ambil masa lebih kurang 15 minit sahaja. Kalau ada perubahan masa, mesej saja, saya ikut masa Tuan/Puan.\n\n${SAYA}`,
   nota: "Semak tarikh yang agent baca betul sebelum simpan. Sehari sebelum, hantar peringatan ringkas."},
  {id: "belum", label: "Belum sedia / sibuk", re: /(belum (sedia|ready|masa)|not ready|busy|sibuk|tak sempat|x sempat|xsempat|lain kali|lain masa|bukan sekarang|nanti dulu|lepas raya|kedai tengah)/,
   peringkat: null, susulan: 7,
   balas: k => `Faham Tuan/Puan, waktu berniaga memang sibuk. Tak ada masalah langsung.\n\nBila agaknya waktu yang lebih senang untuk saya tunjuk sekejap (15 minit sahaja)? Tuan/Puan pilih hari dan masa, contohnya waktu rehat petang atau hari kedai tutup. Saya ikut masa Tuan/Puan.\n\n${SAYA}`,
   nota: "Tunggu pemilik pilih masa. Jika tiada balasan, susulan sekali sahaja pada tarikh di bawah, kemudian berhenti."},
  {id: "mahal", label: "Kata mahal / minta kurang", re: /(mahal|bajet|budget|tak mampu|x mampu|xmampu|diskaun|discount|kurang sikit|murah sikit|nego|potong harga|tak lepas)/,
   peringkat: "Berminat", susulan: 3,
   balas: (k, p) => { const a = PAKEJ.find(x => x.nama === p) || PAKEJ[0];
     return `Faham Tuan/Puan, setiap sen penting untuk kedai. Ada beberapa cara untuk ringankan:\n\n• Mula dengan pakej ${PAKEJ[0].nama} dahulu (${RM(PAKEJ[0].setup)} + ${RM(PAKEJ[0].bulan)}/bulan), dan naik pakej bila-bila masa.\n• Tanpa bayaran pendahuluan: ${RM(0)} setup, ${RM(a.bulan + 30)}/bulan untuk 12 bulan (pakej ${a.nama}).\n• Cuba percuma 14 hari dahulu. Kalau tak sesuai, tak perlu bayar apa-apa.\n\nMana satu lebih sesuai untuk ${k.nama}? Kalau Tuan/Puan perlukan masa untuk fikir, beritahu saja bila waktu yang sesuai untuk saya hubungi semula.\n\n${SAYA}`; }},
  {id: "setuju", label: "Setuju / nak mula", re: /(ok jom|jom (buat|mula)|setuju|bolehlah|boleh la|nak buat|nak ambil|nak ambik|nak pakej|deal|proceed|kita mula|teruskan|confirm)/,
   peringkat: "Setuju & Deposit", susulan: 2, tugas: [["Hantar butiran bayaran deposit", "Kita", 0], ["Terima menu, harga & gambar", "Pemilik", 3]],
   balas: (k, p) => { const a = PAKEJ.find(x => x.nama === p) || PAKEJ[1];
     return `Alhamdulillah, terima kasih Tuan/Puan atas kepercayaan! Ringkasan:\n\n• Pakej: ${a.nama}\n• Setup: ${RM(a.setup)} (deposit 50% = ${RM(a.setup / 2)} untuk mula, baki selepas website live)\n• Bulanan: ${RM(a.bulan)}, bermula bulan selepas live\n• Siap dalam 3 hingga 5 hari bekerja selepas bahan lengkap\n\nUntuk mula, boleh hantar:\n1) Senarai menu dan harga (gambar menu pun boleh)\n2) Gambar makanan (gambar dari telefon pun boleh)\n3) Waktu operasi dan hari cuti\n4) Nombor WhatsApp untuk terima pesanan\n5) Bilangan meja\n\nButiran bayaran deposit saya hantar dalam mesej berasingan.\n\n${SAYA}`; },
   nota: "Hantar butiran bank/DuitNow anda sendiri. Pastikan harga dan tarikh siap memang anda setuju."},
  {id: "harga", label: "Tanya harga", re: /(harga|berapa(?! (lama|hari|minggu))|brp(?! (lama|hari))|price|caj|charge|\bkos\b|bayar|rm ?\d|pakej|package)/,
   peringkat: "Berminat", susulan: 2,
   balas: (k, p) => `Terima kasih bertanya, Tuan/Puan! Ada 3 pakej:\n\n${senaraiPakej()}\n\nTiada komisen untuk setiap pesanan. Untuk ${k.nama}, saya cadangkan pakej ${p}${p !== "Laman" ? ", sebab pelanggan ramai dan pesanan QR dari meja dapat kurangkan beban pelayan" : ""}.\n\nKalau Tuan/Puan nak, boleh mula dengan percubaan percuma 14 hari dulu, semua diuruskan di sini sahaja. Nak saya mulakan?\n\n${SAYA}`},
  {id: "demo", label: "Nak tengok / demo", re: /(jumpa|datang|demo|tunjuk|nak tengok|boleh tengok|meet|bila (free|boleh|nak)|singgah|call|telefon|tepon)/,
   peringkat: "Demo/Jumpa", susulan: 1, tugas: [["Hantar gambar demo app & website di WhatsApp", "Kita", 1]],
   balas: k => `Boleh, dengan senang hati! Tak perlu jumpa, saya tunjuk terus di sini. Saya hantar gambar website ${k.nama} dan cara pelanggan pesan dari meja sampai ke dapur.\n\nLepas tengok, kalau berkenan Tuan/Puan boleh terus cuba percuma 14 hari. Ada bahagian yang Tuan/Puan paling nak tengok dulu?\n\n${SAYA}`,
   nota: "Jalankan: python bina_demo.py <csv> --nombor N untuk demo bernama kedai ini."},
  {id: "siapa", label: "Tanya siapa kita / curiga", re: /(awak siapa|anda siapa|ni siapa|siapa (awak|anda|ni|you|kau)|scam|tipu|dari mana|dapat nombor|mana dapat|ssm|syarikat apa|company apa|betul ke)/,
   peringkat: null, susulan: 3,
   balas: k => `Maaf kerana tidak memperkenalkan diri dengan jelas. Saya ${PENGIRIM.nama} dari ${PENGIRIM.syarikat}. Kami bina website dan sistem pesanan untuk kedai makan sekitar Bangi.\n\nNombor Tuan/Puan saya dapat dari profil Google Maps ${k.nama}, yang dipaparkan untuk pelanggan. Contoh website itu kami buat percuma, dan tiada bayaran apa-apa kecuali Tuan/Puan setuju.\n\nKalau tidak mahu dihubungi lagi, balas STOP dan saya akan padam nombor ini.`,
   nota: "Tambah nombor SSM dalam jawapan ini selepas perniagaan didaftarkan."},
  {id: "sosial", label: "Dah ada FB/IG/Grab", re: /(facebook|\bfb\b|instagram|\big\b|tiktok|grab ?food|foodpanda|food panda|shopee ?food|dah ada (page|website|web))/,
   peringkat: "Berminat", susulan: 3,
   balas: k => `Betul Tuan/Puan, FB/IG memang bagus untuk promosi. Website kami tambah apa yang FB tak boleh buat:\n\n• Menu dan harga terus dibuka tanpa perlu login\n• Pelanggan pesan dari meja guna QR, terus masuk ke dapur\n• Tiada komisen setiap pesanan macam platform penghantaran\n• Pautan boleh diletak di Google Maps dan bio IG\n\nNak saya tunjuk contoh untuk ${k.nama} secara ringkas?\n\n${SAYA}`},
  {id: "teknikal", label: "Soalan teknikal", re: /(domain|hosting|update|tukar (menu|harga)|berapa (hari|lama)|bila siap|siapa urus|order|pesan|\bqr\b|\bpos\b|sistem|\bapps?\b|aplikasi|printer|resit|bayaran online|duitnow)/,
   peringkat: "Berminat", susulan: 2,
   balas: (k, p, teks) => { const j = [];
     if (/domain|hosting/.test(teks)) j.push("Domain (contohnya namakedai.com.my) dan hosting kami uruskan. Termasuk dalam yuran bulanan.");
     if (/update|tukar/.test(teks)) j.push("Tukar menu atau harga: Tuan/Puan boleh tukar sendiri dalam papan pemilik, atau WhatsApp kami dan siap dalam 24 jam.");
     if (/hari|lama|siap/.test(teks)) j.push("Siap dalam 3 hingga 5 hari bekerja selepas menu dan gambar diterima.");
     if (/order|pesan|qr|pos|sistem|app|aplikasi/.test(teks)) j.push("Pelanggan imbas QR di meja, pilih menu, dan pesanan terus masuk ke skrin dapur. Pelayan pun boleh ambil pesanan walk-in guna telefon. Pemilik nampak jualan harian dari telefon.");
     if (/printer|resit/.test(teks)) j.push("Cetak resit dan tiket dapur guna printer Bluetooth kecil (ada dalam pakej Kedai Penuh).");
     if (/duitnow|bayaran online/.test(teks)) j.push("Pelanggan boleh bayar tunai atau DuitNow QR kedai sendiri. Duit terus masuk ke akaun kedai.");
     return `Soalan yang bagus, Tuan/Puan.\n\n${(j.length ? j : ["Boleh terangkan sedikit lagi? Saya nak pastikan jawapan saya tepat."]).map(x => "• " + x).join("\n")}\n\nAda apa-apa lagi yang Tuan/Puan nak tahu?\n\n${SAYA}`; }},
  {id: "fikir", label: "Nak fikir dulu", re: /(fikir|nanti|bincang|tanya (suami|isteri|wife|partner|boss|bos|abang|kakak)|partner|tengok dulu|tgk dulu|later|consider|tunggu)/,
   peringkat: null, susulan: 4,
   nota: "Jika pemilik tidak pilih masa, susulan sekali sahaja pada tarikh di bawah.",
   balas: k => `Takpe Tuan/Puan, tak ada paksaan. Silakan bincang dahulu. Saya simpan contoh website ${k.nama} selama 2 minggu.\n\nBila waktu yang sesuai untuk saya hubungi semula? Kalau perlu, saya boleh hantar ringkasan dan gambar contoh untuk Tuan/Puan kongsi dengan rakan kongsi.\n\n${SAYA}`},
  {id: "tolak2", label: "Tak nak", re: /(tak nak|taknak|x nak|xnak|tak perlu|x perlu|tak payah|x payah|no\b|tidak)/,
   peringkat: "Tolak/Senyap", susulan: null,
   balas: k => `Baik Tuan/Puan, terima kasih atas masa. Saya tak akan ganggu lagi. Kalau satu hari nanti perlukan website atau sistem pesanan, mesej saja. Semoga ${k.nama} terus maju! 🙏\n\n${SAYA}`},
  {id: "terima", label: "Ucap terima kasih / ok", re: /(terima kasih|\btq\b|thanks|thank you|\bok\b|okay|baik|noted|👍)/,
   peringkat: "Dihubungi", susulan: 3,
   balas: k => `Sama-sama Tuan/Puan! Kalau ada soalan tentang website atau sistem pesanan untuk ${k.nama}, mesej saja bila-bila masa. 🙂\n\n${SAYA}`},
];
const LAIN = {id: "lain", label: "Tidak pasti", peringkat: null, susulan: 2,
  balas: k => `Terima kasih atas balasan, Tuan/Puan. Boleh saya tahu lebih lanjut supaya saya boleh bantu dengan tepat?\n\n${SAYA}`,
  nota: "Agent tidak pasti maksud mesej ini. Tulis jawapan sendiri, atau tampal mesej ini kepada Claude."};

let BAL = null;
function naik(k, baru) { return baru && baru !== k.peringkat && (baru === "Tolak/Senyap" || PERINGKAT.indexOf(baru) > PERINGKAT.indexOf(k.peringkat)); }
const susulanOf = n => typeof n.susulan === "function" ? n.susulan(BAL.teks) : n.susulan;
const tugasOf = n => typeof n.tugas === "function" ? n.tugas(BAL.teks) : (n.tugas || []);
// Tangga closing: satu langkah kecil seterusnya ikut peringkat, tanpa mendesak
const LANGKAH = {"Baru": "Hantar mesej pertama dengan gambar mockup.", "Dihubungi": "Tunggu balasan. Susulan sekali sahaja selepas 3 hari.",
  "Berminat": "Hantar gambar contoh, cadangkan satu pakej, tawar percubaan 14 hari. Semua dalam chat, tanpa jumpa.", "Demo/Jumpa": "Selepas pemilik tengok contoh, beri ringkasan tawaran dan minta deposit atau mula percubaan.",
  "Setuju & Deposit": "Hantar butiran deposit dan senarai bahan.", "Kumpul Bahan": "Ingatkan bahan yang belum diterima, secara mesra.",
  "Bina": "Kongsi pratonton apabila siap 80%.", "Semakan Pemilik": "Minta kelulusan akhir dan tarikh live.",
  "Live": "Latih staf, terima baki, minta pemilik letak pautan di Google Maps.", "Langganan Aktif": "Hantar laporan bulanan dan tanya kepuasan.",
  "Tolak/Senyap": "Jangan hubungi lagi kecuali pemilik yang mulakan."};
function waNo(t) { let d = String(t || "").replace(/\D/g, ""); if (d.startsWith("0")) d = "6" + d; return /^601/.test(d) ? d : null; }
function analisis() {
  const masuk = document.getElementById("b-masuk").value.trim(); if (!masuk) return;
  const teks = masuk.toLowerCase(), k = D.kedai[pilih];
  const jumpa = NIAT.filter(n => n.uji ? n.uji(teks) : n.re.test(teks));
  const disebut = /penuh|lengkap|full/.test(teks) ? "Kedai Penuh" : /pesan|order|\bqr\b/.test(teks) ? "Laman + Pesanan" : /asas|basic|website (je|sahaja|saja)|laman sahaja/.test(teks) ? "Laman" : null;
  BAL = {masuk, teks, niat: jumpa.length ? jumpa : [LAIN], pilih: 0, pakej: disebut || pakejCadang(k)};
  lukisBalas();
}
function lukisBalas() {
  const el = document.getElementById("b-hasil"), k = D.kedai[pilih];
  if (!BAL) { el.innerHTML = ""; return; }
  const n = BAL.niat[BAL.pilih], jawapan = n.balas(k, BAL.pakej, BAL.teks), sus = susulanOf(n), tgs = tugasOf(n);
  const tindakan = [];
  if (naik(k, n.peringkat)) tindakan.push(`Peringkat: ${k.peringkat} → <b>${n.peringkat}</b>`);
  tindakan.push(sus == null ? "Susulan: <b>dibuang</b>" : `Susulan: <b>${tarikh(sus)}</b>`);
  for (const [t, s, h] of tgs) tindakan.push(`Tugasan: ${t} (${s}, ${tarikh(h)})`);
  const wa = waNo(k.telefon);
  el.innerHTML = `<div class="bal">
    <div class="muted">Agent kesan: ${BAL.niat.map((x, i) => `<button class="cip ${i === BAL.pilih ? "on" : ""}" onclick="BAL.pilih=${i};lukisBalas()">${x.label}</button>`).join(" ")}</div>
    ${["harga", "setuju", "mahal"].includes(n.id) ? `<div style="margin-top:8px"><span class="muted">Pakej dalam jawapan:</span>
      <select style="width:auto" onchange="BAL.pakej=this.value;lukisBalas()">${PAKEJ.map(p => `<option ${p.nama === BAL.pakej ? "selected" : ""}>${p.nama}</option>`).join("")}</select></div>` : ""}
    <textarea id="b-keluar" rows="10" style="margin-top:8px">${esc(jawapan)}</textarea>
    ${n.nota ? `<p class="amaran">⚠️ ${esc(n.nota)}</p>` : ""}
    <p class="muted" style="margin:6px 0">Cadangan tindakan: ${tindakan.join(" · ")}</p>
    <div style="display:flex;gap:6px;flex-wrap:wrap">
      <button onclick="salinBalas(this)">📋 Salin</button>
      ${wa ? `<button style="background:#25d366;color:#fff" onclick="bukaWa('${wa}')">Buka draf WhatsApp</button>` : `<span class="muted">Talian tetap: tiada WhatsApp, telefon sahaja.</span>`}
      <button class="u" onclick="guna()">✔ Simpan ke log & kemas kini</button>
    </div>
    <p class="muted" style="margin-top:6px">Tiada mesej dihantar dari sini. WhatsApp hanya membuka draf; anda baca dan tekan hantar sendiri.</p></div>`;
}
function salinBalas(b) { navigator.clipboard.writeText(document.getElementById("b-keluar").value).then(() => { b.textContent = "✓ Disalin"; }); }
function bukaWa(no) { window.open(`https://wa.me/${no}?text=${encodeURIComponent(document.getElementById("b-keluar").value)}`, "_blank"); }
function guna() {
  const k = D.kedai[pilih], n = BAL.niat[BAL.pilih], keluar = document.getElementById("b-keluar").value;
  k.log.push({tarikh: hariIni(), teks: `Pemilik: "${BAL.masuk}"`});
  k.log.push({tarikh: hariIni(), teks: `Jawapan kita (${n.label}): "${keluar.slice(0, 160)}${keluar.length > 160 ? "…" : ""}"`});
  if (naik(k, n.peringkat)) { k.log.push({tarikh: hariIni(), teks: `Peringkat: ${k.peringkat} → ${n.peringkat}`}); k.peringkat = n.peringkat; }
  const sus = susulanOf(n); k.susulan = sus == null ? "" : tarikh(sus);
  if (["harga", "setuju", "mahal"].includes(n.id) && !k.pakej) k.pakej = BAL.pakej;
  if (n.id === "setuju") { const a = PAKEJ.find(x => x.nama === BAL.pakej); if (a) { k.pakej = a.nama; k.harga = String(a.bulan); } k.semak["Setuju pakej & harga"] = true; }
  if (n.id === "demo") k.semak["Demo/jumpa pemilik"] = true;
  for (const [t, s, h] of tugasOf(n)) if (!k.tugas.some(x => x.teks === t && !x.siap)) k.tugas.push({teks: t, siapa: s, tarikh: tarikh(h), siap: false});
  BAL = null; simpan();
}
