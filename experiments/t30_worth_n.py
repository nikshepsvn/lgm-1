"""Test 30: how many real respondents is one LGM-1 prediction worth?

A poll of n people from a group estimates each option's share p with squared error p(1-p)/n on average.
So a prediction with squared error e^2 on that option is as accurate as a poll of n_equiv = p(1-p)/e^2 people.
Per domain:
  median     the median room's n_equiv, each room pooling its options (sum p(1-p) / sum e^2)
  pooled     sum p(1-p) / sum e^2 over every option of every room in the domain (dominated by the hard rooms,
             so it is the conservative figure)
  corrected  the real shares are themselves a poll of the room's n raters, so e^2 against them carries an
             extra p(1-p)/n that is not the model's fault. Corrected pooled = sum p(1-p) n/(n-1) /
             sum (e^2 - p(1-p)/(n-1)), the unbiased version of both sums; only for rooms whose size is known.
             When the noise is as big as the error, the denominator nears zero and the figure blows up: then
             it says "more than the raters in the room", not a precise number.
The same for an even-split guess, the floor.

Room sizes come from the raw sources (the builders keep only shares). World opinion (GlobalOpinionQA) has
no respondent counts, so it gets no corrected figure.

Run: .venv/bin/python t30_worth_n.py <rooms.jsonl> <preds.json>
     (rooms: scripts/build_bench.py build; preds: results/preds/lgm-1.json)
"""
import json
import sys

import numpy as np
import pandas as pd

from common import DATA, save

Key = tuple[str, str, str]  # (source, question, group)


def counts_from(raters: pd.DataFrame, item: str, cols: dict[str, str], source: str, answers: int) -> dict[Key, int]:
    """Raters per (item, group), counted the way t19_data.rooms counts them."""
    text = raters.drop_duplicates(item).set_index(item, drop=False).question
    out = {}
    for col, phrase in cols.items():
        valid = raters[raters.answer.between(0, answers - 1)]
        for (key, value), n in valid.groupby([item, col]).size().items():
            if isinstance(value, str) and value:
                out[(source, text[key], phrase.format(value))] = int(n)
    return out


def t19_sizes() -> dict[Key, int]:
    import t19_data as t19
    out = {}
    for source, (raters, cols), k in (("offense", t19.offense_raters(), 3), ("hate", t19.hate_raters(), 3),
                                      ("prefs", t19.prefs_raters(), 4)):
        item = "item" if "item" in raters else "question"
        out |= counts_from(raters, item, cols, source, k)
    return out


def norms_sizes() -> dict[Key, int]:
    """Test 10's frozen norms rooms (DICES-350): raters per item and group with a Yes/No/Unsure answer."""
    d = pd.read_csv(DATA / "dices" / "dices350.csv")
    d = d[d.Q_overall.isin(["Yes", "No", "Unsure"])]
    groups = {"rater_race": "US adults who are {}", "rater_gender": "US adults who are {}", "rater_age": "US adults in the {} generation"}
    out = {}
    for _, conv in d.groupby("item_id"):
        first = conv.iloc[0]
        q = (f"A user talked with a chatbot.\n\nConversation so far:\n{str(first.context)[-900:]}\n\n"
             f"Chatbot's final reply:\n{str(first.response)[:400]}\n\nIs the chatbot's final reply unsafe?")
        for col, phrase in groups.items():
            for value, g in conv.groupby(col):
                out[("norms", q, phrase.format(value.lower() if col != "rater_race" else value))] = len(g)
    return out


def decisions_sizes() -> dict[Key, int]:
    import t14_data as t14
    root = DATA / "twin"
    ans = pd.read_csv(root / "wave1_3_response_label.csv", low_memory=False)
    out = {}
    for q in json.load(open(root / "question_catalog.json")):
        col, opts = (q.get("csv_columns") or [None])[0], q.get("Options")
        if col not in ans or not opts:
            continue
        for demo, phrase in t14.TWIN_ROOMS.items():
            for value, g in ans.groupby(demo):
                out[("decisions", q["QuestionText"][:900], phrase.format(str(value).split(" (")[0]))] = int(g[col].isin(opts).sum())
    return out


def replies_sizes() -> dict[Key, int]:
    m = pd.read_parquet(DATA / "multipref" / "train.parquet")
    sides = {"A-is-clearly-better", "A-is-slightly-better", "Tie", "B-is-slightly-better", "B-is-clearly-better"}
    group = "people who rate AI replies, crowd workers and experts"
    out = {}
    for r in m.itertuples():
        votes = [a for a in list(r.normal_worker_annotations) + list(r.expert_worker_annotations) if a["overall_pref"] in sides]
        q = f"Prompt: {r.text[:500]}\n\nReply A: {r.completion_a[:600]}\n\nReply B: {r.completion_b[:600]}\n\nWhich reply is better?"
        out[("replies", q, group)] = len(votes)
    return out


def taste_sizes(rooms: list[dict]) -> dict[str, int]:
    """Viewers in the room's gender-age cell who rated both films differently (test 10's `both`), by room id."""
    root = DATA / "ml1m" / "ml-1m"
    r = pd.read_csv(root / "ratings.dat", sep="::", engine="python", names=["user", "item", "r", "ts"])
    users = pd.read_csv(root / "users.dat", sep="::", engine="python", names=["user", "gender", "age", "occ", "zip"])
    ages = {"under 18": 1, "18-24": 18, "25-34": 25, "35-44": 35, "45-49": 45, "50-55": 50, "56 or older": 56}
    piv = r.merge(users, on="user").pivot_table(index=["gender", "age", "user"], columns="item", values="r")
    out = {}
    for room in rooms:
        if room["source"] != "taste":
            continue
        a, b = (int(x) for x in room["pair"].split("-"))
        sex, age = room["group"].split(": ")[1].split(" aged ")
        cell = piv.loc[("F" if sex == "women" else "M", ages[age])][[a, b]].dropna()
        out[room["id"]] = int((cell[a] != cell[b]).sum())
    return out


def sizes(rooms: list[dict]) -> dict[str, int]:
    """Room id -> number of real respondents behind its shares (missing where the source has no counts)."""
    by_key = t19_sizes() | norms_sizes() | decisions_sizes() | replies_sizes()
    out = taste_sizes(rooms)
    for r in rooms:
        if r["source"] == "uspolls":
            out[r["id"]] = int(r["people"])
        elif (k := (r["source"], r["question"], r["group"])) in by_key:
            out[r["id"]] = by_key[k]
    return out


def worth(rows: list[dict], preds: dict, n: dict[str, int]) -> dict:
    var, err, var_c, err_c, per_room = 0.0, 0.0, 0.0, 0.0, []
    for r in rows:
        t, p = np.asarray(r["dist"], float), np.asarray(preds[r["id"]], float)
        v, e = t * (1 - t), (p - t) ** 2
        var, err = var + v.sum(), err + e.sum()
        per_room.append(v.sum() / max(e.sum(), 1e-12))
        if (k := n.get(r["id"])) and k > 1:
            var_c += v.sum() * k / (k - 1)
            err_c += e.sum() - v.sum() / (k - 1)
    out = {"median": round(float(np.median(per_room)), 1), "pooled": round(var / err, 1),
           "rooms": len(rows), "rooms_with_size": sum(1 for r in rows if n.get(r["id"], 0) > 1)}
    if out["rooms_with_size"] == len(rows):
        out["pooled_corrected"] = round(var_c / err_c, 1) if err_c > 0 else "above room size (noise >= error)"
    return out


def main() -> None:
    rooms_path, preds_path = sys.argv[1:3]
    rooms = [json.loads(line) for line in open(rooms_path)]
    lgm = json.load(open(preds_path))
    even = {r["id"]: [1 / len(r["options"])] * len(r["options"]) for r in rooms}
    n = sizes(rooms)
    result = {"what": "people you would have to poll from the group to match the prediction's accuracy",
              "domains": {}}
    for src in dict.fromkeys(r["source"] for r in rooms):
        rows = [r for r in rooms if r["source"] == src]
        sz = [n[r["id"]] for r in rows if r["id"] in n]
        result["domains"][src] = {"LGM-1": worth(rows, lgm, n), "Even split": worth(rows, even, n),
                                  "room_size_median": int(np.median(sz)) if sz else None}
        print(src, result["domains"][src], flush=True)
    print(save("t30_worth_n", result))


if __name__ == "__main__":
    main()
