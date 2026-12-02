## Langkah: PUBLISH — Reel {reel} ke Page Facebook melalui Uplika (pemilik sudah lulus)

Workspace `{uplika_workspace}`, akaun Facebook Page `{uplika_facebook_account}`. Sentiasa hantar workspaceId.
Jika `list_accounts` tidak tunjuk Page itu "active" dengan health "ok":
`defer` dengan sebab "PEMILIK: sambung semula Page Facebook di https://uplika.com/dashboard/connections", tanya pemilik, berhenti.

1. Upload `{video}`: `media_presign` (contentType video/mp4, bytes, width 1080, height 1920, durationMs,
   aiGenerated true) → `curl -T "{video}" -H "Content-Type: video/mp4" "<uploadUrl>"` → `media_complete`.
2. `publish` dengan accountIds [`{uplika_facebook_account}`], mediaIds [id video], content = teks "Caption:"
   dari `{caption}` (TANPA baris "Komen:" dan "Sumber:"), options.facebook = {{contentType: "reel", title: <Title dari {caption}>}},
   `wait: true`.
3. Jika status belum siap, `get_post` sehingga ada permalink. Jika gagal, `defer` dengan ralat sebenar dan berhenti.
4. Masukkan Reel ke playlist tunggal "Misteri Sejarah" (arahan pemilik 2026-12-02: semua video baru masuk satu
   playlist; jangan cipta playlist lain). Hanya selepas Reel benar-benar tersiar. Dalam Chrome pemilik buka
   https://www.facebook.com/professional_dashboard/content/playlists/edit/?playlist_id=2087740788572249 →
   "Add reels" → pilih Reel baru SAHAJA → "Add reels" → semak bilangan Reel bertambah satu dan tajuknya ada.
   Jika Reel sudah ada dalam playlist, jangan tambah lagi. Jika gagal, jangan publish semula: teruskan `done`
   dan beritahu pemilik Reel itu belum masuk playlist.
5. Hantar komen affiliate (keputusan pemilik 2026-12-02: link ZUS pada setiap Reel baru): `reply` pada post itu
   dengan teks baris "Komen:" dari `{caption}` yang pemilik lulus bersama Reel, `wait: true`. SATU komen setiap
   Reel: semak `list_replies` dahulu, jangan hantar jika link itu sudah ada. Label "Link affiliate" wajib kekal. Reel 1–9, 11
   dan 13 sudah ada komen ini. Pemilik mahu komen dipin: menu web tiada Pin (disemak 2026-12-02), jadi minta pemilik
   pin di aplikasi telefon. JANGAN tekan Delete dalam menu itu. Jika baris "Komen:" tiada atau gagal dihantar, teruskan `done` dan beritahu pemilik.
   Jika post dijadualkan (`scheduledAt`), jangan `done` sebelum ia tersiar dan langkah 4–5 dibuat.

Selesai: `python studio/engine.py done facebook-reel-misteri-sejarah publish --set last_post_url=<permalink>`
