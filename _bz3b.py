# -*- coding: utf-8 -*-
import json
D=json.load(open("_ana3.json",encoding="utf-8"))
for c in ("605117","601138"):
    print("="*60); print(c,D[c]["name"])
    for it in D[c]["biz"]:
        print("  %s t%s %-14s 收入 %9.2f亿 占比 %6.2f%% 毛利 %6.2f%%"%(it["REPORT_DATE"][:10],it["MAINOP_TYPE"],it["ITEM_NAME"],it["MAIN_BUSINESS_INCOME"]/1e8,(it["MBI_RATIO"] or 0)*100,(it["GROSS_RPOFIT_RATIO"] or 0)*100))
