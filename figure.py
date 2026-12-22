import json, math
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
L = lambda f: [json.loads(l) for l in open(f"results/{f}.jsonl")]
def rows(f, v): return [r for r in L(f) if r["variant"] == v and r["hand"] == "allegro"]
def ci(s, n, z=1.96):
    p = s / n; c = (p + z*z/2/n) / (1 + z*z/n); h = z * math.sqrt(p*(1-p)/n + z*z/4/n/n) / (1 + z*z/n)
    return 100*p, 100*(p-c+h), 100*(c+h-p)
plt.rcParams.update({"font.family": "Arial", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
fig, (a, b) = plt.subplots(1, 2, figsize=(7.1, 2.75), width_ratios=[1.35, 1])
G, B = "#8a8f98", "#1f5fa8"
sets = [("Authors' seeds 0-19\n(340 trials)", "paper"), ("New seeds 2000-2029\n(510 trials)", "fresh")]
for i, (_, f) in enumerate(sets):
    for d, v, c in ((-.2, "base", G), (.2, "veto", B)):
        R = rows(f, v); p, lo, hi = ci(sum(r["success"] for r in R), len(R))
        a.bar(i + d, p, .36, color=c, label={"base": "Released code", "veto": "With look-ahead check"}[v] if not i else None)
        a.errorbar(i + d, p, [[lo], [hi]], color="#333", lw=1, capsize=3)
        a.text(i + d, 81, f"{p:.1f}%", ha="center", color="white", fontweight="bold")
a.axhline(97.64, color="#b03a2e", lw=1, ls="--"); a.text(1.48, 98.1, "paper: 97.64%", ha="right", color="#b03a2e")
a.set_ylim(80, 104); a.set_yticks([80, 85, 90, 95, 100]); a.set_xticks([0, 1], [s for s, _ in sets]); a.set_ylabel("Success rate (%)")
a.legend(frameon=False, loc="upper left", ncols=2, fontsize=8, bbox_to_anchor=(-.02, 1.09), columnspacing=1.2)
for i, v in enumerate(("base", "veto")):
    F = [r for r in rows("fresh", v) if not r["success"]]
    d = sum(r["pos_err"] > .1 for r in F); s = len(F) - d
    b.barh(1-i, d, .5, color="#b03a2e", label="Object fell off the palm" if not i else None)
    b.barh(1-i, s, .5, left=d, color="#d9a29b", label="Object still on the palm" if not i else None)
    b.text(d/2, 1-i, d, ha="center", va="center", color="white", fontweight="bold"); b.text(d+s/2, 1-i, s, ha="center", va="center")
b.set_yticks([1, 0], ["Released\ncode", "With\nlook-ahead"]); b.set_xlabel("Failed trials, new seeds"); b.set_ylim(-.5, 1.95); b.set_xlim(0, 64)
b.legend(frameon=False, loc="upper left", fontsize=8, bbox_to_anchor=(-.02, 1.09))
fig.tight_layout(); fig.savefig("figure.png", dpi=300)
