# -*- coding: utf-8 -*-
import sys, json
sys.path.insert(0, r".trae/skills/a-stock-move-diagnosis/scripts")
import fetch_move_context as fm

PEERS = {
 "松发股份": ["600150","601989","600685","601890","600482"],
 "湖南裕能": ["300769","688275","603906","300432","300073"],
 "北方铜业": ["600362","000630","000878","601899"],
}
out = {}
for grp, codes in PEERS.items():
    qi = [fm.secid(c) for c in codes]
    q = fm.quotes(qi)
    out[grp] = q
    print("===", grp)
    for x in q:
        print(f"  {x.get('f12')} {x.get('f14')} 价{x.get('f2')} 涨{x.get('f3')}% 市值{float(x.get('f20') or 0)/1e8:.1f}亿 PE{x.get('f9')} PB{x.get('f23')}")
json.dump(out, open("_peers5.json","w",encoding="utf-8"), ensure_ascii=False)
