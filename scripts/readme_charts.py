"""Draw the README's hero, charts and finding cards from the result files.

    python scripts/readme_charts.py [--fonts DIR ...]

Every number drawn here is read from a result file in this repo; nothing is typed in.
Writes PNGs (2x, on their own paper background so they read on light and dark pages)
to assets/readme/. Needs matplotlib, fonttools and brotli.

Fonts follow the report page (site/template.html): Charis SIL from video/assets/fonts/,
plus Inter and IBM Plex Mono if found in a --fonts directory or installed. Without
them it falls back to DejaVu, and the numbers stay the same.
"""

from __future__ import annotations

import argparse
import json
import logging
import tempfile
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from matplotlib.patches import Circle, FancyBboxPatch, Rectangle  # noqa: E402

logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)  # "Medium" families have no 400

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "readme"
DPI = 200  # 8 in wide -> 1600 px, shown at about half that

# Palette from site/template.html (light theme). Green marks LGM-1 and nothing else.
PAPER, CARD, INK, BODY = "#f5f3ee", "#fbfaf7", "#1b1c19", "#2b2c28"
MUTED, LINE, SOFT = "#6d6c64", "#dcd9cf", "#ebe8e0"
LGM, LGM_SOFT, DARK, GREY, EVEN = "#2e6b45", "#dfeadf", "#2c2d29", "#a3a197", "#cfccc1"
LOSS, LOSS_SOFT = "#a8452e", "#f3e3dc"
MINUS = "−"

FONT = {"serif": "DejaVu Serif", "sans": "DejaVu Sans", "sans_med": "DejaVu Sans",
        "mono": "DejaVu Sans Mono", "mono_med": "DejaVu Sans Mono"}


# ---------- fonts ----------

def _register(path: Path, tmp: Path) -> str:
    """Register one font file (woff2 converted to ttf) and return its family name."""
    if path.suffix == ".woff2":
        from fontTools.ttLib import TTFont

        font = TTFont(str(path))
        font.flavor = None
        target = tmp / (path.stem + ".ttf")
        font.save(str(target))
        path = target
    font_manager.fontManager.addfont(str(path))
    return font_manager.FontProperties(fname=str(path)).get_name()


def load_fonts(extra_dirs: list[Path]) -> None:
    tmp = Path(tempfile.mkdtemp(prefix="lgm-fonts-"))
    found: set[str] = set()
    for folder in [ROOT / "video" / "assets" / "fonts", *extra_dirs]:
        for path in sorted(folder.glob("*")):
            if path.suffix in {".woff2", ".ttf", ".otf"}:
                found.add(_register(path, tmp))
    installed = {f.name for f in font_manager.fontManager.ttflist} | found
    wanted = {"serif": ["Charis SIL"], "sans": ["Inter"], "sans_med": ["Inter Medium", "Inter"],
              "mono": ["IBM Plex Mono"], "mono_med": ["IBM Plex Mono Medium", "IBM Plex Mono"]}
    for role, names in wanted.items():
        match = next((n for n in names if n in installed), None)
        if match:
            FONT[role] = match
        else:
            print(f"note: {names[0]} not found, using {FONT[role]}")


# ---------- numbers ----------

def r1_float(v: float) -> str:
    """Python float rounding: what the README's t25 tables use (14.85 -> 14.8)."""
    return f"{v:.1f}"


def r_half_up(v: float, places: int = 1) -> str:
    """Half-up on the stored decimal: what the README's t32 and live tables use (2.05 -> 2.1)."""
    q = Decimal(1).scaleb(-places)
    s = str(Decimal(repr(v)).quantize(q, rounding=ROUND_HALF_UP))
    return s.replace("-", MINUS)


def signed(v: float) -> str:
    s = r_half_up(v)
    return s if s.startswith(MINUS) else "+" + s


def load(rel: str) -> dict:
    return json.loads((ROOT / rel).read_text())


# ---------- canvas ----------

class Canvas:
    """A figure whose single axes is measured in inches from the top-left corner."""

    def __init__(self, w: float, h: float):
        self.w, self.h = w, h
        self.fig = plt.figure(figsize=(w, h), dpi=DPI)
        self.ax = self.fig.add_axes((0, 0, 1, 1))
        self.ax.set_xlim(0, w)
        self.ax.set_ylim(h, 0)
        self.ax.axis("off")
        self.ax.add_patch(FancyBboxPatch((0.02, 0.02), w - 0.04, h - 0.04,
                                         boxstyle="round,pad=0,rounding_size=0.14",
                                         fc=PAPER, ec=LINE, lw=0.8))

    def text(self, x, y, s, size=9, font="mono", color=BODY, **kw):
        kw.setdefault("va", "baseline")
        return self.ax.text(x, y, s, fontsize=size, fontfamily=FONT[font], color=color, **kw)

    def line(self, xs, ys, color=LINE, lw=0.8, **kw):
        self.ax.plot(xs, ys, color=color, lw=lw, solid_capstyle="butt", **kw)

    def dot(self, x, y, r, fc, ec=None, lw=1.2, z=3):
        self.ax.add_patch(Circle((x, y), r, fc=fc, ec=ec or fc, lw=lw, zorder=z))

    def rect(self, x, y, w, h, fc, ec="none", lw=0.8, z=2, rounding=0.0):
        if rounding:
            self.ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={rounding}",
                                             fc=fc, ec=ec, lw=lw, zorder=z))
        else:
            self.ax.add_patch(Rectangle((x, y), w, h, fc=fc, ec=ec, lw=lw, zorder=z))

    def header(self, title: str, subtitle: list[str]) -> float:
        self.text(0.45, 0.62, title, size=14, font="sans_med", color=INK)
        y = 0.62
        for line in subtitle:
            y += 0.24
            self.text(0.45, y, line, size=8.5, color=MUTED)
        return y

    def save(self, name: str) -> None:
        OUT.mkdir(parents=True, exist_ok=True)
        self.fig.savefig(OUT / name, dpi=DPI, transparent=True)
        plt.close(self.fig)
        print("wrote", (OUT / name).relative_to(ROOT))


# ---------- shared derived numbers ----------

FRONTIER = ["Claude Opus 5.5", "GPT-6.1 Sol", "Gemini 4 Argon", "GPT-6.1 Terra", "Claude Haiku 5.5"]
NOT_FRONTIER = {"LGM-1", "Even split", "Jev 1.14"}
PUBLISHED = "US polls (OpinionQA)"


def benchmark_summary(t25: dict) -> dict:
    """Mean over the eight unpublished domains, LGM-1 against the best frontier model on each."""
    domains = [d for d in t25 if d != PUBLISHED]
    mean = lambda xs: sum(xs) / len(xs)  # noqa: E731
    return {
        "domains": len(domains),
        "lgm_off": mean([t25[d]["LGM-1"]["points_off"] for d in domains]),
        "best_off": mean([min(t25[d][m]["points_off"] for m in FRONTIER) for d in domains]),
        "lgm_top": mean([t25[d]["LGM-1"]["top_answer"] for d in domains]),
        "best_top": mean([max(t25[d][m]["top_answer"] for m in FRONTIER) for d in domains]),
        "wins": sum(t25[d]["LGM-1"]["points_off"] < min(t25[d][m]["points_off"] for m in FRONTIER)
                    for d in domains),
    }


SUB_NAMES = {"claude-fable-5.2": "Claude Fable 5.2", "claude-opus-5.5": "Claude Opus 5.5",
             "claude-sonnet-5.5": "Claude Sonnet 5.5", "claude-haiku-5.5": "Claude Haiku 5.5",
             "lgm-1": "LGM-1", "Even split": "Even split"}


# ---------- hero ----------

def hero(t25: dict) -> None:
    s = benchmark_summary(t25)
    c = Canvas(8, 2.9)
    c.text(0.5, 0.62, "Research preview · weights, code and every prediction", size=8.5, color=MUTED)
    t = c.text(0.46, 1.42, "LGM", size=50, font="serif", color=INK)
    c.fig.canvas.draw()
    box = t.get_window_extent().transformed(c.ax.transData.inverted())
    c.text(box.x1 + 0.01, 1.42, "-1", size=50, font="serif", color=LGM)
    c.text(0.5, 1.86, "Predicting how groups of people answer", size=15, font="serif", color=BODY)
    c.text(0.5, 2.42, r1_float(s["lgm_off"]), size=24, font="sans_med", color=LGM)
    c.text(1.32, 2.24, f"points off per option on judgments nobody publishes", size=8.5, color=BODY)
    c.text(1.32, 2.44, f"best frontier model on each: {r1_float(s['best_off'])}   (lower is better)",
           size=8.5, color=MUTED)
    brand_mark(c, x0=5.6, y0=0.5, cell=0.18, gap=0.04)
    c.save("hero.png")


def brand_mark(c: Canvas, x0: float, y0: float, cell: float, gap: float) -> None:
    """The pixel figure from site/brand/banner-ideogram.png: a 9x9 grid, a few cells green."""
    green = {(4, 2), (4, 3), (5, 2), (5, 3), (5, 4), (6, 1), (6, 2), (6, 3), (6, 4), (7, 1), (7, 3)}
    for row in range(9):
        for col in range(9):
            fc = LGM if (row, col) in green else "#dddad2"
            c.rect(x0 + col * (cell + gap), y0 + row * (cell + gap), cell, cell, fc=fc, rounding=0.02)


# ---------- chart: benchmark by domain ----------

def chart_benchmark(t25: dict) -> None:
    s = benchmark_summary(t25)
    domains = [d for d in t25 if d != PUBLISHED]
    c = Canvas(8, 7.4)
    y = c.header(f"LGM-1 is closest on {s['wins']} of {s['domains']} judgments nobody publishes",
                 ["Points off per option: mean gap between predicted and real share, in percentage",
                  f"points. Lower is better. Average over the {s['domains']}: LGM-1 {r1_float(s['lgm_off'])}, "
                  f"best frontier model on each {r1_float(s['best_off'])}."])
    px0, px1, vmax = 2.5, 5.7, 35.0
    xv = lambda v: px0 + (px1 - px0) * v / vmax  # noqa: E731
    top = y + 0.5
    c.text(5.95, top - 0.05, "LGM-1 vs closest", size=7.5, color=MUTED)
    for tick in (0, 10, 20, 30):
        c.text(xv(tick), top - 0.05, str(tick), size=7.5, color=MUTED, ha="center")
    rows = domains + [None, PUBLISHED]
    row_h, yy = 0.43, top + 0.12
    ends = []
    for d in rows:
        if d is None:
            c.text(0.45, yy + 0.22, "Published polls (Pew, by party, age and race)", size=7.5, color=MUTED)
            yy += 0.3
            continue
        benchmark_row(c, t25[d], d, yy + row_h / 2, xv)
        ends.append(yy + row_h)
        yy += row_h
    for tick in (0, 10, 20, 30):
        c.line([xv(tick)] * 2, [top + 0.08, yy], color=SOFT, lw=0.8, zorder=1)
    yy += 0.4
    legend(c, yy, [("lgm", "LGM-1"), ("best", "closest frontier model (named right)"),
                   ("other", "other frontier models"), ("even", "even split")])
    c.text(0.45, yy + 0.42, "Frontier: Claude Opus 5.5, GPT-6.1 Sol, Gemini 4 Argon, GPT-6.1 Terra, Claude Haiku 5.5;",
           size=7.5, color=MUTED)
    c.text(0.45, yy + 0.62, "on US polls only Terra and Haiku were run. Every benchmark question is held out of training.",
           size=7.5, color=MUTED)
    c.text(0.45, yy + 0.88, "Source: results/t25_accuracy.json", size=7.5, color=MUTED)
    c.save("benchmark-by-domain.png")


def benchmark_row(c: Canvas, row: dict, name: str, ym: float, xv) -> None:
    ran = [m for m in FRONTIER if m in row]
    best = min(ran, key=lambda m: row[m]["points_off"])
    lgm, best_v = row["LGM-1"]["points_off"], row[best]["points_off"]
    lost = best_v < lgm
    c.text(0.45, ym - 0.01, name, size=9, font="sans", color=INK)
    c.text(0.45, ym + 0.16, f"{row['LGM-1']['rooms']:,} rooms", size=7.5, color=MUTED)
    c.line([xv(0), xv(35)], [ym, ym], color=LINE, lw=0.8)
    even = row["Even split"]["points_off"]
    c.line([xv(even)] * 2, [ym - 0.07, ym + 0.07], color=GREY, lw=1.6)
    for m in ran:
        if m != best:
            c.dot(xv(row[m]["points_off"]), ym, 0.045, fc=EVEN, ec=GREY, lw=0.8)
    c.dot(xv(best_v), ym, 0.055, fc=PAPER, ec=DARK, lw=1.6, z=4)
    c.dot(xv(lgm), ym, 0.065, fc=LGM, ec=PAPER, lw=1.2, z=5)
    c.text(5.95, ym - 0.01, r1_float(lgm), size=9, font="mono_med", color=INK)
    c.text(6.33, ym - 0.01, f"vs {r1_float(best_v)}", size=9, color=MUTED)
    c.text(5.95, ym + 0.16, best + (" closer" if lost else ""), size=7.5, color=LOSS if lost else MUTED)


def legend(c: Canvas, y: float, items: list[tuple[str, str]]) -> None:
    x = 0.45
    for kind, label in items:
        if kind == "lgm":
            c.dot(x + 0.06, y - 0.04, 0.06, fc=LGM)
        elif kind == "best":
            c.dot(x + 0.06, y - 0.04, 0.05, fc=PAPER, ec=DARK, lw=1.6)
        elif kind == "other":
            c.dot(x + 0.06, y - 0.04, 0.045, fc=EVEN, ec=GREY, lw=0.8)
        elif kind == "even":
            c.line([x + 0.06] * 2, [y - 0.11, y + 0.03], color=GREY, lw=1.6)
        t = c.text(x + 0.18, y, label, size=7.5, color=BODY)
        c.fig.canvas.draw()
        x = t.get_window_extent().transformed(c.ax.transData.inverted()).x1 + 0.25


# ---------- chart: reasoning-on frontier, 800 rooms ----------

def chart_reasoning(t32: dict) -> None:
    models = [("Claude Fable 5.2 (reasoning on)", "Fable 5.2", DARK, "o"),
              ("Claude Opus 5.5 (reasoning on)", "Opus 5.5", GREY, "s")]
    domains = [d for d in t32 if not d.startswith("_")]
    total = domains.pop()  # "All eight unpublished domains" is written last
    c = Canvas(8, 6.95)
    y = c.header("With reasoning on, Claude Fable 5.2 and Opus 5.5 are still further off",
                 [f"{t32['_rooms']} benchmark rooms, 100 per unpublished domain. Each model's points off minus",
                  "LGM-1's on the same rooms, with 95% interval. Right of zero: LGM-1 is closer."])
    px0, px1, lo, hi = 2.5, 5.0, -6.0, 12.0
    xv = lambda v: px0 + (px1 - px0) * (v - lo) / (hi - lo)  # noqa: E731
    top = y + 0.5
    for tick in (-5, 0, 5, 10):
        c.text(xv(tick), top - 0.05, f"{tick:+d}".replace("-", MINUS) if tick else "0", size=7.5,
               color=MUTED, ha="center")
    c.text(5.25, top - 0.05, "Fable 5.2", size=7.5, color=MUTED)
    c.text(6.5, top - 0.05, "Opus 5.5", size=7.5, color=MUTED)
    yy, row_h = top + 0.12, 0.42
    for d in domains + [None, total]:
        if d is None:
            c.line([0.45, 7.55], [yy + 0.08, yy + 0.08], color=LINE, lw=0.8)
            yy += 0.16
            continue
        reasoning_row(c, t32[d], "All 800 rooms" if d == total else d, yy + row_h / 2, xv, models, d == total)
        yy += row_h
    c.line([xv(0)] * 2, [top + 0.08, yy], color=MUTED, lw=0.9)
    for tick in (-5, 5, 10):
        c.line([xv(tick)] * 2, [top + 0.08, yy], color=SOFT, lw=0.8, zorder=1)
    yy += 0.25
    c.text(xv(0) - 0.08, yy, "frontier closer", size=7.5, color=LOSS, ha="right")
    c.text(xv(0) + 0.08, yy, "LGM-1 closer", size=7.5, color=LGM)
    yy += 0.35
    x = 0.45
    for _, label, color, shape in models:
        marker(c, x + 0.06, yy - 0.04, color, shape)
        c.text(x + 0.18, yy, f"Claude {label}", size=7.5, color=BODY)
        x += 1.55
    c.text(0.45, yy + 0.26, "Both answered as Claude Code subagents told to use no search: an instruction, not a sandbox.",
           size=7.5, color=MUTED)
    c.text(0.45, yy + 0.46, "Source: experiments/results/t32_reasoning_frontier.json", size=7.5, color=MUTED)
    c.save("reasoning-800-rooms.png")


def marker(c: Canvas, x: float, y: float, color: str, shape: str, z: int = 4) -> None:
    if shape == "o":
        c.dot(x, y, 0.05, fc=color, ec=color, lw=0.5, z=z)
    else:
        c.rect(x - 0.045, y - 0.045, 0.09, 0.09, fc=color, ec=color, lw=0.5, z=z)


def reasoning_row(c, row, label, ym, xv, models, bold) -> None:
    c.text(0.45, ym + 0.03, label, size=9, font="sans_med" if bold else "sans", color=INK)
    for i, (key, _, color, shape) in enumerate(models):
        m = row[key]
        lo, hi = m["minus_lgm_ci"]
        yo = ym + (-0.06 if i == 0 else 0.06)
        c.line([xv(lo), xv(hi)], [yo, yo], color=color, lw=1.6)
        marker(c, xv(m["minus_lgm"]), yo, color, shape)
        text = f"{signed(m['minus_lgm'])} [{r_half_up(lo)}, {r_half_up(hi)}]"
        c.text(5.25 + 1.25 * i, ym + 0.03, text, size=8, font="mono_med" if bold else "mono",
               color=LOSS if m["minus_lgm"] < 0 else BODY)


# ---------- chart: fresh polls, where LGM-1 loses ----------

def chart_fresh_polls(sub: dict) -> None:
    overall = sub["Overall"]
    order = sorted(overall, key=lambda k: overall[k]["points_off"]["value"])
    n = overall["lgm-1"]
    c = Canvas(8, 5.6)
    y = c.header("On fresh published polls, every Claude model we tried is closer than LGM-1",
                 [f"{n['rooms']} rooms from {n['questions']} poll questions first published after LGM-1 was trained.",
                  "Lines are 95% intervals over questions."])
    top = y + 0.55
    c.text(0.45, top - 0.05, "Points off per option (lower is better)", size=8, font="mono_med", color=INK)
    c.text(4.75, top - 0.05, "Gap between groups, predicted ÷ real", size=8, font="mono_med", color=INK)
    lx0, lx1, lmax = 1.95, 3.85, 16.0
    rx0, rx1 = 6.0, 7.45
    lv = lambda v: lx0 + (lx1 - lx0) * v / lmax  # noqa: E731
    rv = lambda v: rx0 + (rx1 - rx0) * v  # noqa: E731
    yy, row_h = top + 0.3, 0.42
    for key in order:
        poll_row(c, overall[key], SUB_NAMES[key], key, yy + row_h / 2, lv, rv)
        yy += row_h
    for tick in (0, 5, 10, 15):
        c.text(lv(tick), yy + 0.18, str(tick), size=7.5, color=MUTED, ha="center")
        c.line([lv(tick)] * 2, [top + 0.15, yy], color=SOFT, lw=0.8, zorder=1)
    for tick in (0, 0.5, 1):
        c.text(rv(tick), yy + 0.18, f"{tick:.1f}" if tick else "0", size=7.5, color=MUTED, ha="center")
        c.line([rv(tick)] * 2, [top + 0.15, yy], color=MUTED if tick == 1 else SOFT, lw=0.8,
               ls="--" if tick == 1 else "-", zorder=1)
    c.text(rv(1) - 0.06, top + 0.25, "true size", size=7.5, color=MUTED, ha="right")
    yy += 0.55
    c.text(0.45, yy, "The Claude models answered blind as Claude Code subagents told to use no search: an instruction,",
           size=7.5, color=MUTED)
    c.text(0.45, yy + 0.2, "not a sandbox. They read all groups of a question together; LGM-1 sees one group at a time.",
           size=7.5, color=MUTED)
    c.text(0.45, yy + 0.46, "Source: live/results_sub400.json (built from live/sub400.jsonl and live/preds_sub/)",
           size=7.5, color=MUTED)
    c.save("fresh-polls.png")


def poll_row(c, m, name, key, ym, lv, rv) -> None:
    is_lgm, is_even = key == "lgm-1", key == "Even split"
    fill = LGM if is_lgm else (EVEN if is_even else GREY)
    c.text(0.45, ym + 0.04, name, size=9, font="sans_med" if is_lgm else "sans", color=INK)
    v, (lo, hi) = m["points_off"]["value"], m["points_off"]["ci95"]
    c.rect(lv(0), ym - 0.1, lv(v) - lv(0), 0.2, fc=fill, z=2)
    c.line([lv(lo), lv(hi)], [ym, ym], color=INK if not is_lgm else BODY, lw=1.0)
    c.line([lv(lo)] * 2, [ym - 0.05, ym + 0.05], color=INK, lw=1.0)
    c.line([lv(hi)] * 2, [ym - 0.05, ym + 0.05], color=INK, lw=1.0)
    c.text(lv(hi) + 0.08, ym + 0.04, f"{r_half_up(v)}", size=8.5, font="mono_med", color=INK)
    c.text(lv(hi) + 0.08 + 0.32, ym + 0.04, f"[{r_half_up(lo)}, {r_half_up(hi)}]", size=7.5, color=MUTED)
    if is_even:
        c.text(rv(0), ym + 0.04, "–", size=8.5, color=MUTED)
        return
    g = m["who_size"]["value"]
    c.rect(rv(0), ym - 0.1, rv(g) - rv(0), 0.2, fc=fill, z=2)
    c.text(rv(g) + 0.07, ym + 0.04, r_half_up(g, 2), size=8.5, font="mono_med", color=INK)


# ---------- finding cards ----------

def cards(t25: dict, t32: dict, sub: dict) -> None:
    s = benchmark_summary(t25)
    all32 = t32["All eight unpublished domains"]
    fable = all32["Claude Fable 5.2 (reasoning on)"]["points_off"]
    opus = all32["Claude Opus 5.5 (reasoning on)"]["points_off"]
    ov = sub["Overall"]
    items = [
        (True, f"{r1_float(s['lgm_off'])} vs {r1_float(s['best_off'])}",
         ["points off per option on judgments nobody",
          "publishes, against the best frontier model on",
          f"each; top answer right {s['lgm_top']:.0f}% vs {s['best_top']:.0f}%"],
         "results/t25_accuracy.json"),
        (True, f"{r_half_up(all32['LGM-1']['points_off'])} vs {r_half_up(fable)}",
         ["on 800 of those rooms with Claude Fable 5.2's",
          f"reasoning on (Opus 5.5: {r_half_up(opus)}). Not a test of",
          "whether reasoning helps: no same-room baseline"],
         "experiments/results/t32_reasoning_frontier.json"),
        (False, f"{r_half_up(ov['lgm-1']['points_off']['value'])} vs {r_half_up(ov['claude-fable-5.2']['points_off']['value'])}",
         [f"on {ov['lgm-1']['rooms']} rooms of fresh published polls: Claude",
          "Fable 5.2 is closer, and so is every Claude",
          "model we tried, down to Haiku 5.5"],
         "live/results_sub400.json"),
        (False, f"{r_half_up(ov['lgm-1']['who_size']['value'], 2)} vs {r_half_up(ov['claude-fable-5.2']['who_size']['value'], 2)}",
         ["size of the gaps between groups, predicted",
          "over real, on the same polls: LGM-1 draws",
          "groups far closer together than they are"],
         "live/results_sub400.json"),
    ]
    c = Canvas(8, 4.3)
    cw, ch, gx, gy, x0, y0 = 3.45, 1.8, 0.2, 0.2, 0.45, 0.3
    for i, item in enumerate(items):
        card(c, x0 + (i % 2) * (cw + gx), y0 + (i // 2) * (ch + gy), cw, ch, *item)
    c.save("findings.png")


def card(c, x, y, w, h, win, big, lines, source) -> None:
    c.rect(x, y, w, h, fc=CARD, ec=LINE, lw=0.8, rounding=0.08)
    chip_fc, chip_ink, chip = (LGM_SOFT, LGM, "LGM-1 closer") if win else (LOSS_SOFT, LOSS, "Frontier closer")
    c.rect(x + 0.22, y + 0.2, 0.13 + 0.072 * len(chip), 0.22, fc=chip_fc, rounding=0.03, z=3)
    c.text(x + 0.29, y + 0.355, chip, size=7.5, font="mono_med", color=chip_ink, zorder=4)
    c.text(x + 0.22, y + 0.82, big, size=20, font="sans_med", color=INK)
    for j, line in enumerate(lines):
        c.text(x + 0.22, y + 1.08 + 0.18 * j, line, size=8, color=BODY)
    c.text(x + 0.22, y + h - 0.12, source, size=7, color=MUTED)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--fonts", type=Path, action="append", default=[], help="extra font folder(s)")
    args = ap.parse_args()
    load_fonts(args.fonts)
    t25 = load("results/t25_accuracy.json")
    t32 = load("experiments/results/t32_reasoning_frontier.json")
    sub = load("live/results_sub400.json")
    hero(t25)
    chart_benchmark(t25)
    chart_reasoning(t32)
    chart_fresh_polls(sub)
    cards(t25, t32, sub)


if __name__ == "__main__":
    main()
