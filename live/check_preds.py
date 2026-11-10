"""Check a prediction file against the subsample before it is scored: every room answered once, right length, sums to 1.

Run: python3 live/check_preds.py live/preds_sub/*.json
Rows that are slightly off (rounding) are renormalised and counted; anything worse is an error, not a silent fix.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
TOLERANCE = 0.05  # a hand-written split over nine options may add to 0.97; further off than this is an error


def check(path: Path, rooms: dict[str, dict]) -> bool:
    preds: dict[str, list[float]] = json.loads(path.read_text())
    missing = sorted(set(rooms) - set(preds))
    extra = sorted(set(preds) - set(rooms))
    bad_len = [i for i, p in preds.items() if i in rooms and len(p) != len(rooms[i]["options"])]
    bad_sum = [i for i, p in preds.items() if i in rooms and abs(sum(p) - 1) > TOLERANCE]
    negative = [i for i, p in preds.items() if any(x < 0 for x in p)]
    nudged = sum(1 for i, p in preds.items() if i in rooms and 1e-6 < abs(sum(p) - 1) <= TOLERANCE)
    # How much the model varies its answer across groups of one question: zero would mean it ignored the groups.
    by_q: dict[str, list[list[float]]] = {}
    for i, room in rooms.items():
        if i in preds and len(preds[i]) == len(room["options"]):
            by_q.setdefault(room["qid"], []).append(preds[i])
    flat = sum(1 for ps in by_q.values() if len(ps) > 1 and all(p == ps[0] for p in ps))
    ok = not (missing or extra or bad_len or bad_sum or negative)
    print(f"{path.stem}: {len(preds)} ids, missing {len(missing)}, extra {len(extra)}, wrong length {len(bad_len)}, "
          f"sum off {len(bad_sum)}, negative {len(negative)}, renormalised {nudged}, questions with identical splits for every group {flat}"
          f" -> {'OK' if ok else 'FAIL'}")
    for label, ids in (("missing", missing), ("wrong length", bad_len), ("sum off", bad_sum)):
        if ids:
            print("   ", label, ids[:8])
    if ok and nudged:
        fixed = {i: [x / sum(p) for x in p] for i, p in preds.items()}
        path.write_text(json.dumps(fixed))
    return ok


def main() -> None:
    rooms = {r["id"]: r for r in map(json.loads, (HERE / "sub400.jsonl").open())}
    results = [check(Path(p), rooms) for p in sys.argv[1:]]
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    main()
