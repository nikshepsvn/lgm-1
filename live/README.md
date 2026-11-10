# Fresh polls: a test no model can have seen

The usual complaint about LGM-1's benchmark is leakage: its test questions come from public datasets that a
model may have read. This folder is the answer to that. Every room here comes from a poll whose results were
**first published after 2026-10-29**, the day LGM-1 finished training. Neither LGM-1 nor any model trained before
that date can contain these answers.

"Fresh" means first publication, not fieldwork. Most rooms were fielded in the last two weeks; one More in Common
table set (Google DeepMind's four-country survey of workers) and the Pew charts were fielded months earlier and only
released now. Results are reported both ways.

## What is in it (built 2026-11-10)

| Pollster | Documents | Questions | Rooms | Published | Fieldwork | Groups |
|---|---:|---:|---:|---|---|---|
| Opinium (UK) | 3 table sets | 144 | 2,867 | Oct 31 - Nov 7 | Oct 28 - Nov 6 | sex, age, region, 2024 vote, EU vote |
| More in Common (UK; one 4-country set) | 8 table sets | 135 | 2,625 | Nov 2 - Nov 10 | May 21 - Jun 11 (DeepMind), Oct 28 - Nov 9 | sex, age, region, degree, 2024 vote; UK/US/Denmark/India |
| Emerson College Polling (US, Kansas) | 2 polls | 13 | 313 | Oct 30 | Oct 24 - 28 | party, 2024 vote, race, age, education, sex, region |
| Pew Research Center (US) | 4 short reads | 7 | 41 | Nov 2 - Nov 6 | May - Sep 2026 | party, LGBTQ, age x party |
| **Total** | 17 | **299** | **5,846** | Oct 30 - Nov 10 | | |

Topics: AI and work, the UK budget, immigration, EU relations, energy, news attention, approval of leaders,
voting intention, AI chatbots, data centres, nuclear power, trust in news, online life. About half is politics.

Files:
- `rooms.jsonl`: one row per room: `id`, `qid` (the question), `source`, `doc`, `source_url` (the publishing page),
  `file_url`, `publish_date`, `field_start`, `field_end`, `fresh_fieldwork`, `population`, `question`, `options`,
  `group`, `trait`, `shares` (real, renormalised), `dk_share` (removed don't-know share), `n`, `n_kind`, `complement`.
  Facts only: question wording, numbers, links. No article text.
- `rooms_blind.jsonl`: the same rooms with only `id`, `question`, `options`, `group`. Hand this to other models.
- `preds/lgm-1.json`: LGM-1's shares per room id, in each room's option order.
- `results.json`: all scores below with intervals. `collect_log.json`: what was read and what was dropped, per document.

## Results

LGM-1 (the released adapter, `adapters/qwen3.5-9b-base-t18-mix-b-9b/chosen`, exact prompt from `lgm/predict.py`),
against an even split. Brackets are 95% bootstrap intervals over questions.

| Slice | Rooms | Points off: LGM-1 · even | Top answer right: LGM-1 · even | Miss: LGM-1 · even |
|---|---:|---|---|---|
| **All fresh polls** | 5,846 | **10.2** [9.6, 10.8] · 13.2 | **57%** [52, 62] · 26% | **4.8** [4.3, 5.2] · 7.2 |
| Opinium | 2,867 | 10.8 · 14.3 | 59% · 35% | 4.5 · 6.6 |
| More in Common | 2,625 | 9.4 · 11.9 | 54% · 15% | 4.9 · 7.4 |
| Emerson | 313 | 11.0 · 13.8 | 56% · 34% | 7.0 · 10.5 |
| Pew | 41 | 10.7 · 17.8 | 85% · 69% | 1.4 · 3.8 |
| Fieldwork ended Oct 1 or later | 5,613 | 10.3 · 13.3 | 57% · 26% | 4.8 · 7.1 |
| Older fieldwork, released now | 233 | 7.6 · 11.9 | 59% · 34% | 3.6 · 7.6 |

(The even split's "top answer" is the first option, a tie-break artifact, as in `experiments/t25_score.py`.)

**Who disagrees** (does it get the gaps between groups on the same question right):

| Slice | Correlation (t22 measure) | Direction right (pairs 5+ pts apart) | Size of gaps (predicted / real) |
|---|---|---|---|
| All fresh polls | 0.37 [0.32, 0.42] (707 question x trait units) | 62% [59, 65] of 8,592 pairs | 0.23 [0.21, 0.25] |
| Recent fieldwork only | 0.34 [0.29, 0.40] | 61% [59, 64] | 0.22 [0.19, 0.24] |
| DeepMind 4-country (older fieldwork) | 0.80 [0.68, 0.88] | 86% [81, 92] | 0.65 [0.52, 0.82] |

**Reading it.** LGM-1 beats an even split everywhere, but not by a lot: 10.2 points off per option against 13.2.
It picks the top answer 57% of the time on rooms with a clear winner. On differences between groups it is weak:
it gets the direction of a gap right 62% of the time (a coin flip gets 50%) and draws gaps about a quarter of
their real size. That is the README's "compresses group differences" limit, stronger here, on UK subgroups and
party splits it never trained on. It does much better between countries (0.80), the one kind of split its training
data (GlobalOpinionQA) covers well. These numbers are not directly comparable with the OpinionQA row in the main
README (different questions and groups). Four frontier models on a sample of this set are scored further down.

Caveats: the bootstrap treats weekly repeats of a tracker question as separate questions; More in Common and Opinium
are both UK online panels; group wordings follow the training data where possible but some are new to LGM-1
("adults in Britain who voted Reform UK in 2024", "workers in Denmark"); Emerson and Opinium samples are likely or
registered voters, written as adults (the true population is in each row's `population`).

## How rooms are made (same rules for every source)

- **Don't know**: answers like don't know, not sure, prefer not to say, can't remember, n/a and skipped are removed
  and the rest renormalised to 100%. The removed share is kept as `dk_share`. A room where over half answered that
  way is dropped. "Neither ... nor" and "I would not vote" are real answers and stay.
- **Net rows** (totals, "Net", More in Common's summary rows above a grid) are not options.
- **Multi-select questions** (options summing to over 106%) are dropped whole: they are not one split.
- **Sub-sample questions** (asked only of some respondents, e.g. those who did a retraining course) are dropped,
  because naming the room after the whole group would be wrong. Split-sample A/B halves stay.
- 2-10 options; groups under 50 respondents dropped; a blank cell drops the room. Columns with no group meaning
  (current vote intention, 2019 vote, pooled-country columns) are skipped. All drops are counted in `collect_log.json`.
- Pew charts mostly show one answer per group, so only seven questions qualify. Two of them publish one side of a
  two-way question; the other side is 100 minus it (the 1-2% who did not answer fold into it; `complement: true`).

## Scoring

`python live/score.py` scores every file in `preds/` (or the files you name) and writes `results.json`.
A prediction file is `{room id: [share per option]}` or `{room id: {option: share}}`; anything missing or malformed
counts as an even split and is reported as unparsed. Adding a model needs no code change: drop its file in `preds/`.

- **Points off**: mean gap per option in percentage points. **Top answer right**: on rooms where the real top option
  leads by 5+ points. **Miss**: 100 x Jensen-Shannon divergence. All as in `experiments/t25_score.py`.
- **Who disagrees**: per question and breakdown (age bands, regions, past vote...): (1) the correlation across groups
  of predicted and real share choosing the first option, as in `experiments/t22_opinionqa.py` (3+ groups, skipped
  when the real share barely moves); (2) on the option that divides those groups most, the share of group pairs
  5+ points apart where the prediction points the same way; (3) total predicted gap over total real gap.
- Intervals: 2,000 bootstrap resamples of questions, fixed seed.

## Forward mode (`pending/`)

No usable pollster publishes questions before their results, so there is nothing truly "in the field" to predict.
The honest substitute: **weekly trackers**. `pending/2026-11-10.jsonl` holds 423 rooms (17 questions) that More in
Common and Opinium asked with identical wording, options and groups in both of their last two weekly waves: voting
intention, leader approval and job ratings, best prime minister. Their next waves (fieldwork after 2026-11-10) are
not out. LGM-1's predictions are saved now; LGM-1 has no notion of time, so they equal its predictions for the latest
wave. Other models can add theirs under `predictions` before the results appear.

When the next tables are out: add them to `sources.py`, run `build.py`, then
`python live/pending.py score live/pending/2026-11-10.jsonl live/rooms.jsonl` (only rooms published after the
pending date are matched; rows are matched on question, group and option set and reordered to the new order).

## Adding a day

1. Find tables first published after the last build. Check the source's robots.txt and terms (see below).
2. Add a `Doc` to `sources.py`: file URL, publishing page, publication date (release date, or the file's upload
   date), fieldwork dates, population, and which parser reads it (`emerson`, `mic`, `opinium`, `pew`). A new
   pollster needs a parser in `parse.py` that returns `Table`s, and its column names in `groups.py`.
3. `python live/build.py` (downloads into `live/.cache/`, 3-10 s apart, then rebuilds both rooms files).
4. Predict: `python live/lgm_run.py inputs`, then
   `modal run scripts/showcase_modal.py --rooms live/.cache/lgm_inputs.jsonl --out live/.cache/lgm_raw.json`,
   then `python live/lgm_run.py split`. Room ids are stable hashes, so old predictions stay valid.
5. `python live/score.py`.

Needs `openpyxl` and `numpy` (any recent version).

## Sources and their terms (checked 2026-11-10)

Used:
- **Emerson College Polling**: robots.txt allows all (crawl delay 10 s, honoured); no terms beyond a privacy policy.
  Crosstabs are the Google Sheets linked from each release; read via the site's WordPress JSON listing.
- **More in Common UK**: robots.txt allows all; tables published under British Polling Council rules; no terms of
  use restricting reuse.
- **Opinium**: robots.txt allows all; the site terms cover panel members only; tables published under BPC rules.
- **Pew Research Center**: robots.txt sets `Content-Signal: ai-input=yes` and allows the `.md` extraction endpoints
  listed in its llms.txt; that is what we read.

Skipped:
- **YouGov** (US daily questions, Economist/YouGov, UK trackers): its public-data licence forbids bots or scripts
  extracting its data and any automated data mining without written permission. Not used, though it has the best
  crosstabs. Worth asking YouGov for permission: it would add thousands of rooms a week.
- **Ipsos** (incl. Reuters/Ipsos): site terms forbid downloading or reproducing anything without written permission.
- **Gallup**: robots.txt lets AI agents read PDFs only; no post-10-29 crosstabs found.
- **Quinnipiac**: no release after 2026-10-21. **Marquette**: site timed out; latest crosstabs predate the window.
- Not checked in the time available: AP-NORC, Marist, CNN/SSRS, Fox, NYT/Siena, Data for Progress, Deltapoll,
  BMG, Survation, Find Out Now, Freshwater, Angus Reid, Essential (AU). Several publish full tables.

## Other models on the same polls (10 November 2026)

`subsample.py` draws 40 whole questions at random (seed 0; 16 Opinium, 16 More in Common, 5 Emerson, 3 Pew), each
with up to ten of its groups: 393 rooms in `sub400.jsonl`. Four Claude models answered the blind version
(`sub400_task.json`) as Claude Code subagents, told to use no search and no file but the task file, and to write
their own estimate for every room. That rule was an instruction, not a sandbox. They read all the groups for a
question together; LGM-1 sees one group at a time. Their answers are in `preds_sub/`, checked by `check_preds.py`
(one Opus row summed to 0.97 and was renormalised), and scored into `results_sub400.json` by:

    python3 live/score.py live/preds_sub/*.json --rooms live/sub400.jsonl --out live/results_sub400.json

| Model | Points off | Top answer right | Miss | Who disagrees: correlation | Direction right | Gap size, predicted / real |
|---|---|---|---|---|---|---|
| Claude Fable 5.2 | 6.8 [5.3, 8.6] | 78% | 2.3 | 0.62 | 77% | 0.72 |
| Claude Opus 5.5 | 7.4 [5.9, 9.3] | 70% | 2.9 | 0.59 | 78% | 0.68 |
| Claude Sonnet 5.5 | 8.1 [6.5, 9.9] | 71% | 3.5 | 0.66 | 74% | 0.65 |
| Claude Haiku 5.5 | 8.3 [7.0, 9.8] | 69% | 3.1 | 0.53 | 70% | 0.64 |
| LGM-1 | 9.2 [8.2, 10.4] | 59% | 4.7 | 0.44 | 66% | 0.24 |
| Even split | 13.2 [11.6, 15.0] | 28% | 8.1 | – | – | – |

Every Claude model is closer than LGM-1 on fresh polls, and all of them are far better at the size of the gaps
between groups. Forty questions is a small sample: Fable's lead over LGM-1 is clear, the order among the Claude
models is not. Only Opinium is close (LGM-1 8.3, Fable 8.6, Opus 9.8, Sonnet 10.8 points off).

