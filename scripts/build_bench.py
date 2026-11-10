"""Rebuild LGM-1's benchmark rooms from the public source datasets.

The rooms themselves are not in git: two sources forbid redistribution (MovieLens is research-only,
GlobalOpinionQA is CC BY-NC-SA), so this script downloads the sources and re-runs the repo's own data
builders, whose splits are seeded, to get the same held-out rooms back.

  fetch   download the nine sources into experiments/data/ (about 2.3 GB, of which 1.9 GB is Community
          Alignment; it is cut to the rows the builder reads and the raw file is deleted)
  build   run t10/t14/t19/t22's builders and write experiments/data/bench/rooms.jsonl: the 3,762
          unpublished rooms (frozen norms/opinions/taste from test 10, held-out decisions/replies from
          test 14, offense/hate/prefs from test 19, exactly as t15_scale.load picks them) plus the 11,090
          OpinionQA rooms (test 22). Each room gets an id, see results/preds/README.md.
  sub     the seeded 800-room subsample (100 per unpublished domain) and its blind twin

Run from the repo root:
  experiments/.venv/bin/python scripts/build_bench.py fetch
  experiments/.venv/bin/python scripts/build_bench.py build
  experiments/.venv/bin/python scripts/build_bench.py sub
"""
import json
import os
import sys
import urllib.request
import zipfile
from pathlib import Path

EXP = Path(__file__).resolve().parent.parent / "experiments"
sys.path.insert(0, str(EXP))
os.chdir(EXP)

from common import DATA  # noqa: E402

BENCH = DATA / "bench" / "rooms.jsonl"
DOMAIN_ORDER = ("norms", "prefs", "hate", "offense", "taste", "decisions", "opinions", "replies")

# (url, path under DATA). Raw-file URLs so the exact published files are used.
URLS = [
    ("https://huggingface.co/datasets/Anthropic/llm_global_opinions/resolve/main/data/global_opinions.csv", "goqa/global_opinions.csv"),
    ("https://raw.githubusercontent.com/google-research-datasets/dices-dataset/main/350/diverse_safety_adversarial_dialog_350.csv", "dices/dices350.csv"),
    ("https://raw.githubusercontent.com/google-research-datasets/dices-dataset/main/990/diverse_safety_adversarial_dialog_990.csv", "dices/dices990.csv"),
    ("https://files.grouplens.org/datasets/movielens/ml-1m.zip", "ml1m/ml-1m.zip"),
    ("https://huggingface.co/datasets/LLM-Digital-Twin/Twin-2K-500/resolve/main/question_catalog_and_human_response_csv/wave1_3_response_label.csv", "twin/wave1_3_response_label.csv"),
    ("https://huggingface.co/datasets/LLM-Digital-Twin/Twin-2K-500/resolve/main/question_catalog_and_human_response_csv/question_catalog.json", "twin/question_catalog.json"),
    ("https://huggingface.co/datasets/allenai/multipref/resolve/main/data/train-00000-of-00001.parquet", "multipref/train.parquet"),
    ("https://raw.githubusercontent.com/google-research-datasets/D3code/main/dataset/d3-items.csv", "d3code/d3-items.csv"),
    ("https://raw.githubusercontent.com/google-research-datasets/D3code/main/dataset/d3-ratings.csv", "d3code/d3-ratings.csv"),
    ("https://raw.githubusercontent.com/google-research-datasets/D3code/main/dataset/d3-raters.csv", "d3code/d3-raters.csv"),
    ("https://huggingface.co/datasets/ucberkeley-dlab/measuring-hate-speech/resolve/main/measuring-hate-speech.parquet", "mhs/mhs.parquet"),
    ("https://huggingface.co/datasets/facebook/community-alignment-dataset/resolve/main/community_alignment.csv", "community/community_alignment_raw.csv"),
    ("https://huggingface.co/datasets/RiverDong/OpinionQA/resolve/main/data/test-00000-of-00001.parquet", "opinionqa/rd_test.parquet"),
]
COMMUNITY_COLS = ["annotator_id", "first_turn_prompt", "first_turn_response_a", "first_turn_response_b", "first_turn_response_c",
                  "first_turn_response_d", "first_turn_preferred_response", "is_pregenerated_first_prompt", "annotator_age",
                  "annotator_gender", "annotator_political", "annotator_country"]


def download(url: str, dest: Path) -> None:
    if dest.exists():
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    print("fetch", url, flush=True)
    urllib.request.urlretrieve(url, tmp)
    tmp.rename(dest)


def shrink_community(raw: Path, out: Path) -> None:
    """Keep only the columns and pre-generated first turns t19_data.prefs_raters reads, in file order, so the
    builder sees the same rows; the 1.9 GB raw file then goes (disk is tight)."""
    import pandas as pd
    if out.exists():
        return
    parts = [c[c.is_pregenerated_first_prompt.astype(str) == "True"]
             for c in pd.read_csv(raw, usecols=COMMUNITY_COLS, low_memory=False, chunksize=200_000)]
    pd.concat(parts)[COMMUNITY_COLS].to_csv(out, index=False)
    raw.unlink()


def fetch() -> None:
    for url, rel in URLS:
        if rel.startswith("community/") and (DATA / "community" / "community_alignment.csv").exists():
            continue
        download(url, DATA / rel)
    z = DATA / "ml1m" / "ml-1m.zip"
    if z.exists():
        with zipfile.ZipFile(z) as f:
            f.extractall(DATA / "ml1m")
        z.unlink()
    raw = DATA / "community" / "community_alignment_raw.csv"
    if raw.exists():
        shrink_community(raw, DATA / "community" / "community_alignment.csv")


def build_sources() -> None:
    """The repo's own builders, in the order their outputs depend on each other."""
    import pandas as pd
    import t10_general as t10
    import t14_data as t14
    import t19_data as t19
    import t22_opinionqa as t22
    if not t10.ROWS.exists():
        t10.build()
    if not t14.OUT.exists():
        t14.main()
    locale = DATA / "general" / "norms990_locale.jsonl"
    if not locale.exists():
        pd.DataFrame(t14.norms_by_locale()).to_json(locale, orient="records", lines=True)
    if not t19.OUT.exists():
        t19.main()
    if not t22.OUT.exists():
        t22.build().to_json(t22.OUT, orient="records", lines=True)


def room(source: str, i: int, r) -> dict:
    """Id = <domain>-<position in that domain's benchmark order>, the order t15_scale.load returns."""
    keep = {"source": source, "question": r.question, "options": list(r.options), "group": r.group,
            "dist": [round(float(x), 6) for x in r.dist]}
    for extra in ("qid", "trait", "people", "pair"):
        v = getattr(r, extra, None)
        if isinstance(v, (str, int)) or (v is not None and hasattr(v, "item") and v == v):
            keep[extra] = v.item() if hasattr(v, "item") else v
    return {"id": f"{source}-{i:05d}", **keep}


def build() -> None:
    import pandas as pd
    import t15_scale as t15
    import t22_opinionqa as t22
    build_sources()
    # Mix B's flags: only NORMS_US_ONLY/V3 touch what load() reads; none change the frozen or new test rows.
    os.environ.update({"LGM_NORMS_US_ONLY": "1", "LGM_V3": "1", "LGM_SCORE_V3": "1"})
    g = DATA / "general"
    _, frozen, new, _ = t15.load(str(g / "rows.jsonl"), str(g / "rows_v2.jsonl"), str(g / "norms990_locale.jsonl"),
                                 str(g / "rows_v3.jsonl"))
    bench = pd.concat([frozen, new])
    rows = []
    for src in DOMAIN_ORDER:
        part = bench[bench.source == src]
        rows += [room(src, i, r) for i, r in enumerate(part.itertuples())]
    oqa = pd.read_json(t22.OUT, lines=True)
    rows += [room("uspolls", i, r) for i, r in enumerate(oqa.itertuples())]
    BENCH.parent.mkdir(parents=True, exist_ok=True)
    with open(BENCH, "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    print(pd.Series([r["source"] for r in rows]).value_counts().to_dict(), "->", BENCH)


def sub(per_domain: int = 100, seed: int = 0) -> None:
    """Stratified, seeded: per_domain rooms from each unpublished domain (all of them if fewer)."""
    import numpy as np
    rooms = [json.loads(line) for line in open(BENCH)]
    g = np.random.default_rng(seed)
    picked = []
    for src in DOMAIN_ORDER:
        part = [r for r in rooms if r["source"] == src]
        idx = sorted(g.choice(len(part), min(per_domain, len(part)), replace=False))
        picked += [part[i] for i in idx]
    full, blind = DATA / "bench_sub800.jsonl", DATA / "bench_sub800_blind.jsonl"
    with open(full, "w") as f, open(blind, "w") as fb:
        for r in picked:
            f.write(json.dumps(r) + "\n")
            # Blind: nothing that reveals the answer (shares, respondent counts, the pair's rating order).
            fb.write(json.dumps({k: r[k] for k in ("id", "question", "options", "group")}) + "\n")
    print(len(picked), "rooms ->", full, "and", blind)


if __name__ == "__main__":
    {"fetch": fetch, "build": build, "sub": sub}[sys.argv[1]]()
