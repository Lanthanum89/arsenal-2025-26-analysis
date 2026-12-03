# Arsenal 2025/26: a Premier League season in data

A small data science project looking at how Arsenal won the 2025/26 Premier League, using match-level data for all 380 league games, then widening out to the players, the Champions League run and the three runner-up seasons before it.

![Arsenal's cumulative points against the rest of the league, and the lead over the best of the rest after each round](figures/02_title_race.png)

The analysis is in one notebook: [notebooks/arsenal_2025_26.ipynb](notebooks/arsenal_2025_26.ipynb). It is committed with its outputs, so it reads on GitHub without running anything. Every chart is also saved as a PNG in [figures/](figures/), ready to drop into a report.

## Headline findings

- Champions with 85 points (26 wins, 7 draws, 5 defeats), 7 clear of Manchester City.
- The defence won it: 27 goals conceded and 19 clean sheets, both the best in the league. Opponents managed 2.4 shots on target a game against a league average of 4.2.
- Best record in the league both home and away.
- All five defeats came against other top-six sides (11 points from 10 games). Against the other 14 clubs Arsenal went 28 games unbeaten: 23 wins, 5 draws.
- Only 2 points dropped from 18 half-time leads, down from 17 in 2024/25.
- 6.2 points above what match-by-match betting odds implied. The odds made Arsenal favourites for the title but not certainties: about a 48% chance, with 85 or more points in roughly one simulated season in five.
- Fewer points than the 89 of 2023/24, which only finished second. The difference was consistency outside the top six (2.64 points per game, the best of the four seasons) and a defence that conceded 27, down from 43, 29 and 34.
- Viktor Gyokeres scored 14 league goals, twice as many as anyone else. Eighteen different players scored.
- Unbeaten in 15 Champions League matches over 90 or 120 minutes, losing the final to Paris Saint-Germain on penalties.

![Every Arsenal result, opponents ordered by final position](figures/04_results_by_opponent.png)

![Goals scored and conceded per game for every team, and share of shots on target against points](figures/05_attack_defence.png)

![Six measures across Arsenal's last four seasons](figures/10_what_changed.png)

![Arsenal league goals by scorer, penalties hatched](figures/11_scorers.png)

![Every Arsenal Premier League and Champions League match by date, coloured by result](figures/14_season_timeline.png)

## Questions

1. How did the title race unfold, and when was it won?
2. Was the title built at home or away, and against which opponents?
3. Was it the attack or the defence that set Arsenal apart?
4. How did Arsenal manage game states, from half-time position to full-time result?
5. Did Arsenal beat what the betting market expected, and how likely was a points total this high?
6. What changed from the three second-place finishes of 2022/23 to 2024/25?
7. Who scored the goals and who played the minutes?
8. Did the Champions League run cost league points?

## Project plan

| Stage | What | Status |
|---|---|---|
| 1. Questions | Eight questions, listed above | Done |
| 2. Data | Match-level league data for four seasons, plus player and European data for 2025/26 | Done |
| 3. Checks | Assert 380 matches, 20 teams, 38 games each for every season; cross-check the two sources on every Arsenal result | Done |
| 4. Reshape | One row per team per match, with market probabilities from the odds | Done |
| 5. Analysis | Table, title race, form, home and away, opponent tiers, attack and defence, game states | Done |
| 6. Benchmark | Results against betting-market expectation, and a 20,000-season simulation | Done |
| 7. Extensions | Previous seasons, scorers and minutes, Champions League fixtures and rotation | Done |
| 8. Write-up | Findings and limitations in the notebook, charts exported to `figures/` | Done |
| 9. Not done | xG (no clearly licensed source), assists, domestic cup fixtures | Open |

## Data

| File | Source | Contents |
|---|---|---|
| `data/raw/E0_2526.csv` | [football-data.co.uk](https://www.football-data.co.uk/englandm.php), `mmz4281/2526/E0.csv`, downloaded 2 Dec 2026 | All 380 Premier League matches: result, half-time score, shots, shots on target, corners, fouls, cards, referee, bookmaker odds |
| `data/raw/E0_2223.csv`, `E0_2324.csv`, `E0_2425.csv` | football-data.co.uk, same layout, downloaded 3 Dec 2026 | The three previous seasons |
| `data/raw/openfootball/en1_2526_full.txt` | [openfootball/england](https://github.com/openfootball/england), `2025-26/1-premierleague-full.txt`, public domain (CC0), downloaded 3 Dec 2026 | Every 2025/26 league match with scorers and minutes, line-ups, substitutions and cards |
| `data/raw/openfootball/cl_2526.txt` | [openfootball/champions-league](https://github.com/openfootball/champions-league), `2025-26/cl.txt`, CC0, downloaded 3 Dec 2026 | Every 2025/26 Champions League match |

Column definitions for the football-data.co.uk files are in its [notes](https://www.football-data.co.uk/notes.txt). All files are kept unmodified. The notebook downloads any that are missing.

## Layout

| Path | What |
|---|---|
| `notebooks/arsenal_2025_26.ipynb` | The analysis |
| `notebooks/afc_style.py` | House style: palette, fonts, chart titles and source lines, table styling, saving to `figures/` |
| `notebooks/openfootball.py` | Parsers for the openfootball text files |
| `tests/test_openfootball.py` | Tests for the parsers, including whole-file checks against the snapshots |
| `figures/` | Every chart as a PNG, regenerated on each run |

## Run it

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m pytest tests
.venv\Scripts\python -m jupyter nbconvert --to notebook --execute --inplace notebooks/arsenal_2025_26.ipynb
```

Or open the notebook in VS Code or JupyterLab and run all cells. The charts use Franklin Gothic, which ships with Windows; on other systems they fall back to DejaVu Sans.

## Limitations

- Domestic cups (FA Cup, League Cup) are not in either source, so the workload analysis misses some fixtures.
- No expected goals (xG). Shots and shots on target stand in for chance quality, which they measure poorly.
- No assists, and no set-piece detail beyond penalties.
- Minutes played are worked out from line-ups and exclude stoppage time.
- Market odds move with form through the season, so "against expectation" means against week-to-week expectation, not a pre-season forecast.
- The simulation treats matches as independent and breaks ties on points at random.

## Possible extensions

- Add xG and shot locations if a licensed route becomes available (Understat and FBref publish it, but their terms do not cover reuse).
- Add FA Cup and League Cup fixtures to complete the workload picture.
