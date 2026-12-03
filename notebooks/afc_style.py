"""House style for the Arsenal 2025/26 notebook: palette, fonts, chart furniture and table styling.

Every chart in the notebook goes through `figure()` and `finish()`, so titles, subtitles, source
notes and the saved PNGs in `figures/` all look the same. Change the look here, not per chart.
"""
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib import font_manager

# Palette. Arsenal red carries the story, everything else stays quiet.
RED = "#DB0007"        # Arsenal, wins, the 2025/26 season
NAVY = "#1F3A60"       # losses, the strongest contrast to red
GOLD = "#9C824A"       # annotation accent only (milestones), never a data series
INK = "#1B1F27"        # titles and labels
MUTED = "#5C6370"      # subtitles, tick labels, notes
CONTEXT = "#C4C7CC"    # every team or season that is not the focus
DRAW = "#A9A398"       # draws (always shown with a text label, it is low contrast)
HAIR = "#E6E2D9"       # grid lines
PAPER = "#FBF9F4"      # chart background
RESULT = {"W": RED, "D": DRAW, "L": NAVY}
RESULT_NAME = {"W": "Win", "D": "Draw", "L": "Loss"}
# Earlier seasons on one blue ramp, light to dark, with 2025/26 in red (validated as an ordinal ramp).
SEASON = {"2022/23": "#9AAACB", "2023/24": "#6880AC", "2024/25": "#3B5684", "2025/26": RED}

FIGURES = Path(__file__).resolve().parent.parent / "figures"
SOURCE_FD = "Data: football-data.co.uk"
SOURCE_OF = "Data: openfootball (CC0)"


def _font(candidates):
    have = {f.name for f in font_manager.fontManager.ttflist}
    return next((c for c in candidates if c in have), "DejaVu Sans")


TITLE_FONT = _font(["Franklin Gothic Demi Cond", "Franklin Gothic Demi", "Franklin Gothic Medium", "Bahnschrift", "Segoe UI Semibold"])
BODY_FONT = _font(["Franklin Gothic Book", "Bahnschrift", "Segoe UI"])


def _register_bold(family, bold_family):
    """Windows ships Franklin Gothic Book and Demi as separate families, so matplotlib cannot find a bold
    'Franklin Gothic Book'. Register the Demi file as that family's bold weight."""
    import dataclasses
    fm = font_manager.fontManager
    demi = next((f for f in fm.ttflist if f.name == bold_family and f.style == "normal"), None)
    if demi and not any(f.name == family and f.weight == 700 for f in fm.ttflist):
        fm.ttflist.append(dataclasses.replace(demi, name=family, weight=700))
        cached = getattr(fm, "_findfont_cached", None)   # clear matplotlib's lookup cache if it exists
        if cached is not None and hasattr(cached, "cache_clear"):
            cached.cache_clear()


if BODY_FONT == "Franklin Gothic Book":
    _register_bold(BODY_FONT, "Franklin Gothic Demi")


def apply():
    """Set matplotlib defaults. Call once at the top of the notebook."""
    plt.rcParams.update({
        "figure.facecolor": PAPER, "axes.facecolor": PAPER, "savefig.facecolor": PAPER,
        "figure.dpi": 110, "savefig.dpi": 200,
        "font.family": BODY_FONT, "font.size": 10.5,
        "text.color": INK, "axes.labelcolor": MUTED, "axes.labelsize": 10,
        "xtick.color": MUTED, "ytick.color": MUTED, "xtick.labelsize": 9.5, "ytick.labelsize": 9.5,
        "axes.edgecolor": HAIR, "axes.linewidth": 1,
        "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
        "xtick.major.size": 0, "ytick.major.size": 0, "xtick.major.pad": 6, "ytick.major.pad": 6,
        "axes.grid": True, "axes.grid.axis": "y", "grid.color": HAIR, "grid.linewidth": 0.9,
        "axes.axisbelow": True, "axes.titlesize": 11.5, "axes.titlelocation": "left",
        "axes.titlecolor": INK, "axes.titlepad": 10, "axes.titleweight": "normal",
        "legend.frameon": False, "legend.fontsize": 9.5,
        "lines.solid_capstyle": "round", "lines.linewidth": 2,
    })


def figure(title, subtitle=None, *, kicker=None, size=(11, 5.5), **subplot_kw):
    """A figure with an editorial header above the plot area: a short red kicker (the section, in capitals),
    a headline that states the finding ("Out in front after 31 of 38 rounds") and a subtitle saying what
    is plotted. Returns (fig, ax) or (fig, axes) like plt.subplots.
    """
    from matplotlib.transforms import offset_copy
    fig, ax = plt.subplots(figsize=size, **subplot_kw)
    fig.text(0.0, 1.0, title, ha="left", va="bottom", fontsize=21, family=TITLE_FONT, color=INK,
             transform=fig.transFigure)
    if kicker:
        fig.text(0.0, 1.0, kicker.upper(), ha="left", va="bottom", fontsize=10, family=TITLE_FONT, color=RED,
                 transform=offset_copy(fig.transFigure, fig=fig, y=30, units="points"))
    if subtitle:
        fig.text(0.0, 0.985, subtitle, ha="left", va="top", fontsize=11, color=MUTED, transform=fig.transFigure)
    return fig, ax


def callout(ax, text, xy, xytext, rad=-0.25, **kw):
    """Annotate one moment that matters, with a curved leader line. Coordinates are data coordinates."""
    ax.annotate(text, xy, xytext=xytext, fontsize=9.5, color=INK, ha=kw.pop("ha", "left"), va=kw.pop("va", "center"),
                arrowprops=dict(arrowstyle="-|>", color=MUTED, lw=0.9, shrinkA=3, shrinkB=4, mutation_scale=9,
                                connectionstyle=f"arc3,rad={rad}"), **kw)


def end_dot(ax, x, y, color=RED, size=60):
    """A marker at the end of the highlighted line, ringed in the paper colour."""
    ax.scatter([x], [y], s=size, color=color, zorder=6, edgecolor=PAPER, linewidth=2, clip_on=False)


def finish(fig, name=None, *, source=SOURCE_FD, note=None, brand="Arsenal 2025/26 in data"):
    """Add the source line and a hairline above it, tighten the layout, save to figures/<name>.png and show it."""
    from matplotlib.lines import Line2D
    footer = source + (f"   |   {note}" if note else "")
    fig.tight_layout(rect=(0, 0.05, 1, 0.93))
    fig.add_artist(Line2D([0, 1], [0.035, 0.035], transform=fig.transFigure, color=HAIR, lw=0.9))
    fig.text(0.0, 0.0, footer, ha="left", va="bottom", fontsize=8.5, color=MUTED, transform=fig.transFigure)
    fig.text(1.0, 0.0, brand, ha="right", va="bottom", fontsize=8.5, color=RED,
             family=TITLE_FONT, transform=fig.transFigure)
    if name:
        FIGURES.mkdir(exist_ok=True)
        (FIGURES / f"{name}.png").parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(FIGURES / f"{name}.png", bbox_inches="tight", pad_inches=0.25)
    plt.show()


def end_label(ax, x, y, text, color=INK, bold=False, dx=6, **kw):
    """Direct label at the end of a line, in text ink unless it is the highlighted series."""
    ax.annotate(text, (x, y), xytext=(dx, 0), textcoords="offset points", va="center", fontsize=9.5,
                color=color, fontweight="bold" if bold else "normal", annotation_clip=False, **kw)


def spread(values, gap):
    """Nudge label positions apart so none are closer than `gap`, keeping their order.
    values: dict label -> y. Returns dict label -> adjusted y."""
    items = sorted(values.items(), key=lambda kv: kv[1], reverse=True)
    out, last = {}, None
    for k, v in items:
        v = v if last is None else min(v, last - gap)
        out[k], last = v, v
    return out


def bold_tick(ax, label, axis="y"):
    """Bold one tick label (the highlighted team) in text ink."""
    ticks = ax.get_yticklabels() if axis == "y" else ax.get_xticklabels()
    for t in ticks:
        if t.get_text() == label:
            t.set_fontweight("bold")
            t.set_color(INK)


def result_legend(ax, loc="upper left", **kw):
    from matplotlib.lines import Line2D
    handles = [Line2D([], [], marker="s", ls="", markersize=9, color=RESULT[r], label=RESULT_NAME[r]) for r in "WDL"]
    ax.legend(handles=handles, loc=loc, ncols=3, handletextpad=0.3, columnspacing=1.2, **kw)


# Tables -------------------------------------------------------------------------------------------

_TABLE_CSS = [
    {"selector": "", "props": f"font-family: '{BODY_FONT}', 'Segoe UI', sans-serif; font-size: 13px; "
                              "border-collapse: collapse; font-variant-numeric: tabular-nums;"},
    {"selector": "caption", "props": f"caption-side: top; text-align: left; font-family: '{TITLE_FONT}', sans-serif; "
                                     f"font-size: 17px; color: {INK}; padding: 0 0 8px 0;"},
    {"selector": "thead th", "props": f"background: {INK}; color: white; font-weight: 600; padding: 6px 10px; "
                                      "text-align: right; border: none;"},
    {"selector": "thead th.index_name, thead th.blank", "props": "text-align: left;"},
    {"selector": "tbody th", "props": f"text-align: left; font-weight: 500; padding: 5px 10px; color: {INK}; "
                                      f"border-bottom: 1px solid {HAIR};"},
    {"selector": "tbody td", "props": f"text-align: right; padding: 5px 10px; border-bottom: 1px solid {HAIR};"},
    {"selector": "tbody tr:hover", "props": "background: #F3EFE6;"},
]


def table(df, caption=None, highlight=None, fmt=None, bars=None):
    """Styled DataFrame: dark header, hairline rows, tabular figures, Arsenal row in bold red.

    highlight: index label to emphasise. bars: columns to give an in-cell bar (red, from zero).
    """
    sty = df.style.set_table_styles(_TABLE_CSS)
    if caption:
        sty = sty.set_caption(caption)
    if fmt:
        sty = sty.format(fmt, na_rep="")
    if bars:
        sty = sty.bar(subset=bars, color="#F2C4C6", vmin=0, height=60, align="left")
    if highlight is not None:
        sty = sty.apply(lambda r: [f"color: {RED}; font-weight: 700" if r.name == highlight else "" for _ in r], axis=1)
        sty = sty.map_index(lambda v: f"color: {RED}; font-weight: 700" if v == highlight else "", axis=0)
    return sty
