# -*- coding: utf-8 -*-
"""中远海控 601919 全量数据采集"""
import json, os, sys, time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                ".trae", "skills", "a-stock-move-diagnosis", "scripts"))
import fetch_move_context as F

CODE = "601919"
PEERS = ["601872", "600026", "601866", "600798", "603209"]

out = {}
q = F.quotes([F.secid(CODE)])
out["quote"] = q[0] if q else {}
print("quote ok", out["quote"].get("f2"))

out["klines"] = F.kline(F.secid(CODE), 250)
print("kline", len(out["klines"]))

m, mseq = F.pull_main(CODE, size=24)
out["main"] = m
out["mseq"] = mseq
print("main", len(m))

for name, rep in (("bs", "RPT_F10_FINANCE_GBALANCE"),
                  ("inc", "RPT_F10_FINANCE_GINCOME"),
                  ("cf", "RPT_F10_FINANCE_GCASHFLOW")):
    rows, seq = F.pull_table(rep, CODE, size=20)
    out[name] = rows
    out[name + "seq"] = seq
    print(name, len(rows))

try:
    out["survey"] = F.survey(CODE)
except Exception as e:
    print("survey fail", e); out["survey"] = {}
try:
    out["biz"] = F.main_business(CODE)
except Exception as e:
    print("biz fail", e); out["biz"] = []
try:
    out["div"] = F.dividends(CODE)
except Exception as e:
    print("div fail", e); out["div"] = []

peer_q = []
for p in PEERS:
    r = F.quotes([F.secid(p)])
    if r:
        peer_q.append(r[0])
    time.sleep(0.2)
out["_peers"] = peer_q
print("peers", len(peer_q))

json.dump(out, open("_hc.json", "w", encoding="utf-8"), ensure_ascii=False)
print("saved", os.path.getsize("_hc.json"))
