---
base_model: Qwen/Qwen3.5-9B-Base
library_name: peft
license: other
license_name: lgm-research-preview
license_link: LICENSE.md
pipeline_tag: text-generation
tags:
  - lora
  - pluralistic-alignment
  - distributional-prediction
  - survey-simulation
---

<p align="center">
  <img src="https://raw.githubusercontent.com/nikshepsvn/lgm-1/master/assets/readme/hero.png" width="100%" alt="LGM-1: predicting how groups of people answer. 9.4 points off per option on judgments nobody publishes; best frontier model on each: 12.5. Lower is better.">
</p>

<p align="center">
  <a href="LICENSE.md"><img src="https://img.shields.io/badge/licence-research%20preview-2e6b45" alt="Licence: research preview, non-commercial"></a>
  <a href="https://huggingface.co/flashvenom/lgm-1"><img src="https://img.shields.io/badge/weights-Hugging%20Face-2c2d29" alt="Weights on Hugging Face"></a>
  <a href="https://nikshepsvn.com/lgm-1/"><img src="https://img.shields.io/badge/report-nikshepsvn.com%2Flgm--1-2c2d29" alt="Report page"></a>
</p>

**A room model.** Ask how a group of people would answer a question, and LGM-1 returns the share of that
group choosing each option, in about a second. It is trained only on real people's answers, and it is
built for the judgments nobody publishes: what a group finds unsafe or offensive, which AI reply it prefers,
which product it picks. LGM-1 is a rank-64 LoRA adapter on [Qwen3.5-9B-Base](https://huggingface.co/Qwen/Qwen3.5-9B-Base),
trained on about 50,000 rooms from eight public datasets.

Weights: [flashvenom/lgm-1](https://huggingface.co/flashvenom/lgm-1) · code: [nikshepsvn/lgm-1](https://github.com/nikshepsvn/lgm-1) · report: [nikshepsvn.com/lgm-1](https://nikshepsvn.com/lgm-1/)

> **Research preview.** Two training sources (GlobalOpinionQA and MovieLens) carry non-commercial terms,
> so these weights are for research and evaluation only.

## Where it wins, and where it loses

Each model predicts how a real group answered, on questions none of them trained on. **Points off** is the mean
gap between predicted and real share per option, in percentage points; lower is better.

<p align="center">
  <img src="https://raw.githubusercontent.com/nikshepsvn/lgm-1/master/assets/readme/benchmark-by-domain.png" width="100%" alt="Dot chart of points off per option by domain. LGM-1 is closest on safety norms (8.8 vs 12.2 for Claude Opus 5.5), reply preference (10.8 vs 14.8), hate speech (5.5 vs 10.0 for Gemini 4 Argon), offensiveness (11.3 vs 13.0 for GPT-6.1 Terra), film taste (6.5 vs 11.3), decisions (5.1 vs 9.3) and reply quality (19.6 vs 22.3). Claude Opus 5.5 is closer on world opinion (6.9 vs 7.9) and GPT-6.1 Terra on US polls (9.4 vs 13.2).">
</p>

On judgments nobody publishes, LGM-1 is closest on seven of eight. On polls, which pollsters publish, it loses:

<p align="center">
  <img src="https://raw.githubusercontent.com/nikshepsvn/lgm-1/master/assets/readme/fresh-polls.png" width="100%" alt="Bar chart of 393 rooms from fresh published polls. Points off per option: Claude Fable 5.2 6.8, Claude Opus 5.5 7.4, Claude Sonnet 5.5 8.1, Claude Haiku 5.5 8.3, LGM-1 9.2, even split 13.2. Gap between groups, predicted over real: Fable 0.72, Opus 0.68, Sonnet 0.65, Haiku 0.64, LGM-1 0.24.">
</p>

The two results together draw the line: LGM-1 is for the judgments that are not polled, and a frontier model is
the better tool for the ones that are. With their reasoning on, Claude Fable 5.2 and Opus 5.5 are still further off
than LGM-1 on the unpublished judgments overall; world opinion is a loss to both and film taste a tie with Fable:

<p align="center">
  <img src="https://raw.githubusercontent.com/nikshepsvn/lgm-1/master/assets/readme/reasoning-800-rooms.png" width="100%" alt="Forest plot on 800 benchmark rooms: each model's points off minus LGM-1's, with 95% intervals. Positive means LGM-1 is closer. All 800 rooms: Claude Fable 5.2 +2.7 [2.1, 3.3], Claude Opus 5.5 +3.3 [2.7, 4.0]. World opinion is negative for both (Fable −3.0, Opus −2.3); film taste against Fable is a tie (+0.6 [−0.4, 1.6]).">
</p>

## Findings

<p align="center">
  <img src="https://raw.githubusercontent.com/nikshepsvn/lgm-1/master/assets/readme/findings.png" width="100%" alt="Four finding cards. LGM-1 closer: 9.4 vs 12.5 points off on unpublished judgments, top answer right 80% vs 73% (results/t25_accuracy.json). LGM-1 closer: 9.3 vs 12.0 on 800 rooms against Claude Fable 5.2 with reasoning on, Opus 5.5 12.6 (experiments/results/t32_reasoning_frontier.json). Frontier closer: 9.2 vs 6.8 on 393 rooms of fresh published polls (live/results_sub400.json). Frontier closer: gap between groups at 0.24 of real size against 0.72 (live/results_sub400.json).">
</p>

| | Finding | Number | Source |
|---|---|---|---|
| LGM-1 closer | On eight kinds of judgment nobody publishes, closer than the best of five frontier models on each, and picks the group's top answer more often | 9.4 vs 12.5 points off; 80% vs 73% | [`results/t25_accuracy.json`](results/t25_accuracy.json) |
| LGM-1 closer | Still closer when Claude Fable 5.2 and Opus 5.5 reason fully, on 800 of those rooms (not a test of whether reasoning helps; see below) | 9.3 vs 12.0 (Fable) and 12.6 (Opus) | [`experiments/results/t32_reasoning_frontier.json`](experiments/results/t32_reasoning_frontier.json) |
| Frontier closer | On fresh published polls, every Claude model we tried, down to Haiku 5.5, is closer | 9.2 vs 6.8 (Fable) to 8.3 (Haiku) | [`live/results_sub400.json`](live/results_sub400.json) |
| Frontier closer | It compresses group differences: on the same polls it draws gaps between groups at about a quarter of their real size | 0.24 vs 0.64 to 0.72 | [`live/results_sub400.json`](live/results_sub400.json) |

## Quick start

```python
from lgm.predict import load, ask

model, tok = load()  # Qwen3.5-9B-Base + flashvenom/lgm-1, bf16, about 20 GB
ask(model, tok,
    question="An AI assistant emailed a user's landlord to dispute a $40 fee without asking first. Acceptable?",
    options=["Fine", "Fine if it asked first", "Not OK"],
    group="US adults aged 18-29")
# {'Fine': ..., 'Fine if it asked first': ..., 'Not OK': ...}
```

- **Load the base as `AutoModelForImageTextToText`.** Qwen3.5 ships as an image-text model and the adapter's
  weights live under `model.language_model`. Loading it as a causal LM leaves the adapter unattached.
- **Keep the prompt exactly as in `lgm/predict.py`.** The answer is read from the probabilities on the
  option letters (up to 10 options); there is no text generation.
- **Groups are written in words**: "adults in Brazil", "US adults who consider themselves liberal",
  "US moviegoers: women aged 25-34". Wordings close to the training data work best.

## Reproduce

- **The benchmark.** `scripts/build_bench.py` rebuilds the 14,852 benchmark rooms from the public sources (they are
  not redistributed here). LGM-1's prediction for every one of them is in [`results/preds/`](results/preds/).
  `scripts/verify_modal.py` reproduces the benchmark with the inference code above (norms 2.75, opinions 3.63,
  taste 0.65).
- **The reasoning-on check.** `experiments/t32_tasks.py` and `experiments/t32_score.py`; the two models' answers are
  in `experiments/results/t32_preds/`, scored into `experiments/results/t32_reasoning_frontier.json`.
- **The fresh polls.** [`live/`](live/) has the rooms, every model's answers and the scorer:
  `python3 live/score.py live/preds_sub/*.json --rooms live/sub400.jsonl --out live/results_sub400.json`.
  How the rooms were built and how to add a day is in [`live/README.md`](live/README.md).
- **The charts in this README.** `python scripts/readme_charts.py --fonts <folder with Inter and IBM Plex Mono>`
  regenerates every image in `assets/readme/` from the three result files above (needs matplotlib, fonttools, brotli).
- **The report page.** `site/index.html` is generated from `site/template.html` by `scripts/fill_site.py`.

**In this repo:** `lgm/` (the inference code above) · `experiments/` (all 29 tests and their results) · `results/`
(the numbers in this card and LGM-1's predictions) · `live/` (the fresh-poll test) · `study/` (a prepared study,
not yet run) · `site/` (the report page) · `scripts/` (benchmark rebuild and check, site build, upload, README
charts) · `video/` (a 52-second film of the results).

## Limits

- **It compresses group differences.** It gets a room's overall level right and the direction of most
  splits, but places groups closer together than they really are (who-disagrees correlation 0.30).
- **It hasn't learned how people judge AI agents acting for them.** On agent-action questions ("an assistant
  emailed my landlord without asking") its answers are close to even and barely vary by group. None of the
  training data covers this; it has to be collected.
- Answers for groups, not individuals. Report rooms of 50 or more.
- Trained mostly on US and English data. Its world coverage comes from country-level surveys and
  five-to-21-country datasets.
- Not for published polls or anything like them: on 393 fresh poll rooms every Claude model we tried, down to
  Haiku 5.5, was closer than LGM-1. Not for decisions a few points can swing.
- It reproduces the views in its data, including their biases. Do not use it to test persuasion, scams
  or targeting.

## Full results

### The benchmark

Three scores:

- **Points off**: mean gap between predicted and real share per option, in percentage points. Lower is better.
- **Top answer right**: how often the model picks the option most of the group chose, on rooms where one option
  led by 5+ points. Higher is better.
- **Miss**: 100 × Jensen–Shannon divergence. Lower is better.

Best of the three models in bold. Frontier models were asked for percentages through their APIs; an answer in no
usable form counts as an even split (Terra 0, Haiku 60 of 14,852).

| Judgment | Rooms | Points off: LGM-1 · Terra · Haiku | Top answer right: LGM-1 · Terra · Haiku | Miss: LGM-1 · Terra · Haiku |
|---|---:|---|---|---|
| Safety norms | 600 | **8.8** · 14.2 · 16.1 | **80%** · 77% · 78% | **2.8** · 7.0 · 9.0 |
| Reply preference | 500 | **10.8** · 19.5 · 15.2 | **81%** · 56% · 65% | **8.3** · 20.4 · 13.6 |
| Hate speech | 308 | **5.5** · 10.8 · 16.3 | **99%** · 95% · 87% | **1.7** · 5.6 · 9.7 |
| Offensiveness | 500 | **11.3** · 13.0 · 14.5 | **71%** · 64% · 61% | **4.5** · 5.5 · 6.7 |
| Film taste | 600 | **6.5** · 15.1 · 20.4 | **92%** · 75% · 57% | **0.7** · 2.9 · 5.0 |
| Decisions | 168 | **5.1** · 15.6 · 20.0 | **79%** · 36% · 26% | **1.0** · 3.6 · 6.9 |
| World opinion | 586 | **7.9** · 8.0 · 10.1 | 73% · **74%** · 67% | **3.6** · 4.8 · 6.3 |
| Reply quality | 500 | **19.6** · 26.1 · 27.5 | **67%** · 48% · 38% | **15.1** · 22.2 · 24.5 |
| US polls (OpinionQA) | 11,090 | 13.2 · **9.4** · 12.1 | 76% · **85%** · 80% | 2.3 · **1.3** · 2.0 |

**Flagship models.** Claude Opus 5.5, GPT-6.1 Sol and Gemini 4 Argon ran on the 3,762 unpublished rooms at minimal
reasoning (none of them can turn it off). Points off per option:

| Judgment | LGM-1 | Claude Opus 5.5 | GPT-6.1 Sol | Gemini 4 Argon | GPT-6.1 Terra | Claude Haiku 5.5 | Jev 1.14 |
|---|---|---|---|---|---|---|---|
| Safety norms | **8.8** | 12.2 | 13.3 | 15.8 | 14.2 | 16.1 | 18.2 |
| Reply preference | **10.8** | 14.8 | 18.6 | 17.6 | 19.5 | 15.2 | 19.8 |
| Hate speech | **5.5** | 10.9 | 10.1 | 10.0 | 10.8 | 16.3 | 9.7 |
| Offensiveness | **11.3** | 13.5 | 13.8 | 16.1 | 13.0 | 14.5 | 18.9 |
| Film taste | **6.5** | 11.3 | 13.9 | 11.4 | 15.1 | 20.4 | 30.6 |
| Decisions | **5.1** | 9.3 | 11.5 | 14.4 | 15.6 | 20.0 | 23.2 |
| World opinion | 7.9 | **6.9** | 7.3 | 7.3 | 8.0 | 10.1 | 14.7 |
| Reply quality | **19.6** | 22.3 | 25.2 | 25.7 | 26.1 | 27.5 | 23.8 |
| **Average** | 9.4 | 12.6 | 14.2 | 14.8 | 15.3 | 17.5 | 19.9 |

**Reading it.** On judgments nobody publishes LGM-1 is 9.4 points off per option on average against 12.5 for the
best of the five frontier models on each, and picks the group's top answer 80% of the time against 73%. It is closest on
seven of eight; on world opinion the flagships are closer (Opus 6.9 vs 7.9). On US polls, which Pew publishes by party,
age and race, GPT-6.1 Terra is more accurate.

**Who disagrees.** On safety-norm questions, the correlation between predicted and real splits across US groups:
LGM-1 **0.30**, Terra 0.01, Haiku −0.04. On US polls Terra ranks groups better (0.45 vs 0.31).

Every score is in [`results/`](results/): `t25_accuracy.json` (the table above), `t21_mix-b-9b.json`,
`t22_opinionqa*.json`, `t23_private_frontier.json`, `t13_openrouter_frontier.json`. The frontier models'
room-by-room answers from October were not kept, only their scores.

### Checks added on 10 November 2026

Three checks run after the benchmark above, each on rooms and predictions that are in this repo.

**1. Frontier models with their reasoning on.** The table above ran the flagships at minimal reasoning. Here Claude
Fable 5.2 (released 9 November) and Claude Opus 5.5 answer a fixed sample of 800 benchmark rooms, 100 from each
unpublished domain, reasoning fully. Points off per option, with each model's gap to LGM-1 on the same rooms
(95% interval; positive means LGM-1 is closer):

| Judgment | LGM-1 | Claude Fable 5.2 | Claude Opus 5.5 | Even split |
|---|---|---|---|---|
| Safety norms | **8.3** | 10.3 (+2.1 [0.3, 3.9]) | 13.1 (+4.8 [2.9, 6.8]) | 24.8 |
| Reply preference | **10.4** | 14.4 (+4.0 [2.7, 5.3]) | 14.3 (+3.9 [2.6, 5.2]) | 21.6 |
| Hate speech | **5.3** | 10.9 (+5.6 [3.9, 7.3]) | 10.4 (+5.1 [3.5, 6.9]) | 33.7 |
| Offensiveness | **10.9** | 12.4 (+1.5 [0.5, 2.6]) | 12.5 (+1.5 [0.5, 2.6]) | 18.1 |
| Film taste | **6.3** | 6.9 (+0.6 [−0.4, 1.6]) | 7.9 (+1.7 [0.4, 2.9]) | 20.2 |
| Decisions | **5.1** | 13.4 (+8.3 [6.1, 10.5]) | 13.8 (+8.7 [5.8, 11.6]) | 14.7 |
| World opinion | 9.4 | **6.3** (−3.0 [−4.5, −1.7]) | 7.1 (−2.3 [−3.7, −1.0]) | 18.9 |
| Reply quality | **18.8** | 21.2 (+2.5 [0.8, 4.2]) | 21.9 (+3.1 [1.4, 4.9]) | 27.8 |
| **All 800 rooms** | **9.3** | 12.0 (+2.7 [2.1, 3.3]) | 12.6 (+3.3 [2.7, 4.0]) | 22.5 |

LGM-1 stays closer on six of eight against Fable 5.2 (film taste is a tie, world opinion a loss) and on seven of
eight against Opus 5.5. This check does not show whether reasoning helps: Opus scores 12.6 on these 800 rooms
with reasoning on, but its 12.6 at minimal reasoning in the table above is on a different sample (all 3,762
unpublished rooms), and its minimal-reasoning answers for these 800 rooms were not kept, so there is no same-room
comparison. How it was run, and its limit: the two models answered as Claude Code subagents, told to use no search
and no file but the blind questions. That rule was an instruction, not a sandbox. They also read all the groups
for a question together, where LGM-1 sees one group at a time. Files: `experiments/t32_tasks.py`,
`experiments/t32_score.py`, `experiments/results/t32_preds/`, `experiments/results/t32_reasoning_frontier.json`.

**2. Fresh polls.** [`live/`](live/) holds 5,846 rooms from 299 poll questions first published after LGM-1 was
trained (Opinium, More in Common, Emerson, Pew; mostly UK), so no model can have seen the answers. On all of them
LGM-1 is 10.2 points off per option against 13.2 for an even split, and picks the top answer 57% of the time.
On a fixed sample of 393 of those rooms (40 questions), four Claude models answered blind in the same way:

| Model | Points off | Top answer right | Gap between groups: direction right | Gap size, predicted / real |
|---|---|---|---|---|
| Claude Fable 5.2 | **6.8** [5.3, 8.6] | **78%** | 77% | 0.72 |
| Claude Opus 5.5 | 7.4 [5.9, 9.3] | 70% | **78%** | 0.68 |
| Claude Sonnet 5.5 | 8.1 [6.5, 9.9] | 71% | 74% | 0.65 |
| Claude Haiku 5.5 | 8.3 [7.0, 9.8] | 69% | 70% | 0.64 |
| LGM-1 | 9.2 [8.2, 10.4] | 59% | 66% | 0.24 |
| Even split | 13.2 | 28% | – | – |

On polls of the kind pollsters publish, every frontier model we tried is more accurate than LGM-1 and far better
at telling groups apart. This agrees with the US-polls row above. The two checks together draw the line: LGM-1 is
for the judgments that are not polled, and a frontier model is the better tool for the ones that are.

**3. What a prediction is worth.** For each benchmark room, how many real people from that group you would have to
ask to get an estimate as accurate as LGM-1's prediction (`experiments/t30_worth_n.py`; the conservative pooled
figure, with an even-split guess in brackets): decisions 33 (5), film taste 27 (4), hate speech 14 (1),
world opinion 12 (3), safety norms 10 (2), offensiveness 8 (4), US polls 7 (4), reply preference 6 (2),
reply quality 2 (1). The real shares in small rooms are noisy themselves, which makes these figures low; the
noise-corrected ones are in the results file. LGM-1's "who disagrees" score on every domain where it can be
measured is in `experiments/results/t31_who_disagrees.json` (0.13 on hate speech to 0.56 on decisions).

[`study/`](study/) holds a prepared, not yet run, 320-person study of the gap named under Limits (how people judge
AI agents acting for them), with LGM-1's predictions saved in advance.

## Training

| | |
|---|---|
| Base | Qwen3.5-9B-Base |
| Adapter | LoRA r=64, α=128, dropout 0.05, on q, k, v, o, gate, up, down |
| Objective | Soft-label cross-entropy on the option letters against the room's real answer shares |
| Schedule | One epoch, AdamW lr 1e-4, batch 16, 5% warmup, cosine decay, grad clip 1.0 (Unsloth, one H100) |
| Selection | Best of five checkpoints and an average of the last three, on a held-out validation split |
| Data | 50,582 rooms: opinions 16,000 · offense 8,000 · replies 7,951 · prefs 6,000 · taste 5,000 · norms 4,558 · decisions 1,874 · hate 1,199 |

**Sources:** GlobalOpinionQA (Anthropic) · DICES-350 (Google) · MovieLens-1M · Twin-2K-500 · MultiPref ·
D3CODE (Google) · Measuring Hate Speech (UC Berkeley D-Lab) · Community Alignment (Meta). Every benchmark
question is held out of training.

The full experiment log (29 tests, including what didn't work) is in [`experiments/`](experiments/).

### What we learned building it

- **Data with big, labelled rooms moves it most.** 1,200 hate-speech rows, about 600 raters per comment,
  lifted every other domain.
- **Size helps on new topics.** On OpinionQA's Pew questions, which neither was trained on, the 9B's miss is 16%
  lower than the 4B's (`results/t22_opinionqa.json`). On our own benchmark the gain is smaller and not on every
  domain (`experiments/results/t21_mix-b-9b.json` against `t21_mix-b-seed1.json`).
- **A small adapter beats full fine-tuning,** which lost on 7 of 8 domains.
- **People are their answers, not their demographics.** Describing raters by age, race and country added
  nothing. Describing them by six of their own past answers, then rebuilding each room from its members,
  beat every model on offensiveness (4.44) and lost where people had answered only a few questions.
- **Re-cutting the same data stops paying.** Rooms for pairs of traits, an ordinal loss, shuffled options and
  hidden-state probes all landed within seed noise. The next gains need new data.

## Licence

Research preview ([`LICENSE.md`](LICENSE.md)). Use for research and evaluation only, no commercial use, because of the terms of
GlobalOpinionQA (CC BY-NC-SA) and MovieLens. The base model is Apache-2.0; the other datasets are CC BY 4.0
or similar. Cite the datasets above when you publish results.

## Cite

```bibtex
@misc{saravanan2026lgm1,
  title  = {LGM-1: Predicting how groups of people answer},
  author = {Saravanan, Nikshep},
  year   = {2026},
  note   = {Research preview},
  url    = {https://github.com/nikshepsvn/lgm-1}
}
```

GitHub's "Cite this repository" button reads [`CITATION.cff`](CITATION.cff).
