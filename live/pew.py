"""Pew short reads: rooms from the chart tables in each post's markdown (the .md endpoint Pew offers to agents).

Pew charts mostly show one answer per group, so only a few become rooms. Each reader below names the chart it
uses and how its numbers become a full answer split. Two charts give only the share choosing one side of a two-way
question; there the other side is 100 minus that share, so the few percent who did not answer are folded into it
(flagged on the room as complement=True).
"""
from parse import Table, md_tables

PARTY = {"Rep/Lean Rep": ("US adults who identify as Republicans", "party"),
         "Dem/Lean Dem": ("US adults who identify as Democrats", "party"),
         "All U.S. adults": ("US adults", "all"), "U.S. adults": ("US adults", "all"),
         "Are LGBTQ": ("US adults who are LGBTQ", "lgbtq"), "Are not LGBTQ": ("US adults who are not LGBTQ", "lgbtq")}
AGES = {"Ages 18-29": "18-29", "30-49": "30-49", "50-64": "50-64", "65+": "65+"}


def _find(tables: list[dict], title_start: str) -> dict:
    hits = [t for t in tables if t["title"].startswith(title_start)]
    if len(hits) != 1:
        raise ValueError(f"Pew chart not found exactly once: {title_start!r} ({len(hits)})")
    return hits[0]


def _pct(cell: str) -> float:
    return float(cell) / 100


def tech_power(text: str) -> list[Table]:
    t = _find(md_tables(text), "Over half of Americans say social media companies")
    options = ["Too much", "About the right amount", "Not enough"]
    out = []
    for row in t["rows"]:
        item = row[0] if row[0].startswith("U.S.") else row[0][0].lower() + row[0][1:]
        q = (f"Do you think {item} have too much, not enough, or about the right amount "
             "of power and influence in politics today?")
        out.append(Table(row[0], q, options, [("Total", "Total")], [[_pct(c) for c in row[1:4]]], [None], "none"))
    return out


def lgbtq_online(text: str) -> list[Table]:
    t = _find(md_tables(text), "LGBTQ adults are more likely than those who aren")
    rows = [r for r in t["rows"] if r[0] in PARTY]
    q = ("In general, do you think personal relationships people form online are not as meaningful as in-person "
         "relationships, or can be just as meaningful?")
    return [Table("online-relationships", q, ["Are not as meaningful", "Can be just as meaningful", "Not sure"],
                  [("pew", r[0]) for r in rows], [[_pct(c) for c in r[1:4]] for r in rows], [None] * len(rows), "none")]


def media_criticism(text: str) -> list[Table]:
    t = _find(md_tables(text), "80% of Americans say criticism from news organizations")
    groups, latest = t["header"][1:], t["rows"][0]
    if latest[0] != "8/2026":
        raise ValueError("Pew media-criticism chart: first row is not the 2026 survey")
    q = ("Do you think criticism from news organizations keeps political leaders from doing their job, or keeps "
         "political leaders from doing things that shouldn't be done?")
    options = ["Keeps them from doing things that shouldn't be done", "Keeps them from doing their job"]
    return [Table("media-criticism", q, options, [("pew", g) for g in groups],
                  [[_pct(c), 1 - _pct(c)] for c in latest[1:]], [None] * len(groups), "none", complement=True)]


def trust_news(text: str) -> list[Table]:
    tables = md_tables(text)
    by_party = _find(tables, "Trust in information from national and local news organizations has risen")
    by_age = _find(tables, "Younger Democrats less likely than older Democrats")
    if by_party["header"][-1] != "Sept. 2026":
        raise ValueError("Pew trust chart: last column is not Sept. 2026")
    options = ["A lot or some", "Not too much or none at all"]
    out, item = [], ""
    rows_by_item: dict[str, list[tuple[str, float]]] = {}
    for r in by_party["rows"]:
        if not r[-1]:
            item = r[0]
            continue
        rows_by_item.setdefault(item, []).append((r[0], _pct(r[-1])))
    items = by_age["header"][2:]
    for r in by_age["rows"]:
        age = AGES[r[0]]
        party = PARTY[r[1]][0].replace("US adults", f"US adults aged {age}")
        for k, it in enumerate(items):
            rows_by_item.setdefault(it, []).append((party, _pct(r[2 + k])))
    for it, cols in rows_by_item.items():
        q = f"How much, if at all, do you trust the information you get from {it.lower()}?"
        out.append(Table(f"trust:{it}", q, options, [("pew", g) for g, _ in cols], [[s, 1 - s] for _, s in cols],
                         [None] * len(cols), "none", complement=True))
    return out


READERS = {"pew_tech_power": tech_power, "pew_lgbtq_online_communities": lgbtq_online,
           "pew_media_criticism": media_criticism, "pew_trust_news": trust_news}


def group(label: str) -> tuple[str, str] | None:
    """Pew column labels are either a PARTY key or an already-written group (age x party)."""
    if label == "Total":
        return "US adults", "all"
    if label in PARTY:
        return PARTY[label]
    if label.startswith("US adults aged"):
        return label, "age_party"
    return None
