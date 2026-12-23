"""Step 3: does MIDI-GPT give the polyphony we ask for?

For each requested level, generate several 8-bar piano pieces with a different seed each,
then measure the result with the model's own attribute definitions (midigpt.attributes):
  - min_polyphony = 15th percentile of how many notes sound at once (non-silent moments)
  - max_polyphony = 85th percentile of the same
The same is done for note duration (min/max_note_duration), which the MIDI-GPT page
reports as the control that works well, as a comparison.

Each request sets min = max = the target level, so the request reads "k voices
throughout" (or "quarter notes throughout"). One attempt per piece (max_attempts=1),
so we see the model's raw behaviour, not the retry loop.

Run:  .venv/bin/python step3_measure.py --seeds 20
Output: results/step3.csv (one row per piece)
"""
import argparse
import csv
import os
import time

from midigpt import Bar, Score, Track
from midigpt.attributes.quantile import NoteDurationQuantile, PolyphonyQuantile
from midigpt.inference import GenerationRequest, InferenceConfig, InferenceEngine, TrackPrompt

BARS = 8
POLY_LEVELS = [1, 2, 3, 4, 5, 6]  # voices
DUR_LEVELS = {"16th": 1, "8th": 2, "quarter": 3, "half": 4}  # bins 0=32nd .. 5=whole

p = argparse.ArgumentParser()
p.add_argument("--seeds", type=int, default=20)
p.add_argument("--out", default="results/step3.csv")
args = p.parse_args()

engine = InferenceEngine.from_pretrained("yellow_small")
min_poly, max_poly = PolyphonyQuantile("min"), PolyphonyQuantile("max")
min_dur, max_dur = NoteDurationQuantile("min"), NoteDurationQuantile("max")


def generate(attributes, seed):
    score = Score(tracks=[Track(bars=[Bar() for _ in range(BARS)])])
    req = GenerationRequest(
        tracks=[TrackPrompt(id=0, bars=list(range(BARS)), autoregressive=True, attributes=attributes)],
        config=InferenceConfig(model_dim=8, mask_mode="attention", temperature=1.0, seed=seed, max_attempts=1),
    )
    return engine.session(score, req).run()


def measure(result):
    notes = sum(len(b.notes) for b in result.tracks[0].bars)
    return {
        "notes": notes,
        "got_min_poly": min_poly.compute(result, 0),
        "got_max_poly": max_poly.compute(result, 0),
        "got_min_dur": min_dur.compute(result, 0),
        "got_max_dur": max_dur.compute(result, 0),
    }


jobs = [("polyphony", k, {"min_polyphony": k - 1, "max_polyphony": k - 1}) for k in POLY_LEVELS]
jobs += [("duration", name, {"min_note_duration": b, "max_note_duration": b}) for name, b in DUR_LEVELS.items()]

os.makedirs(os.path.dirname(args.out), exist_ok=True)
fields = ["control", "target", "seed", "status", "notes",
          "got_min_poly", "got_max_poly", "got_min_dur", "got_max_dur", "seconds"]
with open(args.out, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    for control, target, attrs in jobs:
        for seed in range(args.seeds):
            t0 = time.time()
            row = {"control": control, "target": target, "seed": seed}
            try:
                row.update(measure(generate(attrs, seed)), status="ok")
            except RuntimeError as e:  # the model could not finish a valid piece
                row.update(status="failed: " + str(e).splitlines()[0][:80])
            row["seconds"] = round(time.time() - t0, 1)
            w.writerow(row)
            f.flush()
        print(f"done: {control} {target}")
print("saved", args.out)
