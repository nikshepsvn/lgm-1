"""Read each pollster's published tables into one shape: a question, its options, and one column of shares per
breakdown group. No wording or filtering decisions here (build.py makes those); a table we cannot read raises.
"""
import re
from dataclasses import dataclass
from pathlib import Path

import openpyxl


@dataclass
class Table:
    table_id: str
    question: str
    options: list[str]
    columns: list[tuple[str, str]]       # (category, label), e.g. ("gender", "Female")
    shares: list[list[float | None]]     # one list per column, aligned with options; fractions
    n: list[float | None]                # sample size per column (unweighted where published)
    n_kind: str                          # "unweighted", "weighted" or "none"
    complement: bool = False             # one side published, the other is 100 minus it (Pew)
    base: str = ""                       # who was asked, where the table says (Opinium)


def _clean(text: object) -> str:
    return " ".join(str(text or "").replace("\u2019", "'").split())


def _num(x: object) -> float | None:
    return float(x) if isinstance(x, (int, float)) and not isinstance(x, bool) else None


def _ffill(row: tuple, start: int) -> list[str]:
    """Spanning header cells (a category over several columns) carry forward to the columns they cover."""
    out, last = [], ""
    for cell in row[start:]:
        last = _clean(cell) or last
        out.append(last)
    return out


# ---------------------------------------------------------------- Emerson (SPSS-style crosstabs sheet)

def emerson(path: Path) -> list[Table]:
    rows = list(openpyxl.load_workbook(path, read_only=True, data_only=True)["crosstabs"].iter_rows(values_only=True))
    # Columns 0-1 hold (category, value) in the body; from column 2 each question spans Count/Row N % pairs.
    questions, labels = _ffill(rows[0], 2), _ffill(rows[1], 2)
    kinds = [_clean(c) for c in rows[2][2:]]
    spans: dict[str, list[tuple[int, str, str]]] = {}
    for k, q in enumerate(questions):
        if q and k < len(kinds):
            spans.setdefault(q, []).append((k + 2, labels[k], kinds[k]))
    return [_emerson_table(q, cols, rows[3:]) for q, cols in spans.items() if not q.startswith("Combined")]


def _emerson_table(question: str, cols: list[tuple[int, str, str]], body: list[tuple]) -> Table:
    pct = [(j, lab) for j, lab, kind in cols if kind == "Row N %" and lab != "Total"]
    count_total = [j for j, lab, kind in cols if kind == "Count" and lab == "Total"]
    if not pct or len(count_total) != 1:
        raise ValueError(f"Emerson table without percent/total columns: {question[:60]}")
    columns, shares, ns, category, seen_total = [], [], [], "", False
    for r in body:
        category = _clean(r[0]) or category
        value = _clean(r[1])
        if not value:
            continue
        if value == "Total":
            if seen_total:
                continue
            seen_total, category_label = True, ("Total", "Total")
        else:
            category_label = (category, value)
        columns.append(category_label)
        shares.append([_num(r[j]) for j, _ in pct])
        ns.append(_num(r[count_total[0]]))
    return Table(question[:80], question, [lab for _, lab in pct], columns, shares, ns, "weighted")


# ---------------------------------------------------------------- More in Common (one block per grid item)

def mic(path: Path, skip: tuple[str, ...] = ()) -> list[Table]:
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    tables = []
    for ws in wb.worksheets:
        if ws.title.lower().startswith(("cover", "table of contents")) or ws.title in skip:
            continue
        tables += _mic_sheet(ws.title, list(ws.iter_rows(values_only=True)))
    return tables


def _mic_sheet(name: str, rows: list[tuple]) -> list[Table]:
    var, stem = _clean(rows[0][0]), _clean(rows[1][0])
    out = []
    for i, r in enumerate(rows):
        if len(r) > 1 and _clean(r[1]) == "All":
            out.append(_mic_block(name, var, stem, rows[i - 1], r, rows[i + 1:]))
    if not out:
        raise ValueError(f"MiC sheet {name}: no header row")
    return out


def _mic_block(name: str, var: str, stem: str, cat_row: tuple, head: tuple, body: list[tuple]) -> Table:
    head_label = _clean(head[0])
    item = head_label.split(": ", 1)[1] if head_label.startswith(var + ": ") else ("" if head_label == var else head_label)
    cats, labels = _ffill(cat_row, 1), [_clean(c) for c in head[1:]]
    width = max(k for k, lab in enumerate(labels) if lab) + 1
    options, values, ns = [], [], [None] * width
    for r in body:
        label = _clean(r[0])
        if label == "Unweighted N":
            ns = [_num(x) for x in r[1:1 + width]]
            break
        if label:
            options.append(label)
            values.append([_num(x) for x in r[1:1 + width]])
    if "Net" in options:  # grids lead with summary rows (e.g. Positive, Negative, Net); the full scale follows
        cut = options.index("Net") + 1
        options, values = options[cut:], values[cut:]
    columns = [("Total", "All") if labels[k] == "All" else (cats[k], labels[k]) for k in range(width)]
    shares = [[values[o][k] for o in range(len(options))] for k in range(width)]
    question = f"{stem} {item}".strip() if item else stem
    return Table(f"{name}:{item}" if item else name, question, options, columns, shares, ns, "unweighted")


# ---------------------------------------------------------------- Opinium (one question per sheet)

def opinium(path: Path, skip: tuple[str, ...] = ()) -> list[Table]:
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    tables = []
    for ws in wb.worksheets:
        if ws.title in ("FRONT PAGE", "Index") or ws.title.startswith("Summary") or ws.title in skip:
            continue
        rows = list(ws.iter_rows(values_only=True))
        if not rows or not _clean(rows[0][0]).startswith("Q:"):
            raise ValueError(f"Opinium sheet {ws.title}: no question row")
        tables.append(_opinium_sheet(ws.title, rows))
    return tables


def _opinium_sheet(name: str, rows: list[tuple]) -> Table:
    raw = str(rows[0][0])
    raw = re.sub(r"^Q:\s*[\w.]+\.\s*", "", raw.strip())
    question = _clean(raw.replace("\u2026", "...").replace("\n", " "))
    cats, labels = _ffill(rows[1], 1), [_clean(c) for c in rows[2][1:]]
    width = max(k for k, lab in enumerate(labels) if lab) + 1
    options, values, ns, base = [], [], [None] * width, ""
    for r in rows[3:]:
        label = _clean(r[0])
        if label.startswith("Base:") and "(Unweighted)" in label:
            ns, base = [_num(x) for x in r[1:1 + width]], label
        elif label.startswith(("Base:", "Return to index")):
            continue
        elif label:
            options.append(label)
            values.append([_num(x) for x in r[1:1 + width]])
    columns = [("Total", "Total") if labels[k] == "Total" else (cats[k], labels[k]) for k in range(width)]
    shares = [[values[o][k] for o in range(len(options))] for k in range(width)]
    return Table(name, question, options, columns, shares, ns, "unweighted", base=base)


# ---------------------------------------------------------------- Pew (markdown tables from the .md endpoint)

def md_tables(text: str) -> list[dict]:
    """Every markdown table with the chart title and subtitle above it."""
    tables, title, subtitle, cur = [], "", "", None
    for line in text.splitlines():
        if line.startswith("### "):
            title, subtitle = line[4:].strip(), ""
        elif line.startswith("*") and line.endswith("*") and not line.startswith("**"):
            subtitle = line.strip("*").strip()
        if line.startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if cur is None:
                cur = {"title": title, "subtitle": subtitle, "header": cells, "rows": []}
            elif not set("".join(cells)) <= set("-: "):
                cur["rows"].append(cells)
        elif cur is not None:
            tables.append(cur)
            cur = None
    if cur is not None:
        tables.append(cur)
    return tables
