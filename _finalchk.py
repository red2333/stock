import os, re
root = r"c:\Users\admin\OneDrive\Desktop\stock\1\财报分析"
for d in sorted(os.listdir(root)):
    pd = os.path.join(root, d)
    if not os.path.isdir(pd): continue
    print("="*66)
    print(d)
    for f in sorted(os.listdir(pd)):
        p = os.path.join(pd, f)
        if f.endswith(".md"):
            t = open(p, encoding="utf-8").read()
            ph = len(re.findall(r"<!-- AGENT", t))
            secs = len(re.findall(r"^## ", t, re.M))
            flag = "OK" if ph == 0 else f"[!] 占位{ph}"
            print(f"  {f:<42} 行{t.count(chr(10))+1:>4}  章节{secs:>2}  {os.path.getsize(p)/1024:>6.1f}KB  {flag}")
        else:
            print(f"  {f:<42} {os.path.getsize(p)/1024:>6.1f}KB")
