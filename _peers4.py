# -*- coding: utf-8 -*-
import sys, json
sys.path.insert(0, r".trae/skills/a-stock-move-diagnosis/scripts")
import fetch_move_context as fm

PEERS = {
 "上峰材料": ["600585","600801","000401","600425","000546"],
 "招商轮船": ["600026","601919","601975","601866","01138"],
 "朗迪集团": ["002050","002011","603519","600619"],
}
out = {}
for grp, codes in PEERS.items():
    qi = [fm.secid(c) for c in codes]
    q = fm.quotes(qi)
    out[grp] = q
    print("===", grp)
    for x in q:
        print(f"  {x.get('f12')} {x.get('f14')} 价{x.get('f2')} 涨{x.get('f3')}% 市值{float(x.get('f20') or 0)/1e8:.1f}亿 PE{x.get('f9')} PB{x.get('f23')}")
json.dump(out, open("_peers4.json","w",encoding="utf-8"), ensure_ascii=False)
