import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "notebooks"))
import afc_data  # noqa: E402
import features as ft  # noqa: E402
import ratings  # noqa: E402


def frame(rows, season="2025/26"):
    """rows: (date, home, away, hg, ag). Shots are filled with simple constants."""
    df = pd.DataFrame(rows, columns=["date", "home", "away", "hg", "ag"])
    df["date"] = pd.to_datetime(df["date"])
    df["season"] = season
    for c, v in [("hs", 10), ("as", 8), ("hst", 4), ("ast", 3)]:
        df[c] = v
    return df[["season", "date", "home", "away", "hg", "ag", "hs", "as", "hst", "ast"]]


# --- Elo -------------------------------------------------------------------------------------------

def test_expected_and_multiplier():
    assert ratings.expected(0) == pytest.approx(0.5)
    assert ratings.expected(400) == pytest.approx(10 / 11)
    assert [ratings.gd_multiplier(g) for g in (0, 1, -2, 3, 5)] == [1, 1, 1.5, 14 / 8, 2]


def test_elo_update_is_zero_sum_and_uses_pre_match_ratings():
    m = frame([("2025-08-16", "A", "B", 2, 0), ("2025-08-23", "B", "A", 1, 1)])
    pre, hist, final = ratings.elo_ratings(m, k=20, home_adv=60)
    assert pre.loc[0].tolist() == [1500, 1500]
    exp = ratings.expected(60)
    delta = 20 * 1.5 * (1 - exp)
    assert final["A"] == pytest.approx(1500 + delta + 20 * (0.5 - (1 - ratings.expected(1500 - delta + 60 - 1500 - delta))))
    assert final["A"] + final["B"] == pytest.approx(3000)
    assert pre.loc[1, "elo_h"] == pytest.approx(1500 - delta)      # B before the second match


def test_unplayed_fixtures_get_ratings_but_no_update():
    m = frame([("2025-08-16", "A", "B", 1, 0), ("2025-08-23", "B", "A", np.nan, np.nan)])
    pre, hist, final = ratings.elo_ratings(m)
    assert pre.loc[1].notna().all()
    assert len(hist) == 2
    assert final["A"] == pytest.approx(pre.loc[1, "elo_a"])


def test_promoted_team_starts_at_relegated_average_and_carry_regresses():
    s1 = frame([("2024-08-16", "A", "B", 3, 0), ("2024-08-23", "B", "A", 0, 3)], season="2024/25")
    s2 = frame([("2025-08-16", "A", "C", 1, 1)], season="2025/26")
    pre, _, final1 = ratings.elo_ratings(s1)
    pre2, _, _ = ratings.elo_ratings(pd.concat([s1, s2], ignore_index=True), carry=0.8)
    a_end, b_end = final1["A"], final1["B"]
    mean = (a_end + b_end) / 2
    assert pre2.loc[2, "elo_h"] == pytest.approx(mean + 0.8 * (a_end - mean))
    assert pre2.loc[2, "elo_a"] == pytest.approx(mean + 0.8 * (b_end - mean))   # C replaces B


def test_permutation_test():
    obs, p = ratings.permutation_test([3, 3, 3, 3, 3, 3], [0, 0, 0, 0, 0, 0], n=5000)
    assert obs == 3 and p < 0.01
    obs, p = ratings.permutation_test([1, 2, 3, 1, 2, 3], [3, 2, 1, 3, 2, 1], n=5000)
    assert obs == 0 and p > 0.9


# --- Features --------------------------------------------------------------------------------------

def test_form_uses_only_earlier_matches():
    rows = [(f"2025-08-{d:02d}", "A", "B", g, 0) for d, g in zip(range(1, 29, 7), [1, 2, 3, 4])]
    X = ft.build(frame(rows))
    # The 4th match's home form is the mean of the first three results only (all wins = 3 points)
    assert X.loc[3, "h_pts_5"] == pytest.approx(3.0)
    assert X.loc[3, "h_gd_10"] == pytest.approx((1 + 2 + 3) / 3)
    assert np.isnan(X.loc[1, "h_pts_5"])          # fewer than 3 previous games
    # Changing a later result must not change an earlier row's features
    rows2 = rows[:3] + [("2025-08-22", "A", "B", 0, 9)]
    X2 = ft.build(frame(rows2))
    assert X2.loc[3, ["h_pts_5", "h_gd_10", "elo_diff"]].equals(X.loc[3, ["h_pts_5", "h_gd_10", "elo_diff"]])


def test_result_labels_and_rest():
    X = ft.build(frame([("2025-08-16", "A", "B", 2, 1), ("2025-08-20", "B", "A", 0, 0),
                        ("2025-08-30", "A", "B", np.nan, np.nan)]))
    assert X.result[:2].tolist() == ["H", "D"] and pd.isna(X.result[2])   # unplayed: missing label
    assert X.loc[1, "h_rest"] == 4 and X.loc[2, "h_rest"] == 10


def test_scores_perfect_and_uniform():
    y = ["H", "A", "D"]
    perfect = np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]], float)
    assert ft.scores(y, perfect)["Brier"] == pytest.approx(0)
    uniform = np.full((3, 3), 1 / 3)
    assert ft.scores(y, uniform)["Log loss"] == pytest.approx(np.log(3))


def test_simulate_certain_results():
    pts = pd.Series({"A": 10, "B": 9, "C": 0})
    fx = pd.DataFrame({"home": ["B"], "away": ["A"], "pA": [0.0], "pD": [0.0], "pH": [1.0]})
    P, pos = ft.simulate(pts, fx, n=100)
    assert (P[:, 0] == 10).all() and (P[:, 1] == 12).all()
    assert (pos[:, 1] == 1).all() and (pos[:, 2] == 3).all()


def test_xg_points():
    h, a = ft.xg_points([0.0, 1.5], [0.0, 1.5])
    assert h[0] == pytest.approx(1) and a[0] == pytest.approx(1)     # 0-0 certain: a draw each
    assert h[1] == pytest.approx(a[1])                                # symmetric match
    h, a = ft.xg_points([3.0], [0.2])
    assert h[0] > 2.4 and a[0] < 0.3


def test_name_mapping():
    assert afc_data.fd_name("Manchester City FC") == "Man City"
    assert afc_data.fd_name("AFC Bournemouth") == "Bournemouth"
    assert afc_data.fd_name("Brighton & Hove Albion FC") == "Brighton"
    assert afc_data.fd_name("Arsenal FC") == "Arsenal"
