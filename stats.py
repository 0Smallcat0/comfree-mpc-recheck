import json, math, sys, collections, statistics as st
def mcnemar(a, b):  # exact, two-sided
    n = a + b
    return min(1, 2 * sum(math.comb(n, i) for i in range(min(a, b) + 1)) / 2 ** n)
dropped = lambda r: not r["success"] and r.get("pos_err", 0) > .1
rows = {}
for f in sys.argv[1:]:
    for l in open(f, encoding="utf8"):
        r = json.loads(l); rows[(r["hand"], r.get("sense", "exact"), r["variant"], r["window"], r["obj"], r["seed"])] = r
G = collections.defaultdict(list)
for k, r in rows.items(): G[k[:4]].append(r)
for k in sorted(G):
    R = G[k]; by = collections.defaultdict(list)
    for r in R: by[r["obj"]].append(r["success"])
    rate = [100 * sum(v) / len(v) for v in by.values()]
    ok = [r for r in R if r["success"]]
    print(*k, f"{len(ok)}/{len(R)} = {100*len(ok)/len(R):.2f}% (sd over objects {st.pstdev(rate):.2f}) "
          f"pos {st.mean(r['pos_err'] for r in ok):.4f} quat {st.mean(r['quat_err'] for r in ok):.4f} drops {sum(map(dropped, R))} errors {sum('error' in r for r in R)}")
    print("    failures:", {o: v.count(False) for o, v in sorted(by.items()) if False in v})
    b = [(r, rows.get((*k[:2], "base", 60, r["obj"], r["seed"]))) for r in R]
    if k[2] != "base" and all(y for _, y in b):
        fixed, broken = (sum(x["success"] == w and y["success"] != w for x, y in b) for w in (True, False))
        saved, new = (sum(dropped(x) != w and dropped(y) == w for x, y in b) for w in (True, False))
        print(f"    success: fixed {fixed} broken {broken} p {mcnemar(fixed, broken):.2g}; "
              f"drops: prevented {saved} new {new} p {mcnemar(saved, new):.2g}")
