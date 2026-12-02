# Arsenal 2025/26: a Premier League season in data

A small data science project looking at how Arsenal won the 2025/26 Premier League, using match-level data for all 380 league games.

The analysis is in one notebook: [notebooks/arsenal_2025_26.ipynb](notebooks/arsenal_2025_26.ipynb). It is committed with its outputs, so it reads on GitHub without running anything.

## Project plan

| Stage | What | Status |
|---|---|---|
| 1. Questions | Five questions, listed below | Done |
| 2. Data | Source one complete, free, match-level dataset for the season | Done |
| 3. Checks | Assert 380 matches, 20 teams, 38 games each, no missing core columns | Done |
| 4. Reshape | One row per team per match, with market probabilities from the odds | Done |
| 5. Analysis | Table, title race, form, home and away, opponent tiers, attack and defence, game states | Done |
| 6. Benchmark | Results against betting-market expectation, and a 20,000-season simulation | Done |
| 7. Write-up | Findings and limitations in the notebook | Done |
| 8. Extensions | xG, player-level data, cups and Europe, previous seasons (see below) | Not started |

## Questions

1. How did the title race unfold, and when was it won?
2. Was the title built at home or away, and against which opponents?
3. Was it the attack or the defence that set Arsenal apart?
4. How did Arsenal manage game states, from half-time position to full-time result?
5. Did Arsenal beat what the betting market expected, and how likely was a points total this high?

## Headline findings

- Champions with 85 points (26 wins, 7 draws, 5 defeats), 7 clear of Manchester City.
- The defence won it: 27 goals conceded and 19 clean sheets, both the best in the league. Opponents managed 2.4 shots on target a game against a league average of 4.2.
- Best record in the league both home and away.
- All five defeats came against other top-six sides (11 points from 10 games). Against the other 14 clubs Arsenal went 28 games unbeaten: 23 wins, 5 draws.
- Only 2 points dropped from 18 half-time leads.
- 6.2 points above what match-by-match betting odds implied. The odds made Arsenal favourites for the title but not certainties: about a 48% chance, with 85 or more points in roughly one simulated season in five.

## Data

| File | Source | Contents |
|---|---|---|
| `data/raw/E0_2526.csv` | [football-data.co.uk](https://www.football-data.co.uk/englandm.php), `mmz4281/2526/E0.csv`, downloaded 2 Dec 2026 | All 380 Premier League matches: result, half-time score, shots, shots on target, corners, fouls, cards, referee, bookmaker odds |

Column definitions are in football-data.co.uk's [notes](https://www.football-data.co.uk/notes.txt). The file is kept unmodified. The notebook downloads it again if it is missing.

## Run it

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m jupyter nbconvert --to notebook --execute --inplace notebooks/arsenal_2025_26.ipynb
```

Or open the notebook in VS Code or JupyterLab and run all cells.

## Limitations

- Premier League only. No FA Cup, League Cup or Champions League.
- No expected goals (xG). Shots and shots on target stand in for chance quality, which they measure poorly.
- No player-level data, so nothing here on who scored, set pieces by taker, injuries or minutes.
- Market odds move with form through the season, so "against expectation" means against week-to-week expectation, not a pre-season forecast.
- The simulation treats matches as independent and breaks ties on points at random.

## Possible extensions

- Add xG and shot locations (Understat or StatsBomb open data, if a licensed route is available).
- Player contributions: goals, assists, minutes, and the set-piece share of goals.
- Compare with Arsenal's 2022/23 to 2024/25 runner-up seasons using the same source (`mmz4281/2223` and so on).
- Add European and cup fixtures to look at rotation and fatigue effects on league results.
