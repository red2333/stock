# -*- coding: utf-8 -*-
import sys, time
sys.path.insert(0, r".trae/skills/a-stock-move-diagnosis/scripts")
import fetch_move_context as fm

PEERS = ["601919", "601872", "600026", "601866", "600798", "603209"]
for c in PEERS:
    try:
        m, seq = fm.pull_main(c, size=3)
    except Exception as e:
        print(c, "fail", e)
        continue
    if not seq:
        print(c, "empty")
        continue
    r = m[seq[0]]
    print("%s %s %s | rev %s | np %s | roe %s | gm %s | nm %s | 资产负债率 %s | 流动比 %s | 速动 %s | 有息负债率 %s"
          % (c, fm.v(r, "SECURITY_NAME_ABBR"), seq[0],
             fm.yi(fm.mval(r, "rev")), fm.yi(fm.mval(r, "np")),
             fm.fmt(fm.mval(r, "roe")), fm.fmt(fm.mval(r, "gm")), fm.fmt(fm.mval(r, "nm")),
             fm.fmt(fm.num(fm.v(r, "ZCFZL"))), fm.fmt(fm.num(fm.v(r, "LD"))),
             fm.fmt(fm.num(fm.v(r, "SD"))), fm.fmt(fm.num(fm.v(r, "INTEREST_DEBT_RATIO")))))
    time.sleep(0.3)
