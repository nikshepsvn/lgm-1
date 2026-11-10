# Study: how people judge AI agents acting for them

**Status: prepared, not run.** Nobody has been recruited or paid. The predictions in `preds/lgm-1.json` were saved
on 2026-11-10, before any data exists, and are the pre-registered predictions.

**Why.** LGM-1's admitted gap (main README, "Limits") is judgments about AI agents acting on someone's behalf: its
answers there are near even and barely vary by group, because none of its training data covers this. This study
collects that data once, small and cheap, and scores LGM-1's predictions against it.

## Design

- **Questions**: `questions.json`, 20 multiple-choice questions (2-4 options) on agents handling money, messages,
  privacy, work and family. Neutral wording, no "don't know" option (forced choice keeps rooms comparable with the
  fresh-poll test), option order as listed.
- **Groups**: `groups.json`, 8 groups worded as LGM-1 was trained: US adults aged 18-29 and 50+, US women and men,
  US liberals and conservatives, adults in Britain aged 18-34 and 50+. A person counts in every group they fit.
- **Sample: 320 adults**, online panel (Prolific or similar), quotas set with the panel's screeners:
  - US, n = 200: 100 aged 18-29 and 100 aged 50+; within each, half women and half men; across all 200, about 80
    liberal, 40 moderate and 80 conservative (self-described political views).
  - UK, n = 120: 60 aged 18-34 and 60 aged 50+, half women and half men in each.
  - Every group then has at least 60 people (rooms need 50+). Shares are unweighted; the quotas do the balancing.
- **Exclusions**, decided now: one attention check ("select 'Not at all' for this question"); fails are excluded
  and replaced. Completion under one-third of the median time is excluded. No other exclusions.

## Running it on a panel service

1. Build the survey (Qualtrics, Google Forms or the panel's own tool) with the consent screen below, the 20
   questions in a random order per person, the attention check at position 11, and four profile questions the panel
   already holds (country, age, sex, political views; prefill from the panel's screeners where possible).
2. Create two studies on the panel (US and UK) with the quotas above, a 5-minute time estimate and pay at or above
   the platform's recommended hourly rate.
3. Export one row per person: `participant_id, country, age, sex, ideology, S01 ... S20` (option text exactly as in
   `questions.json`). Delete panel IDs from the file before sharing it; keep nothing else.
4. `python study/score.py export.csv` prints and saves the scores (`study/results.json`).

**Consent wording** (first screen):

> This is a short academic survey about how people feel about AI assistants that act on someone's behalf. It takes
> about 5 minutes and has 21 multiple-choice questions. There are no right or wrong answers. We do not ask for your
> name or contact details; your answers are stored without your panel ID and reported only as group percentages.
> Taking part is voluntary and you can stop at any time. By continuing you confirm you are 18 or older and agree
> to take part.

**Estimated cost** for 320 people at 5 minutes: participant pay about $1.25 each at a $15/hour rate is $400, plus the
platform's service fee (about a third on Prolific at the time of writing; check current rates) for roughly
**$530-560 in total**. A pilot of 20 people first (about $35) catches confusing wording.

## Pre-registered scoring

The same scores as the fresh-poll test (`live/scoring.py`), on every question x group room with 50+ respondents:

1. **Points off**: mean gap per option, in percentage points. Lower is better.
2. **Top answer right**: on rooms where the real top option leads by 5+ points. Higher is better.
3. **Miss**: 100 x Jensen-Shannon divergence. Lower is better.
4. **Who disagrees**: per question and split (US age, US sex, US political views, UK age), whether the predicted gap
   between the two groups points the same way as the real one (pairs 5+ points apart), and predicted gap size over
   real gap size. (The correlation measure needs 3+ groups per split, so it does not apply here.)

Each with a 95% bootstrap interval over the 20 questions, against an even split. Stated in advance: LGM-1 succeeds
if it beats the even split on points off and its interval excludes the even split's value; on who-disagrees, if it
gets the direction right on more than half the pairs. Its saved predictions vary little between groups (largest gap
between any two groups on a question: 7 points on average), so the expected result is a modest win on level and a
weak result on group differences. Any other model scored on this study must save its predictions before the data
is collected.

## Files

- `questions.json`, `groups.json`: the instrument.
- `preds/lgm-1.json`: LGM-1's shares for all 160 question x group rooms, keyed `"S01|us_18_29"`.
- `score.py`: panel export in, scores out.
