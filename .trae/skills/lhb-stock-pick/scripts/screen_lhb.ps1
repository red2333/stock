param(
    [string]$Date = "",
    [int]$Top = 12
)

$ErrorActionPreference = 'Stop'
$script:h = @{'User-Agent' = 'Mozilla/5.0'}

# 一线游资营业部关键词（可自行增补）
$script:hotRe = '上海江苏路|上海溧阳路|绍兴|宁波桑田路|上海分公司|杭州上塘路|深圳金田路|上海牡丹江路'

function Get-Data([string]$rep, [string]$filter) {
    $all = New-Object System.Collections.ArrayList
    $pn = 1
    # 东财服务端把 pageSize 压到 500，必须按 result.pages 翻页（旧版按 <5000 判断会漏数据）
    while ($pn -le 40) {
        $u = "https://datacenter-web.eastmoney.com/api/data/v1/get?reportName=$rep&columns=ALL&pageNumber=$pn&pageSize=5000&source=WEB&client=WEB&filter=$filter"
        try { $r = Invoke-RestMethod -Uri $u -Headers $script:h -TimeoutSec 120 } catch { break }
        if ($r.success -ne $true -or $null -eq $r.result) { break }
        $d = @($r.result.data)
        if ($d.Count -eq 0) { break }
        [void]$all.AddRange($d)
        $pages = 1
        if ($r.result.pages) { $pages = [int]$r.result.pages }
        if ($pn -ge $pages) { break }
        $pn++
    }
    return $all.ToArray()
}

# 上榜原因分类：被动型（跌停/利空/大宗/出逃）直接剔除
function Get-ReasonClass([string]$why) {
    if ([string]::IsNullOrWhiteSpace($why)) { return '缺失' }
    # 不能用 '跌幅' 单字，否则会误匹配 "有价格涨跌幅限制的..."
    if ($why -match '跌幅偏离值|跌幅达到15%|跌幅达15%|利空|大宗交易|违法违规|风险警示|退市|终止上市') { return '被动' }
    return '主动'
}

# 日K：20日均线 / 近20日高低 / 近50日累计涨幅
function Get-Json([string]$u) {
    for ($i = 0; $i -lt 3; $i++) {
        try { return Invoke-RestMethod -Uri $u -Headers $script:h -TimeoutSec 60 } catch { Start-Sleep -Milliseconds 400 }
    }
    return $null
}

function Get-KlineStat($closes, $lows, $highs) {
    $n = $closes.Count
    if ($n -lt 25) { return $null }
    $ma20 = ($closes[($n - 20)..($n - 1)] | Measure-Object -Average).Average
    $low20 = ($lows[($n - 20)..($n - 1)] | Measure-Object -Minimum).Minimum
    $high20 = ($highs[($n - 20)..($n - 1)] | Measure-Object -Maximum).Maximum
    $chg50 = $null
    if ($n -ge 51 -and $closes[$n - 51] -gt 0) { $chg50 = ($closes[$n - 1] / $closes[$n - 51] - 1) * 100 }
    return [pscustomobject]@{ Close = $closes[$n - 1]; MA20 = $ma20; Low20 = $low20; High20 = $high20; Chg50 = $chg50; Bars = $n }
}

function Get-Kline([string]$code, [string]$endDate) {
    # 主源：东方财富（前复权）
    $sec = if ($code.StartsWith('6')) { "1.$code" } else { "0.$code" }
    $beg = ([datetime]::Parse($endDate)).AddDays(-330).ToString('yyyyMMdd')
    $end = ([datetime]::Parse($endDate)).ToString('yyyyMMdd')
    $u = "https://push2his.eastmoney.com/api/qt/stock/kline/get?secid=$sec&fields1=f1,f2,f3&fields2=f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61&klt=101&fqt=1&beg=$beg&end=$end"
    $resp = Get-Json $u
    if ($null -ne $resp -and $null -ne $resp.data) {
        $k = @($resp.data.klines)
        if ($k.Count -ge 25) {
            $closes = New-Object System.Collections.ArrayList
            $lows = New-Object System.Collections.ArrayList
            $highs = New-Object System.Collections.ArrayList
            foreach ($l in $k) {
                $a = $l.Split(',')
                [void]$closes.Add([double]$a[2]); [void]$highs.Add([double]$a[3]); [void]$lows.Add([double]$a[4])
            }
            $st = Get-KlineStat $closes $lows $highs
            if ($st) { return $st }
        }
    }

    # 备源：腾讯（前复权），东财 push2his 偶发整段连接被拒时兜底
    $prefix = 'sz'
    if ($code.StartsWith('6')) { $prefix = 'sh' }
    elseif ($code -match '^(8|4|920)') { $prefix = 'bj' }
    $sym = "$prefix$code"
    $resp2 = $null
    for ($i = 0; $i -lt 3; $i++) {
        Start-Sleep -Milliseconds (250 * ($i + 1))
        $resp2 = Get-Json "https://ifzq.gtimg.cn/appstock/app/fqkline/get?param=$sym,day,,,320,qfq"
        if ($null -ne $resp2 -and $null -ne $resp2.data -and $null -ne $resp2.data.$sym) { break }
    }
    if ($null -eq $resp2 -or $null -eq $resp2.data) { return $null }
    $node = $resp2.data.$sym
    if ($null -eq $node) { return $null }
    $arr = @($node.qfqday)
    if ($arr.Count -lt 25) { $arr = @($node.day) }   # 部分科创板/新股无前复权序列
    if ($arr.Count -lt 25) { return $null }
    $c2 = New-Object System.Collections.ArrayList
    $l2 = New-Object System.Collections.ArrayList
    $h2 = New-Object System.Collections.ArrayList
    foreach ($row in $arr) {
        $a = @($row)
        if ($a.Count -lt 5) { continue }
        if ([string]$a[0] -gt $endDate) { continue }   # 只取到 T 日，剔除盘中未确认的当日K线
        [void]$c2.Add([double]$a[2]); [void]$h2.Add([double]$a[3]); [void]$l2.Add([double]$a[4])
    }
    return (Get-KlineStat $c2 $l2 $h2)
}

# ---------- 1. 定位交易日 ----------
if (-not $Date) { $Date = (Get-Date).AddDays(-1).ToString('yyyy-MM-dd') }
Write-Output "查询日期: $Date"

$det = @(Get-Data 'RPT_DAILYBILLBOARD_DETAILSNEW' "(TRADE_DATE%3D%27$Date%27)")
if ($det.Count -eq 0) {
    $d0 = [datetime]::Parse($Date)
    for ($i = 1; $i -le 6; $i++) {
        $d0 = $d0.AddDays(-1)
        $try = $d0.ToString('yyyy-MM-dd')
        $det = @(Get-Data 'RPT_DAILYBILLBOARD_DETAILSNEW' "(TRADE_DATE%3D%27$try%27)")
        if ($det.Count -gt 0) { $Date = $try; break }
    }
}
if ($det.Count -eq 0) {
    Write-Output "无数据: $Date 及其前 6 日都没有龙虎榜。龙虎榜通常于交易日 17:00-18:00 公布。"
    return
}
Write-Output "实际使用日期: $Date   主表行数: $($det.Count)"

$filter = "(TRADE_DATE%3D%27$Date%27)"
$script:buy = @(Get-Data 'RPT_BILLBOARD_DAILYDETAILSBUY' $filter)
$script:sell = @(Get-Data 'RPT_BILLBOARD_DAILYDETAILSSELL' $filter)
Write-Output "买入席位行数: $($script:buy.Count)   卖出席位行数: $($script:sell.Count)"

$codes = @($det | ForEach-Object { $_.SECURITY_CODE } | Sort-Object -Unique)
Write-Output "上榜个股: $($codes.Count) 只（主表 $($det.Count) 行，多原因为同一标的）`n"

# ---------- 2. 历史榜单（近20日）：连续三日净额 + 上一交易日席位 ----------
$begH = ([datetime]::Parse($Date)).AddDays(-20).ToString('yyyy-MM-dd')
$hist = @(Get-Data 'RPT_DAILYBILLBOARD_DETAILSNEW' "(TRADE_DATE%3E%3D%27$begH%27)(TRADE_DATE%3C%3D%27$Date%27)")
$allDates = @($hist | ForEach-Object { ([datetime]$_.TRADE_DATE).ToString('yyyy-MM-dd') } | Sort-Object -Unique)
$prevDate = @($allDates | Where-Object { $_ -lt $Date } | Select-Object -Last 1)[0]

$netByCodeDate = @{}
foreach ($row in $hist) {
    $c2 = $row.SECURITY_CODE
    $d2 = ([datetime]$row.TRADE_DATE).ToString('yyyy-MM-dd')
    $n2 = 0.0; if ($row.BILLBOARD_NET_AMT) { $n2 = [double]$row.BILLBOARD_NET_AMT }
    if (-not $netByCodeDate.ContainsKey($c2)) { $netByCodeDate[$c2] = @{} }
    if (-not $netByCodeDate[$c2].ContainsKey($d2) -or $n2 -gt $netByCodeDate[$c2][$d2]) { $netByCodeDate[$c2][$d2] = $n2 }
}

$prevBuy = @()
if ($prevDate) {
    $pf = "(TRADE_DATE%3D%27$prevDate%27)"
    $prevBuy = @(Get-Data 'RPT_BILLBOARD_DAILYDETAILSBUY' $pf)
    Write-Output "上一交易日: $prevDate   其买入席位行数: $($prevBuy.Count)"
}

# ---------- 3. 第一阶段：仅用主表硬过滤（原因/净买方向/换手率/占比/净买额门槛） ----------
$stage1 = New-Object System.Collections.ArrayList
foreach ($c in $codes) {
    $grp = @($det | Where-Object { $_.SECURITY_CODE -eq $c })
    $passiveAll = $true
    foreach ($g in $grp) { if ((Get-ReasonClass $g.EXPLANATION) -eq '主动') { $passiveAll = $false } }

    $act = @($grp | Where-Object { (Get-ReasonClass $_.EXPLANATION) -eq '主动' })
    if ($act.Count -gt 0) {
        $x = $act | Sort-Object { if ($_.BILLBOARD_NET_AMT) { [double]$_.BILLBOARD_NET_AMT } else { 0 } } -Descending | Select-Object -First 1
    } else {
        $x = $grp | Sort-Object { if ($_.BILLBOARD_NET_AMT) { [double]$_.BILLBOARD_NET_AMT } else { 0 } } -Descending | Select-Object -First 1
    }

    $net = 0.0; if ($x.BILLBOARD_NET_AMT) { $net = [double]$x.BILLBOARD_NET_AMT }
    $amt = 0.0; if ($x.ACCUM_AMOUNT) { $amt = [double]$x.ACCUM_AMOUNT }
    $lhbAmt = 0.0
    if ($x.BILLBOARD_DEAL_AMT) { $lhbAmt = [double]$x.BILLBOARD_DEAL_AMT }
    else {
        $sb = 0.0; $ss = 0.0
        if ($x.SUM_BUY_AMT) { $sb = [double]$x.SUM_BUY_AMT }
        if ($x.SUM_SELL_AMT) { $ss = [double]$x.SUM_SELL_AMT }
        if ($sb -eq 0 -and $x.BILLBOARD_BUY_AMT) { $sb = [double]$x.BILLBOARD_BUY_AMT }
        if ($ss -eq 0 -and $x.BILLBOARD_SELL_AMT) { $ss = [double]$x.BILLBOARD_SELL_AMT }
        $lhbAmt = $sb + $ss
    }
    # 买入前五合计（官方口径，用于买一集中度分母；席位表明细之和可能小于该值）
    $buyTot = 0.0
    if ($x.BILLBOARD_BUY_AMT) { $buyTot = [double]$x.BILLBOARD_BUY_AMT }
    elseif ($x.SUM_BUY_AMT) { $buyTot = [double]$x.SUM_BUY_AMT }
    $turn = 0.0; if ($x.TURNOVERRATE) { $turn = [double]$x.TURNOVERRATE }
    $cap = 0.0; if ($x.FREE_MARKET_CAP) { $cap = [double]$x.FREE_MARKET_CAP }
    $close = 0.0; if ($x.CLOSE_PRICE) { $close = [double]$x.CLOSE_PRICE }
    $chg = 0.0; if ($x.CHANGE_RATE) { $chg = [double]$x.CHANGE_RATE }

    $ratio = 0.0; if ($amt -gt 0) { $ratio = $lhbAmt / $amt * 100 }
    $power = 0.0; if ($amt -gt 0) { $power = $net / $amt * 100 }

    if ($cap -gt 0) {
        if ($cap -ge 10000000000) { $mkt = '大盘' } else { $mkt = '小盘' }
        $capTxt = [math]::Round($cap / 100000000, 2)
    } else {
        $mkt = '小盘'; $capTxt = $null
    }
    $netFloor = if ($mkt -eq '大盘') { 100000000.0 } else { 50000000.0 }
    # 换手率门槛按流通市值分档：<100亿 10% / 100-500亿 5% / >500亿 3%
    if ($cap -le 0 -or $cap -lt 10000000000) { $turnFloor = 10.0 }
    elseif ($cap -lt 50000000000) { $turnFloor = 5.0 }
    else { $turnFloor = 3.0 }
    # 缩量涨停豁免：涨幅≥9.9% 且净买力度≥10% 且换手低于原分档门槛 → 门槛降为 1%
    $origFloor = $turnFloor
    $limitUp = ($chg -ge 9.9 -and $power -ge 10 -and $turn -lt $origFloor)
    if ($limitUp) { $turnFloor = 1.0 }

    # --- 七步硬过滤（顺序） ---
    $stage = '通过'
    $down = @()
    $tags = @()
    if ($limitUp) { $tags += '缩量涨停' }
    if ($passiveAll) { $stage = '01上榜原因(被动)' }
    elseif ($net -le 0) { $stage = '02净买方向(<0)' }
    elseif ($turn -lt $turnFloor) { $stage = "03换手率(<$turnFloor%)" }
    elseif ($turn -gt 35) { $stage = '03换手率(>35%)' }
    else {
        if ($turn -gt 30) { $tags += '偏热观察' }
        if ($ratio -lt 5) { $stage = '04成交额占比(<5%)' }
        else {
            if ($ratio -lt 10) { $down += '占比5-10%' }
            if ($net -lt $netFloor) {
                if ($mkt -eq '大盘') { $down += '净买<1亿' } else { $down += '净买<5000万' }
            }
        }
    }

    [void]$stage1.Add([pscustomobject]@{
            Code   = $c
            Name   = $x.SECURITY_NAME_ABBR
            Why    = $x.EXPLANATION
            Close  = $close
            Chg    = [math]::Round($chg, 2)
            Turn   = [math]::Round($turn, 2)
            TurnFloor = $turnFloor
            LimitUp = $limitUp
            Net    = $net
            LhbAmt = $lhbAmt
            BuyTot = $buyTot
            Amt    = $amt
            Ratio  = [math]::Round($ratio, 2)
            Power  = [math]::Round($power, 2)
            Mkt    = $mkt
            CapYi  = $capTxt
            Stage  = $stage
            Down   = $down
            Tags   = $tags
            Kill   = ($stage -ne '通过')
        })
}

$passed1 = @($stage1 | Where-Object { -not $_.Kill })
Write-Output "`n第一阶段（原因/方向/换手率/占比）通过: $($passed1.Count) 只 / 总 $($stage1.Count) 只"
$stage1 | Where-Object { $_.Kill } | Group-Object Stage | Sort-Object Count -Descending |
    ForEach-Object { Write-Output ("  淘汰 {0,-22} {1} 只" -f $_.Name, $_.Count) }
$downCnt = @($passed1 | Where-Object { $_.Down.Count -gt 0 }).Count
Write-Output "  其中降级观察（占比5-10% / 净买额未达门槛）: $downCnt 只"

# ---------- 4. 第二阶段：位置 + 高位风险过滤 ----------
$survivors = New-Object System.Collections.ArrayList
foreach ($r in $passed1) {
    $k = Get-Kline $r.Code $Date
    $pos = '数据缺失'
    $riskHigh = $false
    if ($k) {
        if ($r.Close -lt $k.MA20 -and $r.Close -le ($k.Low20 * 1.10)) { $pos = '低位' }
        elseif ($r.Close -ge ($k.High20 * 0.97)) { $pos = '高位' }
        elseif ($r.Close -ge $k.MA20) { $pos = '中位' }
        else { $pos = '中位偏弱' }
        $riskHigh = ($pos -eq '高位')
        if ($null -ne $k.Chg50 -and $k.Chg50 -gt 50) { $riskHigh = $true }
        $r | Add-Member -NotePropertyName MA20 -NotePropertyValue ([math]::Round($k.MA20, 2)) -Force
        $r | Add-Member -NotePropertyName Low20 -NotePropertyValue ([math]::Round($k.Low20, 2)) -Force
        $r | Add-Member -NotePropertyName High20 -NotePropertyValue ([math]::Round($k.High20, 2)) -Force
        $c50 = $null
        if ($null -ne $k.Chg50) { $c50 = [math]::Round($k.Chg50, 1) }
        $r | Add-Member -NotePropertyName Chg50 -NotePropertyValue $c50 -Force
    } else {
        $r | Add-Member -NotePropertyName MA20 -NotePropertyValue $null -Force
        $r | Add-Member -NotePropertyName Low20 -NotePropertyValue $null -Force
        $r | Add-Member -NotePropertyName High20 -NotePropertyValue $null -Force
        $r | Add-Member -NotePropertyName Chg50 -NotePropertyValue $null -Force
    }
    $r | Add-Member -NotePropertyName Pos -NotePropertyValue $pos -Force
    $r | Add-Member -NotePropertyName RiskHigh -NotePropertyValue $riskHigh -Force

    # 第 6 步：高位风险
    if ($riskHigh -and $r.Power -lt 15) {
        $r.Stage = '06高位风险(力度<15%)'
        $r.Kill = $true
        $r.Tags += '高风险诱多'
    } elseif ($riskHigh) {
        $r.Tags += '高位风险'
    }
    # 第 7 步：净买入力度（标记，不剔除）
    if ($r.Power -lt 5) { $r.Tags += '弱流入/警惕对倒' }
    if ($pos -eq '数据缺失') { $r.Tags += '位置数据缺失'; $r.Stage = '06位置数据缺失(不进池)'; $r.Kill = $true }
    [void]$survivors.Add($r)
}

$alive = @($survivors | Where-Object { -not $_.Kill })
$kill6 = @($survivors | Where-Object { $_.Kill }).Count
Write-Output "第二阶段（高位风险）通过: $($alive.Count) 只，淘汰 $kill6 只"

# ---------- 5. 两池分类 + 五维基础评分 ----------
$scored = New-Object System.Collections.ArrayList
foreach ($r in $alive) {
    $isA = ($r.Ratio -ge 10 -and $r.Power -gt 10 -and $r.Turn -ge $r.TurnFloor -and $r.Turn -le 30 -and $r.Pos -ne '高位' -and $r.Pos -ne '数据缺失' -and $r.Down.Count -eq 0)
    $pool = if ($isA) { 'A' } else { 'B' }

    # 五维基础分
    if ($r.Power -gt 15) { $s1 = 35 } elseif ($r.Power -gt 10) { $s1 = 28 } elseif ($r.Power -ge 5) { $s1 = 18 } else { $s1 = 5 }
    if ($r.Ratio -ge 20) { $s2 = 25 } elseif ($r.Ratio -ge 10) { $s2 = 20 } elseif ($r.Ratio -ge 5) { $s2 = 10 } else { $s2 = 0 }
    $hFloor = [math]::Max(15, $r.TurnFloor)
    if ($r.Turn -ge $hFloor -and $r.Turn -le 30) { $s3 = 15 } elseif ($r.Turn -ge $r.TurnFloor -and $r.Turn -lt $hFloor) { $s3 = 10 } elseif ($r.Turn -gt 30 -and $r.Turn -le 35) { $s3 = 8 } else { $s3 = 3 }
    if ($r.LimitUp -and $r.Turn -lt $hFloor) { $s3 = 10 }   # 缩量涨停：低换手按有效参与计分
    if ($r.Pos -eq '低位') { $s4 = 15 } elseif ($r.Pos -eq '中位') { $s4 = 10 } elseif ($r.Pos -eq '中位偏弱') { $s4 = 8 } else { $s4 = 3 }
    if ($r.Net -ge 100000000) { $s5 = 10 } elseif ($r.Net -ge 50000000) { $s5 = 7 } else { $s5 = 3 }
    $base = $s1 + $s2 + $s3 + $s4 + $s5

    # 席位质量
    $bd = @($script:buy | Where-Object { $_.SECURITY_CODE -eq $r.Code -and $_.EXPLANATION -eq $r.Why })
    $sd = @($script:sell | Where-Object { $_.SECURITY_CODE -eq $r.Code -and $_.EXPLANATION -eq $r.Why })
    if ($bd.Count -eq 0 -and $sd.Count -eq 0) {
        $bd = @($script:buy | Where-Object { $_.SECURITY_CODE -eq $r.Code })
        $sd = @($script:sell | Where-Object { $_.SECURITY_CODE -eq $r.Code })
    }
    $buySum = 0.0; $b1 = 0.0
    if ($bd.Count -gt 0) {
        $buySum = ($bd | Measure-Object -Property BUY -Sum).Sum
        $b1 = ($bd | Measure-Object -Property BUY -Maximum).Maximum
        if (-not $buySum) { $buySum = 0 }
        if (-not $b1) { $b1 = 0 }
    }
    $instB = ($bd | Where-Object { $_.OPERATEDEPT_NAME -eq '机构专用' } | Measure-Object -Property BUY -Sum).Sum; if (-not $instB) { $instB = 0 }
    $instS = ($sd | Where-Object { $_.OPERATEDEPT_NAME -eq '机构专用' } | Measure-Object -Property SELL -Sum).Sum; if (-not $instS) { $instS = 0 }
    $nB = ($bd | Where-Object { $_.OPERATEDEPT_NAME -match '沪股通|深股通' } | Measure-Object -Property BUY -Sum).Sum; if (-not $nB) { $nB = 0 }
    $nS = ($sd | Where-Object { $_.OPERATEDEPT_NAME -match '沪股通|深股通' } | Measure-Object -Property SELL -Sum).Sum; if (-not $nS) { $nS = 0 }
    $hB = ($bd | Where-Object { $_.OPERATEDEPT_NAME -match $script:hotRe } | Measure-Object -Property BUY -Sum).Sum; if (-not $hB) { $hB = 0 }
    $hS = ($sd | Where-Object { $_.OPERATEDEPT_NAME -match $script:hotRe } | Measure-Object -Property SELL -Sum).Sum; if (-not $hS) { $hS = 0 }

    $instN = $instB - $instS
    $northN = $nB - $nS
    $hotN = $hB - $hS
    $lasaCnt = @($bd | Where-Object { $_.OPERATEDEPT_NAME -match '拉萨' }).Count
    $b1pct = 0.0
    if ($r.BuyTot -gt 0) { $b1pct = $b1 / $r.BuyTot * 100 }
    elseif ($buySum -gt 0) { $b1pct = $b1 / $buySum * 100 }

    $adj = 0
    $forceObserve = $false
    # 正向
    $joinOK = ($instN -gt 0 -and $northN -gt 0) -or ((($instN -gt 0) -or ($northN -gt 0)) -and ($hotN -gt 0))
    if ($joinOK) { $adj += 5 }

    $sameSeat = 0
    if ($prevBuy.Count -gt 0) {
        $bNames = @($bd | ForEach-Object { $_.OPERATEDEPT_NAME } | Sort-Object -Unique)
        $pNames = @($prevBuy | Where-Object { $_.SECURITY_CODE -eq $r.Code } | ForEach-Object { $_.OPERATEDEPT_NAME } | Sort-Object -Unique)
        $sameSeat = @($bNames | Where-Object { $pNames -contains $_ }).Count
    }
    $d3sum = $null; $d3cnt = 0; $d3allPos = $true
    if ($netByCodeDate.ContainsKey($r.Code)) {
        $ds = @($netByCodeDate[$r.Code].Keys | Sort-Object | Select-Object -Last 3)
        $d3cnt = $ds.Count
        $d3sum = 0.0
        foreach ($d in $ds) { $d3sum += $netByCodeDate[$r.Code][$d]; if ($netByCodeDate[$r.Code][$d] -le 0) { $d3allPos = $false } }
    }
    if ($sameSeat -ge 1) { $adj += 5 }
    elseif ($d3cnt -ge 3 -and $d3allPos) { $adj += 5 }

    # 三日榜与单日榜分流：三日榜的净买/成交/换手为3日累计口径，力度被平均，降权 -10
    $boardType = if ($r.Why -match '连续三个交易日|三个交易日') { '三日榜' } else { '单日榜' }
    $r | Add-Member -NotePropertyName BoardType -NotePropertyValue $boardType -Force
    if ($boardType -eq '三日榜') { $adj -= 10; $r.Tags += '三日榜' }

    # 负向
    if ($lasaCnt -ge 3) { $adj -= 10; $r.Tags += '散户接盘风险'; $forceObserve = $true }
    if ($b1pct -gt 50) { $adj -= 15; $r.Tags += '买一独大(>50%)'; $forceObserve = $true }
    elseif ($b1pct -gt 30) { $adj -= 10; $r.Tags += '买一独大(30-50%)' }
    if ($boardType -eq '单日榜' -and $null -ne $d3sum -and $d3cnt -ge 2 -and $d3sum -lt 0 -and $r.Net -gt 0) { $adj -= 15; $r.Tags += '对倒嫌疑'; $forceObserve = $true }

    if ($adj -gt 10) { $adj = 10 }
    if ($adj -lt -20) { $adj = -20 }

    $final = $base + $adj
    if ($final -gt 100) { $final = 100 }
    if ($final -lt 0) { $final = 0 }
    $final = [int][math]::Round([double]$final, 0, [MidpointRounding]::AwayFromZero)

    $verdict = if ($final -ge 75) { '强候选' } elseif ($final -ge 60) { '观察' } else { '剔除/跟踪' }
    if ($pool -eq 'B' -and $verdict -eq '强候选') { $verdict = '观察' }   # 结论与池对齐：B池最高只到观察
    if ($forceObserve -and $verdict -eq '强候选') { $verdict = '观察' }
    if ($r.Pos -eq '数据缺失' -and $verdict -eq '强候选') { $verdict = '观察' }

    $r | Add-Member -NotePropertyName Pool -NotePropertyValue $pool -Force
    $r | Add-Member -NotePropertyName S1 -NotePropertyValue $s1 -Force
    $r | Add-Member -NotePropertyName S2 -NotePropertyValue $s2 -Force
    $r | Add-Member -NotePropertyName S3 -NotePropertyValue $s3 -Force
    $r | Add-Member -NotePropertyName S4 -NotePropertyValue $s4 -Force
    $r | Add-Member -NotePropertyName S5 -NotePropertyValue $s5 -Force
    $r | Add-Member -NotePropertyName Base -NotePropertyValue $base -Force
    $r | Add-Member -NotePropertyName Adj -NotePropertyValue $adj -Force
    $r | Add-Member -NotePropertyName Final -NotePropertyValue $final -Force
    $r | Add-Member -NotePropertyName Verdict -NotePropertyValue $verdict -Force
    $r | Add-Member -NotePropertyName ForceObserve -NotePropertyValue $forceObserve -Force
    $r | Add-Member -NotePropertyName InstN -NotePropertyValue $instN -Force
    $r | Add-Member -NotePropertyName NorthN -NotePropertyValue $northN -Force
    $r | Add-Member -NotePropertyName HotN -NotePropertyValue $hotN -Force
    $r | Add-Member -NotePropertyName B1Pct -NotePropertyValue ([math]::Round($b1pct, 1)) -Force
    $r | Add-Member -NotePropertyName Lasa -NotePropertyValue $lasaCnt -Force
    $d3txt = $null
    if ($null -ne $d3sum) { $d3txt = [math]::Round($d3sum / 10000, 0) }
    $r | Add-Member -NotePropertyName D3 -NotePropertyValue $d3txt -Force
    $r.Tags = @($r.Tags | Select-Object -Unique)
    [void]$scored.Add($r)
}

# ---------- 6. 排序输出 ----------
$sorted = @($scored | Sort-Object -Property `
    @{Expression = { if ($_.Pool -eq 'A') { 0 } else { 1 } } }, `
    @{Expression = { $_.Final }; Descending = $true }, `
    @{Expression = { if ($_.Tags.Count -gt 0) { 1 } else { 0 } } }, `
    @{Expression = { $_.Power }; Descending = $true }, `
    @{Expression = { $_.Ratio }; Descending = $true }, `
    @{Expression = { if ($_.Turn -ge ([math]::Max(15, $_.TurnFloor)) -and $_.Turn -le 30) { 0 } else { 1 } } }, `
    @{Expression = { if ($_.Pos -eq '高位') { 1 } else { 0 } } }, `
    @{Expression = { $_.Net }; Descending = $true })

Write-Output "`n================ 候选池（满分 100 = 五维基础分 + 席位调整分） ================"
Write-Output "A类强候选: $(@($sorted | Where-Object { $_.Pool -eq 'A' }).Count) 只   B类观察: $(@($sorted | Where-Object { $_.Pool -eq 'B' }).Count) 只   强候选: $(@($sorted | Where-Object { $_.Verdict -eq '强候选' }).Count) 只   观察: $(@($sorted | Where-Object { $_.Verdict -eq '观察' }).Count) 只"
$sorted | Select-Object -First $Top |
    Select-Object @{n = '排名'; e = { [array]::IndexOf($sorted, $_) + 1 } }, @{n = '池'; e = { $_.Pool } }, @{n = '代码'; e = { $_.Code } },
        @{n = '名称'; e = { $_.Name } }, @{n = '最终'; e = { $_.Final } }, @{n = '基础'; e = { $_.Base } }, @{n = '调整'; e = { $_.Adj } },
        @{n = '结论'; e = { $_.Verdict } }, @{n = '标签'; e = { ($_.Tags -join '/') } } |
    Format-Table -AutoSize | Out-String -Width 160 | Write-Output

Write-Output "`n---- 关键指标 ----"
$sorted | Select-Object -First $Top |
    Select-Object @{n = '代码'; e = { $_.Code } }, @{n = '名称'; e = { $_.Name } }, @{n = '涨幅%'; e = { $_.Chg } },
        @{n = '换手%'; e = { $_.Turn } }, @{n = '占比%'; e = { $_.Ratio } }, @{n = '力度%'; e = { $_.Power } },
        @{n = '净买万'; e = { [math]::Round($_.Net / 10000, 0) } }, @{n = '位置'; e = { $_.Pos } }, @{n = '市值亿'; e = { $_.CapYi } },
        @{n = '距20日高%'; e = { if ($_.High20 -and $_.High20 -gt 0) { [math]::Round(($_.Close / $_.High20 - 1) * 100, 1) } else { $null } } } |
    Format-Table -AutoSize | Out-String -Width 160 | Write-Output

Write-Output "`n分数拆解 (力度35/占比25/换手15/位置15/净买额10 | 调整):"
$sorted | Select-Object -First $Top |
    Select-Object @{n = '代码'; e = { $_.Code } }, @{n = '名称'; e = { $_.Name } }, @{n = '基础'; e = { $_.Base } },
        @{n = 'S1力度'; e = { $_.S1 } }, @{n = 'S2占比'; e = { $_.S2 } }, @{n = 'S3换手'; e = { $_.S3 } },
        @{n = 'S4位置'; e = { $_.S4 } }, @{n = 'S5净买'; e = { $_.S5 } }, @{n = '调整'; e = { $_.Adj } }, @{n = '最终'; e = { $_.Final } } |
    Format-Table -AutoSize | Out-String -Width 140 | Write-Output

Write-Output "`n席位质量（机构/北向/游资净买、买一占比、拉萨席位数、近3日净额）:"
$sorted | Select-Object -First $Top |
    Select-Object @{n = '代码'; e = { $_.Code } }, @{n = '名称'; e = { $_.Name } },
        @{n = '机构净万'; e = { [math]::Round($_.InstN / 10000, 0) } }, @{n = '北向净万'; e = { [math]::Round($_.NorthN / 10000, 0) } },
        @{n = '游资净万'; e = { [math]::Round($_.HotN / 10000, 0) } }, @{n = '买一%'; e = { $_.B1Pct } },
        @{n = '拉萨'; e = { $_.Lasa } }, @{n = '3日净万'; e = { $_.D3 } } |
    Format-Table -AutoSize | Out-String -Width 140 | Write-Output

# ---------- 7. 逐股解释（模板） ----------
Write-Output "`n================ 逐股解释 ================"
$i = 0
foreach ($r in ($sorted | Select-Object -First $Top)) {
    $i++
    $hit = @()
    if ($r.Ratio -ge 10) { $hit += "成交额占比$($r.Ratio)%≥10%" }
    if ($r.Power -gt 10) { $hit += "净买入力度$($r.Power)%>10%" }
    if ($r.Turn -ge ([math]::Max(15, $r.TurnFloor)) -and $r.Turn -le 30) { $hit += "换手率处于$([math]::Max(15, $r.TurnFloor))-30%健康区间" }
    if ($r.Pos -eq '低位' -or $r.Pos -eq '中位' -or $r.Pos -eq '中位偏弱') { $hit += "价格位置$($r.Pos)" }
    if ($r.Net -ge 100000000) { $hit += '净买额≥1亿' }
    if ($r.Adj -gt 0) { $hit += "席位质量正向调整+$($r.Adj)分" }
    $miss = @()
    if ($r.Ratio -lt 10) { $miss += '占比<10%（B类）' }
    if ($r.Power -le 10) { $miss += '力度≤10%（未强确认）' }
    if ($r.Turn -gt 30) { $miss += '换手率>30%（偏热）' }
    if ($r.Pos -eq '高位') { $miss += '价格位置高位' }
    foreach ($d in $r.Down) { $miss += "降级项:$d" }
    if ($r.Adj -lt 0) { $miss += "席位质量负向调整$($r.Adj)分" }
    if ($hit.Count -eq 0) { $hit = @('无') }
    if ($miss.Count -eq 0) { $miss = @('无') }
    $tagTxt = if ($r.Tags.Count -gt 0) { $r.Tags -join '/' } else { '无' }
    $netTxt = if ($r.Net -ge 100000000) { "$([math]::Round($r.Net / 100000000, 2))亿" } else { "$([math]::Round($r.Net / 10000, 0))万" }
    Write-Output "$i. $($r.Name)($($r.Code))：上榜原因为$($r.Why)；换手率$($r.Turn)%；龙虎榜成交额占比$($r.Ratio)%；净买额$netTxt，净买入力度$($r.Power)%；价格位置为$($r.Pos)。最终分$($r.Final)（基础$($r.Base)+调整$($r.Adj)）；命中规则：$($hit -join '、')；未命中：$($miss -join '、')；风险标签：$tagTxt；结论为$($r.Verdict)。"
}

# ---------- 8. 前 3 名席位明细 ----------
$j = 0
foreach ($r in ($sorted | Select-Object -First 3)) {
    $j++
    Write-Output "`n---- No.$j $($r.Name) ($($r.Code))  最终分 $($r.Final) | $($r.Verdict) | $($r.Pool)类 ----"
    Write-Output "  上榜原因: $($r.Why)"
    $bRows = @($script:buy | Where-Object { $_.SECURITY_CODE -eq $r.Code -and $_.EXPLANATION -eq $r.Why })
    $sRows = @($script:sell | Where-Object { $_.SECURITY_CODE -eq $r.Code -and $_.EXPLANATION -eq $r.Why })
    if ($bRows.Count -eq 0) { $bRows = @($script:buy | Where-Object { $_.SECURITY_CODE -eq $r.Code }) }
    if ($sRows.Count -eq 0) { $sRows = @($script:sell | Where-Object { $_.SECURITY_CODE -eq $r.Code }) }
    Write-Output "  买入前五:"
    $bRows | Sort-Object { [double]$_.BUY } -Descending | Select-Object -First 5 | ForEach-Object {
        Write-Output ("    {0,-40} {1,10:N0} 万" -f $_.OPERATEDEPT_NAME, ([double]$_.BUY / 10000))
    }
    Write-Output "  卖出前五:"
    $sRows | Sort-Object { [double]$_.SELL } -Descending | Select-Object -First 5 | ForEach-Object {
        Write-Output ("    {0,-40} {1,10:N0} 万" -f $_.OPERATEDEPT_NAME, ([double]$_.SELL / 10000))
    }
}

Write-Output "`n口径提示: 龙虎榜为 T 日盘后数据；本脚本只做资金质量筛选，不含基本面，强候选仍需人工复核题材与业绩。"
