"""Test 32, step 2: do frontier models that reason fully beat LGM-1 on the judgments nobody publishes?

The 2026-10 benchmark (test 27) ran the flagships through their APIs at minimal reasoning, one room per call.
Here Claude Fable 5.2 and Claude Opus 5.5 answer a fixed, seeded subsample (100 rooms from each of the eight
unpublished domains) with their reasoning on, reading each question once with all its groups. They ran as Claude
Code subagents told to use no search and no file but the blind task file; that rule was an instruction, not a
sandbox, and the write-up says so. Scores are the same three as test 25, with a bootstrap interval over rooms and
a paired interval for each model's gap to LGM-1.

Run: experiments/.venv/bin/python experiments/t32_score.py   (needs data/bench_sub800.jsonl from scripts/build_bench.py sub)
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))

import t25_score  # noqa: E402
from common import save  # noqa: E402

DATA = HERE / "data"
PREDS = HERE / "results" / "t32_preds"  # answers keyed by room id; the rooms themselves stay out of git
TOLERANCE = 0.05  # a hand-written split may add to 0.97; further off than this is an error
RESAMPLES = 10_000


def load_parts(model: str, rooms: dict[str, dict]) -> tuple[dict[str, list[float]], dict[str, int]]:
    """Merge a model's part files; count what had to be fixed instead of hiding it."""
    merged: dict[str, list[float]] = {}
    for path in sorted(PREDS.glob(f"{model}.part*.json")):
        merged.update(json.loads(path.read_text()))
    issues = {"missing": 0, "wrong_length": 0, "sum_off": 0, "renormalised": 0, "extra": len(set(merged) - set(rooms))}
    clean: dict[str, list[float]] = {}
    for room_id, room in rooms.items():
        p = merged.get(room_id)
        if p is None:
            issues["missing"] += 1
        elif len(p) != len(room["options"]) or min(p) < 0:
            issues["wrong_length"] += 1
        elif abs(sum(p) - 1) > TOLERANCE:
            issues["sum_off"] += 1
        else:
            issues["renormalised"] += int(abs(sum(p) - 1) > 1e-6)
            clean[room_id] = [x / sum(p) for x in p]
    return clean, issues  # rooms left out are scored as an even split by t25_score.metrics


def points_off(room: dict, preds: dict[str, list[float]]) -> float:
    truth = np.asarray(room["dist"], float)
    p = np.asarray(preds.get(room["id"], [1 / len(truth)] * len(truth)), float)
    return float(100 * np.mean(np.abs(p - truth)))


def interval(values: np.ndarray, rng: np.random.Generator) -> list[float]:
    idx = rng.integers(0, len(values), size=(RESAMPLES, len(values)))
    means = values[idx].mean(axis=1)
    return [round(float(np.percentile(means, 2.5)), 2), round(float(np.percentile(means, 97.5)), 2)]


def summarise(rows: list[dict], models: dict[str, dict[str, list[float]]], rng: np.random.Generator) -> dict:
    out: dict[str, dict] = {}
    lgm_off = np.array([points_off(r, models["LGM-1"]) for r in rows])
    for name, preds in models.items():
        off = np.array([points_off(r, preds) for r in rows])
        out[name] = t25_score.metrics(rows, preds) | {"points_off_ci": interval(off, rng)}
        if name != "LGM-1":
            # Paired: the same rooms for both models, so the gap's interval is far tighter than two separate ones.
            out[name]["minus_lgm"] = round(float((off - lgm_off).mean()), 2)
            out[name]["minus_lgm_ci"] = interval(off - lgm_off, rng)
    return out


def main() -> None:
    rows = [json.loads(line) for line in (DATA / "bench_sub800.jsonl").open()]
    rooms = {r["id"]: r for r in rows}
    lgm_all: dict[str, list[float]] = json.loads((HERE.parent / "results" / "preds" / "lgm-1.json").read_text())
    models: dict[str, dict[str, list[float]]] = {"LGM-1": {i: lgm_all[i] for i in rooms}}
    issues: dict[str, dict[str, int]] = {}
    for model, label in (("claude-fable-5.2", "Claude Fable 5.2 (reasoning on)"), ("claude-opus-5.5", "Claude Opus 5.5 (reasoning on)")):
        models[label], issues[label] = load_parts(model, rooms)
    models["Even split"] = {i: [1 / len(r["options"])] * len(r["options"]) for i, r in rooms.items()}

    rng = np.random.default_rng(0)
    result: dict[str, dict] = {"_issues": issues, "_rooms": len(rows)}
    for src, name in t25_score.DOMAINS.items():
        domain_rows = [r for r in rows if r["source"] == src]
        if domain_rows:
            result[name] = summarise(domain_rows, models, rng)
    result["All eight unpublished domains"] = summarise(rows, models, rng)
    for name, block in result.items():
        if name.startswith("_"):
            continue
        print(name)
        for model, m in block.items():
            gap = f" | vs LGM-1 {m['minus_lgm']:+.2f} {m['minus_lgm_ci']}" if "minus_lgm" in m else ""
            print(f"  {model:34s} off {m['points_off']:5.2f} {m['points_off_ci']} | top {m['top_answer']:5.1f} | miss {m['miss']:5.2f} | unparsed {m['unparsed']}{gap}")
    print("issues", issues)
    print("saved", save("t32_reasoning_frontier", result))


if __name__ == "__main__":
    main()
