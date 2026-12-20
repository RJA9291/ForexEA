# Kedai Tanpa Website: MVP langkah 1 (Agent Pencari)

Skrip ini menyenaraikan kedai di satu kawasan yang ada rating dan ulasan yang baik
tetapi tiada website sendiri. Hasilnya ditulis sebagai CSV ke `data/`.

## Persediaan (sekali sahaja, dibuat oleh anda)

1. Buka https://console.cloud.google.com, buat projek baharu dan aktifkan **billing**.
   Kad diperlukan, tetapi 1,000 carian sebulan adalah percuma.
2. Pergi ke *APIs & Services → Library*, cari **Places API (New)** dan tekan Enable.
3. Pergi ke *Credentials → Create credentials → API key*. Hadkan kunci itu kepada
   "Places API (New)" sahaja.
4. Untuk keselamatan, set *Budgets & alerts* kepada USD 1.
5. Simpan kunci dalam PowerShell (jangan tulis kunci dalam mana-mana fail repo):

```powershell
[Environment]::SetEnvironmentVariable("GOOGLE_PLACES_API_KEY", "TAMPAL_KUNCI_DI_SINI", "User")
```

Tutup dan buka semula terminal selepas itu.

## Guna

```powershell
python cari_kedai.py "kedai makan di Bangi"
```

| Pilihan | Default | Maksud |
|---|---|---|
| `--min-rating` | 4.2 | Rating minimum |
| `--min-ulasan` | 50 | Bilangan ulasan minimum (tanda kedai itu laris) |
| `--had` | 20 | Bilangan kedai maksimum dalam senarai |
| `--tanpa-sosial` | mati | Buang kedai yang hanya ada pautan FB, IG atau Linktree |
| `--halaman` | 3 | 1 hingga 3 halaman x 20 hasil. Setiap halaman dikira sebagai satu panggilan API |

Satu carian penuh menggunakan sehingga 3 panggilan daripada kuota 1,000 percuma sebulan.

Kolum CSV: `place_id, nama, jenis, rating, bil_ulasan, status_website,
pautan_sedia_ada, telefon, alamat, pautan_maps, status_jualan, tarikh_hubungi, nota`.
Lajur `status_website` ialah `tiada` (tiada pautan langsung) atau `sosial_sahaja`
(hanya FB, IG dan seumpamanya). Kemas kini `status_jualan` sendiri, contohnya
baru, dihubungi, berminat, tolak, beli.

## Langkah 2: mockup (Agent Pembina)

```powershell
python bina_mockup.py data\2026-12-19_bangi-kedai-makan-20.csv --nombor 6 11 12
```

Skrip ini menjana satu fail HTML untuk setiap kedai dalam `data\mockup\`. Setiap mockup
ada jalur merah "CONTOH", `noindex`, menu dan gambar placeholder, dan butang WhatsApp
dimatikan. Nombor yang diberi ialah nombor baris dalam CSV.

Susun atur mengikut corak laman restoran yang paling banyak menarik pelanggan:
- gambar makanan penuh di bahagian atas, berserta butang WhatsApp dan arah;
- rating Google sebagai bukti sosial;
- menu bergambar dengan harga;
- bahagian katering, waktu operasi, peta dan soalan lazim;
- bar butang yang melekat di bawah skrin telefon.

Gambar ialah gambar hiasan CC0/CC BY dari Wikimedia Commons, dipautkan dan tidak
dimuat turun, dengan kredit di footer. Halaman perlukan internet untuk memaparkannya.
Gambar utama setiap kedai ditetapkan dalam `gambar_hero.json` (place_id → [url, kredit])
supaya tiada dua kedai sama. Kedai baharu tanpa entri dalam fail itu akan dapat gambar
profil yang belum dipakai. Elakkan gambar yang ada jenama atau logo syarikat lain.

Jenama Laman Kedai dipaparkan secara kecil: logo dalam jalur atas, dan "Templat dijana
oleh Laman Kedai" di footer. Ia tidak menutup kandungan kedai.

## Langkah 3: draf mesej (Agent Jualan; tiada apa-apa dihantar)

```powershell
python draf_mesej.py data\2026-12-19_bangi-kedai-makan-20.csv --nombor 6 11 12 --nama "Rahman" --syarikat "Laman Kedai"
```

Skrip ini menulis `data\outreach\draf_mesej.md`, yang mengandungi teks mesej, pautan wa.me
dan skrip balasan. Talian tetap ditanda kerana biasanya tiada WhatsApp. Gambar mockup
dijana dengan Edge headless pada lebar 500px. Lebar yang lebih kecil akan memotong
bahagian kanan halaman.

## Papan: lihat semua kedai di satu halaman

```powershell
python papan.py data\2026-12-19_bangi-kedai-makan-20.csv --nama "Rahman"
```

Skrip ini menjana `data\papan.html`. Halaman itu memaparkan gambar mockup, rating, status,
pautan Google Maps, pautan "Semak di Google", draf mesej dan butang yang membuka draf
WhatsApp. Jana semula selepas mengemas kini CSV.

## Demo app dan penjejak pelanggan

```powershell
python bina_demo.py data\2026-12-19_bangi-kedai-makan-20.csv --nombor 11
python pengurus.py data\2026-12-19_bangi-kedai-makan-20.csv
```

- `bina_demo.py` menjana `data\demo\NN-demo-app.html`. Demo ini ada empat paparan:
  Pelanggan, Pelayan, Dapur dan Pemilik. Datanya rekaan, disimpan dalam browser
  (localStorage) dan boleh diset semula. Buka dalam dua tab untuk melihat pesanan
  bergerak antara peranan.
- `pengurus.py` menjana `data\pengurus.html` (Agent Pengurus). Halaman ini menjejak
  peringkat jualan, tarikh susulan, permintaan dan tugasan, senarai semak bahan,
  log perbualan dan sandaran JSON.

### Pembantu balasan (Agent Jualan)

Dalam `pengurus.html`, pilih kedai, kemudian tampal balasan pemilik dari WhatsApp. Agent
mengesan maksud mesej itu, sama ada tanya harga, kata mahal, belum sedia, beri masa,
setuju, curiga, atau minta berhenti. Ia kemudian mencadangkan jawapan dan langkah closing
seterusnya.

- **Belum sedia:** agent minta pemilik sendiri pilih masa untuk pitch, dan tidak mendesak.
- **Pemilik beri masa:** tarikh itu menjadi susulan dan tugasan.
- **Setuju:** jawapan mengandungi ringkasan tawaran, deposit 50% dan senarai bahan.
- **Peringkat:** hanya bergerak ke hadapan. "Tolak/Senyap" sentiasa dihormati.

Anda yang semak dan tekan hantar. Pakej dan harga ditetapkan dalam `PAKEJ` dalam
`pengurus.py`, manakala logik jawapan berada dalam `pembantu_balasan.js`.

### Agent Jualan automatik di WhatsApp (mod ujian)

Folder `agent_whatsapp\` mengandungi webhook WhatsApp Cloud API dan otak Claude yang
membalas pemilik secara automatik. Dalam mod ujian, agent hanya membalas nombor dalam
`WA_NOMBOR_DIBENARKAN`. Langkah penuh ada dalam
[agent_whatsapp/PANDUAN.md](agent_whatsapp/PANDUAN.md). Untuk cuba tanpa WhatsApp,
jalankan `python agent_whatsapp\cuba_chat.py <csv> --nombor 11`. Ujian luar talian:
`python -m unittest test_agent_whatsapp test_agent_telegram`.
Sementara Meta belum boleh, agent yang sama boleh diuji melalui bot Telegram:
`python agent_whatsapp\telegram.py <csv> --nombor 11` (env `TG_BOT_TOKEN`, langkah dalam PANDUAN).

## Pusat Kawalan (dashboard bos)

```powershell
python pusat_kawalan.py
```

Arahan ini menjana `data\pusat-kawalan.html`, yang mengandungi:

- "Bandar Agent" (`bandar_agent.js`, dimasukkan terus ke dalam halaman): bandar isometrik dengan
  satu bangunan untuk setiap agent. Robot berjalan membawa kotak ke agent seterusnya dan lampu
  bangunan menyala hanya bila agent itu ada kerja dalam 24 jam lepas; jika tidak, robot tidur.
  Klik bangunan untuk lihat kerja terkini;
- kad bagi setiap agent, dengan status, statistik dan kerja terakhir;
- suapan aktiviti;
- senarai "Menunggu keputusan bos";
- corong saluran jualan, yang dibaca dari penjejak pelanggan dalam browser yang sama.

Setiap skrip agent mencatat kerjanya dalam `data\log_agent.jsonl` melalui `log_agent.py`,
kemudian menjana semula dashboard ini secara automatik. Halaman ini dimuat semula setiap
30 saat.

Proses, harga dan senarai penambahbaikan diterangkan dalam [PELAN-PERNIAGAAN.md](PELAN-PERNIAGAAN.md).

## Peraturan (jangan langgar)

- **Guna API sahaja.** Jangan scrape laman Google Maps.
- **Data sementara.** Terma Google hanya membenarkan `place_id` disimpan kekal. Padam
  CSV dalam masa 30 hari, atau jalankan skrip semula untuk data baharu. Folder `data/`
  sengaja tidak dimasukkan ke git kerana ia mengandungi nombor telefon (PDPA).
- **Semak sendiri.** Medan website yang kosong dalam Google tidak bermakna kedai itu
  tiada website. Google dulu sebelum hubungi.
- **Mesej dihantar oleh anda sendiri**, satu demi satu, 5 hingga 10 sehari. Nyatakan
  dari mana anda dapat nombor itu dan beri pilihan "balas STOP". Padam data kedai yang
  minta berhenti.
- **Contoh website kekal peribadi:** bertanda "CONTOH", ditetapkan `noindex`, tanpa
  logo atau gambar dari Google Maps, dan tidak didaftarkan dengan domain atas nama kedai.

## Ujian luar talian

```powershell
python -m unittest -v test_cari_kedai
```
