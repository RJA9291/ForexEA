## Langkah: SKRIP — Reel {reel} Misteri Sejarah (Bahasa Melayu)

1. Baca `{niche_dir}/Bible.md` (gaya, format, peraturan fakta) dan `{niche_dir}/Topics.md`.
2. Pilih topik pertama dalam "Senarai menunggu (Nusantara)" yang belum ada dalam "Sudah dibuat". Jika tinggal
   kurang 5, tambah topik NUSANTARA baru mengikut kriteria Bible. JANGAN ambil topik bahagian "Dunia": jika tiada
   topik Nusantara lagi, `defer` dengan sebab "PEMILIK: topik Nusantara habis" dan tanya pemilik (keputusan 2026-11-30).
3. Tulis `{script}`:
   - Baris pertama `# Reel {reel}: <topik>`, kemudian `---`.
   - 8–12 blok `[SCENE: <gambar A> | <gambar B>]`: DUA penerangan visual satu ayat (bahasa Inggeris, gambar
     menegak) bagi detik yang sama, contohnya pandangan luas kemudian close-up, supaya gambar bertukar
     setiap ~3.5 saat. Setiap blok diikuti SATU perenggan narasi BM (1–2 ayat pendek).
   - Jumlah narasi 100–140 patah perkataan (≈45–70 saat dengan suara Osman +10%). Wajib bawah 85 saat.
   - Scene 1 = hook dalam 3 saat pertama (soalan atau fakta mengejutkan). Scene terakhir = penutup yang
     menimbulkan rasa ingin tahu, kemudian ajakan follow (keputusan pemilik 2026-12-15, mulai Reel 16) sebagai
     ayat terakhir narasi: "Follow Misteri Sejarah untuk kisah baru setiap malam jam sembilan." Terus selepas
     baris [SCENE] itu letak kad `[INFO: FOLLOW | kisah baru setiap malam 9pm | 2]` (kad ini tidak dikira
     dalam had 2–4 kad fakta).
   - Tiada digit dalam narasi: tulis nombor dan tahun dalam perkataan BM ("tahun seribu empat ratus lima puluh tiga").
   - Fakta: hanya yang tercatat dalam sumber sejarah yang diterima umum. Legenda/teori mesti dilabel
     ("menurut legenda", "ada yang percaya"). Jangan reka nama, tarikh atau angka.
   - Tiada gore dalam penerangan scene; tiada wajah tokoh sebenar yang masih hidup.
   - Jangan sentuh Kesultanan Johor yang ada sekarang atau keluarga diraja semasa mana-mana negeri (salasilah,
     kesahihan keturunan, istana, isu semasa). Keputusan pemilik 2026-12-01. Topik yang melanggar: langkau.
   - Infografik (gaya diluluskan pemilik 2026-11-29: dokumentari pendidikan yang bercerita):
     - 2–4 kad fakta: baris `[INFO: <angka/kata kunci pendek> | <penerangan 2–5 patah perkataan>]` terus
       selepas baris [SCENE] yang narasinya menyebut fakta itu, contohnya `[INFO: 1511 | Portugis tawan Melaka]`
       atau `[INFO: 500+ | tahun, masih belum dijumpai]`. Angka boleh guna digit di sini (bukan dalam narasi).
       Kad mesti tepat dengan detik ia disebut (pemilik tegur 2026-11-29): angka/kata kunci kad WAJIB disebut
       dalam narasi scene itu. Shot A dipapar pada separuh pertama narasi, shot B separuh kedua; jika fakta
       disebut di separuh kedua ayat, tambah `| 2` (contoh `[INFO: 1025 | serangan Chola | 2]`), atau susun
       ayat supaya fakta disebut di awal.
     - Jika cerita ada pergerakan/lokasi (pelayaran, perang, penghijrahan): satu scene dengan shot `PETA`,
       contohnya `[SCENE: PETA | <gambar B>]`, diikuti
       `[PETA: <kawasan dalam bahasa Inggeris, nyatakan susun atur darat/laut> | <TAJUK PENDEK> | <tempat A> > <tempat B>]`.
       Maks 4 tempat, nama ringkas dalam BM.
4. Tulis `{caption}` dengan format:
   ```
   Title: <tajuk Reel BM, maks 60 aksara>
   Caption:
   <2–3 baris hook + ringkasan, BM santai>
   <1 soalan untuk komen>
   <3–5 hashtag, contoh #MisteriSejarah #SejarahMelayu #FaktaSejarah>
   Komen: 📚 <1 ayat pendek yang kaitkan topik Reel ini dengan buku itu, berbeza setiap Reel> <link buku> (Link affiliate: Page ini mungkin menerima komisen jika anda membeli.)
   Sumber: <1–2 sumber rujukan ringkas untuk semakan pemilik, tidak dipublish>
   ```
   Link buku (keputusan pemilik 2026-12-13, ganti voucher ZUS): di https://affiliate.shopee.com.my/offer/product_offer
   (tab baru dalam Chrome pemilik) cari buku sejarah yang BERKAIT dengan topik; pilih yang ada jualan dan komisen lebih
   tinggi; jangan buku tentang kerabat diraja Johor. Get Link → Advanced → Sub_id1 = `Reel{reel}` → Add to Link → salin link.
   Jangan buka link itu sendiri (dikira klik). Jika Shopee log keluar atau tiada buku sesuai: tulis `Komen: TIADA` dan
   beritahu pemilik; jangan guna link ZUS sebagai ganti.
5. Pindahkan topik itu ke "Sudah dibuat" dalam `{niche_dir}/Topics.md` dengan nombor Reel {reel}.
6. Semak sendiri: setiap [SCENE] ada narasi, tiada digit, kiraan perkataan dalam julat.

Selesai: `python studio/engine.py done facebook-reel-misteri-sejarah skrip`
