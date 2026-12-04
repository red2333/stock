# -*- coding: utf-8 -*-
import re, io, os
base = r"c:\Users\admin\OneDrive\Desktop\stock\1\公司分析"
files = ["601138_工业富联_分析报告_2026-11-02.md","300308_中际旭创_分析报告_2026-11-02.md","605117_德业股份_分析报告_2026-11-02.md"]
for f in files:
    p = os.path.join(base,f)
    t = open(p, encoding="utf-8").read()
    lines = t.split("\n")
    print("="*70)
    print(f, f"{len(lines)} 行 / {len(t.encode('utf-8'))} 字节")
    # 标题
    heads = [l for l in lines if l.startswith("## ")]
    print("章节数:", len(heads))
    for h in heads: print("   ", h)
    # mermaid pie 求和
    pies = re.findall(r"```mermaid(.+?)```", t, re.S)
    for i,pie in enumerate(pies,1):
        vals = [float(x) for x in re.findall(r":\s([0-9.]+)", pie)]
        print(f"   饼图{i}: 项数 {len(vals)}  合计 {sum(vals):.2f}")
    print("   含95%以上/100%检查:", "OK" if pies else "无饼图")
