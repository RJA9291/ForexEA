## Langkah: PAKEJ UPLOAD — Episode {ep}

Tulis `{upload_md}` dengan format SAMA seperti `{series_dir}/Episode-02-Upload.md`:
- Jadual: tayang {publish_date} 09:00 MYT.
- Title: cangkuk dahulu, maks 65 aksara, bentuk `<cangkuk cliffhanger episod> | Zombie Survival Day {ep}`
  (contoh Ep 6: `His Radio Went Silent Inside the Truck | Zombie Survival Day 6`). Mesti difahami orang yang
  belum tonton siri ini. Sebab: CTR 0.7% dengan tajuk siri yang sama setiap episod (Studio 2026-12-20).
- Prompt thumbnail.
- Description: hook 1 ayat, ringkasan 2 ayat, pautan "Watch from Day 1: https://www.youtube.com/watch?v=hbSJN6eJSDE",
  ajakan subscribe untuk Day {ep_next}, bab masa (00:00 ...) — masa bab dikira dari permulaan setiap
  `part*.wav` dalam `{audio_dir}` (tambah 1.2 s jarak antara part), 3 hashtag.
- Tags: senarai yang sama seperti Episode 2.
- Settings: Category 24, Made for kids No, bahasa en, tambah ke playlist siri.

Selesai: `python studio/engine.py done youtube-last-shift upload_pack`
