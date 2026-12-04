# -*- coding: utf-8 -*-
import sys
sys.path.insert(0, r".trae/skills/a-stock-move-diagnosis/scripts")
import fetch_move_context as fm
q = fm.quotes([fm.secid(c) for c in ("603268","301358","000737","603726","601872","688525")])
for x in q:
    print(x.get("f12"), x.get("f14"), "价", x.get("f2"), "f8换手", x.get("f8"), "f6成交额", x.get("f6"), "f20市值", x.get("f20"), "f21流通市值", x.get("f21"))
