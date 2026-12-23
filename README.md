# Does MIDI-GPT give the polyphony you ask for?

MIDI-GPT ([paper, AAAI 2025](https://arxiv.org/abs/2501.17011); [model](https://huggingface.co/Metacreation/MIDI-GPT)) lets a composer ask for attributes such as polyphony (how many notes sound at once) and note duration. The [project page](https://metacreation.net/projects/midi-gpt) reports that "note duration controls were effective, while polyphony control was less so".

This repository asks three questions, mostly about the released `yellow_small` model:

1. Where does the polyphony control miss, and in which direction (too many notes or too few)?
2. Which simple fix brings the result closer to the request, and at what cost?
3. Do the larger released models, or the model with per-bar controls, miss less?

![Results](results/chart.png)

## Setup

- Models: `yellow_small` (steps 3 and 4), plus `yellow_medium` and `prism_medium` (step 6; "bars right" counts bars whose own 15th and 85th percentile equal the request), from `midigpt` 0.4.2, on a Mac (Apple GPU), temperature 1.0.
- Each piece: one piano track, 8 bars, generated from scratch.
- A request sets the minimum and the maximum to the same level, for example "5 voices throughout" or "quarter notes throughout".
- 30 pieces per requested level, seeds 0 to 29. Running a script again gives the same numbers.
- "Met" uses the model's own attribute definitions (`midigpt.attributes`): the 15th and 85th percentiles of the number of notes sounding at each moment (or of note durations) must both equal the request.

## Results

### Step 3: how often the request is met (one try per piece)

| Request | Met |
|---|---|
| Note duration, 16th / 8th / quarter / half | 93% / 93% / 97% / 80% (109 of 120) |
| Polyphony, 1 to 4 voices | 100% / 90% / 77% / 87% (106 of 120) |
| Polyphony, 5 and 6 voices | 33% / 27% (18 of 60) |

At 5 and 6 voices, most misses are too few voices. Of the 42 pieces that miss, 25 have only too few (the 15th percentile is below the request), 6 have only too many (the 85th percentile is above it), and 11 have both. The model does not hold a high number of voices steadily.

### Step 4: three fixes at 5 and 6 voices (60 pieces)

| Method | Met | Mean cost (8-bar generations) |
|---|---|---|
| One try (as in step 3) | 18 (30%) | 1.00 |
| Retry with a new seed until the request is met, up to 5 tries | 53 (88%) | 2.45 |
| Hard cap on notes that start together (`polyphony_hard_limit`) | 19 (32%) | 1.00 |
| Find the bars that miss the request and regenerate only those, up to 3 rounds | 34 (57%) | 2.12 |

Costs count every generation. Each infill round asks the library for one attempt only (`max_attempts=1`), so no retries are hidden inside the library call.

- **Retry** works best but throws away the whole piece each time, including bars that were fine. 7 of 60 pieces never met the request within 5 tries.
- **The hard cap** hardly helps. Most misses are too few voices, and a cap can only remove notes. It also limits notes that start at the same moment, while the polyphony attribute counts notes that sound at the same moment, so long notes that overlap still raise the count. In two pieces that met the request without it (5 voices, seeds 14 and 24), the cap made them miss.
- **Bar infilling** keeps the bars that already meet the request, which matters in an interactive tool where the composer wants to keep what they like. It meets the request less often than retry. One likely reason: in infill mode the request is given to the model in the prompt, not enforced as a constraint, and the library warns that the requested level is outside the range it expects given the fixed bars.
- Regenerating can also overshoot. In 3 of 60 pieces the whole-piece 85th percentile rose by 3 or more voices (at 6 voices, seed 4, from 11 to 19). Only whole-piece percentiles are stored, so this does not show which bars rose; the kept bars are not regenerated, so the regenerated ones are the likely cause.
- Retry and infill both stop when the measured count matches the request, so their success rates show how often selection finds a match. They do not mean the model itself got better, and a selected piece can still sound uneven.
- The fixes did not make the music clearly poorer: the median number of distinct pitches per piece stayed between 16 and 20 for all four methods (`results/step4.csv`).

### Step 6: three released models (one try per piece)

| Model | Controls | Met at 1-4 voices | Met at 5-6 voices | Bars right at 5-6 (of 8, mean) |
|---|---|---|---|---|
| `yellow_small` | track-level | 106 of 120 (88%) | 18 of 60 (30%) | 3.8 |
| `yellow_medium` | track-level | 107 of 120 (89%) | 35 of 60 (58%) | 4.9 |
| `prism_medium` | bar-level | 104 of 120 (87%) | 39 of 60 (65%) | 5.9 |

All three models meet 1 to 4 voices about equally often. At 5 and 6 voices the medium model does much better than the small one, and the model with per-bar controls does a little better again. The two medium models differ in more than the controls (a different checkpoint, and the request set on every bar), and 30 pieces per level cannot rank results this close, so this does not show that per-bar encoding is the cause. Even so, all three miss far more often at 5 and 6 voices than at 1 to 4. For `prism_medium` the request is set on every bar (`bar_min_polyphony` and `bar_max_polyphony`), and "met" is still scored on the whole piece, as for the other two.

## Limitations

- Three models, one instrument, 8 bars, one temperature. Multi-track pieces may behave differently.
- 30 pieces per level is enough to see the large gap between 1-4 and 5-6 voices, not to rank close results.
- "Met" follows the model's own percentile definitions, so a piece can meet the request and still have short moments with a different number of voices.
- No listening test: the numbers say whether the request was met, not whether the music is good.

## Run it

```
python3.12 -m venv .venv
.venv/bin/pip install "midigpt[inference]" matplotlib
.venv/bin/hf auth login          # a read token; accept the model licence on Hugging Face first
.venv/bin/python step2_first_music.py      # one 8-bar piece, saved as first_music.mid
.venv/bin/python step3_measure.py --seeds 30   # about 2 minutes
.venv/bin/python step4_fixes.py --seeds 30     # about 3 minutes
.venv/bin/python step6_models.py --seeds 30    # the two medium models
.venv/bin/python step5_report.py               # results/summary.md and results/chart.png
```

The model is released under CC BY-NC 4.0 for non-commercial research and education. This repository contains only code and measurements, not the model or generated MIDI files.
