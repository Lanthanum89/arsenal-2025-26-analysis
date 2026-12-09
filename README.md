# Arsenal 2025/26: a Premier League season in data

How Arsenal won the 2025/26 Premier League, how much of it was luck, what changed from three seasons of finishing second, and a live forecast of 2026/27.

![Arsenal 2025/26 in numbers: 85 points, 27 goals conceded, 19 clean sheets, 11 league games unbeaten in a row, and every league result in order](figures/00_season_in_numbers.png)

| Read | What |
|---|---|
| [Website](https://lanthanum89.github.io/arsenal-2025-26-analysis/) | The season story and the live 2026/27 tracker, installable as an app (PWA) |
| [Season report (PDF, 18 pages)](report/Arsenal_2025-26_season_report.pdf) | The write-up: findings, charts, methods and limitations |
| [Season notebook](notebooks/arsenal_2025_26.ipynb) | The full analysis of 2025/26, committed with its outputs |
| [Live 2026/27 tracker](notebooks/live_2026_27.ipynb) | Pace against last season, momentum, xG and a rest-of-season forecast, refreshed twice a week |

## Headline findings

- Champions with 85 points (26 wins, 7 draws, 5 defeats), 7 clear of Manchester City.
- The defence won it: 27 goals conceded and 19 clean sheets, both the best in the league. Opponents managed 2.4 shots on target a game against a league average of 4.2.
- All five defeats came against other top-six sides. Against the other 14 clubs Arsenal went 28 games unbeaten. A permutation test says that gap is not chance (p < 0.001); the home and away gap could be (p = 0.27).
- Only 2 points dropped from 18 half-time leads, down from 17 in 2024/25.
- Some luck: a PDO of 108 (finishing plus saving on shots on target), second in the league, and 5.1 points above what goal difference usually earns. But the underlying shot numbers were the best in the league.
- 6.2 points above what match odds implied. In 20,000 seasons simulated from the odds, Arsenal won the title 48% of the time and reached 85 points 22% of the time.
- Fewer points than the 89 of 2023/24, which only finished second. Elo rates Arsenal the strongest club at the end of 2025/26 (1711).
- A match model built from 24 engineered pre-match features (forward selection kept three: Elo, a promoted-side flag and weighted shots-on-target share) gets 70% of the way from base rates to the bookmakers on an untouched test season.
- 2026/27 so far: top on 29 points after 12 games, level with last season's pace, 81% to retain the title in simulation, but with weaker underlying numbers and 6.2 points above their xG.

![Arsenal's cumulative points against the rest of the league, and the lead over the best of the rest after each round](figures/02_title_race.png)

![Arsenal's rank among the 20 clubs on 15 measures, as a percentile](figures/05b_profile.png)

![PDO: finishing against saving on shots on target for every club](figures/16_pdo.png)

![Elo ratings for Arsenal, Manchester City and Liverpool across five seasons](figures/19_elo.png)

![The match model's skill against base rates and the bookmakers, and its calibration](figures/21_match_model.png)

## The live tracker

[`notebooks/live_2026_27.ipynb`](notebooks/live_2026_27.ipynb) follows the season in progress. A scheduled GitHub Action ([`.github/workflows/live-update.yml`](.github/workflows/live-update.yml)) runs it every Tuesday and Friday morning: it downloads the latest results and fixtures, reruns the checks, retrains the model, replays the rest of the season 20,000 times and commits the refreshed notebook and charts. Start it by hand from the Actions tab ("Run workflow"), or run it locally (below).

![Projected final points and title chances for 2026/27](figures/live/07_forecast.png)

![Title chances week by week through 2026/27](figures/live/09_title_odds.png)

## Questions

1. How did the title race unfold, and when was it won?
2. Was the title built at home or away, and against which opponents?
3. Was it the attack or the defence that set Arsenal apart?
4. How did Arsenal manage game states, from half-time position to full-time result?
5. Did Arsenal beat what the betting market expected, and how likely was a points total this high?
6. What changed from the three second-place finishes of 2022/23 to 2024/25?
7. Who scored the goals and who played the minutes?
8. Did the Champions League run cost league points?
9. Was it luck or skill?
10. How did Arsenal's underlying strength change across five seasons?
11. Can a model built from pre-match features predict results as well as the bookmakers?
12. How does 2026/27 compare so far, and how is it likely to end?

## Methods

- **Checks first.** Every season file must hold 380 matches, 20 clubs, 19 home and 19 away games each, with no duplicates, or the code stops. The two sources are cross-checked on every Arsenal result in 2025/26 and every 2026/27 result.
- **Market probabilities.** Decimal odds converted to probabilities with the bookmaker margin removed.
- **Simulation.** Seasons replayed 20,000 times from match probabilities.
- **Luck checks.** PDO, points against goal difference across 100 club-seasons, and which first-half measures best predict second-half points.
- **Permutation tests** for small-sample splits.
- **Elo ratings** over five seasons (K = 20, 60-point home advantage, margin-of-victory weighting, 20% regression to the mean each summer).
- **Feature engineering and a match model.** 24 pre-match candidates (Elo, rolling and exponentially weighted form, shot measures, rest days, promoted flags), forward selection on 2024/25, multinomial logistic regression, scored once on 2025/26 with log loss and Brier score against base rates and the bookmakers.
- **22 unit tests** cover the parsers, Elo, the feature builder (including a no-leakage test), scoring, xG points and the simulator.

## Data

| File | Source | Contents |
|---|---|---|
| `data/raw/E0_2122.csv` to `E0_2526.csv` (not in the repo) | [football-data.co.uk](https://www.football-data.co.uk/englandm.php), `mmz4281/<season>/E0.csv`, downloaded on first run | Every Premier League match 2021/22 to 2025/26: result, half-time score, shots, shots on target, corners, fouls, cards, referee, bookmaker odds. 2021/22 only warms up the Elo ratings |
| `data/raw/E0_2627.csv` (not in the repo) | football-data.co.uk, downloaded fresh by the live tracker each run | 2026/27 so far, including xG |
| `data/raw/openfootball/en1_2526_full.txt` | [openfootball/england](https://github.com/openfootball/england), public domain (CC0) | Every 2025/26 league match with scorers, minutes, line-ups, substitutions and cards |
| `data/raw/openfootball/cl_2526.txt` | [openfootball/champions-league](https://github.com/openfootball/champions-league), CC0 | Every 2025/26 Champions League match |
| `data/raw/openfootball/en1_2627.txt` | openfootball/england, CC0, refreshed by the live tracker | The 2026/27 fixture list |

Column definitions for the football-data.co.uk files are in its [notes](https://www.football-data.co.uk/notes.txt). football-data.co.uk provides its files for private use, so they are not stored in this repo: the notebooks download any that are missing into `data/raw/` (gitignored). The openfootball files are public domain and are kept in the repo as snapshots. All files are used unmodified.

## Layout

| Path | What |
|---|---|
| `notebooks/arsenal_2025_26.ipynb` | The 2025/26 analysis |
| `notebooks/live_2026_27.ipynb` | The live 2026/27 tracker |
| `notebooks/afc_data.py` | Loading, checks and market probabilities |
| `notebooks/afc_style.py` | House style: palette, fonts, chart headers and source lines, table styling, saving to `figures/` |
| `notebooks/features.py` | Pre-match features, the match model, scoring, xG points and the season simulator |
| `notebooks/ratings.py` | Elo ratings and a permutation test |
| `notebooks/openfootball.py` | Parsers for the openfootball text files |
| `tests/` | Unit tests |
| `figures/`, `figures/live/` | Every chart as a PNG, regenerated on each run |
| `report/` | The season report (`report.html` and the PDF, rebuilt with `report/build_pdf.ps1`) |
| `site/` | The website: Astro, installable as a PWA. The live page reads `site/src/data/live.json`, written by the live notebook |
| `social/` | The Instagram carousel and the script that draws it |

## Run it

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m pytest tests
.venv\Scripts\python -m jupyter nbconvert --to notebook --execute --inplace notebooks/arsenal_2025_26.ipynb
.venv\Scripts\python -m jupyter nbconvert --to notebook --execute --inplace notebooks/live_2026_27.ipynb
powershell -File report\build_pdf.ps1
```

The website builds from `site/` (`npm ci`, then `npm run dev` or `npm run build`); it copies `figures/` and the PDF in before each build. `.github/workflows/deploy-site.yml` deploys it to GitHub Pages on every push to main and after each live refresh, once the repo's Pages source is set to "GitHub Actions".

The live notebook downloads fresh data each run; set `LIVE_REFRESH=0` to work offline from the files already in `data/raw/`. The charts use Franklin Gothic, which ships with Windows and Office; elsewhere they fall back to DejaVu Sans.

## Limitations

- No xG before 2026/27: shots and shots on target stand in for chance quality, which they measure poorly.
- No assists, and no set-piece detail beyond penalties.
- Domestic cups (FA Cup, League Cup) are not in either source, so the workload analysis misses some fixtures.
- Minutes played are worked out from line-ups and exclude stoppage time.
- Market odds move with form, so "against expectation" means week-to-week expectation, not a pre-season forecast.
- Simulations treat matches as independent and break ties on points at random. The live forecast freezes each club's Elo and form at today's values.

## Licence

The code, notebooks, report and charts are under the [MIT licence](LICENSE). The data is not: it belongs to its sources. football-data.co.uk provides its files free for private, non-commercial use and says they are not for commercial products or AI training, so they are downloaded rather than redistributed here. openfootball's files are public domain (CC0). This is an unofficial, non-commercial project, not affiliated with Arsenal FC or the Premier League.
