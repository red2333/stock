# -*- coding: utf-8 -*-
r"""每日财报雷达：拉取指定日期披露的定期报告（巨潮公告清单 + 东财财务指标），生成披露全景报告。

用法：
    python fetch_daily_earnings.py                       # 默认昨天，自动判断报告期
    python fetch_daily_earnings.py --date 2026-10-29     # 指定日期
    python fetch_daily_earnings.py --date 2026-04-28 --period q1   # 4月需显式指定一季报
    python fetch_daily_earnings.py --date 2026-04-28 --period annual

输出（默认写入 财报分析\{披露日期}\，目录自动创建；可用 --outdir 覆盖）：
    财报分析\{日期}\{期间}披露清单_{date}.csv     巨潮口径：代码/简称/标题/披露时间/市场/PDF链接
    财报分析\{日期}\{期间}财务数据_{date}.csv     东财口径：营收/净利/同比/EPS/ROE/毛利率/行业 等
    财报分析\{日期}\{期间}披露全景_{date}.md      全景报告草稿（含全部数据表格 + 待补充解读的占位标记）

只依赖 Python 标准库（urllib），无需 requests。
"""
import argparse
import csv
import io
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import datetime, timedelta

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

# ---------------- 报告期配置 ----------------
PERIODS = {
    "q1":     {"cn": "一季报", "category": "category_yjdbg_szsh", "month": "03-31"},
    "half":   {"cn": "半年报", "category": "category_bndbg_szsh", "month": "06-30"},
    "q3":     {"cn": "三季报", "category": "category_sjdbg_szsh", "month": "09-30"},
    "annual": {"cn": "年报",   "category": "category_ndbg_szsh", "month": "12-31"},
}

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0 Safari/537.36"

# 巨潮：POST 表单，Referer + X-Requested-With 必带，pageSize 上限 30
CNINFO_API = "https://www.cninfo.com.cn/new/hisAnnouncement/query"
CNINFO_HEADERS = {
    "User-Agent": UA,
    "Referer": "http://www.cninfo.com.cn/new/commonUrl?url=disclosure/list/notice",
    "X-Requested-With": "XMLHttpRequest",
    "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
}

# 东财业绩报表：REPORTDATE=报告期末，NOTICE_DATE=公告日（口径为当天 00:00 起）
EM_API = ("https://datacenter-web.eastmoney.com/api/data/v1/get?"
          "reportName=RPT_LICO_FN_CPD&columns=ALL&source=WEB&sortColumns=NOTICE_DATE&sortTypes=1")

BOARD_MAP = {"SHZB": "沪主板", "SZZB": "深主板", "SZCY": "创业板",
             "SHKCB": "科创板", "BJS": "北交所"}


def detect_period(d: datetime) -> str:
    """按披露月份猜报告期（4月年报/一季报并行，需调用方显式指定）。"""
    m = d.month
    if m == 10:
        return "q3"
    if m in (7, 8):
        return "half"
    if m in (1, 2, 3, 4):
        return "annual"
    return "q3"  # 5/6/9/11/12 月多为更正公告或海外口径，默认三季报，可显式覆盖


def http_post_json(url, data: bytes, headers: dict) -> dict:
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def http_get_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


# ---------------- 巨潮公告清单 ----------------
def fetch_cninfo_all(date_str: str, category: str):
    def fetch_page(page):
        body = urllib.parse.urlencode({
            "pageNum": page, "pageSize": 30, "column": "szse",  # szse+category 即全市场
            "tabName": "fulltext", "plate": "", "stock": "", "searchkey": "",
            "secid": "", "category": category, "trade": "",
            "seDate": f"{date_str}~{date_str}", "sortName": "", "sortType": "",
            "isHLtitle": "true",
        }).encode("utf-8")
        return http_post_json(CNINFO_API, body, CNINFO_HEADERS)

    first = fetch_page(1)
    total = first.get("totalAnnouncement", 0)
    pages = first.get("totalpages", 0)
    print(f"[巨潮] 公告总数 {total}，共 {pages} 页")

    rows = list(first.get("announcements") or [])
    for p in range(2, pages + 1):
        for attempt in range(3):
            try:
                d = fetch_page(p)
                anns = d.get("announcements") or []
                if not anns:
                    print(f"[巨潮] 第{p}页为空，提前停止")
                    return rows, total
                rows.extend(anns)
                break
            except Exception as e:
                if attempt == 2:
                    print(f"[巨潮] 第{p}页失败放弃: {e}")
                time.sleep(2)
        if p % 10 == 0:
            print(f"[巨潮] {p}/{pages} 页，累计 {len(rows)}")
        time.sleep(0.25)

    seen, unique = set(), []
    for a in rows:
        aid = a.get("announcementId")
        if aid and aid not in seen:
            seen.add(aid)
            unique.append(a)
    return unique, total


# ---------------- 东财财务数据 ----------------
def fetch_em_all(report_date: str, date_str: str, next_day: str):
    flt = (f"(REPORTDATE='{report_date}')(NOTICE_DATE>='{date_str}')"
           f"(NOTICE_DATE<'{next_day}')")

    def fetch_page(page):
        url = f"{EM_API}&pageSize=500&pageNumber={page}&filter={urllib.parse.quote(flt)}"
        return http_get_json(url)

    d = fetch_page(1)
    result = d.get("result") or {}
    total, pages = result.get("count", 0), result.get("pages", 1)
    print(f"[东财] 财务记录 {total}，共 {pages} 页")
    rows = list(result.get("data") or [])
    for p in range(2, pages + 1):
        for attempt in range(3):
            try:
                d = fetch_page(p)
                rows.extend((d.get("result") or {}).get("data") or [])
                break
            except Exception as e:
                if attempt == 2:
                    print(f"[东财] 第{p}页失败放弃: {e}")
                time.sleep(2)
        print(f"[东财] {p}/{pages} 页，累计 {len(rows)}")
        time.sleep(0.4)

    seen, unique = set(), []
    for a in rows:
        key = (a.get("SECURITY_CODE"), a.get("SECURITY_NAME_ABBR"))
        if key not in seen:
            seen.add(key)
            unique.append(a)
    return unique


# ---------------- 统计 ----------------
def fnum(x):
    try:
        return float(x) if x is not None else None
    except (TypeError, ValueError):
        return None


def fmt_yi(x):
    return f"{x / 1e8:,.1f}" if x is not None else "-"


def build_stats(em, cn, roe_min, topn, min_profit_for_growth=5e7):
    s = {}
    np_all = [fnum(a.get("PARENT_NETPROFIT")) for a in em]
    s["total_em"] = len(em)
    s["total_cn"] = len({a.get("secCode") for a in cn})
    s["profitable"] = sum(1 for v in np_all if v is not None and v > 0)
    s["loss"] = sum(1 for v in np_all if v is not None and v < 0)
    s["growth30"] = sum(1 for a in em if (fnum(a.get("SJLTZ")) or 0) > 30)
    s["decline30"] = sum(1 for a in em if (fnum(a.get("SJLTZ")) or 0) < -30)
    s["roe_hi"] = [a for a in em if (fnum(a.get("WEIGHTAVG_ROE")) or 0) > roe_min]
    s["roe_hi"].sort(key=lambda a: fnum(a.get("WEIGHTAVG_ROE")), reverse=True)

    s["top_profit"] = sorted([a for a in em if fnum(a.get("PARENT_NETPROFIT")) is not None],
                              key=lambda a: fnum(a.get("PARENT_NETPROFIT")), reverse=True)[:topn]
    s["top_growth"] = sorted(
        [a for a in em if fnum(a.get("SJLTZ")) is not None
         and (fnum(a.get("PARENT_NETPROFIT")) or 0) > min_profit_for_growth],
        key=lambda a: fnum(a.get("SJLTZ")), reverse=True)[:topn]
    s["big_loss"] = sorted(
        [a for a in em if (fnum(a.get("PARENT_NETPROFIT")) or 0) < -5e8],
        key=lambda a: fnum(a.get("PARENT_NETPROFIT")))

    # 行业中位数（样本>=10）
    byind = defaultdict(list)
    for a in em:
        v = fnum(a.get("PARENT_NETPROFIT"))
        if v is not None and a.get("BOARD_NAME"):
            byind[a["BOARD_NAME"]].append(v)
    def med(v):
        v = sorted(v); n = len(v)
        return v[n // 2] if n % 2 else (v[n // 2 - 1] + v[n // 2]) / 2
    meds = sorted(((med(v) / 1e8, k, len(v)) for k, v in byind.items() if len(v) >= 10),
                  reverse=True)
    s["ind_med_top"], s["ind_med_bottom"] = meds[:10], meds[-5:]

    # 巨潮市场分布（按公司去重）
    boards = defaultdict(int)
    seen = set()
    for a in cn:
        c = a.get("secCode")
        if c and c not in seen:
            seen.add(c)
            boards[BOARD_MAP.get(a.get("pageColumn"), a.get("pageColumn") or "?")] += 1
    s["boards"] = dict(boards)

    # 三角互验：质量+成长（ROE>=阈值 且 增速>=30%）；再加规模（净利>10亿）为三榜共振
    s["quality_growth"] = sorted(
        [a for a in em
         if (fnum(a.get("WEIGHTAVG_ROE")) or 0) >= roe_min
         and (fnum(a.get("SJLTZ")) or 0) >= 30],
        key=lambda a: fnum(a.get("WEIGHTAVG_ROE")), reverse=True)
    s["resonance"] = [a for a in s["quality_growth"]
                      if (fnum(a.get("PARENT_NETPROFIT")) or 0) > 1e9]

    # 交叉核对
    cn_codes = {a.get("secCode") for a in cn if a.get("secCode")}
    em_codes = {a.get("SECURITY_CODE") for a in em if a.get("SECURITY_CODE")}
    s["only_cn"] = sorted(cn_codes - em_codes)
    s["only_em_n"] = len(em_codes - cn_codes)
    return s


# ---------------- 输出 ----------------
def write_csvs(cn, em, period_cn, date_str, outdir):
    p1 = f"{outdir}\\{period_cn}披露清单_{date_str}.csv"
    with open(p1, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["代码", "简称", "公告标题", "披露时间", "市场", "PDF链接"])
        for a in cn:
            ts = a.get("announcementTime")
            tstr = time.strftime("%Y-%m-%d %H:%M", time.gmtime(ts / 1000 + 8 * 3600)) if ts else ""
            w.writerow([a.get("secCode"), a.get("secName"), a.get("announcementTitle"),
                        tstr, BOARD_MAP.get(a.get("pageColumn"), a.get("pageColumn")),
                        "https://static.cninfo.com.cn/" + (a.get("adjunctUrl") or "")])

    p2 = f"{outdir}\\{period_cn}财务数据_{date_str}.csv"
    with open(p2, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["代码", "简称", "行业(东财)", "营收(元)", "营收同比%", "归母净利(元)",
                    "净利同比%", "EPS(元)", "扣非EPS(元)", "BPS(元)", "加权ROE%",
                    "毛利率%", "每股经营现金流(元)", "公告日期"])
        for a in sorted(em, key=lambda x: x.get("SECURITY_CODE") or ""):
            w.writerow([a.get("SECURITY_CODE"), a.get("SECURITY_NAME_ABBR"), a.get("BOARD_NAME"),
                        a.get("TOTAL_OPERATE_INCOME"), a.get("YSTZ"), a.get("PARENT_NETPROFIT"),
                        a.get("SJLTZ"), a.get("BASIC_EPS"), a.get("DEDUCT_BASIC_EPS"),
                        a.get("BPS"), a.get("WEIGHTAVG_ROE"), a.get("XSMLL"),
                        a.get("MGJYXJJE"), str(a.get("NOTICE_DATE") or "")[:10]])
    return p1, p2


def md_row_fin(a, with_roe=True):
    np_ = fnum(a.get("PARENT_NETPROFIT"))
    yoy = fnum(a.get("SJLTZ"))
    parts = [a.get("SECURITY_CODE") or "", a.get("SECURITY_NAME_ABBR") or "",
             fmt_yi(np_), f"{yoy:+.1f}%" if yoy is not None else "-"]
    if with_roe:
        roe = fnum(a.get("WEIGHTAVG_ROE"))
        ml = fnum(a.get("XSMLL"))
        parts += [f"{roe:.1f}" if roe is not None else "-", f"{ml:.1f}" if ml is not None else "-"]
    return "| " + " | ".join(parts) + " |"


def write_report(s, period_cn, date_str, today_str, csv1, csv2, outdir):
    p = f"{outdir}\\{period_cn}披露全景_{date_str}.md"
    L = []
    L.append(f"# {date_str} {period_cn}披露全景\n")
    L.append(f"> 生成日期：{today_str} | 数据源：巨潮资讯网（信披公告）+ 东方财富（财务指标）\n")
    L.append("<!-- AGENT: 以下为脚本自动生成的数据底稿。请补充各节「解读」处的定性分析后交付。 -->\n")
    L.append("\n## 一、数据口径\n")
    L.append(f"- 巨潮正式{period_cn}公告：**{s['total_cn']} 家**公司"
             f"（{'、'.join(f'{k} {v}' for k, v in sorted(s['boards'].items(), key=lambda x: -x[1]))}）")
    L.append(f"- 东财财务口径：**{s['total_em']} 家**（含B股/其他形式披露，属正常口径差异，东财覆盖全部巨潮公司）")
    if s["only_cn"]:
        L.append(f"- ⚠️ 仅巨潮有 {len(s['only_cn'])} 家：{','.join(s['only_cn'][:10])} —— 东财可能延迟，建议稍后重跑")
    else:
        L.append("- 交叉核对：巨潮公司 100% 被东财覆盖 ✅")
    L.append("\n<!-- AGENT: 解读（口径是否正常、当日披露量处于披露季什么位置） -->\n")

    L.append(f"\n## 二、盈亏与增长分布（东财口径 {s['total_em']} 家）\n")
    L.append("| 指标 | 数值 |\n| --- | --- |")
    L.append(f"| 盈利 | {s['profitable']} 家 |\n| 亏损 | {s['loss']} 家 |")
    L.append(f"| 净利同比 > +30% | {s['growth30']} 家 |\n| 净利同比 < -30% | {s['decline30']} 家 |")
    L.append(f"| 加权ROE > 20% | {len(s['roe_hi'])} 家 |")
    L.append("\n<!-- AGENT: 解读（分化程度、市场整体业绩温度） -->\n")

    L.append(f"\n## 三、核心榜单（三角互验：规模→质量→成长）\n")
    L.append(f"\n### 3.1 归母净利 Top{len(s['top_profit'])}（规模：谁重要）\n")
    L.append("| 代码 | 简称 | 净利(亿) | 同比 |\n| --- | --- | --- | --- |")
    for a in s["top_profit"]:
        L.append(md_row_fin(a, with_roe=False))
    L.append(f"\n### 3.2 净利增速 Top{len(s['top_growth'])}（成长：谁在变好，已剔除净利<5000万小基数）\n")
    L.append("| 代码 | 简称 | 净利(亿) | 同比 |\n| --- | --- | --- | --- |")
    for a in s["top_growth"]:
        L.append(md_row_fin(a, with_roe=False))
    L.append(f"\n### 3.3 加权ROE > 20% 全名单（质量：谁的生意好，共{len(s['roe_hi'])}家，毛利率列用于杜邦归因）\n")
    L.append("| 代码 | 简称 | 净利(亿) | 同比 | ROE% | 毛利率% |\n| --- | --- | --- | --- | --- | --- |")
    for a in s["roe_hi"]:
        L.append(md_row_fin(a))
    if s["big_loss"]:
        L.append(f"\n### 3.4 亏损超5亿（风险名单）\n")
        L.append("| 代码 | 简称 | 净利(亿) | 同比 |\n| --- | --- | --- | --- |")
        for a in s["big_loss"]:
            L.append(md_row_fin(a, with_roe=False))
    L.append("\n<!-- AGENT: 解读（逐榜单点评 2-4 条：涨价/并表/一次性损益拆分、杜邦归因、周期位置判断） -->\n")

    L.append("\n### 3.5 三榜交叉信号（脚本自动计算）\n")
    L.append(f"**质量+成长**（ROE≥20% 且 净利增速≥30%，共 {len(s['quality_growth'])} 家）：")
    if s["quality_growth"]:
        L.append("\n| 代码 | 简称 | ROE% | 净利(亿) | 同比 |\n| --- | --- | --- | --- | --- |")
        for a in s["quality_growth"]:
            roe = fnum(a.get("WEIGHTAVG_ROE"))
            L.append(f"| {a.get('SECURITY_CODE')} | {a.get('SECURITY_NAME_ABBR')} | "
                     f"{roe:.1f} | {fmt_yi(fnum(a.get('PARENT_NETPROFIT')))} | "
                     f"{fnum(a.get('SJLTZ')):+.1f}% |")
    L.append(f"\n**三榜共振**（再加净利>10亿，规模+质量+成长俱全，共 {len(s['resonance'])} 家）："
             f"{'、'.join(a.get('SECURITY_NAME_ABBR') or '' for a in s['resonance']) or '无'}")
    L.append("\n<!-- AGENT: 解读（共振股要判断增长可持续性——周期涨价顶部 vs 内生成长；背离股找错杀候选） -->\n")

    L.append("\n## 四、行业景气切片（当日披露≥10家行业，净利中位数）\n")
    L.append("**最高**：\n\n| 行业 | 净利中位数(亿) | 披露家数 |\n| --- | --- | --- |")
    for m, k, n in s["ind_med_top"]:
        L.append(f"| {k} | {m:.2f} | {n} |")
    L.append("\n**最低**：\n\n| 行业 | 净利中位数(亿) | 披露家数 |\n| --- | --- | --- |")
    for m, k, n in s["ind_med_bottom"]:
        L.append(f"| {k} | {m:.2f} | {n} |")
    L.append("\n<!-- AGENT: 解读（景气管线：谁在扩张谁在出清，与宏观线索互验） -->\n")

    L.append("\n## 五、数据文件\n")
    L.append(f"- `{csv1.split(chr(92))[-1]}` — 巨潮披露清单（含PDF原文链接）")
    L.append(f"- `{csv2.split(chr(92))[-1]}` — 东财财务指标")
    L.append("\n## 六、后续可做\n")
    L.append("<!-- AGENT: 按需补充：条件筛选候选池 / 指定公司深度分析 / 行业横向对比，并询问用户方向 -->\n")
    L.append("\n---\n\n*免责声明：基于公开披露数据整理，仅供研究参考，不构成投资建议。*")

    with open(p, "w", encoding="utf-8") as f:
        f.write("\n".join(L))
    return p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", help="披露日期 YYYY-MM-DD，默认昨天")
    ap.add_argument("--period", choices=list(PERIODS), help="报告期 q1/half/q3/annual，默认按月自动判断")
    ap.add_argument("--outdir", default=None,
                    help="输出目录。默认：财报分析{日期}（相对当前工作目录，自动创建）")
    ap.add_argument("--topn", type=int, default=10, help="榜单条数，默认10")
    ap.add_argument("--roe-min", type=float, default=20.0, help="ROE门槛，默认20")
    args = ap.parse_args()

    if args.date:
        d = datetime.strptime(args.date, "%Y-%m-%d")
    else:
        d = datetime.now() - timedelta(days=1)
    date_str = d.strftime("%Y-%m-%d")
    period = args.period or detect_period(d)
    pc = PERIODS[period]

    # 输出目录：默认 财报分析\{披露日期}\，自动创建
    outdir = args.outdir or os.path.join("财报分析", date_str)
    os.makedirs(outdir, exist_ok=True)

    # 年报的报告期年份 = 披露年 - 1；其余同披露年
    rep_year = d.year - 1 if period == "annual" else d.year
    report_date = f"{rep_year}-{pc['month']}"
    next_day = (d + timedelta(days=1)).strftime("%Y-%m-%d")
    today_str = datetime.now().strftime("%Y-%m-%d")

    print(f"=== 每日财报雷达 ===")
    print(f"披露日期: {date_str} | 报告期: {pc['cn']} (报告期末 {report_date})\n")

    cn, cn_total = fetch_cninfo_all(date_str, pc["category"])
    if not cn:
        print(f"\n⚠️ 巨潮当日无{pc['cn']}披露。可能原因：周末/节假日、非披露季、日期错误。")
        print("提示：年报季 1-4月、一季报 4月、半年报 7-8月、三季报 10月（均为截止日前）。")
        return

    em = fetch_em_all(report_date, date_str, next_day)
    s = build_stats(em, cn, args.roe_min, args.topn)

    csv1, csv2 = write_csvs(cn, em, pc["cn"], date_str, outdir)
    md = write_report(s, pc["cn"], date_str, today_str, csv1, csv2, outdir)

    print(f"\n=== 汇总 ===")
    print(f"巨潮 {s['total_cn']} 家 / 东财 {s['total_em']} 家 | 盈利 {s['profitable']} / 亏损 {s['loss']}")
    print(f"增速>30%: {s['growth30']} | 下滑>30%: {s['decline30']} | ROE>20%: {len(s['roe_hi'])}")
    print(f"质量+成长: {len(s['quality_growth'])} 家 -> "
          f"{', '.join((a.get('SECURITY_NAME_ABBR') or '') for a in s['quality_growth'][:8])}")
    print(f"三榜共振: {len(s['resonance'])} 家 -> "
          f"{', '.join((a.get('SECURITY_NAME_ABBR') or '') for a in s['resonance'])}")
    print(f"\n输出:\n  {csv1}\n  {csv2}\n  {md}")
    print(f"\n下一步：打开 MD 草稿，补全各 'AGENT: 解读' 占位段后交付。")


if __name__ == "__main__":
    main()
