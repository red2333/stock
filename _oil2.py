# -*- coding: utf-8 -*-
import json, io, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
D = json.load(open("_oil_data.json", encoding="utf-8"))
Y = 1e8

def find(lst, dt):
    for r in lst:
        if (r.get("REPORT_DATE") or "")[:10] == dt:
            return r
    return {}

def g(r, k):
    v = r.get(k)
    return float(v) if isinstance(v, (int, float)) else 0.0

for c in ["600028", "601857"]:
    d = D[c]
    print("="*100); print(c, d["name"], "PRICE", d["quote"].get("f43"))
    q = d["quote"]
    print("quote:", {k: q.get(k) for k in ["f43","f44","f45","f46","f57","f58","f60","f84","f85","f116","f117","f162","f164","f167","f168","f169","f170"]})
    kl = d["kline"]
    if kl:
        hi = max(float(x.split(",")[3]) for x in kl); lo = min(float(x.split(",")[4]) for x in kl)
        print(f"250D high {hi:.2f} low {lo:.2f}; first {kl[0].split(',')[0]} last {kl[-1].split(',')[0]}")
    bal, inc, cf = d["bal"], d["inc"], d["cf"]
    print("bal dates:", [r.get("REPORT_DATE","")[:10] for r in bal])
    print("inc dates:", [r.get("REPORT_DATE","")[:10] for r in inc][:10])
    print("cf dates:", [r.get("REPORT_DATE","")[:10] for r in cf])
    print("\n--- BALANCE 2026-09-30 keys ---")
    b = find(bal, "2026-09-30")
    for k, v in b.items():
        if isinstance(v, (int, float)) and abs(v) > 1e6:
            print(f"  {k:<34}{v/Y:>12.2f}亿")
