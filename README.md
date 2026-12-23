# Does MIDI-GPT give the polyphony you ask for?

MIDI-GPT ([paper, AAAI 2025](https://arxiv.org/abs/2501.17011); [model](https://huggingface.co/Metacreation/MIDI-GPT)) lets a composer ask for attributes such as polyphony (how many notes sound at once) and note duration. The [project page](https://metacreation.net/projects/midi-gpt) reports that "note duration controls were effective, while polyphony control was less so".

This repository asks two questions about the released `yellow_small` model:

1. Where does the polyphony control miss, and in which direction (too many notes or too few)?
2. Which simple fix brings the result closer to the request, and at what cost?

![Results](results/chart.png)

## Setup

- Model: `yellow_small` from `midigpt` 0.4.2, on a Mac (Apple GPU), temperature 1.0.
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

At 5 and 6 voices the misses go both ways inside the same piece. In 36 of 60 pieces the 15th percentile is below the request (moments with too few voices), and in 17 of 60 the 85th percentile is above it (moments with too many). The model does not hold a high number of voices steadily.

### Step 4: three fixes at 5 and 6 voices (60 pieces)

| Method | Met | Mean cost (8-bar generations) |
|---|---|---|
| One try (as in step 3) | 18 (30%) | 1.00 |
| Retry with a new seed until the request is met, up to 5 tries | 53 (88%) | 2.45 |
| Hard cap on notes that start together (`polyphony_hard_limit`) | 19 (32%) | 1.00 |
| Find the bars that miss the request and regenerate only those, up to 3 rounds | 37 (62%) | 2.09 |

- **Retry** works best but throws away the whole piece each time, including bars that were fine.
- **The hard cap** hardly helps. It limits notes that start at the same moment, while the polyphony attribute counts notes that sound at the same moment, so long notes that overlap still raise the count. It also cannot add notes when there are too few.
- **Bar infilling** keeps the bars that already meet the request, which matters in an interactive tool where the composer wants to keep what they like. It meets the request less often than retry. One likely reason: in infill mode the request is given to the model in the prompt, not enforced as a constraint, and the library warns that the requested level is outside the range it expects given the fixed bars.
- The fixes did not make the music clearly poorer: the median number of distinct pitches per piece stayed between 16 and 20 for all four methods (`results/step4.csv`).

## Limitations

- One small model, one instrument, 8 bars, one temperature. The larger models and multi-track pieces may behave differently.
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
.venv/bin/python step5_report.py               # results/summary.md and results/chart.png
```

The model is released under CC BY-NC 4.0 for non-commercial research and education. This repository contains only code and measurements, not the model or generated MIDI files.
