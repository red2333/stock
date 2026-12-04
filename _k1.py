# -*- coding: utf-8 -*-
import json
D = json.load(open("_ana11.json", encoding="utf-8"))
s = D["601872"]
print("ROOT KEYS:", list(s.keys()))
print("MSEQ:", s["mseq"])
print("BSSEQ:", s["bsseq"])
print("INСSEQ:", s["incseq"])
print("CFSEQ:", s["cfseq"])
print("\nINC keys 2026-09-30:")
for k, v in (s["inc"].get("2026-09-30") or {}).items():
    print("  ", k, "=", v)
