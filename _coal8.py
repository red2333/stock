# -*- coding: utf-8 -*-
import json, urllib.request, urllib.parse

d = json.load(open("_coal_data.json", encoding="utf-8"))
for c in ["601088", "601225", "601898", "002128", "601001", "600546", "600188", "601101"]:
    o = d[c]["org"][0]
    print(f"\n{c} {d[c]['name']} | {o.get('ORG_FORM')} | {o.get('REAL_CONTROLER')}")
    print("  主营:", o.get("MAIN_BUSINESS"))
    print("  结构:", o.get("INCOME_STRU_NAMENEW"), o.get("INCOME_STRU_RATIONEW"))
    print("  行业:", o.get("BOARD_NAME_1LEVEL"), o.get("BOARD_NAME_2LEVEL"), o.get("BOARD_NAME_3LEVEL"))

# 巨潮公告标题：601088 近一个月
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0 Safari/537.36",
      "Referer": "http://www.cninfo.com.cn/new/commonUrl?url=disclosure/list/notice",
      "X-Requested-With": "XMLHttpRequest",
      "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}
body = urllib.parse.urlencode({"pageNum": 1, "pageSize": 30, "column": "szse", "tabName": "fulltext",
                               "plate": "", "stock": "601088,org", "searchkey": "",
                               "secDate": "", "category": "", "trade": "", "seDate": "2026-09-01~2026-11-10", "isHLtitle": "true"}).encode()
req = urllib.request.Request("https://www.cninfo.com.cn/new/hisAnnouncement/query", data=body, headers=UA)
r = json.loads(urllib.request.urlopen(req, timeout=40).read().decode("utf-8", "ignore"))
print("\n--- 601088 公告 ---")
for a in (r.get("announcements") or [])[:30]:
    print(a["announcementTitle"][:80], a["adjunctUrl"][-20:])
