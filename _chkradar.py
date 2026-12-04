import os,re
root = r"c:\Users\admin\OneDrive\Desktop\stock\1\财报分析"
for d in ["2026-10-31","2026-11-02"]:
    print("="*60)
    for f in sorted(os.listdir(os.path.join(root,d))):
        p = os.path.join(root,d,f)
        sz = os.path.getsize(p)/1024
        print(f"  {f}  ({sz:,.1f} KB)")
p = os.path.join(root,"2026-10-31","三季报披露全景_2026-10-31.md")
t = open(p,encoding="utf-8").read()
print("\n10-31 报告 行数:", t.count("\n")+1)
print("残留 AGENT 占位段:", len(re.findall(r"<!-- AGENT", t)))
print("章节:", re.findall(r"^## (.+)$", t, re.M))
p2 = os.path.join(root,"2026-11-02","三季报披露全景_2026-11-02.md")
t2 = open(p2,encoding="utf-8").read()
print("\n11-02 报告 行数:", t2.count("\n")+1)
print("残留 AGENT 占位段:", len(re.findall(r"<!-- AGENT", t2)))
