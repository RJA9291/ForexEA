# Backtests XauLondonBreakout with the news filter and daily loss limit (variants fixed before testing).
# "oos" = 2022-2023 (the first orders are in July 2022), not used for any earlier London Breakout test. MT5 must be closed first and stays
# closed afterwards. Live EAs on charts are disabled during the runs; common.ini is restored at the end.
param([string[]]$Only = @())

$terminal  = "C:\Program Files\MetaTrader 5\terminal64.exe"
$dataId    = "D0E8209F77C8CF37AD8BF550E51FF075"
$common    = "$env:APPDATA\MetaQuotes\Terminal\$dataId\config\common.ini"
$agentLogs = "$env:APPDATA\MetaQuotes\Tester\$dataId\Agent-127.0.0.1-3000\logs"
$outDir    = Join-Path $PSScriptRoot "variants"
if (Get-Process terminal64 -ErrorAction SilentlyContinue) { throw "Close MetaTrader 5 first." }

$periods = [ordered]@{ "main" = @("2024.01.02", "2026.11.20"); "oos" = @("2022.01.03", "2023.12.29") }
# name = deposit, news mode, daily loss %. The $1,000 pair is forced to the minimum lot, so the limit has work to do.
$variants = [ordered]@{
    "base" = @(10000, 0, 0); "news_cancel" = @(10000, 1, 0); "news_flat" = @(10000, 2, 0); "news_skip" = @(10000, 3, 0)
    "dl3" = @(10000, 0, 3); "1k_base" = @(1000, 0, 0); "1k_dl3" = @(1000, 0, 3)
}
$backup = "$common.london.bak"
Copy-Item $common $backup -Force
try {
    foreach ($per in $periods.Keys) { foreach ($v in $variants.Keys) {
        $name = "lb_${per}_$v"
        if ($Only.Count -gt 0 -and $Only -notcontains $name) { continue }
        $from, $to = $periods[$per]
        $dep, $news, $dl = $variants[$v]
        $ini = Join-Path $outDir "$name.ini"
        @("[Experts]", "Enabled=0", "", "[Tester]", "Expert=XauLondonBreakout.ex5", "Symbol=XAUUSD", "Period=M5", "Model=0",
          "Optimization=0", "FromDate=$from", "ToDate=$to", "ForwardMode=0", "Deposit=$dep", "Currency=USD",
          "Leverage=100", "ExecutionMode=0", "ShutdownTerminal=1", "", "[TesterInputs]",
          "InpRiskPercent=1.0||1.0||0.1||5||N", "InpAllowMinLot=true||false||0||true||N", "InpMaxRiskPercent=10.0||10||1||20||N",
          "InpKillSwitchDDPct=100||20||1||100||N", "InpMaxDailyLossPct=$dl||0||1||10||N",
          "InpRangeStartHour=3||0||1||23||N", "InpRangeEndHour=8||0||1||23||N", "InpCloseHour=21||0||1||23||N",
          "InpMinRangePct=0.30||0.1||0.05||1||N", "InpMaxRangePct=1.60||1||0.1||3||N", "InpBufferPips=5||0||1||20||N",
          "InpMaxSLPct=0.60||0.2||0.1||2||N", "InpTPR=2.5||1||0.5||5||N", "InpBreakevenR=1.5||0||0.5||3||N",
          "InpMaxSpreadPoints=150||150||1||300||N", "InpEscapeMode=0||0||1||3||N",
          "InpTimeStopHours=3||1||1||12||N", "InpTimeStopMinR=0.5||0||0.1||2||N",
          "InpNewsMode=$news||0||1||3||N", "InpNewsBeforeMin=30||0||5||120||N") | Set-Content $ini -Encoding ascii

        $started = Get-Date
        $p = Start-Process $terminal -ArgumentList "/config:`"$ini`"" -PassThru
        if (-not $p.WaitForExit(2400000)) { throw "$name did not finish; MT5 (pid $($p.Id)) is still open." }
        "===== $name ($([int]((Get-Date) - $started).TotalSeconds)s)"
        $log = Get-ChildItem $agentLogs -ErrorAction SilentlyContinue | Where-Object LastWriteTime -ge $started |
               Sort-Object LastWriteTime | Select-Object -Last 1
        if (-not $log) { "no tester log written"; continue }
        $text = Get-Content $log.FullName -Encoding Unicode
        $hit = $text | Select-String "XauLondonBreakout spec" | Select-Object -Last 1
        if (-not $hit) { "EA did not start"; $text | Select-Object -Last 15; continue }
        $run = $text[($hit.LineNumber - 1)..($text.Count - 1)]
        $run | Set-Content (Join-Path $outDir "$name.log") -Encoding utf8
        $run | Select-String "final balance|XLB year|XLB total|XLB outcome" | ForEach-Object { $_.Line -replace '^.*(XLB |final balance)', '$1' }
    } }
} finally {
    if (-not (Get-Process terminal64 -ErrorAction SilentlyContinue)) { Move-Item $backup $common -Force }
    else { Write-Warning "MT5 still open: restore $common from $backup after closing it." }
}
