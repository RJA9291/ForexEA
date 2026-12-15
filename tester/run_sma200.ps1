# Backtests XauSma200 (variants fixed before testing) and prints the EA's own result lines.
# MT5 must be closed first and stays closed afterwards. Live EAs on charts are disabled during the runs;
# the terminal's common.ini is restored at the end.
param([string[]]$Only = @())

$terminal  = "C:\Program Files\MetaTrader 5\terminal64.exe"
$dataId    = "D0E8209F77C8CF37AD8BF550E51FF075"
$common    = "$env:APPDATA\MetaQuotes\Terminal\$dataId\config\common.ini"
$agentLogs = "$env:APPDATA\MetaQuotes\Tester\$dataId\Agent-127.0.0.1-3000\logs"
$outDir    = Join-Path $PSScriptRoot "variants"
if (Get-Process terminal64 -ErrorAction SilentlyContinue) { throw "Close MetaTrader 5 first." }

# name = deposit, disaster SL %, kill switch % (nokill is diagnostic only: it shows the whole period)
$variants = [ordered]@{
    "sma200_10k"       = @(10000, 0, 20)
    "sma200_100k"      = @(100000, 0, 20)
    "sma200_100k_sl15" = @(100000, 15, 20)
    "sma200_100k_nokill" = @(100000, 0, 100)
}
$backup = "$common.sma200.bak"
Copy-Item $common $backup -Force
try {
    foreach ($name in $variants.Keys) {
        if ($Only.Count -gt 0 -and $Only -notcontains $name) { continue }
        $dep, $sl, $kill = $variants[$name]
        $ini = Join-Path $outDir "$name.ini"
        @("[Experts]", "Enabled=0", "", "[Tester]", "Expert=XauSma200.ex5", "Symbol=XAUUSD", "Period=H1", "Model=1",
          "Optimization=0", "FromDate=2022.01.03", "ToDate=2026.12.11", "ForwardMode=0", "Deposit=$dep", "Currency=USD",
          "Leverage=100", "ExecutionMode=0", "ShutdownTerminal=1", "", "[TesterInputs]",
          "InpSmaPeriod=200||200||1||300||N", "InpTradeHour=2||2||1||23||N", "InpTargetVolPct=10.0||10||1||20||N",
          "InpVolDays=60||60||1||120||N", "InpMaxLeverage=1.0||1||0.1||2||N", "InpForceMinLot=false||false||0||true||N",
          "InpDisasterSLPct=$sl||0||1||30||N", "InpKillSwitchDDPct=$kill||20||1||100||N",
          "InpMaxSpreadPoints=150||150||1||300||N", "InpMagic=920301||920301||1||920302||N") | Set-Content $ini -Encoding ascii

        $started = Get-Date
        $p = Start-Process $terminal -ArgumentList "/config:`"$ini`"" -PassThru
        if (-not $p.WaitForExit(1500000)) { throw "$name did not finish; MT5 (pid $($p.Id)) is still open." }
        "===== $name"
        $log = Get-ChildItem $agentLogs -ErrorAction SilentlyContinue | Where-Object LastWriteTime -ge $started |
               Sort-Object LastWriteTime | Select-Object -Last 1
        if (-not $log) { "no tester log written"; continue }
        $text = Get-Content $log.FullName -Encoding Unicode
        $hit = $text | Select-String "XauSma200 spec" | Select-Object -Last 1
        if (-not $hit) { "EA did not start"; $text | Select-Object -Last 15; continue }
        $run = $text[($hit.LineNumber - 1)..($text.Count - 1)]
        $run | Set-Content (Join-Path $outDir "$name.log") -Encoding utf8
        $run | Select-String "XauSma200 spec|XS2 |KILL|final balance|error|failed" | Select-Object -First 40 | ForEach-Object { $_.Line }
    }
} finally {
    if (-not (Get-Process terminal64 -ErrorAction SilentlyContinue)) { Move-Item $backup $common -Force }
    else { Write-Warning "MT5 still open: restore $common from $backup after closing it." }
}
