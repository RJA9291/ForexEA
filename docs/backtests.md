# Keputusan backtest

## 2026-11-20 — XauTrendPullback v1 (checkpoint TP), XAUUSD M15

Broker: InstaForex demo (`InstaForex-Server`). Tempoh: 2025-11-20 → 2026-11-20. Model: 1-minute OHLC (bukan real ticks).
Spec simbol: **saiz kontrak 500 auns/lot** (0.01 lot = $5 setiap $1 pergerakan), lot minimum 0.01, spread 80 point ($0.80), stops level 80.
Had spread EA dinaikkan ke 100 point untuk ujian ini (60 asal menyekat semua trade).

| Deposit | Trade | Keputusan |
|---|---|---|
| $100 | 0 | Tiada trade. 381 setup dilangkau sebab rugi 0.01 lot pada SL > 10% akaun |
| $10,000 (risiko 1%) | 150 | Baki akhir **$10,826.15 (+8.3%)** |

Butiran $10,000 (dikira dari log tester; untung kasar sebelum kos ialah $1,234.50, beza dengan baki akhir ialah kos dagangan):

| Metrik | Nilai |
|---|---|
| Kalah penuh (SL asal) | 75 |
| Tutup di breakeven (selepas TP1) | 40 |
| Tutup dengan untung dikunci (TP2/TP3) | 27 |
| Sampai Final TP (4R) | 8 |
| Profit factor (sebelum kos) | 1.17 |
| Max drawdown (baki tertutup) | 11.9% |
| Kalah berturut-turut terpanjang | 6 |
| Jarak SL | min $4.12, median $16.06, max $161.85 |

### Kesimpulan
- Strategi ada kelebihan kecil dalam tempoh ini, tapi nipis (PF 1.17 sebelum kos). Ini satu tempoh dan satu model sahaja; belum diuji dengan real ticks atau tempoh lain.
- Dengan kontrak 500 auns InstaForex, median SL $16 = **$80 rugi untuk 0.01 lot**. Akaun $100 tak boleh jalankan strategi ini dengan selamat.
- Daripada 21,000+ penilaian M15, kebanyakan berhenti di "tiada impulse sah" (14,690) — penapis struktur sangat ketat.

Konfigurasi: `tester/backtest_1y.ini` ($100), `tester/backtest_1y_10k.ini` ($10,000).

## 2026-11-21 — XauScalper v1, XAUUSD M5

Tempoh: 2026-08-20 → 2026-11-20. Model: **Every tick (dijana dari M1)** — real ticks InstaForex gagal dimuat turun (server hantar data kosong, sambungan terputus selepas 2 jam).

| Deposit | Trade | Keputusan |
|---|---|---|
| $100 | 0 | Tiada trade: 132 setup dilangkau (0.01 lot > 10% risiko), 269 SL > 60 pip |
| $10,000 (risiko 1%) | 58 | Baki akhir **$8,120.20 (−18.8%)**. **Kill switch aktif 2026-10-14** (ekuiti −20% dari puncak $10,176.75); tiada trade selepas itu |

Pecahan 58 trade ($10,000):

| Keluar | Bilangan |
|---|---|
| Kalah penuh (SL asal) | 37 |
| Time stop (rugi) | 1 |
| Breakeven selepas TP1 | 13 |
| Untung dikunci (TP2/TP3) | 5 |
| Final TP (4R) | 2 |

Jarak SL: min 33, median 50, max 60 pip. Spread 8 pip = ~16% daripada SL median.

### Kesimpulan
- Versi ini **rugi**: 38 kalah daripada 58 (66%), dan checkpoint tak cukup untuk menampung.
- Peraturan escape berfungsi seperti direka: losing streak hentikan 81 penilaian, kill switch hentikan EA sebelum kerugian melebihi 20%.
- Jangan jalankan versi ini di akaun sebenar. Perlu reka semula entry (contoh: penapis sesi London–NY sahaja, SL lebih ketat dengan broker spread rendah) dan uji semula.

## 2026-11-21 — XauScalper v2 (reka semula), perbandingan variasi

Model: Every tick (dijana dari M1). Deposit $10,000, risiko 1%, kill switch dimatikan supaya setiap variasi diukur sepanjang tempoh.
Skrip: `tester/run_scalper_variants.ps1`. Nota: Strategy Tester guna semula input run sebelumnya untuk input yang tak dinyatakan — skrip kini nyatakan semua input yang diuji.

| Variasi | ADX ≥22 | HA kuat | Sesi (server) | SL swing / maks | 3 bulan (Ogos–Nov 2026) | 1 tahun (Nov 2025–Nov 2026) |
|---|---|---|---|---|---|---|
| A v2 default | ya | ya | 15–19 | 3 / 45 pip | 1 trade, −0.9% | 1 trade, −0.9% |
| B tanpa ADX | tidak | ya | 15–19 | 3 / 45 | 1 trade, −0.9% | 1 trade, −0.9% |
| C tanpa HA kuat | ya | tidak | 15–19 | 3 / 45 | 6 trade, −2.7% | 17 trade, −7.5% |
| D sesi luas | ya | ya | 9–21 | 3 / 45 | 4 trade, −1.7% | 12 trade, −1.6% |
| E tetapan v1 | tidak | tidak | 9–21 | 5 / 60 | 112 trade, −24.6% | 357 trade, −47.4% |

### Kesimpulan
- **Tiada variasi yang untung.** Penapis v2 kurangkan kerugian hanya dengan mengurangkan bilangan trade, bukan dengan memilih trade yang lebih baik.
- Entry "pullback EMA20 + flip Heikin Ashi" tiada kelebihan pada kos InstaForex (spread 8 pip). Menambah lebih banyak penapis pada entry ini berisiko curve-fitting.
- Ujian out-of-sample tidak dijalankan kerana tiada variasi yang layak.

## 2026-11-21 — XauLondonBreakout v1, XAUUSD M5

Peraturan dari [mql5.com/en/blogs/post/777540](https://www.mql5.com/en/blogs/post/777540): julat Asia 03:00–08:00 server, buy/sell stop OCO pada 08:00 (+5 pip), SL hujung bertentangan (maks 0.6% harga), TP 2.5R, BE pada 1.5R, tutup 21:00, satu trade sehari, langkau julat <0.30% atau >1.60%.
Tempoh 2024-01-02 → 2026-11-20. Model: Every tick (dijana dari M1). Spread 80 point. Kill switch dimatikan untuk ukuran penuh.

| Deposit | Trade | Keputusan |
|---|---|---|
| $100 | 0 | 551 hari dilangkau: rugi 0.01 lot pada SL > 10% akaun (kontrak 500 auns) |
| $10,000 (risiko 1%) | 543 | Baki akhir **$16,856.98 (+68.6%)**, max drawdown (baki tertutup) **23.7%** |

| Tahun | Trade | Win rate | Net | PF |
|---|---|---|---|---|
| 2024 | 166 | 48.2% | +$642.00 | 1.12 |
| 2025 | 194 | 44.8% | +$1,385.48 | 1.15 |
| 2026 (hingga 20 Nov) | 183 | 49.7% | +$4,829.50 | 1.46 |

Hari dilangkau: julat sempit 69, julat lebar 51, harga terlalu dekat hujung julat (dalam stops level broker) 57, harga dah keluar julat pada 08:00 18.

### Kesimpulan
- Untung dalam ketiga-tiga tahun, tapi 2024–2025 nipis (PF 1.12–1.15); sebahagian besar untung datang dari 2026. Ini selari dengan kajian lain yang dapati strategi ini tak stabil merentasi tempoh.
- Drawdown 23.7% pada risiko 1% — risiko 0.5% lebih munasabah untuk permulaan.
- Belum diuji dengan real ticks (data tick InstaForex gagal dimuat turun) dan tanpa slippage sebenar semasa breakout.

## 2026-11-22 — London Breakout mengikut regime pasaran

Pengelas regime: `Include/XauRegime.mqh` (sama dalam backtest dan Signal Engine), dinilai pada 08:00 server dengan bar yang dah tutup.
HIGH_VOL = ATR D1 > 1.5× purata 100 hari; TREND_UP/DOWN = ADX H4 ≥ 25 + susunan EMA50/200 + harga di sebelah EMA50; RANGING = ADX H4 < 20; MIXED = selain itu.
Backtest yang sama seperti di atas (2024-01-02 → 2026-11-20, $10,000, risiko 1%, baki akhir $16,856.98 — tak berubah).

| Regime | Trade | Win | PF semua | PF 2024–25 | PF 2026 | Kesimpulan |
|---|---|---|---|---|---|---|
| RANGING | 78 | 53.8% | 1.90 | 1.11 (51) | 3.64 (27) | Untung dalam kedua-dua tempoh |
| MIXED | 178 | 50.6% | 1.26 | 1.07 (112) | 1.47 (66) | Untung dalam kedua-dua tempoh |
| TREND_UP | 168 | 37.5% | **0.82** | **0.79** (140) | **0.91** (28) | **Rugi dalam kedua-dua tempoh** (−$1,699) |
| HIGH_VOL | 57 | 59.6% | 2.10 | 3.69 (45) | 0.50 (12) | Tak konsisten |
| TREND_DOWN | 62 | 46.8% | 1.45 | 0.68 (12) | 1.57 (50) | Tak konsisten |

(Nombor dalam kurungan = bilangan trade.)

### Kesimpulan
- TREND_UP ialah satu-satunya regime yang rugi secara konsisten. Tanpa hari TREND_UP, untung bersih akan menjadi lebih kurang +$8,556 atas 375 trade — tapi ini dikira selepas melihat data, jadi anggap ia hipotesis untuk diuji ke hadapan, bukan fakta.
- Signal Engine kini menanda hari TREND_UP sebagai "sejarah lebih baik langkau" dan memaparkan statistik regime dalam app. Ia tak menyekat signal; keputusan kekal pada pengguna.
- HIGH_VOL dan TREND_DOWN mempunyai sampel kecil dalam satu tempoh, jadi tiada kesimpulan.

## 2026-11-22 — Peraturan escape untuk London Breakout

Sama seperti asas (2024-01-02 → 2026-11-20, $10,000, risiko 1%, kill switch dimatikan). Escape hanya bertindak sebelum SL dipindah ke breakeven. Skrip: `tester/run_london_escape.ps1`.

| Variasi | Peraturan | Baki akhir | Untung | Max DD |
|---|---|---|---|---|
| Tanpa escape | SL / TP 2.5R / BE 1.5R / tutup 21:00 | $16,856.98 | **+$6,856.98** | 23.7% |
| A. Breakout gagal | Keluar bila M15 tutup semula dalam julat Asia | $9,969.60 | **−$30.40** | 11.5% |
| B. Time stop | Keluar jika < 0.5R selepas 3 jam | $10,636.50 | **+$636.50** | 28.3% |
| C. Stop-and-reverse | A, kemudian buka arah bertentangan sekali | $1,028.13 | **−$8,971.87** | 89.7% |

- **A** tercetus pada 484 daripada 543 trade: hampir setiap breakout emas kembali ke julat seketika sebelum bergerak. Keluar awal memotong trade yang akhirnya menang (win rate jatuh ke ~10%).
- **C** menggandakan kerugian: arah terbalik juga kembali melawan.
- **B** (diuji semula 2026-11-22 dengan komputer berjaga) tercetus pada 404 trade. PF 0.92 (2024), 1.20 (2025), 0.98 (2026): breakout emas sering mengambil masa lebih 3 jam untuk bergerak, jadi time stop memotong pemenang lewat. Drawdown juga lebih teruk (28.3%).

### Kesimpulan
- Jangan guna escape A, B atau C. Peraturan asal (biarkan SL/TP/BE bekerja) jauh lebih baik.
- Amaran "breakout gagal" telah dibuang dari Signal Engine dan app kerana mengikutnya merugikan.
- Tiada syarat 5 ("kualiti breakout") untuk Clearance Gate: tiada peraturan escape yang lulus ujian.

## 2026-11-23 — Strategy Lab: BBMA dan Support/Resistance

EA: `Experts/XauStrategyLab.mq5` (statistik dari `Include/XauStats.mqh`), runner `tester/run_strategy_lab.ps1`.
Peraturan sama untuk semua: risiko 1%, TP 2R, BE pada 1R, maks 2 trade sehari, 08:00–21:00 server, $10,000, 2024-01-02 → 2026-11-20.
BBMA guna peraturan komuniti (BB 20/2, LWMA 5/10 high/low, EMA50, H1) — tiada spesifikasi rasmi bertulis.

| Strategi | Trade | 2024 PF | 2025 PF | 2026 PF | Untung | Max DD |
|---|---|---|---|---|---|---|
| BBMA Reentry (H1, ikut trend) | 317 | 0.56 | 0.96 | 1.14 | **−$2,910** | 37.7% |
| BBMA Extreme (H1, lawan trend) | 191 | 0.54 | 0.81 | 3.39 (15 trade) | **−$2,099** | 28.1% |
| S/R bounce (M15, PDH/PDL + $50) | 551 | 0.62 | 0.55 | 0.91 | **−$6,909** | 70.0% |

- Tiada regime yang untung secara konsisten dalam kedua-dua tempoh dengan sampel yang munasabah (BBMA Extreme HIGH_VOL: 14 trade, semuanya 2024–25).
- Bilangan trade 2026 kecil kerana ekuiti dah jatuh: dengan kontrak 500 auns InstaForex, risiko 1% bawah lot minimum 0.01 ("lot below minimum": Reentry 233, Extreme 128, S/R 1,072). Jadi PF 2026 tidak boleh dipercayai; 2024–2025 sudah cukup jelas negatif.

### Kesimpulan
- Ketiga-tiga strategi **tidak lulus** dan tidak dimasukkan ke dalam signal.
- London Breakout kekal satu-satunya strategi yang lulus.

## 2026-11-23 — Tokmat Shadow Entry

Dikod dari nota kursus pengguna ("Teknik Rahsia Shadow Entry" dan e-book): zon SnR = shadow candle swing D1/H4; bila
M5 menyentuh zon, tunggu tutup melepasi dua swing high (buy) / dua swing low (sell) M5, kemudian masuk pada pullback ke
paras itu. SL di luar titik ekstrem sejak sentuhan zon (20–80 pip), TP 2R, BE 1R, risiko 1%, tanpa martingale/full margin.
"Pattern rahsia" tidak diperincikan dalam nota, jadi peraturan "pecah 2 level + pullback" dari Easy Setup digunakan.

| Tahun | Trade | Win | PF | Untung |
|---|---|---|---|---|
| 2024 | 337 | 42.4% | 0.79 | −$3,184.83 |
| 2025 | 185 | 36.2% | 0.53 | −$2,279.01 |
| 2026 | 51 | 13.7% | 0.10 | −$1,205.72 |
| **Jumlah** | 573 | | | **−$6,669.56**, max DD 67.9% |

- Mengikut regime: hanya HIGH_VOL positif (2024–25: 28 trade, PF 1.99; 2026: 4 trade) — sampel terlalu kecil.
- 5,915 kali struktur "pecah 2 level"; 2,828 setup di luar sesi/had harian; 1,461 dilangkau kerana SL > 80 pip.

### Kesimpulan
- Versi yang diuji **tidak lulus**; tidak dimasukkan ke dalam signal.
- Keputusan ini untuk tafsiran kod di atas, bukan semestinya untuk cara guru mengajar secara visual.

### Variasi Tokmat (ditetapkan sebelum diuji)

Syarat lulus: PF > 1 dalam 2024–25 **dan** 2026, dengan ≥ 30 trade pada 2026. Peraturan lain sama seperti di atas.

| Variasi | Trade | PF 2024 | PF 2025 | PF 2026 (trade) | Untung | Max DD | Lulus? |
|---|---|---|---|---|---|---|---|
| Asal (M5, SL 20–80, TP 2R) | 573 | 0.79 | 0.53 | 0.10 (51) | −$6,670 | 67.9% | Tidak |
| TP 3R | 558 | 0.77 | 0.57 | 0.09 (54) | −$6,599 | 66.0% | Tidak |
| SL 30–50 pip | 338 | 0.91 | 0.44 | 0.14 (19) | −$3,995 | 42.6% | Tidak |
| SL 30–50 + TP 3R | 330 | 0.87 | 0.47 | 0.20 (19) | −$4,048 | 41.0% | Tidak |
| Sepanjang hari (tiada had sesi) | 720 | 0.66 | 0.72 | 0.40 (55) | −$7,274 | 73.4% | Tidak |
| M1, SL 30–50 | 1,096 | 0.71 | 0.61 | 0.64 (232) | −$8,514 | 86.2% | Tidak |

- Tiada variasi yang lulus. PF bawah 1 dalam setiap tahun bagi setiap variasi.
- Varian M1 (sampel terbesar, 232 trade pada 2026) paling jelas: PF 0.64–0.71 sepanjang tiga tahun.
- Regime HIGH_VOL kadang-kadang positif dalam 2024–25 tetapi hampir tiada trade pada 2026; tidak boleh disahkan.

## 2026-11-24 — Berapa banyak kerugian scalping datang dari spread?

Trade sedia ada dikira semula seolah-olah spread lebih rendah (`tester/spread_sensitivity.py`): setiap trade
menjimatkan (0.80 − spread) dalam harga. Slippage dan komisen akaun raw tidak dikira.

| Strategi (log) | SL median | PF @ $0.80 (InstaForex) | @ $0.40 | @ $0.20 | @ $0.10 |
|---|---|---|---|---|---|
| Scalper v1, M5 (357 trade, 1 tahun) | 50 pip | 0.65 | 0.77 | 0.85 | 0.89 |
| Tokmat M1, SL 30–50 (1,096 trade) | 30 pip | 0.66 | 0.84 | 0.95 | 1.01 |
| Tokmat M5 asal (573 trade) | 55 pip | 0.63 | 0.75 | 0.81 | 0.85 |

### Kesimpulan
- Spread InstaForex menyumbang sebahagian besar kerugian scalping: SL kecil (30–50 pip) membayar 16–27% daripada SL sebagai spread.
- Tetapi spread rendah sahaja **tidak cukup**: walaupun pada $0.10, PF hanya 0.85–1.01 (hampir pulang modal, sebelum komisen).
- Untuk scalping M5 yang menguntungkan, perlu kedua-duanya: broker kos rendah **dan** strategi yang ada edge.

## 2026-12-13 — XauSma200 v1 (trend harian, beli sahaja)

EA: `Experts/XauSma200.mq5`, runner `tester/run_sma200.ps1`. Pegang emas bila tutup D1 semalam di atas SMA200, kosong bila di bawah.
Saiz: sasaran volatiliti 10% setahun, nilai posisi maksimum 1× ekuiti. Tanpa SL secara default; kill switch 20%.
Tempoh 2022-01-03 → 2026-12-11, model 1-minute OHLC. Swap long broker: −327, mod "points" (= $3.27 seauns semalam, ~32% setahun
pada harga $3,730). Tester guna swap semasa untuk seluruh tempoh, jadi beban pada tahun-tahun harga rendah dibesarkan.

| Ujian | Keputusan bersih | Swap | Nota |
|---|---|---|---|
| $10,000 | −$465 | −$343 | Hanya 2 trade; 885 hari dilangkau kerana 0.01 lot (5 auns) melebihi saiz sasaran |
| $100,000 | −$19,899 | −$23,021 | Kill switch aktif 2023-06-29 |
| $100,000 + SL kecemasan 15% | −$19,899 | −$23,021 | SL tak pernah tercetus |
| $100,000 tanpa kill switch (diagnostik) | −$51,066 | −$124,538 | 10 trade, max drawdown terapung 52.8% |

### Kesimpulan
- **Tidak lulus** dengan swap yang dilaporkan broker. Sebelum swap, ujian diagnostik ialah +$73,472: swap memakan semua untung.
- Nilai −327 belum disahkan. Kalau ia sebenarnya dolar setiap lot (~6% setahun, kadar yang lebih lazim), anggaran kasar ialah
  +$48,600 untuk ujian diagnostik (swap ÷ 5, saiz posisi tidak dikira semula). Sahkan dengan satu posisi demo 0.01 lot yang
  dipegang semalaman: swap kira-kira −$16.35 bermaksud "points"; kira-kira −$3.27 bermaksud dolar setiap lot.
- Tempoh ini ialah pasaran menaik emas yang kuat, jadi hasil sebelum swap pun tidak boleh dianggap biasa.

## 2026-12-13 — London Breakout v1.10: penapis news, had rugi harian, dan tahun 2022–2023

Tetapan sama seperti asas (every tick dari M1, risiko 1%, kill switch dimatikan). Skrip: `tester/run_london_news.ps1`. Kriteria ditetapkan sebelum ujian: penapis hanya dihidupkan jika membantu dalam **kedua-dua** tempoh.
Utama = 2024-01-02 → 2026-11-20. Luar sampel = 2022–2023 (order pertama Julai 2022, jadi lebih kurang 18 bulan), belum pernah digunakan untuk strategi ini.
News = NFP, CPI, FOMC; bertindak 30 minit sebelum. Versi asas menghasilkan semula $16,856.98.

| Variasi ($10,000) | Utama: net | Utama: DD | 2022–2023: net | 2022–2023: DD |
|---|---|---|---|---|
| Asas | +$6,856.98 | 23.7% | **−$489.48** | 10.9% |
| News: batal pending sahaja | +$7,283.28 | 21.6% | −$701.98 | 12.9% |
| News: batal + tutup trade | +$6,076.68 | 21.4% | −$873.28 | 14.1% |
| News: langkau hari news | +$6,748.43 | 19.5% | −$649.63 | 12.8% |
| Had rugi harian 3% | +$6,856.98 (tak tercetus) | 23.7% | −$489.48 (tak tercetus) | 10.9% |

| Variasi ($1,000, lot minimum dipaksa) | Utama: net | Utama: DD | 2022–2023: net | 2022–2023: DD |
|---|---|---|---|---|
| Asas | +$3,470.43 | 70.7% | −$481.57 | 67.7% |
| Had rugi harian 3% | −$545.30 | 58.4% | −$630.07 | 67.4% |

### Kesimpulan
- Tiada penapis news lulus: semuanya mengurangkan DD dalam tempoh utama tetapi menambah rugi dan DD dalam 2022–2023. "Batal pending" hanya menyentuh 9 hari dalam kedua-dua tempoh, jadi bezanya mungkin kebetulan. `InpNewsMode` dan `InpMaxDailyLossPct` kekal mati secara default.
- Had 3% tak pernah tercetus pada risiko 1% dan satu trade sehari. Pada $1,000 ia memotong trade sebelum SL dan memusnahkan hasil.
- **Strategi asas rugi dalam tempoh luar sampel** (PF 1.01 pada 2022, 0.88 pada 2023). Status "lulus" sebelum ini bergantung kepada 2024–2026, terutama 2026.
- Kalendar MT5 memberi semua tarikh pada offset server semasa, jadi waktu musim panas lampau tersasar sejam. `Include/XauNewsTable.mqh` menyimpan UTC; disemak dengan lonjakan harga M15.
- Laluan live (kalendar MT5 terus) belum diuji; tester hanya menggunakan jadual.

## 2026-12-16 — Strategy Lab: tiga teknik VWAP (reel Drysdale Trading Group)

Sumber: tiga reel Facebook yang dikongsi pengguna (reel keempat tidak dapat dibuka). EA `Experts/XauStrategyLab.mq5` v1.10 (strategi 5–7), runner `tester/run_vwap_lab.ps1`. M5, every tick, $10,000, risiko 1%, maks 2 trade sehari, 08:00–21:00 server.
VWAP sesi bermula 00:00 server dan ditimbang dengan tick volume, kerana emas spot tiada volume sebenar. Reel itu menggunakan niaga hadapan indeks AS.
Kriteria ditetapkan sebelum ujian: untung dan PF > 1 dalam **kedua-dua** tempoh, sekurang-kurangnya 30 trade setiap tempoh.

| Strategi | Peraturan | 2024-01 → 2026-11 | 2022–2023 |
|---|---|---|---|
| Fade breakout gagal | Bar M5 cucuk high/low sejam lepas tetapi tutup balik; TP = VWAP (≥ 1R) | **−$8,535**, PF 0.61/0.60, DD 86.6% | **−$8,830**, PF 0.52/0.60, DD 88.9% |
| Anchored VWAP pullback | Anchor pada bar impuls (≥ 2.5 ATR M5, badan ≥ 70%); masuk bila pullback sentuh AVWAP dan tutup semula; TP 2R, BE 1R | **−$744**, PF 0.85/1.30/0.71, DD 17.3% | **−$2,887**, PF 0.64/0.67, DD 31.6% |
| Rejection band VWAP | Sesi mendatar (VWAP gerak < 0.25σ sejam), sumbu ≥ 50% tembus band 2σ dan tutup ke dalam; TP = VWAP (≥ 1R) | **−$7,928**, PF 0.52/0.42, DD 79.7% | **−$6,421**, PF 0.45/0.54, DD 64.7% |

PF disenaraikan mengikut tahun. Trade 2026 sangat sedikit bagi fade dan band kerana ekuiti dah jatuh di bawah saiz lot minimum.

### Kesimpulan
- Ketiga-tiga strategi **tidak lulus**. Fade dan band kalah teruk (win rate 16–24% walaupun sasaran ≥ 1R): trade kecil M5 dengan spread $0.80 dan SL di hujung sumbu tidak memberi kelebihan pada emas.
- AVWAP paling hampir (untung hanya 2025) tetapi rugi dalam empat daripada lima tahun.
- Sebahagian order fade/band ditolak broker kerana TP terlalu dekat (dalam stops level 80 point). Itu trade dengan ganjaran paling kecil, jadi kesimpulannya tidak berubah.
- Peraturan "anchor", "seimbang" dan "rejection" dalam video bersifat budi bicara; versi mekanikal di atas ialah tafsiran saya. Reel itu juga mempromosikan sistem percuma melalui komen ("Comment VWAP"), jadi carta di dalamnya ialah contoh terpilih.

## 2026-12-16 — Strategy Lab: trend multi-timeframe (D1/H4/H1) + entry M5

Idea pengguna. `XauStrategyLab.mq5` v1.20 strategi 8, runner `tester/run_vwap_lab.ps1`. Tetapan dan kriteria lulus sama seperti ujian VWAP di atas.
Trend setiap timeframe = bar tertutup terakhir di atas EMA50 di atas EMA200 (sebaliknya untuk turun). Entry M5: bar turun menyentuh EMA20 M5 dan tutup semula di atasnya sebagai bar naik. SL di bawah low terendah 6 bar M5, BE 1R.

| Variasi | 2024-01 → 2026-11 | 2022–2023 |
|---|---|---|
| D1 + H4 + H1 sepakat, TP 2R | **−$6,155**, PF 0.58/0.76/0.58, DD 63.6% | **−$5,796**, PF 0.51/0.44, DD 59.2% |
| D1 + H4 + H1 sepakat, TP 3R | **−$4,686**, PF 0.71/0.87/0.71, DD 52.1% | **−$5,981**, PF 0.56/0.39, DD 61.2% |
| Kawalan: H1 sahaja, TP 2R | **−$7,905**, PF 0.53/0.63/0.77, DD 79.1% | **−$8,054**, PF 0.60/0.53, DD 80.8% |

### Kesimpulan
- **Tidak lulus.** Penapis tiga timeframe memang mengurangkan kerugian berbanding H1 sahaja (lebih sedikit trade, PF lebih tinggi), tetapi PF masih jauh di bawah 1 dalam setiap tahun.
- Masalahnya pada entry M5: pullback ke EMA20 dengan SL di bawah 6 bar terlalu kerap disapu sebelum trend bersambung (win rate 30–45%).

## 2026-12-16 — Strategy Lab: SMC order block

Permintaan pengguna. `XauStrategyLab.mq5` v1.30 strategi 9, runner `tester/run_vwap_lab.ps1`. M15, tetapan dan kriteria lulus sama seperti ujian VWAP.
Break of structure = penutupan pertama melepasi swing high/low terkini (fractal 2). Order block = candle bertentangan terakhir pada/sebelum titik terendah (atau tertinggi) 20 bar sebelum break; zon = high–low candle itu. Buy/sell limit di hujung dekat zon, SL di luar hujung jauh, TP 2R, BE 1R, order luput selepas 12 jam atau 21:00.

| Variasi | 2024-01 → 2026-11 | 2022–2023 |
|---|---|---|
| Order block sahaja | **−$6,268**, PF 0.54/0.78/0.75, DD 64.3% | **−$8,372**, PF 0.33/0.36, DD 84.3% |
| + mesti ada fair value gap | **−$6,099**, PF 0.50/0.82/0.63, DD 61.9% | **−$8,159**, PF 0.29/0.34, DD 82.2% |
| + FVG + trend H4 sepakat | **−$4,345**, PF 0.40/0.71/0.67, DD 43.6% | **−$4,921**, PF 0.29/0.50, DD 49.6% |

### Kesimpulan
- **Tidak lulus.** Win rate 22–44% dengan TP 2R; zon order block sering ditembusi terus.
- Penapis FVG hampir tiada kesan; penapis H4 hanya mengurangkan bilangan trade, jadi rugi lebih kecil dalam dolar tetapi PF tidak naik.
- Kelemahan ujian: pembatalan order ditolak semasa pasaran tutup, jadi sebilangan kecil limit (kira-kira 2–3%) terisi di luar 08:00–21:00. Tidak cukup untuk mengubah kesimpulan.
