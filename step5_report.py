"""Step 5: turn results/step3.csv, step4.csv and step6.csv into numbers and one chart.

Run:  .venv/bin/python step5_report.py
Output: results/summary.md and results/chart.png
"""
import csv
from collections import defaultdict

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

DUR = {"16th": 1, "8th": 2, "quarter": 3, "half": 4}
BLUE, INK, INK2, GRID, AXIS = "#257de0", "#191919", "#666666", "#e7e7e7", "#c2c2c2"


def load(path):
    return list(csv.DictReader(open(path)))


def met(r):
    if r["control"] == "polyphony":
        k = int(r["target"])
        return min(int(r["got_min_poly"]), 10) == k and min(int(r["got_max_poly"]), 10) == k
    k = DUR[r["target"]]
    return int(r["got_min_dur"]) == k and int(r["got_max_dur"]) == k


s3 = [r for r in load("results/step3.csv") if r["status"] == "ok"]
s4 = load("results/step4.csv")

by_level = defaultdict(list)
for r in s3:
    by_level[(r["control"], r["target"])].append(met(r))

by_method = defaultdict(list)
cost = defaultdict(list)
for r in s4:
    by_method[r["method"]].append(r["passed"] == "True")
    cost[r["method"]].append(float(r["cost"]))

pct = lambda xs: 100 * sum(xs) / len(xs)
lines = ["# Results", "", "## Step 3: requested level met (both 15th and 85th percentile equal the request)", "",
         "| control | requested | met | pieces |", "|---|---|---|---|"]
for (c, t), xs in by_level.items():
    lines.append(f"| {c} | {t} | {sum(xs)} ({pct(xs):.0f}%) | {len(xs)} |")
dur_all = [x for (c, _), xs in by_level.items() if c == "duration" for x in xs]
lo = [x for (c, t), xs in by_level.items() if c == "polyphony" and int(t) <= 4 for x in xs]
hi = [x for (c, t), xs in by_level.items() if c == "polyphony" and int(t) >= 5 for x in xs]
lines += ["", f"- Duration, all levels: {sum(dur_all)}/{len(dur_all)} ({pct(dur_all):.0f}%)",
          f"- Polyphony 1-4 voices: {sum(lo)}/{len(lo)} ({pct(lo):.0f}%)",
          f"- Polyphony 5-6 voices: {sum(hi)}/{len(hi)} ({pct(hi):.0f}%)", "",
          "## Step 4: fixes at 5 and 6 voices", "",
          "| method | met | mean cost (generations of 8 bars) |", "|---|---|---|"]
names = {"base": "one try", "retry": "retry, up to 5 tries", "cap": "hard cap on notes starting together",
         "infill": "regenerate only the wrong bars, up to 3 rounds"}
for m in ["base", "retry", "cap", "infill"]:
    xs = by_method[m]
    lines.append(f"| {names[m]} | {sum(xs)}/{len(xs)} ({pct(xs):.0f}%) | {sum(cost[m]) / len(cost[m]):.2f} |")
# direction of the misses at 5-6 voices (one try, step 4 base)
base = [r for r in s4 if r["method"] == "base" and r["passed"] != "True"]
under = sum(1 for r in base if int(r["got_min"]) < int(r["target"]) and int(r["got_max"]) <= int(r["target"]))
over = sum(1 for r in base if int(r["got_max"]) > int(r["target"]) and int(r["got_min"]) >= int(r["target"]))
both = len(base) - under - over
lines += ["", f"Misses at 5-6 voices with one try: {len(base)}; only too few voices {under}, only too many {over}, both {both}."]

# step 6: three released models, same request (min = max = k), 30 pieces per level
s6 = [r for r in load("results/step6.csv") if r["status"] == "ok"]
m6 = defaultdict(list)
bars6 = defaultdict(list)
for r in s6:
    k = int(r["target"])
    band = "1-4" if k <= 4 else "5-6"
    m6[(r["model"], band)].append(int(r["got_min"]) == k and int(r["got_max"]) == k)
    bars6[(r["model"], band)].append(int(r["bars_right"]))
MODELS = [("yellow_small", "track-level controls"), ("yellow_medium", "track-level controls"),
          ("prism_medium", "bar-level controls")]
lines += ["", "## Step 6: three released models", "",
          "| model | controls | met at 1-4 voices | met at 5-6 voices | bars right at 5-6 (of 8, mean) |",
          "|---|---|---|---|---|"]
for m, kind in MODELS:
    a, b = m6[(m, "1-4")], m6[(m, "5-6")]
    lines.append(f"| {m} | {kind} | {sum(a)}/{len(a)} ({pct(a):.0f}%) | {sum(b)}/{len(b)} ({pct(b):.0f}%) | "
                 f"{sum(bars6[(m, '5-6')]) / len(bars6[(m, '5-6')]):.1f} |")
open("results/summary.md", "w").write("\n".join(lines) + "\n")
print("\n".join(lines))

# chart: three small panels, one series each, same 0-100% scale
panels = [
    ("Note duration", [(t, pct(by_level[("duration", t)])) for t in DUR]),
    ("Polyphony (voices)", [(str(k), pct(by_level[("polyphony", str(k))])) for k in range(1, 7)]),
    ("Fixes at 5-6 voices", [("one try", pct(by_method["base"])), ("retry", pct(by_method["retry"])),
                              ("cap", pct(by_method["cap"])), ("bar infill", pct(by_method["infill"]))]),
    ("Models at 5-6 voices", [("small", pct(m6[("yellow_small", "5-6")])), ("medium", pct(m6[("yellow_medium", "5-6")])),
                              ("medium,\nbar-level", pct(m6[("prism_medium", "5-6")]))]),
]
plt.rcParams.update({"font.size": 10, "font.family": "sans-serif"})
fig, axes = plt.subplots(1, 4, figsize=(14, 3.8), sharey=True, gridspec_kw={"width_ratios": [4, 6, 4, 3]})
for ax, (title, data) in zip(axes, panels):
    labels, vals = zip(*data)
    bars = ax.bar(labels, vals, color=BLUE, width=0.6)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 2, f"{v:.0f}%", ha="center", va="bottom", color=INK, fontsize=9)
    ax.set_title(title, color=INK, fontsize=11, loc="left")
    ax.set_ylim(0, 110)
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.yaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(AXIS)
    ax.tick_params(colors=INK2, length=0)
axes[0].set_ylabel("pieces with the requested level (%)", color=INK2)
fig.text(0.01, 0.01, "8-bar piano pieces. Panels 1-3: MIDI-GPT yellow_small, 30 pieces per column (60 in panel 3). Panel 4: three released models, 60 pieces per column.",
         color=INK2, fontsize=8)
fig.tight_layout(rect=(0, 0.04, 1, 1))
fig.savefig("results/chart.png", dpi=160, facecolor="#ffffff")
print("saved results/summary.md and results/chart.png")
