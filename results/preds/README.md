# Per-room predictions

`lgm-1.json` maps each benchmark room id to LGM-1's predicted shares, one number per option in the room's
option order (they add to 1). 14,852 rooms: the 3,762 unpublished rooms and the 11,090 OpinionQA rooms.

The rooms themselves (question, options, group, real shares) are not committed: MovieLens is research-only
with no redistribution, and GlobalOpinionQA is CC BY-NC-SA. Rebuild them from the public sources instead.

## Room ids

`<domain>-<n>`, where `n` (five digits, from 0) is the room's position within its domain in the order
`t15_scale.load` returns the benchmark, which is the order `scripts/build_bench.py build` writes.

| Prefix | Domain (README name) | Rooms | Source and how the rooms were picked |
|---|---|---:|---|
| `norms` | Safety norms | 600 | DICES-350, US raters by race, gender and generation; test 10's held-out questions (`t10_general.split`) |
| `prefs` | Reply preference | 500 | Community Alignment, raters by country, age, gender and politics; test 19's held-out questions |
| `hate` | Hate speech | 308 | Measuring Hate Speech, US raters by race, gender, politics, age, religion, education; test 19 |
| `offense` | Offensiveness | 500 | D3CODE, raters by world region, gender and age; test 19 |
| `taste` | Film taste | 600 | MovieLens-1M, which of two films a gender-and-age cell rates higher; test 10. Rooms carry `pair` = the two MovieLens item ids |
| `decisions` | Decisions | 168 | Twin-2K-500 single-choice items by sex, age, party and region; test 14's held-out questions (all of them) |
| `opinions` | World opinion | 586 | GlobalOpinionQA, people in each of the top 20 countries; test 10 |
| `replies` | Reply quality | 500 | MultiPref, which of two AI replies four or more annotators preferred; test 14 |
| `uspolls` | US polls (OpinionQA) | 11,090 | Pew ATP via the RiverDong/OpinionQA `test` split, 300 questions by nine traits (`t22_opinionqa.build`); rooms carry `qid`, `trait` and `people` |

## Regenerate

From the repo root (needs `experiments/.venv`, see `experiments/README.md`, and a logged-in `modal` CLI):

```sh
experiments/.venv/bin/python scripts/build_bench.py fetch     # sources into experiments/data/ (~2.3 GB download, ~430 MB kept)
experiments/.venv/bin/python scripts/build_bench.py build     # experiments/data/bench/rooms.jsonl, 14,852 rooms with ids
modal run scripts/showcase_modal.py --rooms experiments/data/bench/rooms.jsonl --out experiments/data/bench/lgm_showcase.json
experiments/.venv/bin/python -c "import json; rows = json.load(open('experiments/data/bench/lgm_showcase.json')); \
  json.dump({r['id']: r['lgm'] for r in rows}, open('results/preds/lgm-1.json', 'w'))"
```

The prediction step is `lgm/predict.py` (batch 16, bf16) with the adapter at
`adapters/qwen3.5-9b-base-t18-mix-b-9b/chosen` on the Modal volume `lgm-hf-cache` (also `flashvenom/lgm-1`):
about 5 minutes on one H100. Score it with `experiments/t25_score.py`'s `metrics`.

## How close this is to the published numbers

The rebuilt rooms are the published ones: the even-split guess scores identically to `results/t25_accuracy.json`
on all nine domains (points off, top answer, miss, and the count of rooms and clear rooms), which depends only
on the rooms. This file, made on 2026-11-10, reproduces LGM-1's published scores to within 0.02 points off and
0.02 miss on every domain; top answer moves by up to 0.5 points (a few near-tied rooms flip). The original
predictions were lost, and bf16 results shift slightly with how rooms are batched.

One fix was needed: `t19_data.as_rows` as committed fails for offense and hate. `scripts/build_bench.py` pools
those raters by the source's item id (`item_id`, `comment_id`), which is what gives back the published rooms.
