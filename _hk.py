# -*- coding: utf-8 -*-
import sys
sys.path.insert(0, r".trae/skills/a-stock-move-diagnosis/scripts")
import fetch_move_context as fm

for sid in ("116.01919", "116.00316", "116.01308"):
    q = fm.quotes([sid])
    if q:
        r = q[0]
        print(sid, r.get("f14"), r.get("f2"), r.get("f3"), "PE", r.get("f9"), "PB", r.get("f23"),
              "mcap亿", (r.get("f20") or 0) / 1e8 if r.get("f20") else None)
    else:
        print(sid, "fail")
