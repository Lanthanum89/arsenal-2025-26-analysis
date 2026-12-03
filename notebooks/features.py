"""Pre-match feature engineering, a match-outcome model and a season simulator.

Every feature is built only from information available before kick-off: Elo ratings before the match,
rolling form from earlier matches (shifted by one game), and rest days from the fixture list.
That rule is what makes the model's test score honest, and tests/test_features.py checks it.
"""
import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from ratings import elo_ratings

FORM_STATS = ["pts", "gf", "ga", "sf", "sa", "sotf", "sota"]
WINDOWS = (5, 10)          # simple rolling means over the last n league games
HALF_LIVES = (5, 10, 20)   # exponentially weighted means: recent games count more, nothing drops off a cliff
DERIVED = ["pts", "gd", "shot_diff", "sot_share"]
TEAM_FEATURES = [f"{d}_{w}" for w in WINDOWS for d in DERIVED] + [f"{d}_ewm{h}" for h in HALF_LIVES for d in DERIVED] + ["rest"]
# Every candidate is home minus away, plus Elo and the promoted flags. The notebook selects from these.
CANDIDATES = ["elo_diff"] + [f"{c}_diff" for c in TEAM_FEATURES] + ["home_new", "away_new"]
CLASSES = ["A", "D", "H"]   # sklearn sorts labels, so probability columns come out in this order
# Chosen by forward selection on 2024/25 in the season notebook, which asserts it still gets this answer.
SELECTED = ["elo_diff", "home_new", "sot_share_ewm10_diff"]
SELECTED_C = 0.05


def xg_points(hxg, axg, max_goals=10):
    """Expected points for home and away from a match's xG, treating each side's goals as independent
    Poisson counts. Returns (home xPts, away xPts) arrays."""
    from scipy.stats import poisson
    hxg, axg = np.atleast_1d(np.asarray(hxg, float)), np.atleast_1d(np.asarray(axg, float))
    k = np.arange(max_goals + 1)
    ph = poisson.pmf(k[None, :], hxg[:, None])
    pa = poisson.pmf(k[None, :], axg[:, None])
    joint = ph[:, :, None] * pa[:, None, :]                    # [match, home goals, away goals]
    win = np.tril(np.ones((len(k), len(k))), -1)[None]          # home goals > away goals
    draw = np.eye(len(k))[None]
    total = joint.sum((1, 2))                                   # just under 1: scores above max_goals are cut
    p_h = (joint * win).sum((1, 2)) / total
    p_d = (joint * draw).sum((1, 2)) / total
    p_a = (joint * win.transpose(0, 2, 1)).sum((1, 2)) / total
    return 3 * p_h + p_d, 3 * p_a + p_d


def team_rows(matches):
    """One row per team per match (played or not), from the standard match frame."""
    sides = []
    for us, them, home in [("h", "a", 1), ("a", "h", 0)]:
        sides.append(pd.DataFrame({
            "match": matches.index, "season": matches["season"], "date": matches["date"], "home": home,
            "team": matches["home" if home else "away"], "opp": matches["away" if home else "home"],
            "gf": matches[f"{us}g"], "ga": matches[f"{them}g"],
            "sf": matches[f"{us}s"], "sa": matches[f"{them}s"],
            "sotf": matches[f"{us}st"], "sota": matches[f"{them}st"],
        }))
    t = pd.concat(sides).sort_values(["team", "date", "match"]).reset_index(drop=True)
    played = t["gf"].notna()
    t["pts"] = np.where(played, np.select([t.gf > t.ga, t.gf == t.ga], [3.0, 1.0], 0.0), np.nan)
    return t


def add_form(t):
    """Rolling pre-match form per team. A team's run in the league ("stint") restarts after relegation,
    so a promoted team's form is not taken from games two or more seasons ago."""
    seasons = list(pd.unique(t["season"]))
    in_season = t.groupby("season")["team"].agg(set).to_dict()
    new = {(s, tm): i == 0 or tm not in in_season[seasons[i - 1]] for i, s in enumerate(seasons) for tm in in_season[s]}
    t["new"] = [int(new[(s, tm)]) if seasons.index(s) > 0 else 0 for s, tm in zip(t["season"], t["team"])]
    first_of_stint = t["new"].astype(bool) & (t.groupby(["team", "season"]).cumcount() == 0)
    t["stint"] = first_of_stint.groupby(t["team"]).cumsum()
    g = t.groupby(["team", "stint"])
    for w in WINDOWS:
        for c in FORM_STATS:
            # shift(1): only matches before this one. Unplayed matches are NaN and are skipped by the mean.
            t[f"{c}_{w}"] = g[c].transform(lambda s, w=w: s.shift(1).rolling(w, min_periods=3).mean())
    for h in HALF_LIVES:
        for c in FORM_STATS:
            t[f"{c}_ewm{h}"] = g[c].transform(lambda s, h=h: s.shift(1).ewm(halflife=h, min_periods=3, ignore_na=True).mean())
    for w in [str(w) for w in WINDOWS] + [f"ewm{h}" for h in HALF_LIVES]:
        t[f"gd_{w}"] = t[f"gf_{w}"] - t[f"ga_{w}"]
        t[f"shot_diff_{w}"] = t[f"sf_{w}"] - t[f"sa_{w}"]
        t[f"sot_share_{w}"] = t[f"sotf_{w}"] / (t[f"sotf_{w}"] + t[f"sota_{w}"])
    t["rest"] = t.groupby("team")["date"].diff().dt.days.clip(upper=14).fillna(14)
    return t


def build(matches):
    """Matches (standard frame, all seasons in order, played and unplayed) -> one feature row per match."""
    matches = matches.reset_index(drop=True)
    pre, history, final = elo_ratings(matches)
    t = add_form(team_rows(matches))
    cols = TEAM_FEATURES + ["new"]
    h = t[t.home == 1].set_index("match")[cols].add_prefix("h_")
    a = t[t.home == 0].set_index("match")[cols].add_prefix("a_")
    X = matches.join(pre).join(h).join(a)
    X["elo_diff"] = X.elo_h - X.elo_a
    X = X.assign(**{f"{c}_diff": X[f"h_{c}"] - X[f"a_{c}"] for c in TEAM_FEATURES})
    X["home_new"], X["away_new"] = X.h_new, X.a_new
    X["result"] = np.where(X.hg.isna(), None, np.select([X.hg > X.ag, X.hg == X.ag], ["H", "D"], "A"))
    X.attrs.update(elo_history=history, elo_final=final)
    return X


def make_model(C=0.5):
    """Multinomial logistic regression. Missing form (early season, promoted sides) is mean-imputed and
    the promoted flags let the model adjust for it."""
    return make_pipeline(SimpleImputer(strategy="mean"), StandardScaler(), LogisticRegression(C=C, max_iter=2000))


def scores(y, P):
    """Log loss and Brier score for outcome labels y and probability matrix P (columns A, D, H)."""
    Y = np.column_stack([(np.asarray(y) == c).astype(float) for c in CLASSES])
    P = np.clip(np.asarray(P, float), 1e-12, 1)
    return {"Log loss": float(-np.mean(np.sum(Y * np.log(P), axis=1))),
            "Brier": float(np.mean(np.sum((P - Y) ** 2, axis=1)))}


def forward_select(train, valid, candidates, start=(), C=0.5, max_features=6, min_gain=0.0005):
    """Greedy forward selection on validation log loss. Adds the feature that helps most at each step and
    stops when nothing improves the score by at least min_gain. Returns a list of (features, log loss)."""
    chosen, path = list(start), []
    def loss(cols):
        m = make_model(C).fit(train[cols], train["result"])
        return scores(valid["result"], m.predict_proba(valid[cols]))["Log loss"]
    best = loss(chosen) if chosen else np.inf
    if chosen:
        path.append((list(chosen), best))
    while len(chosen) < max_features:
        trial = {c: loss(chosen + [c]) for c in candidates if c not in chosen}
        c, l = min(trial.items(), key=lambda kv: kv[1])
        if best - l < min_gain:
            break
        chosen.append(c); best = l
        path.append((list(chosen), l))
    return path


def table_points(matches):
    """Points so far for every team in a standard match frame (unplayed rows ignored)."""
    p = matches[matches.hg.notna()]
    home = np.select([p.hg > p.ag, p.hg == p.ag], [3, 1], 0)
    away = np.select([p.ag > p.hg, p.ag == p.hg], [3, 1], 0)
    teams = sorted(set(matches.home) | set(matches.away))
    pts = pd.Series(0.0, index=teams)
    pts = pts.add(pd.Series(home, index=p.home).groupby(level=0).sum(), fill_value=0)
    return pts.add(pd.Series(away, index=p.away).groupby(level=0).sum(), fill_value=0)


def forecast(history, current, model, cols, as_of=None, n=20000, seed=0):
    """Forecast the rest of a season in progress.

    history: standard frame of completed seasons (for Elo and form carried over).
    current: standard frame of the current season, every fixture, unplayed ones with hg missing.
    as_of:   optional date; results after it are hidden, to see what the forecast said at that point.
    Unplayed fixtures use each team's latest Elo and form, so a forecast is a snapshot, not a schedule-aware path.
    """
    assert list(model.classes_) == CLASSES, model.classes_
    cur = current.copy()
    if as_of is not None:
        cur.loc[cur.date > pd.Timestamp(as_of), ["hg", "ag", "hs", "as", "hst", "ast"]] = np.nan
    season = cur.season.iloc[0]
    X = build(pd.concat([history, cur], ignore_index=True))
    Xc = X[X.season == season]
    fut = Xc[Xc.hg.isna()]
    P = model.predict_proba(fut[cols]) if len(fut) else np.empty((0, 3))
    fixtures = fut[["date", "home", "away", "elo_h", "elo_a"]].assign(pA=P[:, 0], pD=P[:, 1], pH=P[:, 2])
    pts = table_points(Xc)
    sims, pos = simulate(pts, fixtures, n=n, seed=seed)
    return {"X": X, "fixtures": fixtures, "points_now": pts, "points": sims, "position": pos, "teams": list(pts.index)}


def simulate(points_now, fixtures, n=20000, seed=0):
    """Play out the remaining fixtures n times.

    points_now: Series team -> points so far (every team in the league).
    fixtures:   DataFrame with home, away, pA, pD, pH for each unplayed match.
    Returns (points, position): arrays of shape (n, teams), with columns in points_now.index order.
    Positions break ties on points at random (no goal difference in the simulation).
    """
    teams = list(points_now.index)
    idx = {t: i for i, t in enumerate(teams)}
    rng = np.random.default_rng(seed)
    pts = np.tile(points_now.to_numpy(float), (n, 1))
    if len(fixtures):
        u = rng.random((n, len(fixtures)))
        pH, pD = fixtures["pH"].to_numpy(), fixtures["pD"].to_numpy()
        hw = u < pH
        dr = ~hw & (u < pH + pD)
        hp, ap = 3 * hw + dr, 3 * (~hw & ~dr) + dr
        H = np.zeros((len(fixtures), len(teams))); H[np.arange(len(fixtures)), fixtures["home"].map(idx)] = 1
        A = np.zeros((len(fixtures), len(teams))); A[np.arange(len(fixtures)), fixtures["away"].map(idx)] = 1
        pts += hp @ H + ap @ A
    order = np.argsort(-(pts + rng.random(pts.shape) * 0.5), axis=1)
    position = np.empty_like(order)
    np.put_along_axis(position, order, np.arange(1, len(teams) + 1)[None, :].repeat(n, 0), axis=1)
    return pts, position
