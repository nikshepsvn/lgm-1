"""Draw the fixed subsample of fresh rooms that other models answer.

LGM-1 answers all rooms in a second each; a chat model answering thousands of rooms by hand is slow and costly,
so the comparison uses whole questions drawn at random (seed 0), each with up to ten of its groups, from rooms
whose fieldwork ended after LGM-1 was trained. Whole questions are kept so "who disagrees" can still be scored.

Run: python3 live/subsample.py   (writes live/sub400.jsonl and live/sub400_blind.jsonl)
"""
import json
import random
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).parent
QUESTIONS_PER_SOURCE: dict[str, int] = {"Opinium": 16, "More in Common": 16, "Emerson College Polling": 5, "Pew Research Center": 3}
GROUPS_PER_QUESTION = 10
BLIND_KEYS = ("id", "question", "options", "group")


def load_rooms() -> list[dict]:
    return [json.loads(line) for line in (HERE / "rooms.jsonl").open()]


def by_question(rooms: list[dict]) -> dict[str, dict[str, list[dict]]]:
    grouped: dict[str, dict[str, list[dict]]] = defaultdict(lambda: defaultdict(list))
    for room in rooms:
        grouped[room["source"]][room["qid"]].append(room)
    return grouped


def draw(rooms: list[dict], seed: int = 0) -> list[dict]:
    rng = random.Random(seed)
    picked: list[dict] = []
    grouped = by_question(rooms)
    unknown = set(grouped) - set(QUESTIONS_PER_SOURCE)
    if unknown:
        raise SystemExit(f"sources with no quota: {sorted(unknown)}")
    for source, quota in QUESTIONS_PER_SOURCE.items():
        # Only questions put to at least two groups can show who disagrees.
        eligible = sorted(q for q, rs in grouped[source].items() if len(rs) >= 2)
        for qid in rng.sample(eligible, min(quota, len(eligible))):
            rs = sorted(grouped[source][qid], key=lambda r: r["id"])
            picked.extend(rng.sample(rs, min(GROUPS_PER_QUESTION, len(rs))))
    return picked


def as_task(sample: list[dict]) -> list[dict]:
    """The blind rooms grouped by question, so a model reads each question once: no answers, no source, no dates."""
    task: dict[str, dict] = {}
    for room in sample:
        entry = task.setdefault(room["qid"], {"question": room["question"], "options": room["options"], "rooms": []})
        entry["rooms"].append({"id": room["id"], "group": room["group"]})
    return list(task.values())


def main() -> None:
    fresh = [r for r in load_rooms() if r.get("fresh_fieldwork") or r["source"] == "Pew Research Center"]
    sample = draw(fresh)
    (HERE / "sub400.jsonl").write_text("".join(json.dumps(r) + "\n" for r in sample))
    (HERE / "sub400_blind.jsonl").write_text("".join(json.dumps({k: r[k] for k in BLIND_KEYS}) + "\n" for r in sample))
    (HERE / "sub400_task.json").write_text(json.dumps(as_task(sample), indent=1))
    per_source: dict[str, int] = defaultdict(int)
    for r in sample:
        per_source[r["source"]] += 1
    print(len(sample), "rooms,", len({r["qid"] for r in sample}), "questions", dict(per_source))


if __name__ == "__main__":
    main()
