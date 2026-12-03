import sys
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "notebooks"))
import openfootball as of  # noqa: E402

LEAGUE_SAMPLE = """\
Sun Aug 17 16:30 UTC+1 @ Old Trafford, Manchester, Att: 73475
  Manchester United v Arsenal  0-1 (0-1)
     (Riccardo Calafiori 13')

Manchester United: Altay BAYINDIR - Matthijs DE LIGT, Leny YORO, Luke SHAW (80' Harry MAGUIRE) -
      DIOGO DALOT (55' Amad DIALLO), Mason MOUNT (65' Benjamin SESKO), BRUNO FERNANDES [c],
      Patrick DORGU - CASEMIRO (65' Manuel UGARTE), Bryan MBEUMO - MATHEUS CUNHA
    Yellow: Patrick DORGU 85'

Arsenal: David RAYA - William SALIBA, Ben White (71' Jurrien TIMBER), GABRIEL MAGALHAES,
      Riccardo Calafiori (72' Myles LEWIS-SKELLY) - Martin ODEGAARD [c], Martin ZUBIMENDI,
      Declan RICE (83' Mikel MERINO) - Bukayo SAKA, GABRIEL MARTINELLI (60' Noni MADUEKE (85' Max Dowman)),
      Viktor GYOKERES (60' Kai HAVERTZ)
    Yellow: Riccardo Calafiori 42', David RAYA 85'
    Red:    Bukayo SAKA 70'

Refs: Simon Hooper, Adrian Holmes, Simon Long


Sat Jan 3 15:00 UTC+0 @ Emirates Stadium, London, Att: 60110
  Arsenal v Leeds United  3-1 (2-0)
     (Jurrien TIMBER 34', 56', Viktor GYOKERES 90+5'(p);
      Joe RODON 80'(og))

Arsenal: A1 - A2, A3, A4, A5 - A6, A7, A8 - A9, A10, A11
Leeds United: L1 - L2, L3, L4, L5 - L6, L7, L8 - L9, L10, L11

Refs: Jarred Gillett
"""


def test_minutes_and_names():
    assert of.parse_minute("45+3'") == (45, 3)
    assert of.parse_minute("13'") == (13, 0)
    assert of.tidy_name("Martin ODEGAARD [c]") == "Martin Odegaard"
    assert of.tidy_name("Myles LEWIS-SKELLY") == "Myles Lewis-Skelly"
    assert of.season_date(8, 17, 2025) == date(2025, 8, 17)
    assert of.season_date(1, 3, 2025) == date(2026, 1, 3)


def test_goal_list_carries_name_forward():
    goals = of.parse_goal_list("Jurrien TIMBER 34', 56', Viktor GYOKERES 90+5'(p)")
    assert goals == [("Jurrien Timber", 34, 0, ""), ("Jurrien Timber", 56, 0, ""), ("Viktor Gyokeres", 90, 5, "p")]


def test_single_list_goes_to_the_side_that_scored():
    home, away = of.split_goals("(Riccardo Calafiori 13')", 0, 1)
    assert home == [] and away == [("Riccardo Calafiori", 13, 0, "")]


def test_scorer_count_must_match_score():
    with pytest.raises(ValueError):
        of.split_goals("(A 1', B 2')", 1, 0)


def test_league_parse():
    s = of.parse_league(LEAGUE_SAMPLE, 2025)
    assert [m["date"] for m in s.matches] == [date(2025, 8, 17), date(2026, 1, 3)]
    assert s.matches[1]["ht_hg"] == 2
    ars_goals = [g for g in s.goals if g["team"] == "Arsenal"]
    assert len(ars_goals) == 4                      # 1 + 3, including nothing from the other side
    og = [g for g in s.goals if g["kind"] == "og"]
    assert og == [{"match_no": 1, "team": "Leeds United", "player": "Joe Rodon", "minute": 80, "added": 0, "kind": "og"}]

    apps = {a["player"]: a for a in s.appearances if a["match_no"] == 0 and a["team"] == "Arsenal"}
    assert sum(a["started"] for a in apps.values()) == 11
    assert apps["Ben White"]["minutes"] == 71 and apps["Jurrien Timber"]["minutes"] == 19
    assert apps["Noni Madueke"]["on"] == 60 and apps["Noni Madueke"]["off"] == 85
    assert apps["Max Dowman"]["minutes"] == 5
    assert apps["Bukayo Saka"]["minutes"] == 70      # sent off
    assert apps["Martin Odegaard"]["captain"]
    cards = [(c["player"], c["card"]) for c in s.cards if c["team"] == "Arsenal"]
    assert ("Bukayo Saka", "Red") in cards and ("David Raya", "Yellow") in cards


def test_lineup_needs_eleven_starters():
    with pytest.raises(ValueError):
        of.parse_lineup("A - B, C")


def test_cl_scores_and_results():
    s = of.parse_cl_score("4-3 pen. 1-1 a.e.t. (1-1, 0-1)")
    assert (s["hg"], s["ag"], s["pens_h"], s["pens_a"], s["aet"], s["ht_hg"], s["ht_ag"]) == (1, 1, 4, 3, True, 0, 1)
    s = of.parse_cl_score("0-2 (0-0)")
    assert (s["hg"], s["ag"], s["ht_hg"], s["aet"], s["pens_h"]) == (0, 2, 0, False, None)
    assert of.team_result(1, 1, 3, 4) == "L"
    assert of.team_result(1, 1) == "D"
    assert of.team_result(2, 0) == "W"


def test_cl_parse():
    text = """\
▪ League, Matchday 1
  Tue Sep 16 2025
    18:45  Athletic Club (ESP)     v Arsenal FC (ENG)         0-2 (0-0)
           PSV (NED)               v Royale Union Saint-Gilloise (BEL)  1-3 (0-2)
▪ Finals, Final
  Sat May 30
    18:00  Paris Saint-Germain FC (FRA) v Arsenal FC (ENG)         4-3 pen. 1-1 a.e.t. (1-1, 0-1)
"""
    rows = of.parse_cl(text, 2025)
    assert len(rows) == 3
    assert rows[0]["away"] == "Arsenal FC" and rows[0]["stage"] == "League" and rows[0]["round"] == "Matchday 1"
    assert rows[2]["date"] == date(2026, 5, 30) and rows[2]["pens_h"] == 4


def test_fixture_list_parse():
    text = """\
▪ Matchday 1
  Fri Aug 21 2026
    20:00  Arsenal FC              v Coventry City FC         3-0 (2-0)
  Sat Aug 22
           Brighton & Hove Albion FC v Aston Villa FC           4-0 (4-0)
▪ Matchday 38
  Sun May 30
    16:00  Ipswich Town FC         v Everton FC
           Arsenal FC              v Brighton & Hove Albion FC
"""
    rows = of.parse_fixtures(text, 2026)
    assert [(r["home"], r["away"], r["hg"]) for r in rows] == [
        ("Arsenal FC", "Coventry City FC", 3), ("Brighton & Hove Albion FC", "Aston Villa FC", 4),
        ("Ipswich Town FC", "Everton FC", None), ("Arsenal FC", "Brighton & Hove Albion FC", None)]
    assert rows[2]["date"] == date(2027, 5, 30) and rows[2]["matchday"] == "Matchday 38"


# Whole-file checks against the committed snapshots ------------------------------------------------

RAW = ROOT / "data" / "raw" / "openfootball"


@pytest.mark.skipif(not (RAW / "en1_2526_full.txt").exists(), reason="snapshot not present")
def test_full_league_file():
    s = of.parse_league((RAW / "en1_2526_full.txt").read_text(encoding="utf-8"), 2025)
    assert len(s.matches) == 380
    assert len(s.goals) == sum(m["hg"] + m["ag"] for m in s.matches)
    starters = sum(a["started"] for a in s.appearances)
    assert starters == 380 * 2 * 11


@pytest.mark.skipif(not (RAW / "cl_2526.txt").exists(), reason="snapshot not present")
def test_full_cl_file():
    rows = of.parse_cl((RAW / "cl_2526.txt").read_text(encoding="utf-8"), 2025)
    assert len(rows) == 189  # the file header says "Matches 189"
    assert sum("Arsenal FC" in (r["home"], r["away"]) for r in rows) == 15
