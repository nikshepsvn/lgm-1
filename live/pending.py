"""Forward mode: predictions saved before the results exist, scored once the pollster publishes them.

No pollster we can use publishes its questionnaire before results, so the forward set is built from weekly
trackers: questions that More in Common and Opinium asked with identical wording, options and groups in both of
their last two weekly waves. Their next wave has not been fielded or published yet; when it is, the same
question/group rooms will exist again and can be scored against what LGM-1 said today.

  python live/pending.py make 2026-11-10            # writes live/pending/2026-11-10.jsonl
  python live/pending.py score live/pending/2026-11-10.jsonl <new rooms.jsonl> [preds key]

LGM-1 has no notion of time and is deterministic, so its forward prediction for a tracker room is the prediction it
gives for the latest wave's identical room (taken from live/preds/lgm-1.json, no new GPU run). Other models can add
their own forward predictions under another key in the same rows before the results come out.
"""
import json
import sys
from pathlib import Path

LIVE = Path(__file__).parent
sys.path.insert(0, str(LIVE))

from scoring import fmt, load_jsonl, score  # noqa: E402

WAVES = {"More in Common": ("31-10-to-01-11-Voting-Intention", "November-9th-Votingintention-1"),
         "Opinium": ("VI-2026-10-28-Opinium-Observer-Tables-Web-Tables-1403", "VI-2026-11-04-Opinium-Observer-Web-Tables-1242")}
NEXT = {"More in Common": "next weekly voting-intention and trackers tables (fieldwork after 2026-11-10)",
        "Opinium": "next weekly Observer tables (fieldwork after 2026-11-10)"}


def key(r: dict) -> tuple:
    return r["source"], " ".join(r["question"].lower().split()), r["group"], tuple(sorted(r["options"]))


def make(date: str) -> None:
    rooms = load_jsonl(LIVE / "rooms.jsonl")
    preds = json.loads((LIVE / "preds" / "lgm-1.json").read_text())
    rows = []
    for source, (prev, last) in WAVES.items():
        before = {key(r) for r in rooms if r["doc"] == prev}
        for r in rooms:
            if r["doc"] == last and key(r) in before:
                rows.append({"pending_id": f"{date}:{r['id']}", "made_on": date, "source": source,
                             "awaiting": NEXT[source], "based_on_room": r["id"], "question": r["question"],
                             "options": r["options"], "group": r["group"], "trait": r["trait"],
                             "predictions": {"lgm-1": preds[r["id"]]}})
    out = LIVE / "pending" / f"{date}.jsonl"
    with open(out, "w") as f:
        f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    print(len(rows), "pending rooms,", len({(r["source"], r["question"]) for r in rows}), "questions ->", out)


def score_pending(pending_path: Path, new_rooms_path: Path, model: str = "lgm-1") -> None:
    """Match each pending row to the newly published room with the same question, group and options; reorder the
    saved shares to the new option order; score. Unmatched rows (a tracker that was dropped) are counted."""
    pending = load_jsonl(pending_path)
    made_on = min(p["made_on"] for p in pending)
    # Only rooms published after the predictions were saved count; older waves of the same tracker are ignored.
    new = {key(r): r for r in load_jsonl(new_rooms_path) if r["publish_date"] > made_on}
    matched, preds = [], {}
    for p in pending:
        r = new.get(key(p))
        if r is None:
            continue
        saved = dict(zip(p["options"], p["predictions"][model]))
        preds[r["id"]] = [saved[o] for o in r["options"]]
        matched.append({**r, "qid": f"{r['source']}:{r['question']}"})
    print(f"{len(matched)} of {len(pending)} pending rooms matched")
    if matched:
        print(model, fmt(score(matched, preds)))


if __name__ == "__main__":
    if sys.argv[1] == "make":
        make(sys.argv[2])
    else:
        score_pending(Path(sys.argv[2]), Path(sys.argv[3]), *(sys.argv[4:5] or []))
