# Results

## Step 3: requested level met (both 15th and 85th percentile equal the request)

| control | requested | met | pieces |
|---|---|---|---|
| polyphony | 1 | 30 (100%) | 30 |
| polyphony | 2 | 27 (90%) | 30 |
| polyphony | 3 | 23 (77%) | 30 |
| polyphony | 4 | 26 (87%) | 30 |
| polyphony | 5 | 10 (33%) | 30 |
| polyphony | 6 | 8 (27%) | 30 |
| duration | 16th | 28 (93%) | 30 |
| duration | 8th | 28 (93%) | 30 |
| duration | quarter | 29 (97%) | 30 |
| duration | half | 24 (80%) | 30 |

- Duration, all levels: 109/120 (91%)
- Polyphony 1-4 voices: 106/120 (88%)
- Polyphony 5-6 voices: 18/60 (30%)

## Step 4: fixes at 5 and 6 voices

| method | met | mean cost (generations of 8 bars) |
|---|---|---|
| one try | 18/60 (30%) | 1.00 |
| retry, up to 5 tries | 53/60 (88%) | 2.45 |
| hard cap on notes starting together | 19/60 (32%) | 1.00 |
| regenerate only the wrong bars, up to 3 rounds | 37/60 (62%) | 2.09 |
