"""The three scores and "who disagrees", with bootstrap intervals over questions. Shared by live/score.py and
study/score.py.

Per room (same definitions as experiments/t25_score.py):
  points off  mean absolute gap per option, in percentage points
  top answer  on rooms whose real top option leads by 5+ points: does the model pick it (%)
  miss        100 x Jensen-Shannon divergence (log base 2, as experiments/t6_global_opinions.py)
A room with no usable prediction counts as an even split and is reported as "unparsed".

Who disagrees, per question and breakdown (trait) with groups on the same question:
  corr        experiments/t22_opinionqa.py's measure: across the trait's groups (3 or more), the correlation of
              predicted and real share choosing the first option; questions where the real share barely moves
              (sd <= 2 points) or the prediction is constant are skipped. Averaged over question x trait.
  direction   on the option whose real share differs most across the trait's groups: of all group pairs whose
              real gap is 5+ points, the % where the predicted gap points the same way.
  size        on those pairs, total predicted gap / total real gap. 1 = right size, below 1 = groups placed closer
              together than they are.
Intervals: 95% percentile bootstrap over questions (2,000 resamples, fixed seed).
"""
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

BOOT = 2000
SEED = 0


def jsd(p: np.ndarray, q: np.ndarray) -> float:
    m = (p + q) / 2
    kl = lambda a, b: float(np.sum(np.where(a > 0, a * np.log2(np.clip(a, 1e-12, None) / np.clip(b, 1e-12, None)), 0)))
    return (kl(p, m) + kl(q, m)) / 2


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in open(path)]


def to_vector(pred: object, options: list[str]) -> np.ndarray | None:
    """A prediction is a list aligned with the options or a {option: share} dict; anything else is unusable."""
    if isinstance(pred, dict):
        pred = [pred.get(o) for o in options]
    if not isinstance(pred, list) or len(pred) != len(options):
        return None
    try:
        v = np.asarray(pred, float)
    except (TypeError, ValueError):
        return None
    if not np.all(np.isfinite(v)) or v.min() < 0 or v.sum() <= 0:
        return None
    return v / v.sum()


def room_scores(rooms: list[dict], preds: dict) -> dict[str, np.ndarray]:
    off, miss, top, clear, unparsed, p0 = [], [], [], [], [], []
    for r in rooms:
        t = np.asarray(r["shares"], float)
        p = to_vector(preds.get(r["id"]), r["options"])
        unparsed.append(p is None)
        if p is None:
            p = np.full(len(t), 1 / len(t))
        off.append(100 * np.mean(np.abs(p - t)))
        miss.append(100 * jsd(p, t))
        s = np.sort(t)
        clear.append(s[-1] - s[-2] >= 0.05)
        top.append(float(np.argmax(p) == np.argmax(t)))
        p0.append(p)
    return {"off": np.array(off), "miss": np.array(miss), "top": np.array(top), "clear": np.array(clear),
            "unparsed": np.array(unparsed), "pred": p0}


def disagreement_units(rooms: list[dict], pred: list[np.ndarray]) -> list[dict]:
    """One unit per (question, trait) with 2+ groups: the per-unit corr and pairwise gap sums."""
    by_unit: dict[tuple, list[int]] = defaultdict(list)
    for i, r in enumerate(rooms):
        if r["trait"] != "all":
            by_unit[(r["qid"], r["trait"])].append(i)
    units = []
    for (qid, trait), idx in by_unit.items():
        if len(idx) < 2:
            continue
        real = np.array([rooms[i]["shares"] for i in idx], float)
        prd = np.array([pred[i] for i in idx], float)
        units.append({"qid": qid, "trait": trait, "corr": _corr(real[:, 0], prd[:, 0]), **_gaps(real, prd)})
    return units


def _corr(t0: np.ndarray, p0: np.ndarray) -> float | None:
    if len(t0) < 3 or t0.std() <= 0.02 or p0.std() <= 1e-6:
        return None
    return float(np.corrcoef(t0, p0)[0, 1])


def _gaps(real: np.ndarray, prd: np.ndarray) -> dict:
    k = int(np.argmax(real.max(0) - real.min(0)))  # the option that divides these groups most
    same, pairs, pred_gap, real_gap = 0, 0, 0.0, 0.0
    for a in range(len(real)):
        for b in range(a + 1, len(real)):
            dt, dp = real[a, k] - real[b, k], prd[a, k] - prd[b, k]
            if abs(dt) >= 0.05:
                pairs += 1
                same += int(np.sign(dp) == np.sign(dt))
                pred_gap += abs(dp)
                real_gap += abs(dt)
    return {"pairs": pairs, "same": same, "pred_gap": pred_gap, "real_gap": real_gap}


def score(rooms: list[dict], preds: dict, rng_seed: int = SEED) -> dict:
    """Point estimates plus bootstrap 95% intervals (resampling questions) for every score."""
    sc = room_scores(rooms, preds)
    units = disagreement_units(rooms, sc["pred"])
    qids = sorted({r["qid"] for r in rooms})
    room_q = defaultdict(list)
    for i, r in enumerate(rooms):
        room_q[r["qid"]].append(i)
    unit_q = defaultdict(list)
    for u in units:
        unit_q[u["qid"]].append(u)
    point = _summary_idx(sc, np.arange(len(rooms)), units)
    rng, draws = np.random.default_rng(rng_seed), defaultdict(list)
    for _ in range(BOOT):
        pick = rng.choice(len(qids), len(qids), replace=True)
        idx = np.concatenate([room_q[qids[j]] for j in pick])
        sel_units = [u for j in pick for u in unit_q[qids[j]]]
        for k, v in _summary_idx(sc, idx, sel_units).items():
            if v is not None:
                draws[k].append(v)
    out = {k: {"value": None if v is None else round(v, 3),
               "ci95": [round(float(np.percentile(draws[k], 2.5)), 3), round(float(np.percentile(draws[k], 97.5)), 3)]
               if draws[k] else None} for k, v in point.items()}
    out["rooms"], out["questions"] = len(rooms), len(qids)
    out["clear_rooms"], out["unparsed"] = int(sc["clear"].sum()), int(sc["unparsed"].sum())
    out["who_units"] = len(units)
    out["who_corr_units"] = sum(u["corr"] is not None for u in units)
    out["who_pairs"] = sum(u["pairs"] for u in units)
    return out


def _summary_idx(sc: dict, idx: np.ndarray, unit_sel: list[dict]) -> dict:
    """All scores over a list of room indices (in a bootstrap draw, rooms repeat when their question repeats)."""
    clear = idx[sc["clear"][idx]]
    corrs = [u["corr"] for u in unit_sel if u["corr"] is not None]
    pairs = sum(u["pairs"] for u in unit_sel)
    return {"points_off": float(sc["off"][idx].mean()), "top_answer": 100 * float(sc["top"][clear].mean()) if len(clear) else None,
            "miss": float(sc["miss"][idx].mean()), "who_corr": float(np.mean(corrs)) if corrs else None,
            "who_direction": 100 * sum(u["same"] for u in unit_sel) / pairs if pairs else None,
            "who_size": sum(u["pred_gap"] for u in unit_sel) / sum(u["real_gap"] for u in unit_sel) if pairs else None}


def even_split(rooms: list[dict]) -> dict:
    return {r["id"]: [1 / len(r["options"])] * len(r["options"]) for r in rooms}


def fmt(s: dict) -> str:
    def f(k: str, d: int = 1) -> str:
        v = s[k]
        if v["value"] is None:
            return f"{k} n/a"
        ci = f" [{v['ci95'][0]:.{d}f}, {v['ci95'][1]:.{d}f}]" if v["ci95"] else ""
        return f"{k} {v['value']:.{d}f}{ci}"
    return " | ".join([f("points_off"), f("top_answer"), f("miss", 2), f("who_corr", 2), f("who_direction"), f("who_size", 2)])
