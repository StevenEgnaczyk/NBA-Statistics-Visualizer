# NBA Statistics Visualizer

How often did Cleveland win when it recorded at least 30 assists? Choose any of the 30 NBA teams and compare its box scores with opponents’ stats across a regular season.

[**Try the visualizer**](https://stevenegg.com/nba-api) · [Chart renderer](scripts/nba_api.py) · [Nightly data pipeline](.github/workflows/season.yml)

![Cleveland Cavaliers assists versus opponent turnovers in 2025–26, with 52 wins and 30 losses](https://raw.githubusercontent.com/StevenEgnaczyk/Portfolio-Homepage/316fb76a74fdc3e60cae05925ec95b1126bb9a69/src/assets/Projects/NBA%20API/nba_2.jpg)

Each game contributes a green circle for a win or a red cross for a loss. Larger marks indicate repeated results at the same coordinates. The dashed lines show season averages. In the upper right, Cleveland recorded more assists than usual and its opponents turned the ball over more often than usual.

## Reproduce the chart

From the repository root, run the Flask API in a Python virtual environment.

```sh
python -m pip install -r requirements.txt
python app.py
```

In another terminal, save the response as a PNG.

```sh
curl -f http://localhost:10000/submit \
  -H 'Content-Type: application/json' \
  -d '{"team":"Cleveland Cavaliers","stat1":"Assists","stat2":"Turnovers","season":"2025-26"}' \
  -o cleveland.png
```

- `stat1` selects the team’s x-axis metric and `stat2` selects the opponent’s y-axis metric. Use any of the [18 statistic names](scripts/nba_api.py) for either axis.
- Omit `season` to use 2026–27. The 2025–26 snapshot stays fixed for reproducible comparisons.
- `GET /health` reports the current season, game counts and latest data date. Invalid chart requests return HTTP 400 with a JSON error.

## Keeping the charts available

Chart requests read local snapshots, so a slow upstream feed only affects how fresh the results are. The [importer](refresh_season.py) pairs [ESPN box scores from hoopR](https://github.com/sportsdataverse/sportsdataverse-data/releases/tag/espn_nba_team_boxscores) by game ID, excludes exhibitions and the Cup final, validates paired scores and rejects updates that drop games.

GitHub Actions checks for changes daily at 10:17 UTC or on manual dispatch. Only changed data passing `python -m unittest test_backend` goes to `main` for deployment on Render. Publication and deployment can lag.

Run `python refresh_season.py` locally or pass a path to `team_box_2027.csv`. For a new season, review the source file, Cup final ID, date range, archive and season picker.
