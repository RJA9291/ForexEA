# Backtests XauStrategyLab strategies 5-9: VWAP set, multi-timeframe and SMC order block (rules fixed before testing). Pass rule, also fixed beforehand:
# net profit and PF > 1 in BOTH periods, with at least 30 trades in each.
# "oos" = 2022-2023 (tick data starts mid-2022). MT5 must be closed first and stays
# closed afterwards. Live EAs on charts are disabled during the runs; common.ini is restored at the end.
param([string[]]$Only = @())

$terminal  = "C:\Program Files\MetaTrader 5\terminal64.exe"
$dataId    = "D0E8209F77C8CF37AD8BF550E51FF075"
$common    = "$env:APPDATA\MetaQuotes\Terminal\$dataId\config\common.ini"
$agentLogs = "$env:APPDATA\MetaQuotes\Tester\$dataId\Agent-127.0.0.1-3000\logs"
$outDir    = Join-Path $PSScriptRoot "variants"
if (Get-Process terminal64 -ErrorAction SilentlyContinue) { throw "Close MetaTrader 5 first." }

$periods = [ordered]@{ "main" = @("2024.01.02", "2026.11.20"); "oos" = @("2022.01.03", "2023.12.29") }
# name = strategy, breakeven R (0 for VWAP-target trades, whose R cannot be recovered from the TP), TP in R, MTF levels, SMC needs FVG, SMC needs H4 trend
$variants = [ordered]@{ "vwap_fade" = @(5, 0, 2, 3, 0, 0); "avwap_pull" = @(6, 1.0, 2, 3, 0, 0); "vwap_band" = @(7, 0, 2, 3, 0, 0)
    "mtf3" = @(8, 1.0, 2, 3, 0, 0); "mtf3_tp3" = @(8, 1.0, 3, 3, 0, 0); "mtf1_h1only" = @(8, 1.0, 2, 1, 0, 0)
    "smc_ob" = @(9, 1.0, 2, 3, 0, 0); "smc_ob_fvg" = @(9, 1.0, 2, 3, 1, 0); "smc_ob_fvg_h4" = @(9, 1.0, 2, 3, 1, 1) }
$backup = "$common.vwap.bak"
Copy-Item $common $backup -Force
try {
    foreach ($per in $periods.Keys) { foreach ($v in $variants.Keys) {
        $name = "${v}_$per"
        if ($Only.Count -gt 0 -and $Only -notcontains $name) { continue }
        $from, $to = $periods[$per]
        $strat, $be, $tpr, $lv, $fvg, $h4 = $variants[$v]
        $ini = Join-Path $outDir "$name.ini"
        @("[Experts]", "Enabled=0", "", "[Tester]", "Expert=XauStrategyLab.ex5", "Symbol=XAUUSD", "Period=M5", "Model=0",
          "Optimization=0", "FromDate=$from", "ToDate=$to", "ForwardMode=0", "Deposit=10000", "Currency=USD",
          "Leverage=100", "ExecutionMode=0", "ShutdownTerminal=1", "", "[TesterInputs]",
          "InpStrategy=$strat||1||1||9||N", "InpRiskPercent=1.0||1||0.1||5||N", "InpTPR=$tpr||2||0.5||5||N",
          "InpBreakevenR=$be||0||0.5||3||N", "InpSLBufferATR=0.2||0.2||0.1||1||N", "InpMinSLATR=0.3||0.3||0.1||1||N",
          "InpMaxSLATR=2.0||2||0.1||5||N", "InpMaxTradesPerDay=2||2||1||10||N", "InpStartHour=8||8||1||23||N",
          "InpEndHour=21||21||1||24||N", "InpMaxSpreadPoints=150||150||1||300||N", "InpSRTouchATR=0.15||0.15||0.05||1||N",
          "InpTkMinSLPips=20||20||1||100||N", "InpTkMaxSLPips=80||80||1||200||N", "InpTkTouchHours=12||12||1||48||N",
          "InpTkTF=5||5||1||5||N", "InpMinRR=1.0||1||0.1||3||N", "InpMtfLevels=$lv||3||1||3||N", "InpObNeedFvg=$([bool]$fvg)||false||0||true||N", "InpObNeedH4Trend=$([bool]$h4)||false||0||true||N", "InpMagic=920300||920300||1||920399||N") | Set-Content $ini -Encoding ascii

        $started = Get-Date
        $p = Start-Process $terminal -ArgumentList "/config:`"$ini`"" -PassThru
        if (-not $p.WaitForExit(2400000)) { throw "$name did not finish; MT5 (pid $($p.Id)) is still open." }
        "===== $name ($([int]((Get-Date) - $started).TotalSeconds)s)"
        $log = Get-ChildItem $agentLogs -ErrorAction SilentlyContinue | Where-Object LastWriteTime -ge $started |
               Sort-Object LastWriteTime | Select-Object -Last 1
        if (-not $log) { "no tester log written"; continue }
        $text = Get-Content $log.FullName -Encoding Unicode
        $hit = $text | Select-String "XauStrategyLab spec" | Select-Object -Last 1
        if (-not $hit) { "EA did not start"; $text | Select-Object -Last 15; continue }
        $run = $text[($hit.LineNumber - 1)..($text.Count - 1)]
        $run | Set-Content (Join-Path $outDir "$name.log") -Encoding utf8
        $run | Select-String -CaseSensitive "final balance|LAB \w+ (year|total)|LAB outcome" | ForEach-Object { $_.Line -replace '^.*(LAB |final balance)', '$1' }
    } }
} finally {
    if (-not (Get-Process terminal64 -ErrorAction SilentlyContinue)) { Move-Item $backup $common -Force }
    else { Write-Warning "MT5 still open: restore $common from $backup after closing it." }
}

