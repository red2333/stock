import re,os
p = r"c:\Users\admin\OneDrive\Desktop\stock\1\财报分析\2026-10-31\三季报披露全景_2026-10-31.md"
t = open(p,encoding="utf-8").read()
print("行数:", t.count("\n")+1, "| 残留占位:", len(re.findall(r"<!-- AGENT", t)))
