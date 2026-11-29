## Langkah: PUBLISH — Reel {reel} ke Page Facebook melalui Uplika (pemilik sudah lulus)

Workspace `{uplika_workspace}`, akaun Facebook Page `{uplika_facebook_account}`. Sentiasa hantar workspaceId.
Jika `list_accounts` tidak tunjuk Page itu "active" dengan health "ok":
`defer` dengan sebab "PEMILIK: sambung semula Page Facebook di https://uplika.com/dashboard/connections", tanya pemilik, berhenti.

1. Upload `{video}`: `media_presign` (contentType video/mp4, bytes, width 1080, height 1920, durationMs,
   aiGenerated true) → `curl -T "{video}" -H "Content-Type: video/mp4" "<uploadUrl>"` → `media_complete`.
2. `publish` dengan accountIds [`{uplika_facebook_account}`], mediaIds [id video], content = teks "Caption:"
   dari `{caption}` (TANPA baris "Sumber:"), options.facebook = {{contentType: "reel", title: <Title dari {caption}>}},
   `wait: true`.
3. Jika status belum siap, `get_post` sehingga ada permalink. Jika gagal, `defer` dengan ralat sebenar dan berhenti.

Selesai: `python studio/engine.py done facebook-reel-misteri-sejarah publish --set last_post_url=<permalink>`
