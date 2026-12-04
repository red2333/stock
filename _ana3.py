# -*- coding: utf-8 -*-
import sys, json
sys.path.insert(0, r".trae/skills/a-stock-move-diagnosis/scripts")
import fetch_move_context as fm

CODES = {"601138": "工业富联", "300308": "中际旭创", "605117": "德业股份"}
PEERS = {
    "601138": ["002463", "002475", "000977", "603019", "300308"],
    "300308": ["300502", "300394", "002281", "300570", "301205"],
    "605117": ["300274", "300763", "688390", "688032", "688690"],
}

out = {}
for code, name in CODES.items():
    sec = fm.secid(code)
    q = fm.quotes([sec])
    ks = fm.kline(sec, 250)
    m, mseq = fm.pull_main(code, 40)
    bs, bsseq = fm.pull_table("RPT_F10_FINANCE_GBALANCE", code, 6)
    inc, incseq = fm.pull_table("RPT_F10_FINANCE_GINCOME", code, 6)
    cf, cfseq = fm.pull_table("RPT_F10_FINANCE_GCASHFLOW", code, 6)
    out[code] = {
        "name": name,
        "quote": q[0] if q else {},
        "klines": ks,
        "main": {d: m[d] for d in mseq[:14]},
        "mseq": mseq[:14],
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

peers_all = []
for code, plist in PEERS.items():
    peers_all.append(fm.secid(code))
    peers_all += [fm.secid(p) for p in plist]
pq = fm.quotes(peers_all)
out["_peers"] = pq

with open("_ana3.json", "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False)
print("saved", len(json.dumps(out)))
