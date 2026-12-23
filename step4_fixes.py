"""Step 4: three ways to fix the polyphony control where step 3 found it weak (5 and 6 voices).

For each target and seed, four methods (a piece "passes" when the model's own track-level
min_polyphony and max_polyphony both equal the target, as in step 3):
  base   : one try, as in step 3.
  retry  : try again with a new seed until it passes, up to 5 tries.
  cap    : one try with polyphony_hard_limit = target (a hard cap on notes starting together).
  infill : one try, then find the bars whose own polyphony is wrong and regenerate only
           those bars (bar infilling), up to 3 rounds, one attempt per round.
Cost is counted in 8-bar generations: retry adds 1 per try, infill adds (bars regenerated) / 8.
We also record notes and distinct pitches, to see whether a fix makes the music poorer.

Run:  .venv/bin/python step4_fixes.py --seeds 30
Output: results/step4.csv
"""
import argparse
import csv
import os

from midigpt import Bar, Score, Track
from midigpt.attributes.quantile import PolyphonyQuantile
from midigpt.inference import GenerationRequest, InferenceConfig, InferenceEngine, TrackPrompt

BARS = 8
TARGETS = [5, 6]
MAX_TRIES = 5
MAX_ROUNDS = 3

p = argparse.ArgumentParser()
p.add_argument("--seeds", type=int, default=30)
p.add_argument("--out", default="results/step4.csv")
args = p.parse_args()

engine = InferenceEngine.from_pretrained("yellow_small")
tmin, tmax = PolyphonyQuantile("min"), PolyphonyQuantile("max")
bmin, bmax = PolyphonyQuantile("min", level="bar"), PolyphonyQuantile("max", level="bar")


def attrs(k):
    return {"min_polyphony": k - 1, "max_polyphony": k - 1}


def run(score, bars, k, seed, autoregressive, cap=0):
    req = GenerationRequest(
        tracks=[TrackPrompt(id=0, bars=bars, autoregressive=autoregressive, attributes=attrs(k))],
        config=InferenceConfig(model_dim=8, mask_mode="attention", temperature=1.0, seed=seed,
                               max_attempts=1, polyphony_hard_limit=cap),
    )
    return engine.session(score, req).run()


def empty():
    return Score(tracks=[Track(bars=[Bar() for _ in range(BARS)])])


def passes(s, k):
    return min(tmin.compute(s, 0), 10) == k and min(tmax.compute(s, 0), 10) == k


def wrong_bars(s, k):
    out = []
    for i, bar in enumerate(s.tracks[0].bars):
        if not bar.notes:
            out.append(i)
        elif min(bmin.compute(s, 0, i), 10) != k or min(bmax.compute(s, 0, i), 10) != k:
            out.append(i)
    return out


def describe(s):
    notes = [n for b in s.tracks[0].bars for n in b.notes]
    return {"notes": len(notes), "pitches": len({n.pitch for n in notes}),
            "got_min": tmin.compute(s, 0), "got_max": tmax.compute(s, 0)}


rows = []
for k in TARGETS:
    for seed in range(args.seeds):
        base = run(empty(), list(range(BARS)), k, seed, True)
        rows.append({"method": "base", "target": k, "seed": seed, "passed": passes(base, k),
                     "cost": 1, **describe(base)})

        s, tries = base, 1
        while not passes(s, k) and tries < MAX_TRIES:
            s = run(empty(), list(range(BARS)), k, 1000 + seed * 10 + tries, True)
            tries += 1
        rows.append({"method": "retry", "target": k, "seed": seed, "passed": passes(s, k),
                     "cost": tries, **describe(s)})

        s = run(empty(), list(range(BARS)), k, seed, True, cap=k)
        rows.append({"method": "cap", "target": k, "seed": seed, "passed": passes(s, k),
                     "cost": 1, **describe(s)})

        s, rounds, regenerated = base, 0, 0
        while not passes(s, k) and rounds < MAX_ROUNDS:
            bad = wrong_bars(s, k)
            if not bad:
                break
            try:
                s = run(s, bad, k, 2000 + seed * 10 + rounds, False)
            except RuntimeError:
                pass  # the attempt was rejected (for example, no change); it still counts as work
            rounds += 1
            regenerated += len(bad)
        rows.append({"method": "infill", "target": k, "seed": seed, "passed": passes(s, k),
                     "cost": 1 + regenerated / BARS, **describe(s)})
    print("done: target", k)

os.makedirs(os.path.dirname(args.out), exist_ok=True)
with open(args.out, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)
print("saved", args.out)
