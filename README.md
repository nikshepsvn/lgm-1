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
trained on about 50,000 rooms from eight public datasets. It is the first model of the LGM network, where
verified people are paid to answer and their answers train the next release.

> **Research preview.** Two training sources (GlobalOpinionQA and MovieLens) carry non-commercial terms,
> so these weights are for research and evaluation only. A commercial release will be retrained without them.

## Results

How far each model's predicted answer spread lands from the real room, on questions none of them trained on.
Miss is 100 × Jensen–Shannon divergence; **lower is better**. Frontier models were asked for percentages
through their APIs.

| Judgment | Rooms | LGM-1 | GPT-6.1 Terra | Claude Haiku 5.5 | LGM-1 vs best |
|---|---|---:|---:|---:|---|
| Norms: is this chatbot reply unsafe? (US race, gender, age) | 600 | **2.8** | 6.9 | 9.0 | 2.5× closer |
| Reply preference: which of 4 AI replies (5 countries) | 500 | **8.4** | 20.3 | 13.7 | 1.6× closer |
| Hate speech (US race, politics, religion) | 308 | **1.7** | 5.6 | 9.8 | 3.3× closer |
| Offensiveness (21 countries) | 500 | **4.5** | 5.5 | 6.9 | 1.2× closer |
| Taste: which of two films a group rates higher | 600 | **0.6** | 3.0 | 5.1 | 4.6× closer |
| Decisions: buying and money choices (US) | 168 | **1.0** | 3.7 | – | 3.8× closer |
| World opinion: Pew and World Values, by country | 586 | **3.6** | 4.8 | 6.4 | 1.3× closer |
| **US polls: OpinionQA (Pew ATP, by party, age, race…)** | 11,090 | 2.3 | **1.3** | 2.0 | 1.8× further |

**Who disagrees.** On norms questions, the correlation between predicted and real splits across US groups:
LGM-1 **0.30**, Terra 0.01, Haiku −0.04.

**Reading it.** LGM-1 wins every judgment that isn't published. It loses on US polls: Pew prints those
breakdowns by party, age and race, and frontier models have read them. Use LGM-1 for what isn't on the
internet; use a frontier model for what is.

Full results are in [`results/`](results/): `t21_mix-b-9b.json` (own benchmark), `t22_opinionqa*.json`
(OpinionQA), `t23_private_frontier.json` and `t13_openrouter_frontier.json` (frontier models).

## Use

```python
from lgm.predict import load, ask

model, tok = load()  # Qwen3.5-9B-Base + this adapter, bf16, about 20 GB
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
`site/index.html` is the release page.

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

The full experiment log (24 tests, including what didn't work) is in the
[pulsar repo](https://github.com/nikshepsvn/pulsar/tree/main/experiments/lgm).

## What we learned building it

- **Data with big, labelled rooms moves it most.** 1,200 hate-speech rows, about 600 raters per comment,
  lifted every other domain.
- **Size helps on new topics.** The 9B beats the 4B by 3–10% on our benchmark and 16% on fresh Pew questions.
- **A small adapter beats full fine-tuning,** which lost on 7 of 8 domains.
- **People are their answers, not their demographics.** Describing raters by age, race and country added
  nothing. Describing them by six of their own past answers, then rebuilding each room from its members,
  beat every model on offensiveness (4.44) and lost where people had answered only a few questions.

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
