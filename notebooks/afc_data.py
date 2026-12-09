"""Loading and checking match data, shared by the season notebook and the live tracker."""
import re
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

RAW = Path(__file__).resolve().parent.parent / "data" / "raw"
FD_URL = "https://www.football-data.co.uk/mmz4281/{code}/E0.csv"
TEAM = "Arsenal"


def fetch(path, url, refresh=False):
    """Download url to path. football-data.co.uk files are not kept in the repo, so they are downloaded on
    first run; openfootball snapshots are kept. Downloads only when the file is missing,
    or always when refresh=True (the live season)."""
    path = Path(path)
    if refresh or not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=60) as r:
            body = r.read()
        if len(body) < 1000:
            raise RuntimeError(f"download from {url} looks wrong ({len(body)} bytes)")
        path.write_bytes(body)
    return path


def check_season(m, code, complete=True):
    """A full season is 380 matches, 20 teams, 38 games each. A season in progress gets the checks that
    still apply. Anything else would make every later number wrong, so these are hard assertions."""
    assert m["HomeTeam"].nunique() <= 20 and m["AwayTeam"].nunique() <= 20, code
    assert not m.duplicated(["HomeTeam", "AwayTeam"]).any(), f"{code}: duplicate fixtures"
    if complete:
        assert len(m) == 380, f"{code}: expected 380 matches, got {len(m)}"
        assert m["HomeTeam"].nunique() == 20, code
        assert (m["HomeTeam"].value_counts() == 19).all() and (m["AwayTeam"].value_counts() == 19).all(), code
        assert TEAM in set(m["HomeTeam"]), code
    else:
        assert len(m) <= 380, code


def load_matches(code, complete=True, refresh=False):
    """One football-data.co.uk season file, cleaned and checked. code is e.g. "2526"."""
    m = pd.read_csv(fetch(RAW / f"E0_{code}.csv", FD_URL.format(code=code), refresh=refresh), encoding="utf-8-sig")
    m = m.dropna(subset=["HomeTeam", "AwayTeam", "FTHG", "FTAG"]).reset_index(drop=True)
    m["Date"] = pd.to_datetime(m["Date"], format="%d/%m/%Y")
    check_season(m, code, complete)
    return m


def pick_odds(df, outcome):
    """First available odds for an outcome ('H', 'D', 'A'), in order of preference."""
    out = pd.Series(np.nan, index=df.index)
    for prefix in ["AvgC", "Avg", "B365C", "B365", "PSC", "PS"]:
        col = prefix + outcome
        if col in df.columns:
            out = out.fillna(pd.to_numeric(df[col], errors="coerce"))
    return out


def add_market(m):
    """Bookmaker odds to probabilities, with the margin removed by rescaling to sum to 1."""
    odds = pd.DataFrame({o: pick_odds(m, o) for o in "HDA"})
    assert odds.notna().all().all(), "some matches have no odds at all"
    inv = 1 / odds
    m = m.copy()
    m[["p_H", "p_D", "p_A"]] = inv.div(inv.sum(axis=1), axis=0).values
    m.attrs["margin"] = (inv.sum(axis=1) - 1).mean()
    return m


def season_label(code):
    """"2526" -> "2025/26"."""
    return f"20{code[:2]}/{code[2:]}"


def standard(m, code):
    """Columns the feature builder and Elo use, under neutral names, for one football-data season."""
    out = pd.DataFrame({
        "season": season_label(code), "date": m["Date"], "home": m["HomeTeam"], "away": m["AwayTeam"],
        "hg": m["FTHG"].astype(float), "ag": m["FTAG"].astype(float),
        "hs": m["HS"], "as": m["AS"], "hst": m["HST"], "ast": m["AST"],
    })
    for c in ["p_H", "p_D", "p_A", "HxG", "AxG"]:
        if c in m.columns:
            out[c.replace("HxG", "hxg").replace("AxG", "axg")] = m[c].values
    return out


# openfootball uses full club names; football-data.co.uk uses short ones.
OPENFOOTBALL_NAMES = {
    "Manchester City": "Man City", "Manchester United": "Man United", "Nottingham Forest": "Nott'm Forest",
    "Brighton & Hove Albion": "Brighton", "Tottenham Hotspur": "Tottenham", "Leeds United": "Leeds",
    "Hull City": "Hull", "Ipswich Town": "Ipswich", "Coventry City": "Coventry", "Newcastle United": "Newcastle",
    "West Ham United": "West Ham", "Wolverhampton Wanderers": "Wolves", "Leicester City": "Leicester",
    "Luton Town": "Luton", "Sheffield United": "Sheffield United", "Norwich City": "Norwich",
    "Stoke City": "Stoke", "Cardiff City": "Cardiff", "Swansea City": "Swansea", "West Bromwich Albion": "West Brom",
}


def fd_name(openfootball_name):
    """"Manchester City FC" -> "Man City", "AFC Bournemouth" -> "Bournemouth"."""
    n = re.sub(r"^AFC\s+|\s+(AFC|FC)$", "", openfootball_name.strip())
    return OPENFOOTBALL_NAMES.get(n, n)
