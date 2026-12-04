# -*- coding: utf-8 -*-
import json
D = json.load(open("_hc.json", encoding="utf-8"))
bs = D["bs"]["2026-09-30"]
bs0 = D["bs"]["2025-12-31"]
Y = 1e8
skip = ("SECUCODE", "SECURITY_CODE", "SECURITY_NAME_ABBR", "ORG_CODE", "ORG_TYPE", "REPORT_DATE",
        "REPORT_TYPE", "REPORT_DATE_NAME", "SECURITY_TYPE_CODE", "NOTICE_DATE", "UPDATE_DATE",
        "CURRENCY")
rows = []
for k, v in bs.items():
    if k in skip or k.endswith("_YOY"):
        continue
    try:
        f = float(v)
    except Exception:
        continue
    if abs(f) < Y * 0.05:
        continue
    v0 = bs0.get(k)
    try:
        f0 = float(v0)
    except Exception:
        f0 = None
    rows.append((k, f / Y, f0 / Y if f0 else None))
rows.sort(key=lambda x: -x[1])
tot = 0
for k, f, f0 in rows:
    print("%-32s %12.2f  %12.2f  %8.1f%%" % (k, f, f0 if f0 else 0, f / 5021.0 * 100))
    tot += f
print("sum", round(tot, 2))
