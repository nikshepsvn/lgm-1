---
base_model: Qwen/Qwen3.5-9B-Base
library_name: peft
license: other
license_name: lgm-research-preview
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
trained on about 50,000 rooms from eight public datasets. Weights: [flashvenom/lgm-1](https://huggingface.co/flashvenom/lgm-1) · code: [nikshepsvn/lgm-1](https://github.com/nikshepsvn/lgm-1). It is the first model of the LGM network, where
verified people are paid to answer and their answers train the next release.

> **Research preview.** Two training sources (GlobalOpinionQA and MovieLens) carry non-commercial terms,
> so these weights are for research and evaluation only. A commercial release will be retrained without them.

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

Every number is in [`results/`](results/): `t25_accuracy.json` (the table above, from saved predictions),
`t21_mix-b-9b.json`, `t22_opinionqa*.json`, `t23_private_frontier.json`, `t13_openrouter_frontier.json`.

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
`site/index.html` is the release page, generated from `site/template.html` by `scripts/fill_site.py`.

**In this repo:** `lgm/` (the inference code above) · `experiments/` (all 29 tests and their results) · `results/`
(the numbers in this card) · `site/` (lgm.network: home, this report, and `join.html`, which asks five questions and
shows LGM-1's prediction for the visitor's country) · `network/` (the signup endpoint behind the join page) ·
`space/` (a Hugging Face demo: type a question and a group, get the predicted split) · `video/` (the launch film).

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
- **Size helps on new topics.** The 9B beats the 4B by 3–10% on our benchmark and 16% on fresh Pew questions.
- **A small adapter beats full fine-tuning,** which lost on 7 of 8 domains.
- **People are their answers, not their demographics.** Describing raters by age, race and country added
  nothing. Describing them by six of their own past answers, then rebuilding each room from its members,
  beat every model on offensiveness (4.44) and lost where people had answered only a few questions.

- **Re-cutting the same data stops paying.** Rooms for pairs of traits, an ordinal loss, shuffled options and
  hidden-state probes all landed within seed noise. The next gains need new data, which is what the network collects.

## Limits

- **It compresses group differences.** It gets a room's overall level right and the direction of most
  splits, but places groups closer together than they really are (who-disagrees correlation 0.30).
- **It hasn't learned how people judge AI agents acting for them.** On agent-action questions ("an assistant
  emailed my landlord without asking") its answers are close to even and barely vary by group. None of the
  training data covers this; it has to be collected.
- Answers for groups, not individuals. Report rooms of 50 or more.
- Trained mostly on US and English data. Its world coverage comes from country-level surveys and
  five-to-21-country datasets.
- Not for published polls (a frontier model is better) or for decisions a few points can swing.
- It reproduces the views in its data, including their biases. Do not use it to test persuasion, scams
  or targeting.

## Licence

Research preview. Use for research and evaluation only, no commercial use, because of the terms of
GlobalOpinionQA (CC BY-NC-SA) and MovieLens. The base model is Apache-2.0; the other datasets are CC BY 4.0
or similar. Cite the datasets above when you publish results.
