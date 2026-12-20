# Laman Kedai: pelan proses, harga dan produk (draf 2026-12-19)

Produk yang dijual ialah website dan sistem pesanan sekali gus, bukan website sahaja:
1. Laman kedai: menu bergambar, pesan melalui QR meja atau bungkus, dan tempahan meja/katering.
2. Aplikasi pelayan untuk ambil pesanan walk-in mengikut meja.
3. Skrin dapur yang menyusun pesanan dengan pemasa.
4. Papan pemilik: jualan, menu laris, tempahan, urus menu dan pelanggan setia.

Demo boleh dibuka di `data/demo/11-demo-app.html` (dijana oleh `bina_demo.py`).

## 1. Aliran kerja dengan pemilik kedai

| # | Langkah | Siapa | Alat |
|---|---|---|---|
| 1 | Cari kedai layak | Agent Pencari | `cari_kedai.py` |
| 2 | Semak manual: memang tiada website? | Anda | `papan.html` → "Semak di Google" |
| 3 | Mesej pertama + gambar mockup | Anda tekan hantar | `papan.html` → Buka WhatsApp |
| 4 | Susulan sekali, hari ke-3. Selepas itu berhenti jika senyap | Anda | `pengurus.html` → tarikh susulan |
| 5 | Jika berminat: tunjuk demo dalam chat (gambar website dan app nama kedai mereka), tawar percubaan 14 hari. Semua online, tanpa jumpa | Agent Jualan / Anda | `bina_demo.py` |
| 6 | Tawaran pakej, dengan percubaan percuma 14 hari jika mereka ragu | Anda | Seksyen 2 |
| 7 | Deposit 50%, kemudian kumpul bahan | Pemilik | Senarai semak dalam `pengurus.html` |
| 8 | Bina (3–5 hari kerja), masukkan menu, cetak QR meja | Kita | `bina_mockup.py` + sistem |
| 9 | Semakan pemilik dan pembetulan | Pemilik + kita | Log dalam `pengurus.html` |
| 10 | Live, latih pelayan/dapur 30 minit, terima baki | Kita | |
| 11 | Bulanan: laporan jualan melalui sistem, kemas kini menu dalam 24 jam | Kita | Tugasan dalam `pengurus.html` |

**Bahan yang perlu diminta daripada pemilik:**
- senarai menu dan kategori, berserta harga setiap menu;
- gambar makanan (gambar dari telefon pemilik, dihantar melalui chat);
- logo, jika ada;
- waktu operasi dan hari cuti;
- nombor WhatsApp untuk pesanan;
- bilangan meja;
- cara bayaran (tunai, DuitNow QR);
- pakej katering;
- nama staf untuk akaun pelayan dan dapur.

Semua item ini ada dalam senarai semak setiap kedai.

**Menjejak permintaan pemilik:** setiap permintaan (contohnya "tambah menu sarapan"
atau "tukar harga teh tarik") direkod sebagai tugasan dalam `pengurus.html`, dengan
maklumat siapa yang perlu buat (Kita atau Pemilik) dan tarikh akhir. Tugasan yang lewat
dan susulan hari ini muncul di "📅 Hari ini". Buat sandaran JSON setiap minggu, kerana
data hanya tersimpan dalam browser itu.

## 2. Harga (cadangan, belum diuji di pasaran)

Harga dinaikkan mengikut penggunaan. Kedai yang lebih laris mendapat nilai lebih,
jadi bayaran juga lebih.

| Pakej | Isi | Setup | Bulanan |
|---|---|---|---|
| **Laman** | Website, butang WhatsApp, borang tempahan, peta | RM299 | RM39 |
| **Laman + Pesanan** | + pesanan QR meja & bungkus, aplikasi pelayan, skrin dapur, papan pemilik | RM599 | RM99 (sehingga 1,000 pesanan/bulan) |
| **Kedai Penuh** | + pelanggan setia & promosi WhatsApp, katering, laporan stok, cetak resit | RM999 | RM199 (pesanan tanpa had) |

- Melebihi had pakej: naik pakej, atau RM0.10 untuk setiap pesanan tambahan.
- Pilihan tanpa bayaran pendahuluan: setup RM0, bulanan +RM30, kontrak 12 bulan.
- Jual berdasarkan hasil: laporan bulanan menunjukkan "RMx jualan melalui sistem
  bulan ini". Ini angka yang membuatkan pemilik terus melanggan.
- Pesaing perlu dikaji sebelum harga dimuktamadkan. Ada sistem POS yang percuma untuk
  ciri asas (contohnya Loyverse), dan ada juga StoreHub, Qashier dan FeedMe. Kelebihan
  kita ialah website dan pesanan dalam satu pakej, kita yang pasang semuanya, sokongan
  dalam BM melalui WhatsApp, dan tiada komisen untuk setiap pesanan seperti platform
  penghantaran.

**Anggaran kasar (andaian):** 10 kedai dengan pakej Laman + Pesanan memberi RM990
sebulan dan RM5,990 setup. Kos hosting dan pangkalan data boleh hampir RM0 pada skala
kecil (contohnya tahap percuma Supabase dan Cloudflare Pages). Masa sokongan anda ialah
kos sebenar.

## 3. Apa yang demo sudah ada

- QR meja, pesanan bungkus, nota dapur ("kurang pedas"), dan status pesanan untuk pelanggan.
- Aplikasi pelayan: peta meja, bil terbuka, bayar tunai/DuitNow.
- Skrin dapur: susunan masa, warna amaran selepas 15 minit, butang Mula masak → Siap → Dihantar.
- Papan pemilik: jualan hari ini, purata bil, peratus pesanan QR/online, graf jualan ikut
  jam, menu laris, tempahan dan katering, harga atau stok terus berubah di laman pelanggan,
  dan senarai pelanggan setia yang memberi persetujuan PDPA.

## 4. Yang perlu ditambah untuk kegunaan sebenar

**Wajib sebelum dijual:**
1. **Penyelarasan berbilang peranti.** Demo hanya guna simpanan browser satu peranti.
   Versi sebenar perlukan pangkalan data masa nyata (contohnya Supabase) supaya telefon
   pelayan, tablet dapur dan telefon pemilik melihat data yang sama.
2. **Log masuk mengikut peranan** (PIN pelayan, akses penuh pemilik).
3. **Mod luar talian.** Pesanan tetap boleh diambil bila internet terputus, dan diselaraskan kemudian.
4. **Tambahan pada menu** (tambah telur, pedas/tak pedas, saiz) dan **bahagi bil**.
5. **Batal/void dengan sebab dan nama staf**, untuk elak kebocoran wang.
6. **Laporan tutup kedai harian**: jumlah tunai dikira lawan sistem.
7. **Cetak tiket dapur dan resit** (pencetak termal Bluetooth).
8. **e-Invois LHDN.** Semak sama ada kedai itu terlibat. Perniagaan kecil di bawah had
   jualan tertentu dikecualikan; sahkan had semasa dengan LHDN.

**Untuk tambah nilai dan naik pakej:**
- Minta ulasan Google selepas pelanggan bayar. Ini menaikkan rating, yang memang sumber pelanggan baharu.
- Kad setia digital (contohnya 10 lawatan, dapat 1 percuma) dan promosi WhatsApp kepada
  pelanggan yang bersetuju sahaja.
- Pra-pesan dengan masa ambil (contohnya pekerja pejabat pesan pukul 12:30).
- Sebut harga katering automatik daripada pakej.
- Amaran stok untuk bahan utama (ayam, ikan, beras).
- Prestasi staf dan waktu sibuk untuk jadual kerja.
- Berbilang cawangan dalam satu papan pemilik.

## 5. Langkah seterusnya yang dicadangkan

1. Hantar mesej kepada 20 kedai, dan rekod balasan dalam `pengurus.html`.
2. Jika ada yang berminat, bawa `bina_demo.py` dengan nama kedai mereka semasa demo.
3. Hanya selepas ada sekurang-kurangnya seorang pemilik yang serius, bina versi sebenar
   dengan pangkalan data (perkara 1–3 di atas). Jangan bina sistem penuh sebelum ada
   permintaan sebenar.
