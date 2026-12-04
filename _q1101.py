import urllib.request, urllib.parse, json, os, re

base = "https://datacenter-web.eastmoney.com/api/data/v1/get"
def cnt(day, nxt):
    flt = f"(REPORTDATE='\''2026-09-30'\'')(NOTICE_DATE>='\''{day}'\'')(NOTICE_DATE<'\''{nxt}'\'')"
    q = {"reportName":"RPT_LICO_FN_CPD","columns":"SECURITY_CODE,SECURITY_NAME_ABBR,NOTICE_DATE,PARENT_NETPROFIT,TOTAL_OPERATE_INCOME,BOARD_NAME",
         "pageSize":"500","pageNumber":"1","source":"WEB","client":"WEB","filter":flt}
    url = base + "?" + urllib.parse.urlencode(q)
    req = urllib.request.Request(url, headers={"User-Agent":"Mozilla/5.0","Referer":"https://data.eastmoney.com/"})
    r = json.loads(urllib.request.urlopen(req, timeout=30).read().decode("utf-8","ignore"))
    res = r.get("result") or {}
    data = res.get("data") or []
    print(f"{day}: count={res.get('count')} 本页={len(data)}")
    for d in data[:8]:
        print("    ", d.get("SECURITY_CODE"), d.get("SECURITY_NAME_ABBR"), d.get("NOTICE_DATE"), d.get("BOARD_NAME"))
    return data

print("=== 昨日 2026-11-01（周日）===")
cnt("2026-11-01","2026-11-02")
print("\n=== 2026-10-31（周六，收官日）===")
cnt("2026-10-31","2026-11-01")
print("\n=== 2026-10-30（周五，最大批）===")
cnt("2026-10-30","2026-10-31")

print("\n=== 已有报告状态 ===")
root = r"c:\Users\admin\OneDrive\Desktop\stock\1\财报分析"
for d in sorted(os.listdir(root)):
    pd = os.path.join(root,d)
    if os.path.isdir(pd):
        for f in sorted(os.listdir(pd)):
            p = os.path.join(pd,f)
            if f.endswith(".md"):
                t = open(p,encoding="utf-8").read()
                print(f"  {d}\\{f}  行数={t.count(chr(10))+1} 占位={len(re.findall('<!-- AGENT', t))} 大小={os.path.getsize(p)/1024:.1f}KB")
            else:
                print(f"  {d}\\{f}  {os.path.getsize(p)/1024:.1f}KB")
