$ErrorActionPreference = "Stop"
$terminal = $env:MT5_TERMINAL_PATH
$dataPath = $env:MT5_DATA_PATH
if (-not $terminal -or -not (Test-Path $terminal)) { throw "MT5_TERMINAL_PATH must point to terminal64.exe." }
if (-not $dataPath -or -not (Test-Path $dataPath)) { throw "MT5_DATA_PATH must point to the active MT5 data folder." }
$symbol = $env:TEST_SYMBOL
$period = $env:TEST_TIMEFRAME
$from = $env:TEST_FROM
$to = $env:TEST_TO
if (-not $symbol -or -not $period -or -not $from -or -not $to) { throw "Missing tester inputs." }
$periodMap = @{ M15 = "15"; M30 = "30"; H1 = "16385" }
if (-not $periodMap.ContainsKey($period)) { throw "Unsupported timeframe: $period" }
foreach ($date in @($from,$to)) {
  $parsed = [datetime]::MinValue
  if (-not [datetime]::TryParseExact($date,"yyyy.MM.dd",$null,[Globalization.DateTimeStyles]::None,[ref]$parsed)) { throw "Dates must use YYYY.MM.DD." }
}
if ([datetime]::ParseExact($from,"yyyy.MM.dd",$null) -ge [datetime]::ParseExact($to,"yyyy.MM.dd",$null)) { throw "Start date must precede end date." }
$outDir = Join-Path $PSScriptRoot "output"
New-Item -ItemType Directory -Force -Path $outDir | Out-Null
$stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$report = Join-Path $outDir "MadarAI-$symbol-$period-$stamp.html"
$ini = Join-Path $outDir "tester-$stamp.ini"
$config = @"
[Tester]
Expert=MadarAI_GoldPro.ex5
Symbol=$symbol
Period=$($periodMap[$period])
Model=4
Optimization=0
FromDate=$from
ToDate=$to
ForwardMode=0
Deposit=10000
Currency=USD
Leverage=100
Report=$report
ReplaceReport=1
ShutdownTerminal=1
"@
Set-Content -Path $ini -Value $config -Encoding Unicode
Write-Host "Running MT5 real-tick tester: $symbol $period $from - $to"
$p = Start-Process -FilePath $terminal -ArgumentList "/config:`"$ini`"" -PassThru -Wait
Start-Sleep -Seconds 3
if (-not (Test-Path $report)) { throw "MT5 did not produce a report. Check broker history, symbol, terminal journal and tester settings. Exit code $($p.ExitCode)" }
$item = Get-Item $report
if ($item.Length -lt 1000) { throw "Tester report is unexpectedly small." }
@"
Completed: $(Get-Date -Format o)
Symbol: $symbol
Timeframe: $period
Period: $from to $to
Tester model: Every tick based on real ticks (Model=4)
Report: $report
Report bytes: $($item.Length)
Process exit code: $($p.ExitCode)
Review profit factor, expected payoff, drawdown, trade count and journal. Report generation is not a profitability verdict.
"@ | Set-Content (Join-Path $outDir "run-summary.txt") -Encoding UTF8
