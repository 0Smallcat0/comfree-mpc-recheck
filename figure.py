import json, math
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
R = [json.loads(l) for f in ("fresh", "sensing") for l in open(f"results/{f}.jsonl", encoding="utf8")]
def ci(s, n, z=1.96):
    p = s / n; c = (p + z*z/2/n) / (1 + z*z/n); h = z * math.sqrt(p*(1-p)/n + z*z/4/n/n) / (1 + z*z/n)
    return 100*p, 100*(p-c+h), 100*(c+h-p)
plt.rcParams.update({"font.family": "Arial", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
fig, (a, b) = plt.subplots(1, 2, figsize=(7.1, 2.9))
G, B = "#8a8f98", "#1f5fa8"
levels = [("exact", "Exact\nstate"), ("delay", "Delay\n80 ms"), ("half", "Half error,\n40 ms"), ("error", "Full error,\nno delay"), ("both", "Full error,\n80 ms")]
for i, (s, _) in enumerate(levels):
    for d, v, c, name in ((-.2, "base", G, "Released code"), (.2, "veto", B, "With look-ahead check")):
        T = [r for r in R if r.get("sense", "exact") == s and r["variant"] == v]
        assert len(T) == 510
        p, lo, hi = ci(sum(r["success"] for r in T), len(T))
        a.bar(i + d, p, .38, color=c, label=name if not i else None)
        a.errorbar(i + d, p, [[lo], [hi]], color="#333", lw=1, capsize=2)
        a.text(i + d, 3, f"{p:.0f}", ha="center", color="white", fontweight="bold", fontsize=8)
        n = sum(not r["success"] and r["pos_err"] > .1 for r in T)
        b.bar(i + d, n, .38, color=c)
        b.text(i + d, n + 3, n, ha="center", fontsize=8)
a.set_ylim(0, 100); a.set_ylabel("Success rate (%)"); b.set_ylim(0, 200); b.set_ylabel("Object dropped (of 510 trials)")
for x in (a, b): x.set_xticks(range(5), [n for _, n in levels], fontsize=7.3)
fig.legend(frameon=False, loc="upper center", ncols=2, fontsize=8.5)
fig.tight_layout(rect=(0, 0, 1, .94)); fig.savefig("figure.png", dpi=300)
