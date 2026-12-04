# -*- coding: utf-8 -*-
"""主营构成（产品/地区）+ 公司概况"""
import json
import sys
import io
import urllib.request

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0"}

for code, nm in [("SH688072", "拓荆科技"), ("SZ300394", "天孚通信"), ("BJ920186", "中科仪")]:
    print("=" * 60, f"\n{nm} ({code})")
    for path, label in [("BusinessAnalysis/PageAjax", "主营构成")]:
        u = f"https://emweb.securities.eastmoney.com/PC_HSF10/{path}?code={code}"
        try:
            req = urllib.request.Request(u, headers=UA)
            with urllib.request.urlopen(req, timeout=25) as r:
                j = json.loads(r.read().decode("utf-8"))
            keys = list(j.keys())
            print(f"  返回字段: {keys}")
            for k in keys:
                v = j[k]
                if isinstance(v, list) and v:
                    print(f"  -- {k} ({len(v)}条) --")
                    for item in v[:8]:
                        s = {kk: vv for kk, vv in item.items()
                             if kk in ("REPORT_DATE", "MAINOP_TYPE", "ITEM_NAME", "MAIN_BUSINESS_INCOME",
                                       "MBI_RATIO", "MAIN_BUSINESS_RPOFIT", "GROSS_RPOFIT_RATIO", "RANK")}
                        print("    ", json.dumps(s, ensure_ascii=False))
        except Exception as e:
            print(f"  {label} 失败: {e}")
