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

# LGM-1

**A room model.** Ask how a group of people would answer a question, and LGM-1 returns the share of that
group choosing each option, in about a second. It is trained only on real people's answers, and it is
built for the judgments nobody publishes: what a group finds unsafe or offensive, which AI reply it prefers,
which product it picks.

LGM-1 is a rank-64 LoRA adapter on [Qwen3.5-9B-Base](https://huggingface.co/Qwen/Qwen3.5-9B-Base),
trained on about 50,000 rooms from eight public datasets. Weights: [flashvenom/lgm-1](https://huggingface.co/flashvenom/lgm-1) · code: [nikshepsvn/lgm-1](https://github.com/nikshepsvn/lgm-1) · report: [nikshepsvn.github.io/lgm-1](https://nikshepsvn.github.io/lgm-1/).

> **Research preview.** Two training sources (GlobalOpinionQA and MovieLens) carry non-commercial terms,
> so these weights are for research and evaluation only.

## Results

Each model predicts how a real group answered, on questions none of them trained on. Three scores:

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
`t22_opinionqa*.json`, `t23_private_frontier.json`, `t13_openrouter_frontier.json`. LGM-1's prediction for every
one of the 14,852 benchmark rooms is in [`results/preds/`](results/preds/); `scripts/build_bench.py` rebuilds the
rooms from the public sources (they are not redistributed here). The frontier models' room-by-room answers from
October were not kept, only their scores.

## Checks added on 10 November 2026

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

## Use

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

`scripts/verify_modal.py` reproduces the benchmark with this exact code (norms 2.75, opinions 3.63, taste 0.65).
`site/index.html` is the report, generated from `site/template.html` by `scripts/fill_site.py`.

**In this repo:** `lgm/` (the inference code above) · `experiments/` (all 29 tests and their results) · `results/`
(the numbers in this card and LGM-1's predictions) · `live/` (the fresh-poll test) · `study/` (a prepared study,
not yet run) · `site/` (the report page) · `scripts/` (benchmark rebuild and check, site build, upload) ·
`video/` (a 52-second film of the results).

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

## What we learned building it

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

## Licence

Research preview ([`LICENSE.md`](LICENSE.md)). Use for research and evaluation only, no commercial use, because of the terms of
GlobalOpinionQA (CC BY-NC-SA) and MovieLens. The base model is Apache-2.0; the other datasets are CC BY 4.0
or similar. Cite the datasets above when you publish results.
