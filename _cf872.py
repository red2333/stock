# -*- coding: utf-8 -*-
import json
D = json.load(open("_ana11.json", encoding="utf-8"))
s = D["601872"]
def f(x):
    try: return float(x)
    except: return None
print("CF 2026-09-30 非零项:")
for k,v in (s["cf"].get("2026-09-30") or {}).items():
    if "YOY" in k: continue
    x=f(v)
    if x and abs(x)>1e7: print(f"  {k} = {x/1e8:.2f}")
print()
print("BS 大额变动 (9M2026 vs 2025年报, |Δ|>1亿):")
a=(s["bs"].get("2026-09-30") or {}); b=(s["bs"].get("2025-12-31") or {})
rows=[]
for k in a:
    if "YOY" in k: continue
    x=f(a.get(k)); y=f(b.get(k))
    if x is None or y is None: continue
    if abs(x-y)>1e8: rows.append((abs(x-y),k,y,x))
for d,k,y,x in sorted(rows, reverse=True):
    print(f"  {k}: {y/1e8:.2f} -> {x/1e8:.2f}  ({(x-y)/1e8:+.2f})")
