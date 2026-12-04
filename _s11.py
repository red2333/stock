import urllib.request, urllib.parse, json, os

names = ["佰维存储","朗迪集团","松发股份","石药创新","中科仪","天孚通信","上峰材料","招商轮船","拓荆科技","湖南裕能","北方铜业"]
tok = "D43BF722C8E33BDC906FB84D85E326E8"
for n in names:
    url = ("https://searchapi.eastmoney.com/api/suggest/get?input=" + urllib.parse.quote(n)
           + "&type=14&token=" + tok + "&count=8")
    req = urllib.request.Request(url, headers={"User-Agent":"Mozilla/5.0","Referer":"https://www.eastmoney.com/"})
    try:
        r = json.loads(urllib.request.urlopen(req, timeout=20).read().decode("utf-8","ignore"))
        items = (r.get("QuotationCodeTable") or {}).get("Data") or []
        hits = [d for d in items if d.get("SecurityType") in ("A股","沪A","深A","京A") or str(d.get("SecurityTypeName","")).find("A股")>=0]
        print(f"【{n}】")
        for d in items[:6]:
            print(f"   {d.get('Code')} {d.get('Name')} | {d.get('SecurityTypeName')} | {d.get('MktNum')} | {d.get('MarketType')}")
    except Exception as e:
        print(f"【{n}】 ERR {e}")

print("\n=== 已有公司分析报告 ===")
d = r"c:\Users\admin\OneDrive\Desktop\stock\1\公司分析"
for f in sorted(os.listdir(d)):
    print("  ", f, f"{os.path.getsize(os.path.join(d,f))/1024:.0f}KB")
