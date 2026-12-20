# Pelancar Agent Jualan (Telegram). Dijalankan oleh MULA-TELEGRAM.bat.
# Token hanya ditaip di sini (tersembunyi), tidak disimpan dalam mana-mana fail projek.
param([string]$Nombor = "")
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")

Write-Host ""
Write-Host "=== Agent Jualan Laman Kedai (ujian Telegram) ===" -ForegroundColor Yellow
Write-Host ""

$ant = Get-Command ant -ErrorAction SilentlyContinue
if (-not $ant) {
    $cari = Get-ChildItem "$env:LOCALAPPDATA\Microsoft\WinGet\Packages\Anthropic.Ant*\ant.exe" -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($cari) { $ant = $cari.FullName } else { Write-Host "Arahan 'ant' tiada. Jalankan: winget install Anthropic.Ant" -ForegroundColor Red; Read-Host "Tekan Enter untuk tutup"; exit 1 }
} else { $ant = $ant.Source }

if (-not $env:ANTHROPIC_API_KEY) {
    $status = (& $ant auth status 2>&1 | Out-String)
    if ($status -match "not configured|run .ant auth login") {
        Write-Host "[1/3] Log masuk Claude Console. Browser akan dibuka..." -ForegroundColor Cyan
        & $ant auth login
        $status = (& $ant auth status 2>&1 | Out-String)
        if ($status -match "not configured") { Write-Host "Log masuk Claude belum berjaya." -ForegroundColor Red; Read-Host "Tekan Enter untuk tutup"; exit 1 }
    }
}
Write-Host "[1/3] Claude: sudah log masuk." -ForegroundColor Green

if (-not $env:TG_BOT_TOKEN) { $env:TG_BOT_TOKEN = [Environment]::GetEnvironmentVariable("TG_BOT_TOKEN", "User") }
if (-not $env:TG_BOT_TOKEN) {
    Write-Host "[2/3] Tampal token dari @BotFather (tidak akan dipaparkan), kemudian tekan Enter:" -ForegroundColor Cyan
    $s = Read-Host -AsSecureString
    $b = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($s)
    $env:TG_BOT_TOKEN = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($b).Trim()
    [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($b)
    if (-not $env:TG_BOT_TOKEN) { Write-Host "Token kosong." -ForegroundColor Red; Read-Host "Tekan Enter untuk tutup"; exit 1 }
    $jwp = Read-Host "Simpan token dalam akaun Windows anda supaya tidak perlu tampal lagi? (y/n)"
    if ($jwp -eq "y") { [Environment]::SetEnvironmentVariable("TG_BOT_TOKEN", $env:TG_BOT_TOKEN, "User"); Write-Host "Disimpan." -ForegroundColor Green }
}
Write-Host "[2/3] Token Telegram: sedia." -ForegroundColor Green

$csv = Get-ChildItem "data\[0-9]*.csv" | Sort-Object Name | Select-Object -Last 1
if (-not $csv) { Write-Host "Tiada fail kedai dalam data\." -ForegroundColor Red; Read-Host "Tekan Enter untuk tutup"; exit 1 }
$nombor = $Nombor
if (-not $nombor) { $nombor = Read-Host "[3/3] Kedai baris ke berapa dalam $($csv.Name)? (Enter = 11, Warong Din)" }
if (-not $nombor) { $nombor = "11" }

$env:PYTHONIOENCODING = "utf-8"
Write-Host ""
Write-Host "Bot sedang hidup. Biarkan tetingkap ini terbuka. Ctrl+C untuk berhenti." -ForegroundColor Yellow
python agent_whatsapp\telegram.py $csv.FullName --nombor $nombor
Read-Host "Tekan Enter untuk tutup"
