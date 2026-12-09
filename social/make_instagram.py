"""Instagram carousel (1080 x 1350, 4:5) in the report's house style. Run from the repo root:
    .venv\\Scripts\\python social\\make_instagram.py
Numbers come from the data files through the same modules the notebooks use.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "notebooks"))
import afc_data as ad      # noqa: E402
import afc_style as afc    # noqa: E402

afc.apply()
OUT = ROOT / "social" / "instagram"
OUT.mkdir(parents=True, exist_ok=True)
W, H, DPI = 10.8, 13.5, 100          # 1080 x 1350 px
TEAM = ad.TEAM
FOOTER = "Built from the back"


def canvas(slide, of):
    fig = plt.figure(figsize=(W, H), dpi=DPI, facecolor=afc.PAPER)
    fig.add_artist(plt.Line2D([0.074, 0.926], [0.955, 0.955], color=afc.INK, lw=2.2))
    fig.text(0.074, 0.935, "ARSENAL 2025/26  |  SEASON IN DATA", fontsize=15, family=afc.TITLE_FONT, color=afc.RED, va="top")
    fig.text(0.926, 0.935, f"{slide}/{of}", fontsize=15, family=afc.TITLE_FONT, color=afc.INK, va="top", ha="right")
    fig.add_artist(plt.Line2D([0.074, 0.926], [0.06, 0.06], color=afc.HAIR, lw=1.4))
    fig.text(0.074, 0.035, FOOTER, fontsize=15, family=afc.TITLE_FONT, color=afc.INK, va="center")
    fig.text(0.926, 0.035, "Data: football-data.co.uk, openfootball", fontsize=12, color=afc.MUTED, va="center", ha="right")
    return fig


def headline(fig, text, y=0.885, size=58):
    fig.text(0.074, y, text, fontsize=size, family=afc.TITLE_FONT, color=afc.INK, va="top", linespacing=0.95)


def body(fig, text, y, size=20, color=None):
    fig.text(0.074, y, text, fontsize=size, color=color or afc.MUTED, va="top", linespacing=1.35)


def save(fig, name):
    fig.savefig(OUT / name, dpi=DPI, facecolor=afc.PAPER)
    plt.close(fig)


# ---- data ----------------------------------------------------------------------------------------
seasons = {}
for code in ["2223", "2324", "2425", "2526"]:
    m = ad.load_matches(code)
    rows = []
    for _, r in m.sort_values("Date").iterrows():
        for side, team, gf, ga in [("H", r.HomeTeam, r.FTHG, r.FTAG), ("A", r.AwayTeam, r.FTAG, r.FTHG)]:
            rows.append((team, gf, ga, 3 if gf > ga else 1 if gf == ga else 0))
    d = pd.DataFrame(rows, columns=["team", "gf", "ga", "pts"])
    d["cum"] = d.groupby("team").pts.cumsum(); d["g"] = d.groupby("team").cumcount() + 1
    seasons[ad.season_label(code)] = d
s26 = seasons["2025/26"]
final = s26.groupby("team").pts.sum().sort_values(ascending=False)
ga_by_season = {s: int(d[d.team == TEAM].ga.sum()) for s, d in seasons.items()}
m26 = ad.load_matches("2526")
ars_sot_against = np.where(m26.HomeTeam == TEAM, m26.AST, np.where(m26.AwayTeam == TEAM, m26.HST, np.nan))
sot_against_pg = np.nanmean(ars_sot_against)
N = 5

# ---- 1. cover ------------------------------------------------------------------------------------
fig = canvas(1, N)
headline(fig, "Built from\nthe back.", y=0.895, size=96)
fig.text(0.074, 0.60, f"{ga_by_season['2025/26']}", fontsize=230, family=afc.TITLE_FONT, color=afc.RED, va="top")
body(fig, f"league goals conceded. The fewest in the\nPremier League, from just {sot_against_pg:.1f} shots on\ntarget against a game.", 0.385, size=23, color=afc.INK)
ax = fig.add_axes([0.52, 0.405, 0.40, 0.17])
labels = list(ga_by_season); vals = list(ga_by_season.values())
ax.bar(range(4), vals, color=[afc.SEASON[s] for s in labels], width=0.68)
for i, v in enumerate(vals):
    ax.text(i, v + 1, str(v), ha="center", fontsize=15, color=afc.INK, fontweight="bold" if i == 3 else "normal")
ax.set_xticks(range(4)); ax.set_xticklabels([l.replace("20", "", 1) for l in labels], fontsize=12)
ax.set_yticks([]); ax.grid(False); ax.set_ylim(0, max(vals) * 1.22)
ax.set_title("Goals conceded, last four seasons", fontsize=13, color=afc.MUTED, loc="left")
body(fig, "Champions with 85 points, seven clear.\nSwipe for how they did it, how much was\nluck, and what the model says about 2026/27.", 0.20, size=19)
save(fig, "01_cover.png")

# ---- 2. the race ---------------------------------------------------------------------------------
fig = canvas(2, N)
race = s26.pivot(index="g", columns="team", values="cum")
lead = race[TEAM] - race.drop(columns=TEAM).max(axis=1)
headline(fig, f"Top after {(lead > 0).sum()} of\n38 rounds.")
body(fig, "Behind early, in front from game six, and\nnever more than seven points clear.", 0.70, size=21)
ax = fig.add_axes([0.11, 0.13, 0.70, 0.50])
for t in race.columns:
    if t not in (TEAM, "Man City"):
        ax.plot(race.index, race[t], color=afc.CONTEXT, lw=1.1)
ax.plot(race.index, race["Man City"], color="#5C6370", lw=2.4)
ax.plot(race.index, race[TEAM], color=afc.RED, lw=4.5)
afc.end_dot(ax, 38, race[TEAM].iloc[-1], size=120)
ax.annotate(f"{TEAM}  {race[TEAM].iloc[-1]}", (38, race[TEAM].iloc[-1]), xytext=(12, 4), textcoords="offset points", fontsize=17, fontweight="bold", color=afc.INK, va="center", annotation_clip=False)
ax.annotate(f"Man City  {race['Man City'].iloc[-1]}", (38, race["Man City"].iloc[-1]), xytext=(12, -6), textcoords="offset points", fontsize=15, color=afc.INK, va="center", annotation_clip=False)
ax.set(xlim=(1, 38), ylim=(0, 92)); ax.set_xticks([1, 10, 20, 30, 38]); ax.tick_params(labelsize=13)
ax.set_xlabel("Games played", fontsize=13); ax.set_ylabel("Points", fontsize=13)
save(fig, "02_race.png")

# ---- 3. luck or skill ----------------------------------------------------------------------------
fig = canvas(3, N)
headline(fig, "Was it luck?")
body(fig, "Mostly skill, with a following wind.", 0.80, size=24, color=afc.INK)
items = [("1st", "for share of shots on target, the measure that\nbest predicts future points (r = 0.77)"),
         ("108", "PDO: finishing plus saving on shots on target.\nSecond in the league. It rarely lasts."),
         ("+5.1", "points above what their goal difference\nusually earns"),
         ("22%", "of 20,000 seasons simulated from the odds\nreached 85 points or more")]
for i, (big, small) in enumerate(items):
    y = 0.70 - i * 0.155
    fig.add_artist(plt.Line2D([0.074, 0.926], [y + 0.012, y + 0.012], color=afc.HAIR, lw=1.3))
    fig.text(0.074, y, big, fontsize=64, family=afc.TITLE_FONT, color=afc.RED if i == 0 else afc.INK, va="top")
    fig.text(0.40, y - 0.018, small, fontsize=18, color=afc.MUTED, va="top", linespacing=1.35)
save(fig, "03_luck.png")

# ---- 4. 2026/27 ----------------------------------------------------------------------------------
fig = canvas(4, N)
headline(fig, "2026/27: same pace,\nthinner margins.")
body(fig, "Top on 29 points after 12 games, level with\nlast season. But fewer shots, more conceded,\nand 6.2 points above what their xG suggests.", 0.70, size=21)
title_odds = pd.Series({"Arsenal": 0.81, "Man City": 0.11, "Liverpool": 0.03, "Brighton": 0.02, "Bournemouth": 0.02})
ax = fig.add_axes([0.28, 0.14, 0.55, 0.36])
t = title_odds.iloc[::-1]
ax.barh(t.index, t, color=[afc.RED if x == TEAM else afc.CONTEXT for x in t.index], height=0.62)
for k, v in t.items():
    ax.text(v + 0.015, k, f"{v:.0%}", va="center", fontsize=18, color=afc.INK, fontweight="bold" if k == TEAM else "normal")
ax.set_xlim(0, 1); ax.set_xticks([]); ax.grid(False); ax.tick_params(labelsize=16)
ax.spines["bottom"].set_visible(False)
afc.bold_tick(ax, TEAM)
fig.text(0.074, 0.535, "TITLE CHANCE, 20,000 SIMULATED SEASONS", fontsize=14, family=afc.TITLE_FONT, color=afc.MUTED)
fig.text(0.074, 0.095, "Results to 29 Nov 2026. Updates itself twice a week.", fontsize=14, color=afc.MUTED)
save(fig, "04_this_season.png")

# ---- 5. how it was made ---------------------------------------------------------------------------
fig = canvas(5, N)
headline(fig, "How I built it")
steps = [("Data", "Every Premier League match since 2021/22, two\nfree sources, cross-checked on every result"),
         ("Checks", "380 matches, 20 clubs, 38 games each, or the\ncode stops. 22 unit tests on the logic"),
         ("Elo", "A chess-style rating for every club, updated\nafter every match"),
         ("Model", "24 engineered pre-match features, 3 kept,\ntested once on a season it never saw"),
         ("Forecast", "The rest of 2026/27 played out 20,000 times,\nrefreshed by a scheduled GitHub Action")]
for i, (k, v) in enumerate(steps):
    y = 0.76 - i * 0.128
    fig.add_artist(plt.Line2D([0.074, 0.926], [y + 0.012, y + 0.012], color=afc.HAIR, lw=1.3))
    fig.text(0.074, y, k, fontsize=30, family=afc.TITLE_FONT, color=afc.RED, va="top")
    fig.text(0.33, y - 0.004, v, fontsize=18, color=afc.INK, va="top", linespacing=1.35)
fig.text(0.074, 0.11, "Python, scikit-learn, matplotlib, Astro. Live tracker, report and code: link in bio.", fontsize=16, color=afc.MUTED)
save(fig, "05_how.png")
print("wrote", sorted(p.name for p in OUT.glob("*.png")))
