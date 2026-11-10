"""Fetch the fresh polls, turn their tables into rooms, and write live/rooms.jsonl and live/rooms_blind.jsonl.

  python live/build.py            # downloads anything missing into live/.cache, then builds
  python live/build.py --offline  # build from the cache only

A room is one question put to one group with the real answer shares. Rules, applied to every source:
  - "Don't know"-type answers (don't know, not sure, prefer not to say, n/a, skipped...) are removed and the
    rest renormalised to sum to 1; the removed share is kept on the room as dk_share. A room whose removed share
    is over 50% is dropped (the question mostly measured awareness, not opinion).
  - Net/total rows are not options. A table whose remaining options sum to more than 106% in its total column is
    a multi-select ("tick all that apply") and is dropped: its shares are not one split.
  - 2-10 options after removal; groups with fewer than 50 respondents (unweighted, or weighted where only that is
    published) are dropped; blank cells drop the room.
Everything dropped is counted in live/collect_log.json; nothing is silently skipped.
"""
import argparse
import hashlib
import json
import re
import sys
import time
import urllib.request
from collections import Counter
from pathlib import Path

LIVE = Path(__file__).parent
sys.path.insert(0, str(LIVE))

import groups  # noqa: E402
import parse  # noqa: E402
import pew  # noqa: E402
from sources import CUTOFF, DOCS, TERMS, Doc  # noqa: E402

CACHE = LIVE / ".cache"
UA = "Mozilla/5.0 (compatible; research-poll-reader/1.0)"
DK = re.compile(r"^(don'?t know|do not know|not sure|unsure|no opinion|neutral or no opinion|prefer not to say|"
                r"refused|skipped|can'?t remember|n/?a\b)", re.I)
NET = re.compile(r"^(net\b|net:|total\b)", re.I)
MIN_N = 50
FRESH_FIELD = "2026-10-01"  # fieldwork ending on/after this counts as recent fieldwork, not just recent release


def cache_path(doc: Doc) -> Path:
    return CACHE / (doc.key + (".md" if doc.fmt == "pew" else ".xlsx"))


def fetch(doc: Doc, offline: bool, log: Counter) -> Path:
    path = cache_path(doc)
    if path.exists():
        return path
    if offline:
        raise FileNotFoundError(f"{path} missing and --offline set")
    req = urllib.request.Request(doc.url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as resp:
        path.write_bytes(resp.read())
    log["downloaded"] += 1
    time.sleep(10 if "emerson" in doc.key else 3)  # Emerson asks for a 10 s crawl delay
    return path


def read_tables(doc: Doc, path: Path) -> list[parse.Table]:
    if doc.fmt == "emerson":
        return parse.emerson(path)
    if doc.fmt == "mic":
        return parse.mic(path, doc.skip_tables)
    if doc.fmt == "opinium":
        return parse.opinium(path, doc.skip_tables)
    return pew.READERS[doc.key](path.read_text())


def map_group(doc: Doc, category: str, label: str) -> tuple[str, str] | None:
    return pew.group(label) if doc.fmt == "pew" else groups.for_doc(doc.geo, category, label)


def room_id(doc: Doc, qid: str, group: str) -> str:
    return hashlib.sha1(f"{doc.key}|{qid}|{group}".encode()).hexdigest()[:12]


def split_options(options: list[str]) -> tuple[list[int], list[int]]:
    """Indices of real options and of don't-know-type options; net rows are neither."""
    keep = [i for i, o in enumerate(options) if not NET.match(o) and not DK.match(o)]
    dk = [i for i, o in enumerate(options) if DK.match(o)]
    return keep, dk


def is_multiselect(table: parse.Table, keep: list[int], dk: list[int]) -> bool:
    total = table.shares[0]
    if any(total[i] is None for i in keep + dk):
        return False
    return sum(total[i] for i in keep + dk) > 1.06


OPINIUM_FULL_BASES = ("Base: All respondents", "Base: All GB respondents", "Base: All respondents who saw the question",
                      "Base: All who might vote and giving consent", "Base: All giving voting intention")
SUBSAMPLE_RATIO = 0.45  # a MiC table asked of under 45% of the poll's sample is a sub-group question (A/B halves pass)


def is_subsample(doc: Doc, table: parse.Table, full_n: float) -> bool:
    """A question asked only of some respondents (e.g. those who did a retraining course) would be mislabelled
    if its rooms were named after the whole group, so such tables are dropped."""
    if doc.fmt == "opinium":
        return not table.base.replace("  ", " ").startswith(OPINIUM_FULL_BASES)
    if doc.fmt == "mic" and table.n[0] is not None and full_n:
        return table.n[0] < SUBSAMPLE_RATIO * full_n
    return False


def table_rooms(doc: Doc, k: int, table: parse.Table, log: Counter, full_n: float = 0) -> list[dict]:
    if not table.question:
        log["table_dropped_no_question"] += 1
        return []
    if is_subsample(doc, table, full_n):
        log["table_dropped_subsample"] += 1
        return []
    keep, dk = split_options(table.options)
    if not 2 <= len(keep) <= 10:
        log["table_dropped_option_count"] += 1
        return []
    if is_multiselect(table, keep, dk):
        log["table_dropped_multiselect"] += 1
        return []
    qid, rooms, seen = f"{doc.key}:{table.table_id}", [], set()  # content-based, so ids survive dropped tables
    for (category, label), shares, n in zip(table.columns, table.shares, table.n):
        g = map_group(doc, category, label)
        if g is None:
            log["column_unmapped"] += 1
            continue
        if g[0] in seen:  # e.g. the same total printed twice
            continue
        seen.add(g[0])
        room = make_room(doc, qid, table, g, [shares[i] for i in keep], [shares[i] for i in dk], n, log)
        if room:
            rooms.append(room)
    return rooms


def make_room(doc: Doc, qid: str, table: parse.Table, g: tuple[str, str], real: list, dks: list, n: float | None,
              log: Counter) -> dict | None:
    if any(s is None for s in real + dks):
        log["room_dropped_blank"] += 1
        return None
    if n is not None and n < MIN_N:
        log["room_dropped_small_n"] += 1
        return None
    total, dk_share = sum(real) + sum(dks), sum(dks)
    if total <= 0 or sum(real) <= 0:
        log["room_dropped_empty"] += 1
        return None
    if dk_share / total > 0.5:
        log["room_dropped_mostly_dk"] += 1
        return None
    keep_opts = [o for o in table.options if not NET.match(o) and not DK.match(o)]
    shares = [round(s / sum(real), 4) for s in real]
    return {"id": room_id(doc, qid, g[0]), "qid": qid, "source": doc.source, "doc": doc.key,
            "source_url": doc.page, "file_url": doc.url, "publish_date": doc.published,
            "field_start": doc.field[0] or None, "field_end": doc.field[1] or None,
            "fresh_fieldwork": bool(doc.field[1]) and doc.field[1] >= FRESH_FIELD if doc.field[1] else None,
            "population": doc.population, "question": table.question, "options": keep_opts,
            "group": g[0], "trait": g[1], "shares": shares, "dk_share": round(dk_share / total, 4),
            "n": round(n) if n is not None else None, "n_kind": table.n_kind if n is not None else "none",
            "complement": table.complement}


def build(offline: bool) -> tuple[list[dict], dict]:
    log: dict = {"cutoff": CUTOFF, "docs": {}, "failures": []}
    rooms: list[dict] = []
    for doc in DOCS:
        counts: Counter = Counter()
        if doc.published <= CUTOFF:
            raise ValueError(f"{doc.key} published {doc.published}, not after the cutoff")
        try:
            tables = read_tables(doc, fetch(doc, offline, counts))
        except Exception as e:  # a failed fetch or unreadable file is logged and counted, never skipped quietly
            log["failures"].append({"doc": doc.key, "error": repr(e)})
            print("FAILED", doc.key, repr(e), file=sys.stderr)
            continue
        counts["tables"] = len(tables)
        if len({t.table_id for t in tables}) != len(tables):
            raise ValueError(f"{doc.key}: two tables share an id, room ids would collide")
        full_n = max((t.n[0] or 0) for t in tables)
        doc_rooms = [r for k, t in enumerate(tables) for r in table_rooms(doc, k, t, counts, full_n)]
        counts["rooms"], counts["questions"] = len(doc_rooms), len({r["qid"] for r in doc_rooms})
        log["docs"][doc.key] = {"source": doc.source, "terms": TERMS[doc.source], **counts}
        rooms += doc_rooms
        print(f"{doc.key}: {dict(counts)}")
    ids = Counter(r["id"] for r in rooms)
    if max(ids.values()) > 1:
        raise ValueError(f"duplicate room ids: {[i for i, c in ids.items() if c > 1][:5]}")
    return rooms, log


BLIND_FIELDS = ("id", "question", "options", "group")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--offline", action="store_true")
    args = ap.parse_args()
    CACHE.mkdir(exist_ok=True)
    rooms, log = build(args.offline)
    with open(LIVE / "rooms.jsonl", "w") as f:
        f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rooms)
    with open(LIVE / "rooms_blind.jsonl", "w") as f:
        f.writelines(json.dumps({k: r[k] for k in BLIND_FIELDS}, ensure_ascii=False) + "\n" for r in rooms)
    by_source = Counter(r["source"] for r in rooms)
    q_by_source = Counter(s for s, _ in {(r["source"], r["qid"]) for r in rooms})
    log["totals"] = {"rooms": len(rooms), "questions": len({r["qid"] for r in rooms}),
                     "rooms_by_source": dict(by_source), "questions_by_source": dict(q_by_source),
                     "publish_dates": [min(r["publish_date"] for r in rooms), max(r["publish_date"] for r in rooms)]}
    (LIVE / "collect_log.json").write_text(json.dumps(log, indent=1))
    print(json.dumps(log["totals"], indent=1))


if __name__ == "__main__":
    main()
