# -*- coding: utf-8 -*-
import sys, json
sys.path.insert(0, r".trae/skills/a-stock-move-diagnosis/scripts")
import fetch_move_context as fm

CODES = [
    ("688525", "佰维存储"), ("603726", "朗迪集团"), ("603268", "松发股份"),
    ("300765", "石药创新"), ("920186", "中科仪"), ("300394", "天孚通信"),
    ("000672", "上峰材料"), ("601872", "招商轮船"), ("688072", "拓荆科技"),
    ("301358", "湖南裕能"), ("000737", "北方铜业"),
]

out = {}
for code, name in CODES:
    try:
        sec = fm.secid(code)
        q = fm.quotes([sec])
        ks = fm.kline(sec, 250)
        m, mseq = fm.pull_main(code, 30)
        bs, bsseq = fm.pull_table("RPT_F10_FINANCE_GBALANCE", code, 6)
        inc, incseq = fm.pull_table("RPT_F10_FINANCE_GINCOME", code, 6)
        cf, cfseq = fm.pull_table("RPT_F10_FINANCE_GCASHFLOW", code, 6)
        out[code] = {
            "name": name,
            "quote": q[0] if q else {},
            "klines": ks,
            "main": {d: m[d] for d in mseq[:12]},
            "mseq": mseq[:12],
            "bs": {d: bs[d] for d in bsseq},
            "bsseq": bsseq,
            "inc": {d: inc[d] for d in incseq},
            "incseq": incseq,
            "cf": {d: cf[d] for d in cfseq},
            "cfseq": cfseq,
            "survey": fm.survey(code),
            "biz": fm.main_business(code),
            "div": fm.dividends(code),
        }
        print("OK", code, name, "| k线", len(ks), "| main期", len(mseq), "| bs期", len(bsseq))
    except Exception as e:
        print("ERR", code, name, repr(e)[:160])

with open("_ana11.json", "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False)
print("saved bytes:", len(json.dumps(out)))
