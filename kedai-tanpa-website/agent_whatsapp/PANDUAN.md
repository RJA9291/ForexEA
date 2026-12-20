# Agent Jualan di WhatsApp: panduan ujian dengan nombor anda

Agent ini membalas mesej pemilik secara automatik melalui WhatsApp Cloud API. Ia
menggunakan Claude untuk memahami mesej, kemudian membawa perbualan ke arah closing
tanpa mendesak. Dalam mod ujian, agent **hanya** membalas nombor yang disenaraikan
dalam `WA_NOMBOR_DIBENARKAN`.

## Apa yang anda perlukan

1. **Akaun Meta for Developers dan app WhatsApp.** Meta memberi nombor ujian percuma
   yang boleh menghantar mesej kepada sehingga 5 nombor penerima.
2. **Kelayakan Claude.** Gunakan `ant auth login`, atau set `ANTHROPIC_API_KEY`. Kosnya
   dibayar mengikut penggunaan.
3. **cloudflared**, iaitu terowong percuma supaya Meta boleh menghantar webhook ke komputer anda.

## Langkah

### 1. Sediakan app WhatsApp di Meta (anda yang buat)
- Buka developers.facebook.com, log masuk, kemudian pilih **Create App** → Business → tambah produk **WhatsApp**.
- Di **WhatsApp → API Setup**:
  - Salin **Temporary access token**. Token ini tamat dalam kira-kira 24 jam.
  - Salin **Phone number ID** bagi nombor ujian.
  - Di bahagian **To**, tambah nombor telefon anda dan sahkan dengan kod yang dihantar ke telefon.
- Di **App settings → Basic**, salin **App secret**.

### 2. Simpan rahsia sebagai env (PowerShell, tetingkap yang sama)
```powershell
$env:WA_TOKEN = "token-dari-meta"
$env:WA_PHONE_NUMBER_ID = "phone-number-id"
$env:WA_APP_SECRET = "app-secret"
$env:WA_VERIFY_TOKEN = "pilih-apa-apa-teks-rahsia"
$env:WA_NOMBOR_DIBENARKAN = "60123456789"
```
Jangan tulis nilai-nilai ini dalam mana-mana fail atau dalam chat.

### 3. Log masuk Claude
```powershell
ant auth login
```
Jika arahan `ant` tiada, set `$env:ANTHROPIC_API_KEY` dengan kunci dari platform.claude.com.

### 4. Hidupkan agent dan terowong (dua tetingkap)
```powershell
python agent_whatsapp\pelayan.py --port 8787
```
```powershell
cloudflared tunnel --url http://localhost:8787
```
cloudflared akan memaparkan alamat `https://....trycloudflare.com`. Jika cloudflared
belum dipasang, jalankan `winget install Cloudflare.cloudflared`.

### 5. Sambungkan webhook di Meta
- Pergi ke **WhatsApp → Configuration → Webhook → Edit**.
- **Callback URL:** alamat trycloudflare tadi.
- **Verify token:** nilai yang sama dengan `WA_VERIFY_TOKEN`.
- Tekan **Verify and save**, kemudian langgan medan **messages**.

### 6. Berlakon sebagai pemilik kedai
```powershell
python agent_whatsapp\mula_perbualan.py data\2026-12-19_bangi-kedai-makan-20.csv --nombor 11 --ke 60123456789
```
Selepas itu, dari telefon anda, hantar "hi" ke nombor ujian Meta. Agent akan mula pitch
sebagai Laman Kedai. Balas seperti pemilik sebenar, contohnya tanya harga, kata sibuk,
beri masa, tawar-menawar, atau setuju.

Setiap balasan muncul dalam Pusat Kawalan (`data\pusat-kawalan.html`). Kalau agent perlu
anda ambil alih, contohnya kerana diskaun, bayaran atau aduan, dashboard akan
memaparkan "⚠️ Perlu bos".

## Cuba tanpa WhatsApp dahulu (paling cepat)
```powershell
python agent_whatsapp\cuba_chat.py data\2026-12-19_bangi-kedai-makan-20.csv --nombor 11
```
Langkah ini hanya perlukan kelayakan Claude (langkah 3).

## Cuba melalui Telegram (bila Meta belum boleh)
Otak, cara closing dan peraturan sama seperti WhatsApp. Tidak perlu Meta, webhook atau cloudflared.
1. Dalam Telegram, buka **@BotFather**, hantar `/newbot`, beri nama (cth "Laman Kedai Ujian")
   dan username yang berakhir dengan `bot`. BotFather memberi satu token.
2. Dalam PowerShell anda (bukan dalam chat): `$env:TG_BOT_TOKEN = "token-dari-botfather"`
3. Log masuk Claude (langkah 3 di atas), kemudian:
```powershell
python agent_whatsapp\telegram.py data\2026-12-19_bangi-kedai-makan-20.csv --nombor 11
```
4. Terminal memaparkan `/mula KOD`. Hantar arahan itu kepada bot anda dalam Telegram, kemudian
   hantar "hi". Agent mula pitch dan anda berlakon sebagai pemilik. `/semula` untuk mula semula.

Bot hanya melayan chat yang dipasangkan dengan kod itu; orang lain yang menjumpai bot diabaikan.
Sejarah disimpan dalam `data\tg\` (gitignored).

## Had keselamatan yang sudah dibina
- Agent membalas nombor dalam `WA_NOMBOR_DIBENARKAN` sahaja. Nombor lain diabaikan.
- Webhook disahkan dengan tandatangan `X-Hub-Signature-256`, jadi permintaan palsu ditolak.
- Mesej STOP dihormati: agent ucap selamat tinggal sekali sahaja.
- Agent tidak boleh memberi diskaun, menetapkan harga lain, atau menerima bayaran. Perkara itu diserahkan kepada anda.
- Sejarah perbualan disimpan dalam `data\wa\` (gitignored).

## Sebelum guna dengan pemilik sebenar (belum dibuat)
- **Nombor perniagaan sebenar** dengan pengesahan perniagaan Meta. Token tetap perlu disediakan melalui System User.
- **Mesej pertama kepada kedai** mesti menggunakan templat yang diluluskan Meta, atau dihantar sendiri oleh anda. Mesej pemasaran automatik kepada orang yang belum bersetuju melanggar polisi WhatsApp.
- **Kos mesej** dikenakan oleh Meta mengikut kategori. Rujuk halaman harga rasmi Meta.
- **Pelayan yang hidup 24 jam**, sama ada hosting atau komputer yang sentiasa terpasang.
