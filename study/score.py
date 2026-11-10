"""Score the pre-registered predictions against the panel's answers (the study has not been run yet).

  python study/score.py panel_export.csv [study/preds/*.json ...] [--out study/results.json]

Panel export: one row per participant who passed the attention check, with columns
  participant_id, country (US or UK), age (years), sex (male/female), ideology (liberal/moderate/conservative,
  US only; blank otherwise), and S01 ... S20 holding the chosen option text exactly as in questions.json.
A room is one question x one group in groups.json; rooms with fewer than 50 respondents are left out, as
pre-registered. Shares are unweighted (the quotas in README.md do the balancing). Scores and "who disagrees"
come from live/scoring.py, identical to the fresh-poll test.
"""
import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path

STUDY = Path(__file__).parent
sys.path.insert(0, str(STUDY.parent / "live"))

from scoring import even_split, fmt, score  # noqa: E402

MIN_N = 50


def in_group(person: dict, group: dict) -> bool:
    if person["country"].strip().upper() != group["country"]:
        return False
    for field, rule in group["screen"].items():
        value = person.get(field, "").strip().lower()
        if field == "age":
            if not value.isdigit() or not rule[0] <= int(value) <= rule[1]:
                return False
        elif value != rule:
            return False
    return True


def trait(group: dict) -> str:
    """Groups split on the same screen in the same country are compared with each other (e.g. US age bands)."""
    return f"{group['country']}_{next(iter(group['screen']))}"


def build_rooms(people: list[dict], questions: list[dict], groups: list[dict]) -> tuple[list[dict], Counter]:
    rooms, log = [], Counter()
    for q in questions:
        for g in groups:
            answers = [p.get(q["id"], "").strip() for p in people if in_group(p, g)]
            answers = [a for a in answers if a]
            unknown = [a for a in answers if a not in q["options"]]
            if unknown:
                raise ValueError(f"{q['id']}: answers not in the option list, e.g. {unknown[:3]}")
            if len(answers) < MIN_N:
                log["room_dropped_small_n"] += 1
                continue
            counts = Counter(answers)
            rooms.append({"id": f"{q['id']}|{g['id']}", "qid": q["id"], "trait": trait(g), "group": g["group"],
                          "options": q["options"], "n": len(answers),
                          "shares": [counts[o] / len(answers) for o in q["options"]]})
    return rooms, log


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("export", type=Path)
    ap.add_argument("preds", nargs="*", type=Path)
    ap.add_argument("--out", type=Path, default=STUDY / "results.json")
    args = ap.parse_args()
    questions = json.loads((STUDY / "questions.json").read_text())
    groups = json.loads((STUDY / "groups.json").read_text())
    with open(args.export, newline="") as f:
        people = list(csv.DictReader(f))
    rooms, log = build_rooms(people, questions, groups)
    print(f"{len(people)} participants, {len(rooms)} rooms, dropped: {dict(log)}")
    files = args.preds or sorted((STUDY / "preds").glob("*.json"))
    models = {p.stem: json.loads(p.read_text()) for p in files}
    models["Even split"] = even_split(rooms)
    results = {m: score(rooms, preds) for m, preds in models.items()}
    for m, s in results.items():
        print(f"  {m:<14} {fmt(s)}  (unparsed {s['unparsed']})")
    args.out.write_text(json.dumps({"rooms": rooms, "scores": results}, indent=1))
    print("saved", args.out)


if __name__ == "__main__":
    main()
