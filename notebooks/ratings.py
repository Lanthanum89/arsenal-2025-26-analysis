"""Elo ratings for league football, and a permutation test for small-sample splits.

Elo here follows the World Football Elo approach: a home advantage in rating points, and a bigger update
for bigger wins. Ratings carry over between seasons with some regression to the mean, and promoted teams
start at the average of the teams they replaced.
"""
import numpy as np
import pandas as pd


def expected(diff):
    """Expected score (win = 1, draw = 0.5) for a side `diff` rating points stronger."""
    return 1.0 / (1.0 + 10.0 ** (-diff / 400.0))


def gd_multiplier(gd):
    """Margin-of-victory weight: 1 for a one-goal game or draw, 1.5 for two goals, (11 + n) / 8 for n >= 3."""
    gd = abs(gd)
    return 1.0 if gd <= 1 else 1.5 if gd == 2 else (11 + gd) / 8


def elo_ratings(matches, k=20.0, home_adv=60.0, carry=0.8, start=1500.0):
    """Run Elo over matches in date order.

    matches: DataFrame with season, date, home, away, hg, ag. Seasons must appear in chronological order.
    Rows with hg missing are fixtures not yet played: they get pre-match ratings but cause no update.
    Returns (pre, history, final):
      pre      DataFrame on matches.index with elo_h, elo_a (ratings before kick-off)
      history  one row per team per played match: season, date, team, elo (after the match)
      final    dict team -> latest rating
    """
    r, pre, hist, prev_teams = {}, {}, [], None
    for season in pd.unique(matches["season"]):
        sm = matches[matches["season"] == season].sort_values("date", kind="stable")
        teams = set(sm["home"]) | set(sm["away"])
        if prev_teams is None:
            r.update({t: start for t in teams})
        else:
            mean = np.mean([r[t] for t in prev_teams])
            for t in prev_teams:
                r[t] = mean + carry * (r[t] - mean)
            gone = prev_teams - teams
            newcomer = np.mean([r[t] for t in gone]) if gone else start
            for t in teams - prev_teams:
                r[t] = newcomer
        for idx, m in sm.iterrows():
            rh, ra = r[m["home"]], r[m["away"]]
            pre[idx] = (rh, ra)
            if pd.isna(m["hg"]):
                continue
            score = 1.0 if m["hg"] > m["ag"] else 0.5 if m["hg"] == m["ag"] else 0.0
            delta = k * gd_multiplier(m["hg"] - m["ag"]) * (score - expected(rh + home_adv - ra))
            r[m["home"]] += delta
            r[m["away"]] -= delta
            hist += [(season, m["date"], m["home"], r[m["home"]]), (season, m["date"], m["away"], r[m["away"]])]
        prev_teams = teams
    pre = pd.DataFrame.from_dict(pre, orient="index", columns=["elo_h", "elo_a"]).reindex(matches.index)
    history = pd.DataFrame(hist, columns=["season", "date", "team", "elo"])
    return pre, history, dict(r)


def permutation_test(a, b, n=20000, seed=0):
    """Two-sided permutation test for a difference in means. Returns (observed difference, p-value).

    Shuffles the group labels n times and counts how often a difference at least as large turns up by chance.
    """
    a, b = np.asarray(a, float), np.asarray(b, float)
    obs = a.mean() - b.mean()
    pooled = np.concatenate([a, b])
    rng = np.random.default_rng(seed)
    perms = rng.permuted(np.tile(pooled, (n, 1)), axis=1)
    diffs = perms[:, :len(a)].mean(axis=1) - perms[:, len(a):].mean(axis=1)
    p = (np.sum(np.abs(diffs) >= abs(obs) - 1e-12) + 1) / (n + 1)
    return obs, p
