"""Test 32, step 1: split the blind 800-room benchmark subsample into task files a chat model can answer by hand.

The 2026-10 benchmark ran frontier models through their APIs at minimal reasoning. Test 32 asks whether a model
allowed to reason fully does better on the judgments nobody publishes. Rooms are grouped by question so the
model reads each question once; each task file holds two domains. Answers are never in these files. Each model writes its estimates to
results/t32_preds/<model>.part<N>.json (room id -> shares).

Run: python3 experiments/t32_tasks.py   (reads experiments/data/bench_sub800_blind.jsonl)
"""
import json
from collections import defaultdict
from pathlib import Path

DATA = Path(__file__).parent / "data"
OUT = DATA / "t32"
DOMAINS_PER_FILE = 2


def domain_of(room_id: str) -> str:
    return room_id.rsplit("-", 1)[0]


def as_questions(rooms: list[dict]) -> list[dict]:
    """One entry per (question, options): the question once, then every group it was put to."""
    grouped: dict[str, dict] = {}
    for room in rooms:
        key = json.dumps([room["question"], room["options"]])
        entry = grouped.setdefault(key, {"question": room["question"], "options": room["options"], "rooms": []})
        entry["rooms"].append({"id": room["id"], "group": room["group"]})
    return list(grouped.values())


def main() -> None:
    rooms = [json.loads(line) for line in (DATA / "bench_sub800_blind.jsonl").open()]
    leaked = [k for k in rooms[0] if k not in ("id", "question", "options", "group")]
    if leaked:
        raise SystemExit(f"blind file carries extra fields: {leaked}")
    by_domain: dict[str, list[dict]] = defaultdict(list)
    for room in rooms:
        by_domain[domain_of(room["id"])].append(room)
    OUT.mkdir(exist_ok=True)
    domains = sorted(by_domain)
    for part, start in enumerate(range(0, len(domains), DOMAINS_PER_FILE), 1):
        chunk = domains[start:start + DOMAINS_PER_FILE]
        task = [q for d in chunk for q in as_questions(by_domain[d])]
        path = OUT / f"task{part}.json"
        path.write_text(json.dumps(task, indent=1))
        print(path.name, chunk, sum(len(q["rooms"]) for q in task), "rooms,", len(task), "questions,", path.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
