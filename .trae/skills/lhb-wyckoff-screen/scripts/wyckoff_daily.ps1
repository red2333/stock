param(
    [Parameter(Mandatory = $true)][string]$Codes,
    [string]$End = "",
    [int]$LookbackDays = 400
)

$ErrorActionPreference = "Stop"

if ([string]::IsNullOrWhiteSpace($End)) {
    $End = (Get-Date).ToString("yyyy-MM-dd")
}
$endCompact = $End -replace "-", ""
$begCompact = ([datetime]::Parse($End)).AddDays(-$LookbackDays).ToString("yyyyMMdd")

function Get-Secid([string]$code) {
    if ($code.StartsWith("6")) { return "1.$code" }
    return "0.$code"
}

$codeList = $Codes -split "[,;\s]+" | Where-Object { $_ -ne "" }

foreach ($code in $codeList) {
    $secid = Get-Secid $code
    $url = "https://push2his.eastmoney.com/api/qt/stock/kline/get?secid=$secid&fields1=f1,f2,f3&fields2=f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61&klt=101&fqt=1&beg=$begCompact&end=$endCompact"
    try {
        $r = Invoke-RestMethod -Uri $url -TimeoutSec 30
        if ($null -eq $r.data -or $null -eq $r.data.klines -or $r.data.klines.Count -eq 0) {
            Write-Output "FAIL $code -> no kline returned"
            continue
        }

        $name = $r.data.name
        $rows = New-Object System.Collections.ArrayList
        foreach ($line in $r.data.klines) {
            $p = $line -split ','
            $o = [PSCustomObject]@{
                Date  = $p[0]
                Open  = [double]$p[1]
                Close = [double]$p[2]
                High  = [double]$p[3]
                Low   = [double]$p[4]
                Vol   = [double]$p[5]
                Pct   = [double]$p[8]
            }
            [void]$rows.Add($o)
        }

        $n = $rows.Count
        if ($n -lt 65) {
            Write-Output "WARN $code 样本不足($n根)，判定可靠性低"
        }
        $last = $rows[$n - 1]

        $w250 = $rows | Select-Object -Last ([Math]::Min(250, $n))
        $w120 = $rows | Select-Object -Last ([Math]::Min(120, $n))
        $w60  = $rows | Select-Object -Last ([Math]::Min(60, $n))
        $w20  = $rows | Select-Object -Last ([Math]::Min(20, $n))
        $w5   = $rows | Select-Object -Last ([Math]::Min(5, $n))

        $h250 = ($w250 | Measure-Object High -Maximum).Maximum
        $l250 = ($w250 | Measure-Object Low -Minimum).Minimum
        $h120 = ($w120 | Measure-Object High -Maximum).Maximum
        $l120 = ($w120 | Measure-Object Low -Minimum).Minimum
        $h60  = ($w60 | Measure-Object High -Maximum).Maximum
        $l60  = ($w60 | Measure-Object Low -Minimum).Minimum
        $h20  = ($w20 | Measure-Object High -Maximum).Maximum
        $l20  = ($w20 | Measure-Object Low -Minimum).Minimum
        $l5   = ($w5  | Measure-Object Low -Minimum).Minimum
        $h5   = ($w5  | Measure-Object High -Maximum).Maximum

        $a20  = ($w20 | Measure-Object Vol -Average).Average
        $a60  = ($w60 | Measure-Object Vol -Average).Average
        $a120 = ($w120 | Measure-Object Vol -Average).Average
        $a5   = ($w5 | Measure-Object Vol -Average).Average

        $pos250 = 0.0
        if ($h250 -ne $l250) { $pos250 = [Math]::Round(($last.Close - $l250) / ($h250 - $l250) * 100, 1) }

        $w60width = 0.0
        if ($l60 -ne 0) { $w60width = [Math]::Round(($h60 - $l60) / $l60 * 100, 1) }

        $chg60 = 0.0
        $base60 = $rows[[Math]::Max(0, $n - 60)]
        if ($base60.Close -ne 0) { $chg60 = [Math]::Round(($last.Close - $base60.Close) / $base60.Close * 100, 2) }

        $chg5 = 0.0
        $base5 = $rows[[Math]::Max(0, $n - 5)]
        if ($base5.Close -ne 0) { $chg5 = [Math]::Round(($last.Close - $base5.Close) / $base5.Close * 100, 2) }

        $r20_60 = 0.0
        if ($a60 -gt 0) { $r20_60 = [Math]::Round($a20 / $a60, 2) }
        $r20_120 = 0.0
        if ($a120 -gt 0) { $r20_120 = [Math]::Round($a20 / $a120, 2) }

        # ---- auto signals (hints only, manual confirmation required) ----
        $isTR = ($w60width -lt 30) -and ([Math]::Abs($chg60) -lt 15) -and ($r20_60 -ge 0.7) -and ($r20_60 -le 1.3)
        $springCand = ($l5 -le ($l60 * 1.005)) -and ($last.Close -gt ($l5 * 1.05))
        $sosCand = ($last.Close -gt ($h60 * 0.995)) -and ($last.Vol -gt (1.5 * $a20))
        $highPos = ($pos250 -gt 85)
        $breakdown = ($chg5 -lt -10) -and ($last.Close -lt ($l60 * 1.03))
        $effortNoResult = ($last.Close -gt ($h60 * 0.97)) -and ($last.Vol -lt (0.8 * $a20))

        Write-Output ""
        Write-Output "=============== $code $name ==============="
        Write-Output ("last {0}  close={1}  pct={2}%  vol={3:N0}  volr20={4}x" -f $last.Date, $last.Close, $last.Pct, $last.Vol, [Math]::Round($last.Vol / $a20, 2))
        Write-Output ("pos250={0}%  (250d high={1} low={2})" -f $pos250, $h250, $l250)
        Write-Output ("range60 high={0} low={1} width={2}%  chg60={3}%  chg5={4}%" -f $h60, $l60, $w60width, $chg60, $chg5)
        Write-Output ("avgvol 5/20/60/120 = {0:N0}/{1:N0}/{2:N0}/{3:N0}  r20_60={4}  r20_120={5}" -f $a5, $a20, $a60, $a120, $r20_60, $r20_120)
        Write-Output ("SIGNALS: TR={0} Spring={1} SOS={2} HighPos={3} Breakdown={4} EffortNoResult={5}" -f $isTR, $springCand, $sosCand, $highPos, $breakdown, $effortNoResult)

        Write-Output "-- last 60d in 10d segments (high/low/close/avgvol/segchg) --"
        $segStart = [Math]::Max(0, $n - 60)
        $i = $segStart
        while ($i -lt $n) {
            $j = [Math]::Min($i + 9, $n - 1)
            $sh = -1.0e9; $sl = 1.0e9; $svSum = 0.0; $cnt = 0
            for ($k = $i; $k -le $j; $k++) {
                if ($rows[$k].High -gt $sh) { $sh = $rows[$k].High }
                if ($rows[$k].Low -lt $sl) { $sl = $rows[$k].Low }
                $svSum += $rows[$k].Vol
                $cnt++
            }
            $segVol = $svSum / $cnt
            $segClose = $rows[$j].Close
            $segOpen = $rows[$i].Open
            $segChg = 0.0
            if ($segOpen -ne 0) { $segChg = [Math]::Round(($segClose - $segOpen) / $segOpen * 100, 2) }
            Write-Output ("{0}..{1} | H={2} L={3} C={4} | avgV={5:N0} | chg={6}%" -f $rows[$i].Date, $rows[$j].Date, $sh, $sl, $segClose, $segVol, $segChg)
            $i += 10
        }

        Write-Output "-- last 20 bars (date open high low close pct vol volr20) --"
        $st = [Math]::Max(0, $n - 20)
        for ($k = $st; $k -lt $n; $k++) {
            $bar = $rows[$k]
            $vr = 0.0
            if ($a20 -gt 0) { $vr = [Math]::Round($bar.Vol / $a20, 2) }
            Write-Output ("{0} {1,8} {2,8} {3,8} {4,8} {5,7}% {6,11:N0} x{7}" -f $bar.Date, $bar.Open, $bar.High, $bar.Low, $bar.Close, $bar.Pct, $bar.Vol, $vr)
        }
    }
    catch {
        Write-Output "FAIL $code -> $($_.Exception.Message)"
    }
}

Write-Output ""
Write-Output "=== DONE. Signals are hints only; confirm Wyckoff phase manually. ==="
