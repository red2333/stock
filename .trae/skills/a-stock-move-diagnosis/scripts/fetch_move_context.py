#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
A股个股异动诊断「数据卡」——一条命令拉齐行情 / 价格位置 / 财务 / 结构面数据。

设计原则：脚本拉数，模型解读。脚本只负责把可核验的数字摆到桌面上，
并按规则打出一批"信号标记"；归因结论由 agent 结合 WebSearch 消息面完成。

用法：
    python fetch_move_context.py --code 920186
    python fetch_move_context.py --code 688072 --peers 300394,688498 --lhb
    python fetch_move_context.py --code 600302 --json out.json --out card.md

依赖：仅 Python 标准库（本机无 requests）。
"""

import argparse
import json
import shutil
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")

DC_URLS = [
    "https://datacenter.eastmoney.com/securities/api/data/v1/get",
    "https://datacenter-web.eastmoney.com/api/data/v1/get",
]
PUSH = "https://push2.eastmoney.com/api/qt/stock/get"
PUSH_HIS = "https://push2his.eastmoney.com/api/qt/stock/kline/get"
EMWEB = "https://emweb.securities.eastmoney.com/PC_HSF10/{mod}/PageAjax?code={code}"

INDEX_LIST = [
    ("上证指数", "1.000001"),
    ("深证成指", "0.399001"),
    ("创业板指", "0.399006"),
    ("科创50", "1.000688"),
    ("北证50", "0.899050"),
    ("沪深300", "1.000300"),
]


# ---------------------------------------------------------------- 基础工具
def _curl(url, timeout=25):
    """push2 系域名对 urllib 的 TLS 指纹有拦截，改用 curl.exe 兜底。"""
    exe = shutil.which("curl") or shutil.which("curl.exe")
    if not exe:
        raise RuntimeError("curl 不可用")
    proc = subprocess.run(
        [exe, "-sS", "--max-time", str(timeout), "-A", UA,
         "-e", "https://quote.eastmoney.com/", url],
        capture_output=True, text=False, timeout=timeout + 5,
    )
    if proc.returncode != 0 or not proc.stdout.strip():
        raise RuntimeError(f"curl 失败 rc={proc.returncode} {proc.stderr[:200]}")
    return proc.stdout


def http_get(url, timeout=25, retries=3, encoding="utf-8"):
    last = None
    for i in range(retries):
        # 1) 先用 curl（对 push2 有效，对 datacenter 同样有效）
        try:
            return _curl(url, timeout).decode(encoding, "ignore")
        except Exception as exc:             # noqa: BLE001
            last = exc
        # 2) 再用 urllib 兜底
        try:
            req = urllib.request.Request(url, headers={
                "User-Agent": UA,
                "Referer": "https://data.eastmoney.com/",
                "Accept": "application/json,text/plain,*/*",
            })
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read().decode(encoding, "ignore")
        except Exception as exc:             # noqa: BLE001
            last = exc
        time.sleep(1.0 * (i + 1))
    raise last


def http_json(url, **kw):
    txt = http_get(url, **kw)
    txt = txt.strip()
    if txt.startswith("("):                       # 偶发 jsonp 包裹
        txt = txt[txt.find("{"):txt.rfind("}") + 1]
    return json.loads(txt)


def dc(report, filt, size=40, sort="REPORT_DATE", stype=-1):
    """东财数据中心（F10）通用取数，双域名兜底，自动翻页。"""
    out, page = [], 1
    while page <= 4:
        params = {
            "reportName": report, "columns": "ALL", "pageNumber": page,
            "pageSize": size, "source": "WEB", "client": "WEB",
            "filter": filt, "sortColumns": sort, "sortTypes": stype,
        }
        qs = urllib.parse.urlencode(params)
        data = None
        for base in DC_URLS:
            try:
                j = http_json(base + "?" + qs)
            except Exception:                # noqa: BLE001
                continue
            if j.get("success") is True and j.get("result"):
                data = j["result"].get("data") or []
                break
        if not data:
            break
        out.extend(data)
        if len(data) < size:
            break
        page += 1
    return out


def v(row, *keys, default=None):
    """按候选字段名取值，兼容东财字段改名。"""
    if not isinstance(row, dict):
        return default
    for k in keys:
        val = row.get(k)
        if val in (None, "", "-", "--", "—"):
            continue
        return val
    return default


def num(x):
    try:
        if x in (None, "", "-", "--", "—"):
            return None
        return float(x)
    except (TypeError, ValueError):
        return None


def fmt(x, d=2):
    return "—" if x is None else f"{x:,.{d}f}"


def yi(x, d=2):
    return "—" if x is None else f"{x / 1e8:,.{d}f}"


def wan(x, d=0):
    return "—" if x is None else f"{x / 1e4:,.{d}f}"


def pc(x, d=2):
    return "—" if x is None else f"{x:,.{d}f}%"


def ratio(a, b, d=1):
    if a is None or b in (None, 0):
        return "—"
    return f"{a / b * 100:,.{d}f}%"


def yoy(cur, prev):
    if cur is None or prev in (None, 0):
        return None
    return (cur / abs(prev) - 1) * 100 if prev > 0 else None


def d10(s):
    return (s or "")[:10]


# ---------------------------------------------------------------- 代码映射
def norm_code(raw):
    c = "".join(ch for ch in str(raw) if ch.isdigit())
    if len(c) < 6:                       # PowerShell 会把 002158 当数字丢掉前导 0
        c = c.zfill(6)
    if len(c) != 6:
        raise SystemExit(f"代码不合法：{raw}（需 6 位数字）")
    return c


def market_of(code):
    if code.startswith("6"):
        return "SH", "沪", "1."
    if code.startswith(("4", "8")):
        return "BJ", "北", "0."
    if code.startswith("92"):
        return "BJ", "北", "0."
    return "SZ", "深", "0."


def secid(code):
    return market_of(code)[2] + code


def secucode(code):
    return f"{code}.{market_of(code)[0]}"


def emcode(code):
    return market_of(code)[0] + code


# ---------------------------------------------------------------- 行情 / K线
QUOTE_FIELDS = ",".join([
    "f43", "f44", "f45", "f46", "f47", "f48", "f50", "f57", "f58", "f60",
    "f84", "f85", "f92", "f116", "f117", "f162", "f167", "f168", "f169",
    "f170", "f171",
])


def _px(d, key):
    """push2 价格类字段为 ×100 的整数，统一还原为元/百分比。"""
    val = num(d.get(key))
    return None if val is None else val / 100


def _tsym(sid):
    """东财 secid → 腾讯代码（sh/sz/bj）。"""
    mkt, code = sid.split(".")
    if mkt == "1":
        return "sh" + code
    if code.startswith("899"):              # 北证50 指数
        return "bj" + code
    if code.startswith(("43", "83", "87", "88", "92")):
        return "bj" + code
    return "sz" + code


def _tencent(sids):
    """腾讯行情兜底：push2 被限流时仍能拿到完整快照。返回 {sid: {...}}。"""
    syms = {sid: _tsym(sid) for sid in sids}
    url = "https://qt.gtimg.cn/q=" + ",".join(syms.values())
    try:
        txt = http_get(url, timeout=20, encoding="gb18030")
    except Exception:                       # noqa: BLE001
        return {}
    by_sym = {}
    for seg in txt.split(";"):
        if "=" not in seg:
            continue
        key, val = seg.split("=", 1)
        sym = key.strip().replace("v_", "")
        f = val.strip().strip('"').split("~")
        if len(f) < 45:
            continue
        # 腾讯各市场字段位次不同，用时间戳字段做锚点后再相对取值
        base = next((i for i, x in enumerate(f)
                     if len(x) == 14 and x.isdigit()), None)
        if base is None:
            continue

        def g(off):
            i = base + off
            return num(f[i]) if 0 <= i < len(f) else None

        by_sym[sym] = {
            "f14": f[1], "f2": num(f[3]), "f18": num(f[4]), "f17": num(f[5]),
            "f5": num(f[6]),
            "f4": g(1), "f3": g(2), "f15": g(3), "f16": g(4),
            "f6": (g(7) or 0) * 1e4 if g(7) else None,   # 成交额（万元）
            "f8": g(8), "f9": g(22) or g(9) or None,     # 换手率 / PE(动，退化取TTM)
            "f7": g(13),                                 # 振幅
            "f21": (g(14) or 0) * 1e8 if g(14) else None,  # 流通市值（亿）
            "f20": (g(15) or 0) * 1e8 if g(15) else None,  # 总市值（亿）
            "f23": g(16) or None,                        # PB
            "f10": g(19) or None,                        # 量比
            "f84": None, "f85": None, "f92": None,
        }
    return {sid: by_sym[sym] for sid, sym in syms.items() if sym in by_sym}


def _one_quote(sid):
    url = f"{PUSH}?secid={sid}&fields={QUOTE_FIELDS}"
    d = {}
    for attempt in range(2):
        try:
            d = http_json(url, retries=2).get("data") or {}
        except Exception:                   # noqa: BLE001
            d = {}
        if isinstance(d, dict) and d:
            break
        time.sleep(0.35)
    if not d:
        return None
    # 统一成 ulist 风格字段名，便于下游复用
    q = {
        "f2": _px(d, "f43"), "f3": _px(d, "f170"), "f4": _px(d, "f169"),
        "f5": num(d.get("f47")), "f6": num(d.get("f48")),
        "f7": _px(d, "f171"), "f8": _px(d, "f168") or None,
        "f9": _px(d, "f162") or None, "f10": _px(d, "f50"),
        "f12": d.get("f57"), "f13": sid.split(".")[0], "f14": d.get("f58"),
        "f15": _px(d, "f44"), "f16": _px(d, "f45"),
        "f17": _px(d, "f46"), "f18": _px(d, "f60"),
        "f20": num(d.get("f116")), "f21": num(d.get("f117")),
        "f23": _px(d, "f167") or None,
        "f84": num(d.get("f84")), "f85": num(d.get("f85")),
        "f92": num(d.get("f92")),
    }
    return q


def quotes(ids):
    """逐只取行情：push2 优先，失败降级腾讯。"""
    out, miss = [], []
    for sid in ids:
        q = _one_quote(sid)
        if q:
            q["f13"] = sid.split(".")[0]
            out.append(q)
        else:
            miss.append(sid)
        time.sleep(0.25)                     # 降速，避免 push2 直接 reset
    if miss:
        fb = _tencent(miss)
        for sid in miss:
            if sid in fb:
                q = fb[sid]
                q["f12"] = sid.split(".")[1]
                q["f13"] = sid.split(".")[0]
                q["_src"] = "tencent"
                out.append(q)
    return out


def kline(sec, lmt=70):
    url = (f"{PUSH_HIS}?secid={sec}&fields1=f1,f2,f3,f4,f5,f6"
           f"&fields2=f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61"
           f"&klt=101&fqt=1&lmt={lmt}&end=20500101")
    rows = []
    try:
        j = http_json(url, retries=2)
        rows = ((j.get("data") or {}).get("klines")) or []
    except Exception:                       # noqa: BLE001
        rows = []
    if not rows:                            # 降级腾讯前复权日线
        return _kline_tencent(sec, lmt)
    out = []
    for line in rows:
        a = line.split(",")
        if len(a) < 11:
            continue
        out.append({
            "d": a[0], "o": num(a[1]), "c": num(a[2]), "h": num(a[3]),
            "l": num(a[4]), "vol": num(a[5]), "amt": num(a[6]),
            "amp": num(a[7]), "pct": num(a[8]), "chg": num(a[9]),
            "to": num(a[10]),
        })
    return out


def _kline_tencent(sec, lmt=70):
    """腾讯前复权日线兜底（无成交额/换手率字段，涨幅自行计算）。"""
    sym = _tsym(sec)
    url = (f"https://web.ifzq.gtimg.cn/appstock/app/fqkline/get"
           f"?param={sym},day,,,{lmt},qfq")
    try:
        j = http_json(url, retries=2)
    except Exception:                       # noqa: BLE001
        return []
    block = ((j.get("data") or {}).get(sym) or {})
    rows = block.get("qfqday") or block.get("day") or []
    out, prev = [], None
    for r in rows:
        if len(r) < 6:
            continue
        o, c, h, lo, vol = num(r[1]), num(r[2]), num(r[3]), num(r[4]), num(r[5])
        pct = (c / prev - 1) * 100 if (prev and c) else None
        out.append({"d": r[0], "o": o, "c": c, "h": h, "l": lo,
                    "vol": vol, "amt": None, "amp": (h / lo - 1) * 100 if (h and lo) else None,
                    "pct": pct, "chg": (c - prev) if (prev and c) else None,
                    "to": None})
        prev = c or prev
    return out


# ---------------------------------------------------------------- 财务取数
def pull_main(code, size=40):
    rows = dc("RPT_F10_FINANCE_MAINFINADATA",
              f'(SECUCODE="{secucode(code)}")', size=size,
              sort="REPORT_DATE", stype=-1)
    m, seq = {}, []
    for r in rows:
        d = d10(v(r, "REPORT_DATE"))
        if not d or d in m:
            continue
        m[d] = r
        seq.append(d)
    seq.sort(reverse=True)
    return m, seq


def pull_table(report, code, size=8):
    rows = dc(report, f'(SECUCODE="{secucode(code)}")', size=size,
              sort="REPORT_DATE", stype=-1)
    m, seq = {}, []
    for r in rows:
        d = d10(v(r, "REPORT_DATE"))
        if not d or d in m:
            continue
        m[d] = r
        seq.append(d)
    seq.sort(reverse=True)
    return m, seq


MAIN_F = {
    "rev": ("TOTALOPERATEREVE",),
    "rev_yoy": ("TOTALOPERATEREVETZ",),
    "np": ("PARENTNETPROFIT",),
    "np_yoy": ("PARENTNETPROFITTZ",),
    "dnp": ("KCFJCXSYJLR", "KCFJCXSYJL"),
    "dnp_yoy": ("KCFJCXSYJLRTZ",),
    "gm": ("XSMLL",),
    "nm": ("XSJLL",),
    "roe": ("ROEJQ",),
    "roe_d": ("ROEKCJQ",),
    "eps": ("EPSJB",),
    "bps": ("BPS",),
    "ocf_ps": ("MGJYXJJE",),
    "ocf_rev": ("JQJYXJLYYSR",),
    "ar_rev": ("YSZKYYSR",),
}


def mval(row, key):
    return num(v(row, *MAIN_F[key]))


def single_q(m, fld, d):
    """把累计口径拆成单季（Q1 本身即单季）。"""
    if d not in m:
        return None
    cur = mval(m[d], fld)
    if cur is None:
        return None
    mm = d[5:7]
    if mm == "03":
        return cur
    prev = {"06": "03-31", "09": "06-30", "12": "09-30"}.get(mm)
    if not prev:
        return None
    pd_ = d[:4] + "-" + prev
    if pd_ not in m:
        return None
    base = mval(m[pd_], fld)
    if base is None:
        return None
    return cur - base


def ttm(m, fld, d):
    """最新累计 → TTM（用上年年报 − 上年同期累计）。"""
    if d not in m:
        return None
    cur = mval(m[d], fld)
    if cur is None:
        return None
    if d[5:7] == "12":
        return cur
    ann = f"{int(d[:4]) - 1}-12-31"
    sim = f"{int(d[:4]) - 1}{d[4:]}"
    if ann not in m or sim not in m:
        return None
    a, b = mval(m[ann], fld), mval(m[sim], fld)
    if a is None or b is None:
        return None
    return cur + a - b


# ---------------------------------------------------------------- 公司概况
def emweb(mod, code):
    try:
        j = http_json(EMWEB.format(mod=mod, code=emcode(code)))
    except Exception:                       # noqa: BLE001
        return {}
    return j if isinstance(j, dict) else {}


def survey(code):
    raw = emweb("CompanySurvey", code)
    out = {}
    for key in ("jbzl", "fxxg", "fxxg2"):
        block = raw.get(key)
        if isinstance(block, list) and block and isinstance(block[0], dict):
            out.update(block[0])
    return out


def main_business(code):
    raw = emweb("BusinessAnalysis", code)
    rows = raw.get("zygcfx") or raw.get("Zygcfx") or []
    return [r for r in rows if isinstance(r, dict)]


# ---------------------------------------------------------------- 分红
def dividends(code):
    rows = dc("RPT_SHAREBONUS_DET", f'(SECURITY_CODE="{code}")', size=20,
              sort="REPORT_DATE", stype=-1)
    keep = []
    for r in rows:
        bonus = num(v(r, "PRETAX_BONUS_RMB", "BONUS_RMB"))
        if bonus is None:
            continue
        keep.append({
            "date": d10(v(r, "REPORT_DATE")),
            "bonus": bonus,
            "exdiv": d10(v(r, "EX_DIVIDEND_DATE")),
            "notice": d10(v(r, "NOTICE_DATE", "EQUITY_RECORD_DATE")),
        })
    return keep


# ---------------------------------------------------------------- 龙虎榜
def billboard(code, days=90):
    beg = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
    filt = f'(SECURITY_CODE="{code}")(TRADE_DATE>=\'{beg}\')'
    rows = dc("RPT_DAILYBILLBOARD_DETAILSNEW", filt, size=50,
              sort="TRADE_DATE", stype=-1)
    out = []
    for r in rows:
        out.append({
            "d": d10(v(r, "TRADE_DATE")),
            "why": v(r, "EXPLANATION", "EXPLAIN", default=""),
            "net": num(v(r, "BILLBOARD_NET_AMT")),
            "amt": num(v(r, "ACCUM_AMOUNT")),
            "chg": num(v(r, "CHANGE_RATE")),
        })
    return out


# ---------------------------------------------------------------- 主流程
def main():
    if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:                   # noqa: BLE001
            pass

    ap = argparse.ArgumentParser(description="A股个股异动诊断数据卡")
    ap.add_argument("--code", required=True, help="6 位股票代码，如 920186")
    ap.add_argument("--peers", default="", help="可比公司代码，逗号分隔")
    ap.add_argument("--lhb", action="store_true", help="附加近 90 日龙虎榜记录")
    ap.add_argument("--days", type=int, default=90, help="龙虎榜回溯天数")
    ap.add_argument("--json", default="", help="将原始数据保存为 JSON")
    ap.add_argument("--out", default="", help="将数据卡保存为 Markdown")
    ap.add_argument("--periods", type=int, default=8, help="展示的财报期数")
    args = ap.parse_args()

    code = norm_code(args.code)
    mk, mk_cn, _ = market_of(code)
    sec = secid(code)
    lines = []
    add = lines.append

    # ---- 行情
    qs = quotes([sec])
    q = qs[0] if qs else {}
    name = v(q, "f14", default=code)
    price = num(v(q, "f2"))
    pct = num(v(q, "f3"))
    amount = num(v(q, "f6"))
    mcap = num(v(q, "f20"))
    fcap = num(v(q, "f21"))
    pe_dyn = num(v(q, "f9"))
    pb_q = num(v(q, "f23"))

    # ---- K 线
    ks = kline(sec, 70)
    last_k = ks[-1] if ks else None
    date_tag = last_k["d"] if last_k else datetime.now().strftime("%Y-%m-%d")
    if price is None and last_k:
        price = last_k["c"]
    if last_k and last_k.get("amt") is None and amount:
        last_k["amt"] = amount            # 腾讯 K 线无成交额，用快照补最后一日
    if name == code and last_k:
        name = v(q, "f14", default=code)

    # ---- 财务
    m, mseq = pull_main(code, 40)
    bs, bsseq = pull_table("RPT_F10_FINANCE_GBALANCE", code, 6)
    inc, incseq = pull_table("RPT_F10_FINANCE_GINCOME", code, 6)
    cf, cfseq = pull_table("RPT_F10_FINANCE_GCASHFLOW", code, 6)
    cur_d = mseq[0] if mseq else None

    if not q and not ks and not mseq:
        print(f"[错误] 未取到 {code} 的任何数据：请核对代码是否存在、是否已停牌/退市，"
              f"或接口是否被限流（可稍后重跑）。", file=sys.stderr)
        sys.exit(2)

    total_share = num(v(q, "f84"))
    float_share = num(v(q, "f85"))
    if total_share is None and mcap and price:
        total_share = mcap / price
    if float_share is None and fcap and price:
        float_share = fcap / price

    # 每股净资产：接口优先，缺失时用"归母权益 / 总股本"
    bps = num(v(q, "f92"))
    if bps is None and cur_d and total_share:
        eq_p0 = num(v(bs.get(cur_d, {}), "TOTAL_PARENT_EQUITY"))
        if eq_p0:
            bps = eq_p0 / total_share

    # TTM 与口径修正 PE
    np_ttm = ttm(m, "np", cur_d) if cur_d else None
    dnp_ttm = ttm(m, "dnp", cur_d) if cur_d else None
    rev_ttm = ttm(m, "rev", cur_d) if cur_d else None
    pe_ttm = mcap / np_ttm if (mcap and np_ttm and np_ttm > 0) else None
    pe_dnp = mcap / dnp_ttm if (mcap and dnp_ttm and dnp_ttm > 0) else None

    # ---- 公司概况 / 主营 / 分红
    sv = survey(code)
    biz = main_business(code)
    divs = dividends(code)

    listing_raw = v(sv, "LISTING_DATE", "LISTINGDATE", default="")
    listing = ""
    if listing_raw:
        s = str(listing_raw)
        if s[:4].isdigit() and len(s) >= 8 and "-" not in s:
            listing = f"{s[:4]}-{s[4:6]}-{s[6:8]}"
        else:
            listing = s[:10]
    list_days = None
    if listing:
        try:
            list_days = (datetime.strptime(date_tag, "%Y-%m-%d")
                         - datetime.strptime(listing, "%Y-%m-%d")).days
        except ValueError:
            list_days = None

    # ============================================================ 输出
    add(f"# {name}（{code}.{mk}）异动诊断数据卡")
    add("")
    add(f"> 数据基准：{date_tag}（收盘）　|　生成："
        f"{datetime.now().strftime('%Y-%m-%d %H:%M')}　|　"
        f"数据源：东财 push2 行情 / push2his K线 / F10 财务 / emweb 公司概况")
    if q.get("_src") == "tencent":
        add("> ⚠️ push2 实时接口被限流，行情快照降级为腾讯 qt.gtimg.cn；"
            "成交量/成交额/市值/涨跌幅口径一致，量比与 PE 口径略有差异。")
    if not ks:
        add("> ⚠️ K 线接口无返回，第 2 节价格位置缺失；请稍后重跑或改用 MCP 行情工具补位。")
    add("> ⚠️ 本数据卡仅提供可核验数字与规则信号，不构成投资建议；"
        "归因结论需结合消息面检索。")
    add("")

    # ---------- 1 行情快照
    add("## 1. 行情快照")
    add("")
    add("| 项目 | 数值 | 项目 | 数值 |")
    add("|---|---|---|---|")
    add(f"| 最新价 | **{fmt(price)} 元** | 涨跌幅 | **{pc(pct)}** |")
    add(f"| 涨跌额 | {fmt(num(v(q, 'f4')))} 元 | 振幅 | {pc(num(v(q, 'f7')))} |")
    add(f"| 今开 / 昨收 | {fmt(num(v(q, 'f17')))} / {fmt(num(v(q, 'f18')))} | "
        f"最高 / 最低 | {fmt(num(v(q, 'f15')))} / {fmt(num(v(q, 'f16')))} |")
    add(f"| 成交量 | {wan(num(v(q, 'f5')), 2) if num(v(q, 'f5')) is not None else '—'} 万手 | "
        f"成交额 | **{yi(amount)} 亿** |")
    add(f"| 换手率 | {pc(num(v(q, 'f8')))} | 量比 | {fmt(num(v(q, 'f10')))} |")
    add(f"| 总市值 | **{yi(mcap)} 亿** | 流通市值 | {yi(fcap)} 亿 |")
    add(f"| 总股本 | {fmt(total_share / 1e8 if total_share else None)} 亿股 | "
        f"流通股本 | {fmt(float_share / 1e8 if float_share else None)} 亿股 |")
    add(f"| 流通占比 | {ratio(fcap, mcap)} | 量能（成交额/流通市值） | "
        f"{ratio(amount, fcap)} |")
    add(f"| PE（动态年化，接口） | {fmt(pe_dyn)}x | PB（接口） | {fmt(pb_q)}x |")
    add(f"| **PE-TTM（归母，自算）** | **{fmt(pe_ttm)}x** | "
        f"**PE-TTM（扣非，自算）** | **{fmt(pe_dnp)}x** |")
    add(f"| 每股净资产 | {fmt(bps)} 元 | TTM 归母净利 | {yi(np_ttm)} 亿 |")
    add("")

    # ---------- 2 价格位置
    if ks:
        add("## 2. 价格位置（近 %d 个交易日）" % len(ks))
        add("")
        closes = [k["c"] for k in ks if k["c"] is not None]
        highs = [k["h"] for k in ks if k["h"] is not None]
        lows = [k["l"] for k in ks if k["l"] is not None]
        hi, lo = (max(highs) if highs else None), (min(lows) if lows else None)
        w20 = ks[-20:]
        h20 = max([k["h"] for k in w20 if k["h"] is not None] or [None])
        l20 = min([k["l"] for k in w20 if k["l"] is not None] or [None])

        def ma(n):
            sub = [k["c"] for k in ks[-n:] if k["c"] is not None]
            return sum(sub) / len(sub) if len(sub) >= min(n, 5) else None

        add(f"- 区间最高 / 最低：**{fmt(hi)} / {fmt(lo)} 元**")
        add(f"- 距区间高点：**{ratio(price, hi) if False else (f'{(price / hi - 1) * 100:,.1f}%' if price and hi else '—')}**；"
            f"距区间低点：**{f'{(price / lo - 1) * 100:,.1f}%' if price and lo else '—'}**")
        add(f"- 近 20 日高 / 低：{fmt(h20)} / {fmt(l20)} 元；"
            f"20 日内振幅 {f'{(h20 / l20 - 1) * 100:,.1f}%' if h20 and l20 else '—'}")
        add(f"- 均线：MA5 {fmt(ma(5))}｜MA10 {fmt(ma(10))}｜"
            f"MA20 {fmt(ma(20))}｜MA60 {fmt(ma(60))}")
        up = sum(1 for k in ks[-20:] if (k["pct"] or 0) > 0)
        add(f"- 近 20 日上涨 {up} 天 / 下跌 {20 - up} 天；"
            f"近 5 日累计 {sum((k['pct'] or 0) for k in ks[-5:]):,.1f}%")
        add("")
        add("最近 10 个交易日：")
        add("")
        add("| 日期 | 开 | 收 | 高 | 低 | 涨跌% | 振幅% | 换手% | 成交额(亿) |")
        add("|---|---|---|---|---|---|---|---|---|")
        for k in ks[-10:]:
            add(f"| {k['d']} | {fmt(k['o'])} | {fmt(k['c'])} | {fmt(k['h'])} | "
                f"{fmt(k['l'])} | {pc(k['pct'])} | {pc(k['amp'])} | "
                f"{pc(k['to'])} | {yi(k['amt'])} |")
        add("")

    # ---------- 3 财务主指标
    add("## 3. 财务主指标（累计口径，近 %d 期）" % min(args.periods, len(mseq)))
    add("")
    add("| 报告期 | 营收(亿) | 营收同比 | 归母(亿) | 归母同比 | 扣非(亿) | 扣非同比 | 扣非/归母 | 毛利率 | 净利率 | 加权ROE | OCF/营收 |")
    add("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for d in mseq[: args.periods]:
        r = m[d]
        npv, dnpv = mval(r, "np"), mval(r, "dnp")
        add(f"| {d} | {yi(mval(r, 'rev'))} | {pc(mval(r, 'rev_yoy'))} | "
            f"{yi(npv)} | {pc(mval(r, 'np_yoy'))} | {yi(dnpv)} | "
            f"{pc(mval(r, 'dnp_yoy'))} | "
            f"{ratio(dnpv, npv) if dnpv is not None and npv else '—'} | "
            f"{pc(mval(r, 'gm'))} | {pc(mval(r, 'nm'))} | "
            f"{pc(mval(r, 'roe'))} | {pc(mval(r, 'ocf_rev'))} |")
    add("")
    add("> 提示：本表为**报告期累计值**。三季报的「同比」是前三季度对前三季度，"
        "不等于单季同比；要看拐点必须看第 4 节单季拆分。")
    add("")

    # ---------- 4 单季拆分
    add("## 4. 单季拆分（近 8 季）")
    add("")
    add("| 季度 | 营收(亿) | 营收同比 | 归母(亿) | 归母同比 | 扣非(亿) | 扣非同比 | 扣非/归母 |")
    add("|---|---|---|---|---|---|---|---|")
    qseq, seen = [], set()
    for d in mseq:
        mm = d[5:7]
        if mm not in ("03", "06", "09", "12"):
            continue
        label_map = {"03": "Q1", "06": "Q2", "09": "Q3", "12": "Q4"}
        lab = f"{d[:4]}{label_map[mm]}"
        if lab in seen:
            continue
        seen.add(lab)
        qseq.append((d, lab))
        if len(qseq) >= 8:
            break
    for d, lab in qseq:
        prev_d = f"{int(d[:4]) - 1}{d[4:]}"
        rv, nv, dv = single_q(m, "rev", d), single_q(m, "np", d), single_q(m, "dnp", d)
        rv0, nv0, dv0 = (single_q(m, "rev", prev_d), single_q(m, "np", prev_d),
                         single_q(m, "dnp", prev_d))
        chg = "（亏损）" if (nv is not None and nv < 0) else ""
        add(f"| {lab} | {yi(rv)} | {pc(yoy(rv, rv0))} | {yi(nv)}{chg} | "
            f"{pc(yoy(nv, nv0))} | {yi(dv)} | {pc(yoy(dv, dv0))} | "
            f"{ratio(dv, nv) if dv is not None and nv else '—'} |")
    add("")
    add("> 若单季归母同比与累计同比方向相反，说明拐点出现在 latest 季度，"
        "是异动归因的关键线索。")
    add("")

    # ---------- 5 利润质量校验
    add("## 5. 利润质量校验（%s）" % (cur_d or "无数据"))
    add("")
    im, cm, bm = inc.get(cur_d, {}), cf.get(cur_d, {}), bs.get(cur_d, {})
    tp = num(v(im, "TOTAL_PROFIT"))
    fv = num(v(im, "FAIRVALUE_CHANGE_INCOME"))
    inv = num(v(im, "INVEST_INCOME"))
    oi = num(v(im, "OTHER_INCOME"))
    npv = num(v(im, "PARENT_NETPROFIT"))
    ocf = num(v(cm, "NETCASH_OPERATE"))
    cip = num(v(cm, "CONSTRUCT_LONG_ASSET"))
    fcf = (ocf - cip) if (ocf is not None and cip is not None) else None
    dnpv = mval(m.get(cur_d, {}), "dnp")

    add("| 校验项 | 数值 | 判读 |")
    add("|---|---|---|")
    add(f"| 扣非 / 归母 | {ratio(dnpv, npv)} | "
        f"{'非经常性损益主导，表观PE失真' if (dnpv is not None and npv and abs(dnpv / npv) < 0.5) else '以主营为主，口径基本可用'} |")
    fv_inv = (fv or 0) + (inv or 0)
    add(f"| 公允价值变动 | {yi(fv)} 亿 | "
        f"{'占利润总额 ' + ratio(fv, tp) if fv is not None and tp else '—'} |")
    add(f"| 投资收益 | {yi(inv)} 亿 | — |")
    add(f"| **公允价值 + 投资收益 / 利润总额** | "
        f"**{ratio(fv_inv if (fv is not None or inv is not None) else None, tp)}** | "
        f"{'⚠️ 利润主要由金融资产重估驱动，不可持续、不可预测' if tp and abs(fv_inv / tp) > 0.3 else '经营性利润为主'} |")
    add(f"| 其他收益（多为政府补助） | {yi(oi)} 亿 | "
        f"{ratio(oi, tp) if oi is not None and tp else '—'} |")
    add(f"| 经营现金流 / 归母净利 | "
        f"{ratio(ocf, npv) if ocf is not None and npv else '—'} | "
        f"{'⚠️ 盈利未转化为现金' if ocf is not None and npv and npv > 0 and ocf / npv < 0.5 else '现金流匹配'} |")
    add(f"| 经营现金流 / 营收 | "
        f"{ratio(ocf, num(v(im, 'TOTAL_OPERATE_INCOME')))} | — |")
    add(f"| 资本开支 | {yi(cip)} 亿 | — |")
    add(f"| **自由现金流 FCF** | **{yi(fcf)} 亿** | "
        f"{'为负，扩张靠融资/存量现金' if fcf is not None and fcf < 0 else '为正'} |")
    add("")

    # ---------- 6 资产负债表关键科目
    if bm:
        add("## 6. 资产负债表关键科目（期末 vs 年初）")
        add("")
        ta = num(v(bm, "TOTAL_ASSETS"))
        ta0 = None
        if cur_d:
            y0 = f"{int(cur_d[:4]) - 1}-12-31"
            ta0 = num(v(bs.get(y0, {}), "TOTAL_ASSETS"))
        add(f"总资产 **{yi(ta)} 亿**（年初 {yi(ta0)} 亿，"
            f"{'变动 ' + pc(yoy(ta, ta0)) if ta0 else '—'}）")
        add("")
        add("| 科目 | 金额(亿) | 占总资产 | 较年初 |")
        add("|---|---|---|---|")
        items = [
            ("货币资金", ("MONETARYFUNDS",)),
            ("交易性金融资产", ("TRADE_FINASSET_NOTFVTPL", "TRADE_FINASSET")),
            ("应收票据及应收账款", ("NOTE_ACCOUNTS_RECE", "ACCOUNTS_RECE")),
            ("其中：应收账款", ("ACCOUNTS_RECE",)),
            ("合同资产", ("CONTRACT_ASSET",)),
            ("存货", ("INVENTORY",)),
            ("其他流动资产", ("OTHER_CURRENT_ASSET",)),
            ("固定资产", ("FIXED_ASSET",)),
            ("在建工程", ("CIP",)),
            ("无形资产", ("INTANGIBLE_ASSET",)),
            ("开发支出", ("DEVELOP_EXPENSE",)),
            ("商誉", ("GOODWILL",)),
            ("其他非流动金融资产", ("OTHER_NONCURRENT_FINASSET",)),
            ("短期借款", ("SHORT_LOAN", "SHORTLOAN")),
            ("应付票据及应付账款", ("NOTE_ACCOUNTS_PAYABLE", "ACCOUNTS_PAYABLE")),
            ("合同负债", ("CONTRACT_LIAB",)),
            ("长期借款", ("LONG_LOAN", "LONGLOAN")),
            ("应付债券", ("BOND_PAYABLE",)),
            ("租赁负债", ("LEASE_LIAB",)),
            ("递延所得税负债", ("DEFER_TAX_LIAB",)),
            ("负债合计", ("TOTAL_LIABILITIES",)),
            ("归母股东权益", ("TOTAL_PARENT_EQUITY",)),
            ("少数股东权益", ("MINORITY_EQUITY",)),
        ]
        y0d = f"{int(cur_d[:4]) - 1}-12-31" if cur_d else ""
        b0 = bs.get(y0d, {})
        for lab, keys in items:
            val = num(v(bm, *keys))
            if val is None:
                continue
            base = num(v(b0, *keys)) if b0 and y0d != cur_d else None
            delta = f"{yoy(val, base):+,.1f}%" if base else "—"
            add(f"| {lab} | {yi(val)} | {ratio(val, ta)} | {delta} |")
        add("")

    # ---------- 7 现金与偿债
    add("## 7. 现金与偿债")
    add("")
    cash = num(v(bm, "MONETARYFUNDS"))
    tfa = num(v(bm, "TRADE_FINASSET_NOTFVTPL", "TRADE_FINASSET"))
    oca = num(v(bm, "OTHER_CURRENT_ASSET"))
    onfa = num(v(bm, "OTHER_NONCURRENT_FINASSET"))
    fin_assets = sum(x for x in (cash, tfa, oca, onfa) if x) or None
    debt_items = [
        ("短期借款", ("SHORT_LOAN", "SHORTLOAN")),
        ("一年内到期非流动负债", ("NONCURRENT_LIAB_1YEAR",)),
        ("长期借款", ("LONG_LOAN", "LONGLOAN")),
        ("应付债券", ("BOND_PAYABLE",)),
        ("租赁负债", ("LEASE_LIAB",)),
    ]
    debt_parts = [(k, num(v(bm, *ks))) for k, ks in debt_items]
    debt = sum(x for _, x in debt_parts if x) or None
    tca = num(v(bm, "TOTAL_CURRENT_ASSETS"))
    tcl = num(v(bm, "TOTAL_CURRENT_LIAB"))
    inv_s = num(v(bm, "INVENTORY"))
    ta = num(v(bm, "TOTAL_ASSETS"))
    teq = num(v(bm, "TOTAL_EQUITY")) or num(v(bm, "TOTAL_PARENT_EQUITY"))
    eq_p = num(v(bm, "TOTAL_PARENT_EQUITY"))
    notes = "、".join(f"{k} {yi(x)}" for k, x in debt_parts if x)
    add(f"- 货币资金 **{yi(cash)} 亿**；交易性金融资产 **{yi(tfa)} 亿**；"
        f"其他流动资产 {yi(oca)} 亿；其他非流动金融资产 {yi(onfa)} 亿")
    add(f"- 金融类资产合计 **{yi(fin_assets)} 亿**，占总资产 "
        f"{ratio(fin_assets, ta)}，占归母权益 {ratio(fin_assets, eq_p)}")
    add(f"- 有息负债 **{yi(debt)} 亿**（{notes or '无'}）；"
        f"有息负债率（/总资产）**{ratio(debt, ta)}**")
    add(f"- 资产负债率 {ratio(num(v(bm, 'TOTAL_LIABILITIES')), ta)}；"
        f"流动比率 {fmt(tca / tcl if tca and tcl else None)}；"
        f"速动比率 {fmt((tca - inv_s) / tcl if tca and tcl and inv_s else None)}")
    add(f"- 现金覆盖流动负债倍数："
        f"{fmt(cash / tcl if cash and tcl else None)}x（仅货币资金口径）")
    add("")

    # ---------- 8 公司概况
    add("## 8. 公司概况")
    add("")
    add("| 项目 | 内容 |")
    add("|---|---|")
    add(f"| 公司全称 | {v(sv, 'ORG_NAME', default='—')} |")
    add(f"| 行业（东财） | {v(sv, 'EM2016', 'INDUSTRYCSRC', default='—')} |")
    add(f"| 所属板块 | {mk_cn}（{mk}） |")
    add(f"| 上市日期 | {listing or '—'}"
        + (f"（距今 {list_days} 天 ≈ {list_days / 30:.1f} 个月）" if list_days is not None else "")
        + f"　{'⚠️ 次新股（<1年）' if list_days is not None and list_days < 365 else ''} |")
    add(f"| 发行价 / 发行数量 | {fmt(num(v(sv, 'ISSUE_PRICE', 'FXJG')))} 元 / "
        f"{fmt(num(v(sv, 'TOTAL_ISSUE_NUM', 'FXSL')) / 1e4 if num(v(sv, 'TOTAL_ISSUE_NUM', 'FXSL')) else None)} 万股 |")
    add(f"| 募资净额 | {yi(num(v(sv, 'NET_RAISE_FUNDS', 'MJJE')))} 亿 |")
    add(f"| 董事长 / 总经理 | {v(sv, 'CHAIRMAN', default='—')} / "
        f"{v(sv, 'PRESIDENT', 'GENERALMANAGER', default='—')} |")
    add(f"| 员工人数 | {v(sv, 'EMP_NUM', default='—')} |")
    add(f"| 注册地 | {v(sv, 'REG_ADDRESS', 'ADDRESS', default='—')} |")
    add("")

    # ---------- 9 主营构成
    if biz:
        latest = max((d10(v(r, "REPORT_DATE")) for r in biz), default="")
        rows = [r for r in biz if d10(v(r, "REPORT_DATE")) == latest]
        rows.sort(key=lambda r: (str(v(r, "MAINOP_TYPE", default="")),
                                 -(num(v(r, "MAIN_BUSINESS_INCOME", "MBI")) or 0)))
        type_map = {"1": "按行业", "2": "按产品", "3": "按地区", "4": "按销售模式"}
        add(f"## 9. 主营构成（东财 F10，报告期 {latest}）")
        add("")
        add("| 分类 | 项目 | 收入(亿) | 占比 | 毛利率 |")
        add("|---|---|---|---|---|")
        for r in rows:
            t = str(v(r, "MAINOP_TYPE", default=""))
            add(f"| {type_map.get(t, t or '—')} | {v(r, 'ITEM_NAME', default='—')} | "
                f"{yi(num(v(r, 'MAIN_BUSINESS_INCOME', 'MBI', 'MAINOPERATEINCOME')))} | "
                f"{pc(num(v(r, 'MBI_RATIO')) * 100 if num(v(r, 'MBI_RATIO')) is not None else None)} | "
                f"{pc(num(v(r, 'GROSS_RPOFIT_RATIO', 'GRESS_RPOFIT_RATIO')) * 100 if num(v(r, 'GROSS_RPOFIT_RATIO', 'GRESS_RPOFIT_RATIO')) is not None else None)} |")
        add("")

    # ---------- 10 分红
    add("## 10. 分红记录（近 %d 条）" % len(divs[:6]))
    add("")
    if divs:
        add("| 报告期 | 每10股派现(元) | 折每股 | 估算股息率 | 除息日 |")
        add("|---|---|---|---|---|")
        for r in divs[:6]:
            dps = r["bonus"] / 10
            add(f"| {r['date']} | {fmt(r['bonus'])} | {fmt(dps, 3)} 元 | "
                f"{pc(dps / price * 100) if price else '—'} | {r['exdiv'] or '—'} |")
        add("")
        last_annual = next((x for x in divs if x["date"][5:7] == "12"), None)
        if last_annual:
            eps_a = mval(m.get(last_annual["date"], {}), "eps")
            pay = last_annual["bonus"] / 10
            add(f"- 最近年报（{last_annual['date']}）每股派 {fmt(pay, 3)} 元，"
                f"年报 EPS {fmt(eps_a, 3)} 元 → 支付率 "
                f"**{pc(pay / eps_a * 100) if eps_a else '—'}**")
    else:
        add("- 数据源无分红记录（可能从未分红，或接口未覆盖北交所早期数据）")
    add("")

    # ---------- 11 龙虎榜
    if args.lhb:
        add("## 11. 龙虎榜（近 %d 日）" % args.days)
        add("")
        bb = billboard(code, args.days)
        if bb:
            add(f"- 上榜 **{len(bb)} 次**；最近一次 **{bb[0]['d']}**")
            add("")
            add("| 日期 | 上榜原因 | 涨跌% | 龙虎榜净买(万) | 成交额(亿) |")
            add("|---|---|---|---|---|")
            for r in bb[:8]:
                add(f"| {r['d']} | {r['why'] or '—'} | {pc(r['chg'])} | "
                    f"{wan(r['net'])} | {yi(r['amt'])} |")
        else:
            add(f"- 近 {args.days} 日无龙虎榜记录")
        add("")

    # ---------- 12 可比公司 / 指数环境
    if args.peers:
        peer_codes = [norm_code(c.strip()) for c in args.peers.split(",") if c.strip()]
        ids = [sec] + [secid(c) for c in peer_codes]
        rows = quotes(ids)
        if rows:
            add("## 12. 可比公司（同一交易日）")
            add("")
            add("| 代码 | 名称 | 现价 | 涨跌幅 | 总市值(亿) | PE动 | PB |")
            add("|---|---|---|---|---|---|---|")
            for r in rows:
                c = str(v(r, "f12", "f57", default=""))
                tag = "**" if c == code else ""
                add(f"| {tag}{c}{tag} | {tag}{v(r, 'f14', default='—')}{tag} | "
                    f"{fmt(num(v(r, 'f2')))} | {pc(num(v(r, 'f3')))} | "
                    f"{yi(num(v(r, 'f20')))} | {fmt(num(v(r, 'f9')))}x | "
                    f"{fmt(num(v(r, 'f23')))}x |")
            add("")
            add("> 若可比公司同向大幅波动，说明是**板块联动**；若只有本股异动，"
                "则更可能是**个股独立事件**。")
            add("")

    idx = quotes([i for _, i in INDEX_LIST])
    if idx:
        add("## 13. 指数环境（同一交易日）")
        add("")
        parts = []
        for nm, sid in INDEX_LIST:
            hit = next((r for r in idx
                        if str(v(r, "f13", default="")) + "." + str(v(r, "f12", default="")) == sid), None)
            if hit is None:
                continue
            parts.append(f"{nm} {pc(num(v(hit, 'f3')))}")
        add("- " + "　|　".join(parts) if parts else "- 指数数据无返回")
        add("")

    # ---------- 14 规则信号
    add("## 14. 规则信号（脚本自动打标）")
    add("")
    flags = []
    if dnpv is not None and npv:
        r_ = dnpv / npv
        if r_ < 0.2:
            flags.append(f"⚠️ 扣非/归母仅 {r_ * 100:.1f}%：利润几乎全部来自非经常性损益，"
                         f"PE-TTM（归母）{fmt(pe_ttm)}x 严重失真，应以扣非 PE {fmt(pe_dnp)}x 判断估值")
        elif r_ < 0.5:
            flags.append(f"⚠️ 扣非/归母 {r_ * 100:.1f}%：非经常性损益贡献过半，"
                         f"表观 PE 需打折看（扣非 PE {fmt(pe_dnp)}x）")
    if tp and abs(fv_inv / tp) > 0.3:
        flags.append(f"⚠️ 公允价值+投资收益 = 利润总额的 {fv_inv / tp * 100:.1f}%："
                     f"利润由金融资产重估驱动，波动不可预测（本例 Q3 单季已出现反向）")
    if ocf is not None and npv and npv > 0:
        if ocf < 0:
            flags.append("⚠️ 经营现金流为负：盈利与现金流背离，关注应收/存货占用")
        elif ocf / npv < 0.5:
            flags.append(f"⚠️ 现金流/净利仅 {ocf / npv * 100:.0f}%：盈利质量偏弱")
    # 单季拐点
    if qseq:
        d0 = qseq[0][0]
        nv0 = single_q(m, "np", d0)
        nvp = single_q(m, "np", f"{int(d0[:4]) - 1}{d0[4:]}")
        if nv0 is not None and nv0 < 0 <= (nvp or 0):
            flags.append("⚠️ 最新单季由盈转亏：这是最强的向下拐点信号，须核对单季非经常性损益")
        elif nv0 is not None and nvp is not None and nvp > 0 and (nv0 / nvp - 1) < -0.3:
            flags.append(f"⚠️ 最新单季归母同比 {(nv0 / nvp - 1) * 100:.0f}%：单项大幅下滑")
        elif nv0 is not None and nvp is not None and nvp > 0 and (nv0 / nvp - 1) > 1.0:
            flags.append(f"✅ 最新单季归母同比 +{(nv0 / nvp - 1) * 100:.0f}%：向上拐点，"
                         f"须核实是否为一次性收益")
    # 应收 / 存货
    if bm and ta:
        y0d = f"{int(cur_d[:4]) - 1}-12-31" if cur_d else ""
        b0 = bs.get(y0d, {})
        ar, ar0 = num(v(bm, "ACCOUNTS_RECE")), num(v(b0, "ACCOUNTS_RECE"))
        iv, iv0 = num(v(bm, "INVENTORY")), num(v(b0, "INVENTORY"))
        rev_c = mval(m.get(cur_d, {}), "rev")
        rev_p = mval(m.get(f"{int(cur_d[:4]) - 1}{cur_d[4:]}", {}), "rev") if cur_d else None
        g_rev = yoy(rev_c, rev_p) if (rev_c and rev_p) else None
        if ar and ar0 and g_rev is not None and (ar / ar0 - 1) * 100 > g_rev + 30:
            flags.append(f"⚠️ 应收增速 {(ar / ar0 - 1) * 100:.0f}% 远高于营收增速 "
                         f"{g_rev:.0f}%：以账期换份额，回款恶化（应收/营收 "
                         f"{ar / rev_c * 100 if rev_c else 0:.1f}%）")
        if iv and iv0 and g_rev is not None and (iv / iv0 - 1) * 100 > g_rev + 50:
            flags.append(f"⚠️ 存货增速 {(iv / iv0 - 1) * 100:.0f}% 远高于营收增速 "
                         f"{g_rev:.0f}%：备货/滞销风险")
    # 估值
    if pe_ttm and pe_ttm > 100:
        flags.append(f"⚠️ PE-TTM {fmt(pe_ttm)}x：估值由情绪与预期支撑，对负面消息极度敏感")
    if pe_ttm and 0 < pe_ttm < 20 and dnpv is not None and npv and dnpv / npv > 0.8:
        flags.append(f"✅ PE-TTM {fmt(pe_ttm)}x 且扣非/归母 {dnpv / npv * 100:.0f}%：低估值有基本面支撑")
    # 财务安全
    if debt is not None and ta and debt / ta < 0.05 and tca and tcl and tca / tcl > 2:
        flags.append(f"✅ 有息负债率 {debt / ta * 100:.1f}%、流动比 "
                     f"{tca / tcl:.2f}：负债端极干净，异动不可能来自偿债压力")
    # 次新 / 流通盘
    if list_days is not None and list_days < 365:
        flags.append(f"⚠️ 上市仅 {list_days} 天（次新股）：流通盘小、无历史套牢盘参照，"
                     f"易被资金控盘；注意解禁时间表")
    if fcap and mcap and fcap / mcap < 0.5:
        flags.append(f"⚠️ 流通市值仅占总市值 {fcap / mcap * 100:.1f}%："
                     f"小流通盘，涨跌易被放大")
    # 位置
    if ks and price and hi and lo:
        pos = (price - lo) / (hi - lo) * 100 if hi > lo else None
        if pos is not None:
            level = "高位" if pos > 80 else ("低位" if pos < 20 else "中位")
            flags.append(f"· 价格处于近 {len(ks)} 日区间 **{level}**（{pos:.0f}% 分位），"
                         f"距高点 {(price / hi - 1) * 100:.1f}%、距低点 {(price / lo - 1) * 100:.1f}%")
    if not flags:
        flags.append("· 未触发规则信号，异动更可能来自消息面/资金面，重点查第 3-5 步")
    for f in flags:
        add(f"- {f}")
    add("")

    add("## 15. 下一步（交给 agent）")
    add("")
    add("1. 消息面检索：`{简称} {代码} {日期} 大涨/大跌 原因`、`{简称} 公告/解禁/业绩`")
    add("2. 行业与商品面：周期股必须查当日产品价格/期货（生意社、Mysteel、Wind）")
    add("3. 与第 12/13 节对照：板块同向 → 行业联动；独走 → 个股事件/资金博弈")
    add("4. 用第 14 节信号解释「为何被放大」：扣非口径、单季拐点、次新流通盘、估值")
    add("5. 结论落盘：`公司分析\\{代码}_{简称}_异动诊断_{异动日期}.md`")
    add("")

    text = "\n".join(lines)
    print(text)

    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text)
        print(f"\n[已保存] {args.out}", file=sys.stderr)

    if args.json:
        payload = {
            "code": code, "name": name, "date": date_tag,
            "quote": q, "kline": ks, "main": mseq[:12], "balance": bsseq[:6],
            "income": incseq[:6], "cashflow": cfseq[:6],
            "survey": sv, "business": biz, "dividend": divs,
        }
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=1)
        print(f"[已保存] {args.json}", file=sys.stderr)


if __name__ == "__main__":
    main()
