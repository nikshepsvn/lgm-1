"""One batched LGM-1 run for the fresh polls and the study pack, through the existing Modal script.

  python live/lgm_run.py inputs      # writes live/.cache/lgm_inputs.jsonl (blind rooms + study question x group)
  modal run scripts/showcase_modal.py --rooms live/.cache/lgm_inputs.jsonl --out live/.cache/lgm_raw.json
  python live/lgm_run.py split       # writes live/preds/lgm-1.json and study/preds/lgm-1.json

Only the blind fields (question, options, group) go to the model. Predictions are saved as
{room id: [share per option, in the room's option order]}.
"""
import json
import sys
from pathlib import Path

LIVE = Path(__file__).parent
STUDY = LIVE.parent / "study"
INPUTS = LIVE / ".cache" / "lgm_inputs.jsonl"
RAW = LIVE / ".cache" / "lgm_raw.json"


def study_rows() -> list[dict]:
    questions = json.loads((STUDY / "questions.json").read_text())
    groups = json.loads((STUDY / "groups.json").read_text())
    return [{"id": f"{q['id']}|{g['id']}", "question": q["question"], "options": q["options"], "group": g["group"]}
            for q in questions for g in groups]


def write_inputs() -> None:
    live = [json.loads(line) for line in open(LIVE / "rooms_blind.jsonl")]
    rows = [{**r, "part": "live"} for r in live] + [{**r, "part": "study"} for r in study_rows()]
    if any(len(r["options"]) > 10 for r in rows):
        raise ValueError("LGM-1 reads at most 10 option letters")
    with open(INPUTS, "w") as f:
        f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    print(f"{len(live)} live rooms + {len(rows) - len(live)} study rows -> {INPUTS}")


def split_outputs() -> None:
    out = json.loads(RAW.read_text())
    expected = sum(1 for _ in open(INPUTS))
    if len(out) != expected:
        raise ValueError(f"Modal returned {len(out)} rows, expected {expected}")
    # Match on what the model saw (question, options, group), not on ids, so a rebuild that renames or drops rooms
    # can never attach a prediction to the wrong question.
    by_input = {(r["question"], tuple(r["options"]), r["group"]): r["lgm"] for r in out}
    wanted = {"live": [json.loads(line) for line in open(LIVE / "rooms_blind.jsonl")], "study": study_rows()}
    for part, path in (("live", LIVE / "preds" / "lgm-1.json"), ("study", STUDY / "preds" / "lgm-1.json")):
        rows = wanted[part]
        missing = [r["id"] for r in rows if (r["question"], tuple(r["options"]), r["group"]) not in by_input]
        if missing:
            raise ValueError(f"{part}: {len(missing)} rooms have no prediction; rerun Modal")
        preds = {r["id"]: [round(float(s), 4) for s in by_input[(r["question"], tuple(r["options"]), r["group"])]]
                 for r in rows}
        path.write_text(json.dumps(preds, indent=0))
        print(part, len(preds), "->", path)


if __name__ == "__main__":
    {"inputs": write_inputs, "split": split_outputs}[sys.argv[1]]()
