"""Build the lgm.network site: site/lgm-1.html (the report) from site/template.html, filling benchmark data from
t25 scores (pulsar/experiments/lgm/t25_score.py, copied to results/t25_accuracy.json), and site/index.html from
site/home.html, which is written without a document head so it can also be published as an Artifact page.

Run: python scripts/fill_site.py results/t25_accuracy.json <rooms.jsonl>
"""
import json
import sys
from pathlib import Path

TEMPLATE = Path(__file__).parent.parent / "site" / "template.html"
SITE = TEMPLATE.with_name("lgm-1.html")
HOME = TEMPLATE.with_name("home.html")
HEAD = '<!doctype html>\n<html lang="en">\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n<style>[hidden] { display: none !important; }</style>\n'
WINS = ["Safety norms", "Reply preference", "Hate speech", "Offensiveness", "Film taste", "Decisions", "World opinion", "Reply quality"]
RIVALS = ["GPT-6.1 Terra", "Claude Haiku 5.5", "Claude Opus 5.5", "GPT-6.1 Sol", "Gemini 4 Argon"]


def main() -> None:
    scores = json.load(open(sys.argv[1]))
    rooms = [json.loads(line) for line in open(sys.argv[2])]
    # An even split has no top answer: show chance, one over the number of options, on the same clear rooms.
    for name, by_model in scores.items():
        src = next(r["source"] for r in rooms if r["source"] in {"norms", "prefs", "hate", "offense", "taste", "decisions", "opinions", "replies", "uspolls"}
                   and name == {"norms": "Safety norms", "prefs": "Reply preference", "hate": "Hate speech", "offense": "Offensiveness",
                                "taste": "Film taste", "decisions": "Decisions", "opinions": "World opinion", "replies": "Reply quality",
                                "uspolls": "US polls (OpinionQA)"}[r["source"]])
        k = [len(r["options"]) for r in rooms if r["source"] == src]
        by_model["Even split"]["top_answer"] = round(100 * sum(1 / n for n in k) / len(k), 1)
    bench = {d: {m: {k: v[k] for k in ("points_off", "top_answer", "miss", "rooms")} for m, v in s.items()} for d, s in scores.items()}

    wins = [d for d in WINS if d in scores]
    lgm = lambda d, k: scores[d]["LGM-1"][k]
    best = lambda d, k, hi=False: (max if hi else min)(scores[d][m][k] for m in RIVALS if m in scores[d])
    won = sum(lgm(d, "points_off") <= best(d, "points_off") for d in wins)
    avg_off = sum(lgm(d, "points_off") for d in wins) / len(wins)
    avg_off_rival = sum(best(d, "points_off") for d in wins) / len(wins)
    avg_top = sum(lgm(d, "top_answer") for d in wins) / len(wins)
    avg_top_rival = sum(best(d, "top_answer", True) for d in wins) / len(wins)
    polls = scores["US polls (OpinionQA)"]
    rooms_n = sum(scores[d]["LGM-1"]["rooms"] for d in scores)
    unparsed = {m: sum(scores[d][m]["unparsed"] for d in scores if m in scores[d]) for m in RIVALS}

    text = f"""
  document.getElementById('stats').innerHTML = `
    <div><b class="num">{avg_off:.1f}<small>pts</small></b><p><strong>Average points off per option</strong> across the {len(wins)} unpublished judgments, against {avg_off_rival:.1f} for the best frontier model on each.</p></div>
    <div><b class="num">{avg_top:.0f}<small>%</small></b><p><strong>Top answer right</strong>: how often LGM-1 picks what most of the group chose, against {avg_top_rival:.0f}% for the best frontier model.</p></div>
    <div><b class="num">{won}<small>/{len(wins)}</small></b><p><strong>Unpublished judgments</strong> where LGM-1 is fewer points off than GPT-6.1 Terra and Claude Haiku 5.5. World opinion is a near tie; published US polls it loses.</p></div>`;
  document.getElementById('bfoot').textContent = 'Held-out rooms per row: ' + {json.dumps(', '.join(f"{scores[d]['LGM-1']['rooms']:,}" for d in [*wins, 'US polls (OpinionQA)']))} + '. {rooms_n:,} rooms in all. LGM-1 reads its probabilities on the option letters; frontier models were asked for percentages through their APIs, and an answer they gave in no usable form counts as an even split ({unparsed["GPT-6.1 Terra"]} for Terra, {unparsed["Claude Haiku 5.5"]} for Haiku).';
  document.getElementById('winp').textContent = 'Judgments that live in people, not on the web: safety, offence, hate speech, which AI reply people prefer, taste, everyday decisions. Across these LGM-1 is {avg_off:.1f} points off per option on average, against {avg_off_rival:.1f} for the best frontier model.';
  document.getElementById('losep').textContent = 'US polls. Pew publishes its results by party, age and race, and frontier models have read them. On {polls["LGM-1"]["rooms"]:,} OpinionQA rooms LGM-1 is {polls["LGM-1"]["points_off"]:.1f} points off per option, GPT-6.1 Terra {polls["GPT-6.1 Terra"]["points_off"]:.1f}. For what is published, ask a frontier model.';"""
    html = TEMPLATE.read_text()
    # Older templates take generated headline text; the editorial one writes its own.
    SITE.write_text(html.replace("__BENCH__", json.dumps(bench)).replace("  __TEXT__", text if "__TEXT__" in html else ""))
    HOME.with_name("index.html").write_text(HEAD + HOME.read_text())
    print("built", SITE, "and", HOME.with_name("index.html"))


if __name__ == "__main__":
    main()
