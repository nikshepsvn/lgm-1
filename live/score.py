"""Score any number of prediction files on the fresh-poll rooms.

  python live/score.py                          # every live/preds/*.json
  python live/score.py live/preds/lgm-1.json other.json --out live/results.json

A prediction file is {room id: [share per option in the room's order]} or {room id: {option: share}}. The model
name is the file name without .json. An even split is always added as the floor. Results are reported overall,
per pollster, and split by whether fieldwork ended after 2026-10-01 (all rooms were first published after
2026-10-29; a few tables were fielded months earlier and only released now).
"""
import argparse
import json
import sys
from pathlib import Path

LIVE = Path(__file__).parent
sys.path.insert(0, str(LIVE))

from scoring import even_split, fmt, load_jsonl, score  # noqa: E402


def slices(rooms: list[dict]) -> dict[str, list[dict]]:
    out = {"Overall": rooms}
    for src in sorted({r["source"] for r in rooms}):
        out[src] = [r for r in rooms if r["source"] == src]
    out["Recent fieldwork (ended 2026-10-01 or later)"] = [r for r in rooms if r["fresh_fieldwork"]]
    out["Older fieldwork, released after 2026-10-29"] = [r for r in rooms if r["fresh_fieldwork"] is False]
    out["Fieldwork date not published"] = [r for r in rooms if r["fresh_fieldwork"] is None]
    return {k: v for k, v in out.items() if v}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("preds", nargs="*", type=Path)
    ap.add_argument("--rooms", type=Path, default=LIVE / "rooms.jsonl")
    ap.add_argument("--out", type=Path, default=LIVE / "results.json")
    args = ap.parse_args()
    rooms = load_jsonl(args.rooms)
    files = args.preds or sorted((LIVE / "preds").glob("*.json"))
    models = {p.stem: json.loads(p.read_text()) for p in files}
    models["Even split"] = even_split(rooms)
    results = {}
    for name, part in slices(rooms).items():
        results[name] = {m: score(part, preds) for m, preds in models.items()}
        print(f"\n{name}: {len(part)} rooms, {len({r['qid'] for r in part})} questions")
        for m, s in results[name].items():
            print(f"  {m:<14} {fmt(s)}  (unparsed {s['unparsed']})")
    args.out.write_text(json.dumps(results, indent=1))
    print("\nsaved", args.out)


if __name__ == "__main__":
    main()
