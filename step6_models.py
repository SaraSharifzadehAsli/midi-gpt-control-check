"""Step 6: is the weak polyphony control a matter of model size or of how the control is encoded?

Same test as step 3 (polyphony only, 1 to 6 voices, min = max = the target, one try per piece),
on two more released checkpoints:
  yellow_medium : larger model, same track-level control as yellow_small
  prism_medium  : larger model, polyphony controlled bar by bar (bar_min/bar_max_polyphony)
Every piece is scored two ways: the track-level check of step 3, and the share of bars whose own
15th and 85th percentile both equal the target (the bar-level check prism is trained on).

Run:  .venv/bin/python step6_models.py --seeds 30
Output: results/step6.csv
"""
import argparse
import csv
import os

from midigpt import Bar, Score, Track
from midigpt.attributes.quantile import PolyphonyQuantile
from midigpt.inference import GenerationRequest, InferenceConfig, InferenceEngine, TrackPrompt

BARS = 8
LEVELS = [1, 2, 3, 4, 5, 6]
p = argparse.ArgumentParser()
p.add_argument("--seeds", type=int, default=30)
p.add_argument("--models", default="yellow_small,yellow_medium,prism_medium")
p.add_argument("--out", default="results/step6.csv")
args = p.parse_args()

tmin, tmax = PolyphonyQuantile("min"), PolyphonyQuantile("max")
bmin, bmax = PolyphonyQuantile("min", level="bar"), PolyphonyQuantile("max", level="bar")


def prompt(model, k):
    bars = list(range(BARS))
    if model.startswith("prism"):
        per_bar = {b: {"bar_min_polyphony": k - 1, "bar_max_polyphony": k - 1} for b in bars}
        return TrackPrompt(id=0, bars=bars, autoregressive=True, bar_attributes=per_bar)
    return TrackPrompt(id=0, bars=bars, autoregressive=True,
                       attributes={"min_polyphony": k - 1, "max_polyphony": k - 1})


os.makedirs(os.path.dirname(args.out), exist_ok=True)
with open(args.out, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["model", "target", "seed", "status", "notes", "got_min", "got_max", "bars_right"])
    for model in args.models.split(","):
        engine = InferenceEngine.from_pretrained(model)
        for k in LEVELS:
            for seed in range(args.seeds):
                score = Score(tracks=[Track(bars=[Bar() for _ in range(BARS)])])
                req = GenerationRequest(tracks=[prompt(model, k)],
                                        config=InferenceConfig(model_dim=8, mask_mode="attention", temperature=1.0,
                                                               seed=seed, max_attempts=1))
                try:
                    s = engine.session(score, req).run()
                except RuntimeError as e:
                    w.writerow([model, k, seed, "failed: " + str(e).splitlines()[0][:60], "", "", "", ""])
                    continue
                notes = sum(len(b.notes) for b in s.tracks[0].bars)
                right = sum(1 for i in range(BARS)
                            if min(bmin.compute(s, 0, i), 10) == k and min(bmax.compute(s, 0, i), 10) == k)
                w.writerow([model, k, seed, "ok", notes, tmin.compute(s, 0), tmax.compute(s, 0), right])
                f.flush()
            print("done:", model, k, flush=True)
print("saved", args.out)
