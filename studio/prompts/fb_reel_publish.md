## Langkah: PUBLISH — Reel {reel} ke Page Facebook melalui Uplika (pemilik sudah lulus)

Workspace `{uplika_workspace}`, akaun Facebook Page `{uplika_facebook_account}`. Sentiasa hantar workspaceId.
Jika `list_accounts` tidak tunjuk Page itu "active" dengan health "ok":
`defer` dengan sebab "PEMILIK: sambung semula Page Facebook di https://uplika.com/dashboard/connections", tanya pemilik, berhenti.

0. SEMAK DAHULU supaya tidak tersiar dua kali: `list_posts` (workspaceId, limit 20) dan cari tajuk atau kapsyen Reel ini.
   - Status `scheduled` / `publishing`: JANGAN upload atau publish. Berhenti senyap; jangan `done`.
   - Status `published`: JANGAN publish semula. Ambil permalink dan terus ke langkah 4.
   - Tiada: teruskan langkah 1.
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
5. Hantar komen affiliate (keputusan pemilik 2026-12-13: link buku berkait topik, bukan ZUS): `reply` pada post itu
   dengan teks baris "Komen:" dari `{caption}` yang pemilik lulus bersama Reel, `wait: true`. SATU komen setiap
   Reel: semak `list_replies` dahulu, jangan hantar jika link itu sudah ada. Label "Link affiliate" wajib kekal. Reel 1–9, 11
   dan 13 kekal dengan komen ZUS. Pin tidak dapat dibuat di web mahupun oleh pemilik (2026-12-02): jangan cuba
   atau minta pin. Jika baris "Komen:" tiada, `TIADA` atau gagal dihantar, teruskan `done` dan beritahu pemilik.
   Jika post dijadualkan (`scheduledAt`), jangan `done` sebelum ia tersiar dan langkah 4–5 dibuat.

Selesai: `python studio/engine.py done facebook-reel-misteri-sejarah publish --set last_post_url=<permalink>`
