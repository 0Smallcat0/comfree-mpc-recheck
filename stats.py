import json, sys, collections, statistics as st
rows = {}
for f in sys.argv[1:]:
    for l in open(f, encoding="utf8"):
        r = json.loads(l); rows[(r["hand"], r["variant"], r["window"], r["obj"], r["seed"])] = r
G = collections.defaultdict(list)
for k, r in rows.items(): G[k[:3]].append(r)
for k in sorted(G):
    R = G[k]; by = collections.defaultdict(list)
    for r in R: by[r["obj"]].append(r["success"])
    rate = [100 * sum(v) / len(v) for v in by.values()]
    ok = [r for r in R if r["success"]]
    print(*k, f"{len(ok)}/{len(R)} = {100*len(ok)/len(R):.2f}% (sd over objects {st.pstdev(rate):.2f}) "
          f"pos {st.mean(r['pos_err'] for r in ok):.4f} quat {st.mean(r['quat_err'] for r in ok):.4f} errors {sum('error' in r for r in R)}")
    print("    failures:", {o: v.count(False) for o, v in sorted(by.items()) if False in v})
    b = [(r, rows.get((k[0], "base", 60, r["obj"], r["seed"]))) for r in R]
    if k[1] != "base" and all(y for _, y in b):
        print("    fixed", sum(x["success"] and not y["success"] for x, y in b), "broken", sum(y["success"] and not x["success"] for x, y in b))
