# Experiments

Every test behind LGM-1, in the order they were run (Oct 27–29, 2026), including the ones that didn't work.
Each script's docstring says what it asks and how it is scored. Results are in [`results/`](results/), one
JSON per run, and every number in the report and model card comes from one of them.

Scores: **miss** is 100 × Jensen–Shannon divergence between the predicted and real answer shares (lower is
better); **points off** is the mean gap per option in percentage points; **who disagrees** is the correlation
between predicted and real differences across groups.

## The tests

**Can a room be predicted at all? (tests 1–9, CPU and small GPU jobs)**

| Test | Script | Question | What we found |
|---|---|---|---|
| 1 | `t1_movielens.py` | Does a personal taste vector beat demographics for unseen people? | 5 ratings beat age/gender/occupation about 4×; taste rooms 11.6 vs 13.0 points |
| 2 | `t2_prism.py` | Same, for people judging chatbot replies in 75 countries (PRISM) | No gain from personal vectors |
| 3 | `t3_truth_serum.py` | Does truth-serum pay keep honest minority answers? | Lying and rings stop paying; a strong LLM bot still out-earns honest people from 5% |
| 4 | `t4_dices.py` | Vectors vs demographics when every rater rates every item (DICES-350) | Taste and strictness rooms beat demographic rooms (5.3 vs 14.8) |
| 5 | `t5_pickapic.py` | Does a vector predict visual taste on new prompts? (Pick-a-Pic) | No |
| 6 | `t6_global_opinions.py` | Fine-tune on real country answers vs prompt a model to play a country | Fine-tuning halves the miss (10.7 → 5.2); a tuned 4B beats a prompted 9B |
| 7 | `modal_app.py::run_int8` | Cost of a noise-masked int8 matmul at 9B shapes | Kept the answers; too slow unfused |
| 8 | `t8_para.py` | Visual taste against a rich profile (Big Five, art experience) | Vectors add nothing |
| 9 | `t9_scale_vs_taste.py` | How much of a vector's gain is just how harshly someone rates? | 75–89% of it |

**One general model, and how it compares (tests 10–17)**

| Test | Script | Question | What we found |
|---|---|---|---|
| 10 | `t10_general.py` | One model for opinions, norms and taste, or one per domain? | One general model matches the specialists |
| 11 | `t11_twin_transfer.py` | Does a person's vector carry across parts of life? (Twin-2K-500) | No: about 1% vs 14% in-domain |
| 12 | `t12_frontier.py` | Tuned small model vs prompted 27B models | Tuned 4B wins on norms and taste; ties on public polls |
| 13 | `t13_openrouter.py` | The same, against API models | Same pattern |
| 14 | `t14_data.py` | Five domains of training data, benchmark held out | Data for tests 15+ |
| 15 | `t15_scale.py` | More data, newer and bigger models | 27B was 2–5× worse with this recipe; bigger isn't automatically better |
| 16 | `modal_app.py::run_base` | Base vs chat models, gentler training | Settings matter more than base vs chat; LFM3 fails to load |
| 17 | `modal_app.py::run_fix` | Why did "who disagrees" collapse on norms? | Two populations shared one group name; fixed (split 0.31) |

**The recipe and the release (tests 18–26)**

| Test | Script | Question | What we found |
|---|---|---|---|
| 18 | `modal_app.py::run_sweep` | Schedule, rank, rebalancing, checkpoint choice | Warmup + cosine, rank 64, best-of-checkpoints on a val split |
| 19 | `t19_data.py` | Three new open datasets for the weak spots | Hate speech, offensiveness and reply preferences all help |
| 20 | `modal_app.py::run_data_sweep` | Which data mix? | Mix B: US-only norms, the three new sets, opinions 2× |
| 21 | `modal_app.py::run_final` | Mix B on 4B and 9B | **LGM-1** = the 9B. Lower miss than the 4B on most domains, not all; 16% lower on OpinionQA (test 22) |
| 22 | `t22_opinionqa.py` | An outside benchmark: 11,090 Pew ATP rooms | Frontier models win (they've read Pew's crosstabs) |
| 23 | `t23_private.py` | Frontier models on judgments nobody publishes | LGM-1 wins by 1.2–6× |
| 24 | `t24_people.py` | Model people instead of rooms; also retrieval, full fine-tuning, JSD loss | From demographics: nothing. From 6 of a person's own past answers: best on offensiveness. Full fine-tuning lost 7 of 8 |
| 25 | `t25_preds.py`, `t25_score.py` | Plain-language accuracy for every model | LGM-1 9.4 points off per option; top answer 80% |
| 26 | `t26_jev.py` | A calibrated decision model (Jev 1.14) | 19.9 points off, behind every frontier model |
| 27 | `t25_preds.py` (reasoning set to minimal) | The flagships: Claude Opus 5.5, GPT-6.1 Sol, Gemini 4 Argon | Best frontier model per domain: 12.5 points off, 73% top answer. Opus wins world opinion |

**Getting more from the same data (tests 28–29): all within seed noise**

| Test | Script | Question | What we found |
|---|---|---|---|
| 28 | `t28_data.py`, `modal_app.py::run_t28` | Rooms for pairs of traits, an ordinal loss, a contrast loss, shuffled options with test-time averaging | No gain beyond noise (about 0.25 miss); contrast loss hurts |
| 29 | `t29_probe.py`, `t29_score.py` | Hidden-state probes; composing two groups' answers | A linear probe on the untuned base gets about 77% of fine-tuning's gain; composing groups equals asking directly |

The conclusion of 28–29 is in the model card: the recipe is saturated on these 50,000 rooms, and the next gains
need new data.

**Checks after training (tests 30–32, 10 November 2026)**

| Test | Script | Question | What we found |
|---|---|---|---|
| 30 | `t30_worth_n.py` | How many real respondents is one LGM-1 prediction worth? | 2 (reply quality) to 33 (decisions), pooled; an even split is worth 1 to 5 |
| 31 | `t31_who_disagrees.py` | Who-disagrees on every domain that allows it, with intervals | 0.13 (hate speech) to 0.56 (decisions); 0.32 on safety norms |
| 32 | `t32_tasks.py`, `t32_score.py` | Do Claude Fable 5.2 and Opus 5.5, reasoning fully, beat LGM-1 on unpublished judgments? (800 rooms) | No: 12.0 and 12.6 points off against 9.3. LGM-1 loses only world opinion; film taste ties with Fable |

The fresh-poll test, where the frontier models do win, is in [`../live/`](../live/).

Note on `results/t29_probe.json` and `t29_probe_smoke.json`: the question text was removed on 2026-11-29 and
replaced by a short hash per row, because the source datasets hold real people's messages that can carry
personal details. Sources, groups, answer shares and predictions are unchanged, and `t29_score.py` reads none of
the removed text.

## Running them

```sh
uv venv .venv --python 3.11
uv pip install --python .venv/bin/python numpy pandas scikit-learn pyarrow sentence-transformers modal
```

Data lives outside git, in `experiments/data/` (or wherever `LGM_DATA` points). Each data script's docstring
lists its sources and where to put them; `t14_data.py`, `t19_data.py`, `t24_people.py` and `t28_data.py` build the
training rows from them.

The benchmark (14,852 rooms) is rebuilt from the downloaded sources by one script, and LGM-1's per-room
predictions are committed in [`../results/preds/`](../results/preds/) (its README covers room ids and regenerating them):

```sh
.venv/bin/python ../scripts/build_bench.py fetch    # the nine sources, into data/
.venv/bin/python ../scripts/build_bench.py build    # data/bench/rooms.jsonl (runs t10, t14, t19, t22's builders)
.venv/bin/python ../scripts/build_bench.py sub      # data/bench_sub800.jsonl, 100 rooms per unpublished domain, and a blind twin
.venv/bin/python t30_worth_n.py data/bench/rooms.jsonl ../results/preds/lgm-1.json        # test 30: worth N respondents
.venv/bin/python t31_who_disagrees.py data/bench/rooms.jsonl ../results/preds/lgm-1.json  # test 31: who disagrees, with intervals
```

```sh
.venv/bin/python t1_movielens.py                         # CPU tests: minutes each
.venv/bin/python -m modal run modal_app.py::run_final    # GPU jobs on Modal, one entrypoint per test
OPENROUTER_API_KEY=... .venv/bin/python t25_preds.py <rooms.jsonl> <model> <out.json>
```

GPU spend for all 29 tests was about $150 on Modal (H100s and L40Ses) and a few dollars of API calls.

Choices fixed before looking at test data: the benchmark questions (held out of every training set), LoRA rank,
ridge strengths, and the slope that turns rating gaps into choice probabilities (1.4).
