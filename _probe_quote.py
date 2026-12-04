import urllib.request, json
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
V = [
 ("ulist.np", "https://push2.eastmoney.com/api/qt/ulist.np/get?fltt=2&invt=2&fields=f2,f3,f9,f12,f14,f20,f21,f23,f84,f85,f92&secids=0.920186,1.000001,0.399006"),
 ("ulist.np+ut", "https://push2.eastmoney.com/api/qt/ulist.np/get?ut=fa5fd1943c7b386f172d6893dbfba10b&fltt=2&invt=2&fields=f2,f3,f9,f12,f14,f20,f21,f23,f84,f85,f92&secids=0.920186,1.000001"),
 ("stock/get", "https://push2.eastmoney.com/api/qt/stock/get?secid=0.920186&fields=f43,f57,f58,f60,f84,f85,f116,f117,f162,f167,f168,f169,f170,f171,f47,f48,f50,f92"),
 ("stock/get+fltt", "https://push2.eastmoney.com/api/qt/stock/get?fltt=2&invt=2&secid=0.920186&fields=f43,f57,f58,f60,f84,f85,f116,f117,f162,f167,f168,f169,f170,f171,f47,f48,f50,f92"),
 ("push2delay", "https://push2delay.eastmoney.com/api/qt/stock/get?fltt=2&invt=2&secid=0.920186&fields=f43,f57,f58,f60,f84,f85,f116,f117,f162,f167,f168,f169,f170"),
 ("82push", "https://82.push2.eastmoney.com/api/qt/stock/get?fltt=2&invt=2&secid=0.920186&fields=f43,f57,f58,f60,f84,f85,f116,f117,f162,f167,f168,f169,f170"),
]
for name, u in V:
    try:
        req = urllib.request.Request(u, headers={"User-Agent": UA, "Referer": "https://quote.eastmoney.com/"})
        with urllib.request.urlopen(req, timeout=20) as r:
            t = r.read().decode("utf-8", "ignore")
        print("==", name, "OK len", len(t))
        print(t[:400])
    except Exception as e:
        print("==", name, "FAIL", type(e).__name__, e)
