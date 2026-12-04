import re, os
d = r"c:\Users\admin\OneDrive\Desktop\stock\1\公司分析"
files = ["601138_工业富联_分析报告_2026-11-02.md","300308_中际旭创_分析报告_2026-11-02.md","605117_德业股份_分析报告_2026-11-02.md"]
for f in files:
    p = os.path.join(d,f)
    t = open(p, encoding="utf-8").read()
    print("="*70)
    print(f)
    print("  行数:", t.count("\n")+1, " 字节:", os.path.getsize(p))
    print("  二级标题:", re.findall(r"^## (.+)$", t, re.M).__len__())
    for i,pie in enumerate(re.findall(r"```mermaid(.+?)```", t, re.S),1):
        vals=[float(x) for x in re.findall(r":\s([0-9.]+)", pie)]
        print(f"    饼图{i}: 项数 {len(vals)} 合计 {sum(vals):.2f}")
    for kw in ["健康度","目标","评级","PEG"]:
        pass
