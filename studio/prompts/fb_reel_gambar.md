## Langkah: GAMBAR — jana gambar menegak 9:16 Reel {reel} di ChatGPT (Chrome pemilik)

Input: `{reel_dir}/image-prompts.md` (satu prompt setiap scene); bilangan scene = panjang senarai `scenes`
dalam `{edit_json}`. Output: `{image_dir}/scene01.png`, `scene02.png`, ... (nombor 2 digit).

1. Muatkan alat Claude in Chrome (satu ToolSearch). Buka tab baru ke https://chatgpt.com.
   Jika belum log masuk: `defer` dengan sebab "PEMILIK: ChatGPT belum login", tanya pemilik, berhenti.
2. Guna chat niche ini (URL dalam `{niche_dir}/Bible.md`, bahagian "Chat ChatGPT"). Jika tiada URL atau chat
   hilang: buka chat baru, hantar "Mesej Setup gambar" dari Bible.md, kemudian tulis URL chat itu ke Bible.md.
   JANGAN guna chat The Last Shift.
3. Langkau scene yang fail `sceneNN.png` sudah wujud. Untuk setiap scene lain, satu demi satu:
   - Hantar prompt scene, tunggu gambar siap (1–2 minit).
   - Kebenaran muat turun: minta SEKALI daripada pemilik untuk semua gambar Reel ini (nyatakan bilangan dan
     sumber chatgpt.com) sebelum muat turun pertama. Ikut "Bila perlukan pemilik" dalam `studio/ROUTINE.md`.
   - Cara muat turun (sama seperti `prompts/gambar.md`, disahkan 2026-11-28): `find` "Generated image 1" →
     klik butang `Generated image 1` yang TERAKHIR → klik ikon Download di bar atas paparan → Escape.
     JANGAN guna butang "Download file" pada kad fail.
     Jika ChatGPT beri dua gambar ("Image 1 is better" / "Image 2 is better"), klik "Image 1 is better" dahulu.
     Untuk gambar daripada siri seperti ini, klik Download akan buka menu: pilih menuitem "Download image",
     bukan "Download 2 images in this series". Jika tiada fail masuk, semak menu ini dahulu sebelum menganggap
     Chrome menyekat muat turun (dikenal pasti pemilik 2026-11-29).
   - Pindah fail: `python studio/grab_download.py {image_dir}/sceneNN.png 3`.
   - Lihat gambar (Read): mesti potret/menegak, tiada teks/huruf, tiada gore, subjek di tengah
     (tepi kiri-kanan akan dipotong ke 9:16). Jika rosak, minta jana semula.
   - Gambar PETA (ditanda dalam image-prompts.md): selepas simpan, jalankan
     `python tools/reel_fx.py grid {image_dir}/sceneNN.png <scratchpad>/grid.jpg`, lihat grid itu (Read), dan isi
     `"xy": [x, y]` (pecahan 0–1 lebar/tinggi) bagi setiap titik di bawah `"map"` dalam `{edit_json}` mengikut
     lokasi sebenar tempat itu pada peta. Titik di laut mesti jatuh pada warna laut. Jika peta tidak menyerupai
     geografi sebenar, jana semula.
4. Jika ChatGPT menolak kerana had harian: `python studio/engine.py defer facebook-reel-misteri-sejarah gambar "had ChatGPT, sambung esok"`
   dan berhenti.

Selesai (semua scene ada): `python studio/engine.py done facebook-reel-misteri-sejarah gambar`
