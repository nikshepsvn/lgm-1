"""Test 31: who disagrees, for LGM-1 on every domain where one question is put to several groups.

The repo's split metric, unchanged: per question, the correlation across groups between the predicted and the
real share choosing the first option, averaged over questions.
  unpublished domains  t6_global_opinions.score (test 21's `country_split_corr`): all of a question's groups
                       together, questions with 5+ groups whose real first-option share varies (std > 0.02)
  US polls             t22_opinionqa.score: per question and trait (the five income bands, the parties...),
                       3+ groups, the same variation filter; one correlation per (question, trait)
A 95% interval comes from resampling questions (for US polls, questions with all their traits) 2,000 times.
Domains with one group per question (reply quality) or too few questions with a split get no figure.

Run: .venv/bin/python t31_who_disagrees.py <rooms.jsonl> <preds.json>
"""
import json
import sys

import numpy as np
import pandas as pd

from common import save

BOOT, SEED = 2000, 0


def corrs_by_question(df: pd.DataFrame, by: list[str], min_groups: int) -> pd.DataFrame:
    """One row per correlation: the question it belongs to and r (the filters of t6.score / t22.score)."""
    out = []
    for key, g in df.groupby(by):
        if len(g) >= min_groups and g.t0.std() > 0.02 and g.p0.std() > 1e-6:
            out.append({"q": key[0] if isinstance(key, tuple) else key, "r": g.p0.corr(g.t0)})
    return pd.DataFrame(out, columns=["q", "r"])


def bootstrap(c: pd.DataFrame) -> list[float]:
    per_q = [g.r.to_numpy() for _, g in c.dropna().groupby("q")]
    g = np.random.default_rng(SEED)
    means = [np.mean(np.concatenate([per_q[i] for i in g.integers(len(per_q), size=len(per_q))])) for _ in range(BOOT)]
    return [round(float(np.percentile(means, 2.5)), 3), round(float(np.percentile(means, 97.5)), 3)]


def domain(rows: list[dict], preds: dict, uspolls: bool, min_groups: int) -> dict:
    # A question is its text plus its options: every film-taste room shares one text, and t6.score's
    # text-only key lumped all 600 film pairs into one "question" (test 21's taste split rests on 1).
    df = pd.DataFrame({"q": [r["question"] + "|" + json.dumps(r["options"]) for r in rows],
                       "trait": [r.get("trait", "") for r in rows],
                       "p0": [preds[r["id"]][0] for r in rows], "t0": [r["dist"][0] for r in rows]})
    c = corrs_by_question(df, ["q", "trait"] if uspolls else ["q"], min_groups)
    if c.r.notna().sum() < 3:
        return {"who_disagrees": None, "questions": int(c.q.nunique()), "note": "fewer than 3 questions with a split"}
    return {"who_disagrees": round(float(np.nanmean(c.r)), 3), "ci95": bootstrap(c),
            "questions": int(c.dropna().q.nunique()), "correlations": int(c.r.notna().sum())}


def main() -> None:
    rooms_path, preds_path = sys.argv[1:3]
    rooms = [json.loads(line) for line in open(rooms_path)]
    preds = json.load(open(preds_path))
    result = {"metric": "mean over questions of corr(pred, real) of the first option's share across groups", "domains": {}}
    for src in dict.fromkeys(r["source"] for r in rooms):
        rows = [r for r in rooms if r["source"] == src]
        us = src == "uspolls"
        result["domains"][src] = {"repo_metric": domain(rows, preds, us, 3 if us else 5)}
        if not us:
            # The benchmark samples 500-600 rooms from each domain's held-out rows, so most offense and prefs
            # questions keep only 2-4 of their groups; 3+ groups (t22's rule) shows more of them. Labelled apart.
            result["domains"][src]["min_3_groups"] = domain(rows, preds, False, 3)
        print(src, result["domains"][src], flush=True)
    print(save("t31_who_disagrees", result))


if __name__ == "__main__":
    main()
