# -*- coding: utf-8 -*-
import urllib.request, json

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0 Safari/537.36",
      "Referer": "https://quote.eastmoney.com/"}
groups = {
 "宝钢可比": [("1.600019","宝钢股份"),("0.000898","鞍钢股份"),("0.000932","华菱钢铁"),("0.000959","首钢股份"),("1.600808","马钢股份"),("0.000708","中信特钢")],
 "稀土可比": [("1.600111","北方稀土"),("0.000831","中国稀土"),("1.600392","盛和资源"),("1.600259","中稀有色"),("0.300748","金力永磁"),("1.600366","宁波韵升")],
 "云路可比": [("1.688190","云路股份"),("0.000969","安泰科技"),("0.300811","铂科新材"),("0.002056","横店东磁"),("1.600330","天通股份"),("0.002057","中钢天源")],
}
for g, lst in groups.items():
    secids = ",".join(x[0] for x in lst)
    url = f"https://push2.eastmoney.com/api/qt/ulist.np/get?fltt=2&invt=2&secids={secids}&fields=f43,f57,f58,f116,f164,f167,f162"
    r = json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30).read().decode("utf-8","ignore"))
    print("\n" + g)
    for x in (r.get("data") or {}).get("diff") or []:
        mv = x.get('f116'); mv = mv if isinstance(mv, (int, float)) else 0
        print(f"  {x.get('f57')} {x.get('f58')}: 价 {x.get('f43')} 市值 {mv/1e8:.0f}亿 PE_TTM {x.get('f164')} PB {x.get('f167')} PE动 {x.get('f162')}")
