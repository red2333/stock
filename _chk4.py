import json
D = json.load(open("_ana3.json", encoding="utf-8"))
M = D["605117"]["main"]
print(sorted(M.keys()))
