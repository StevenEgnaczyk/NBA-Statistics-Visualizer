# Getting Started

To begin, start by running

### `pip install -r requirements.txt`

This will install all necessary packages for the api. From here - you can can

### `python app.py` 

Which will run the API locally on port 10000. From here you can submit an API request to the /submit endpoint.

## Arguments
* team - The NBA team who's statistics you want to plot
* stat1 - The X-axis stat representing the team's statistics
* stat2 - The Y-axis stat representing the opposing team's statistics

# Example Outputs

## Chicago Bulls - Points - Points
![image](https://github.com/user-attachments/assets/c701982e-1c5f-40b0-8756-a13301adbc75)

## Milwaukee Bucks - Turnovers - Turnovers
![image](https://github.com/user-attachments/assets/f1fadd07-f67d-40a0-a8f7-51d47a4e5763)

## Cleveland Cavaliers - Field Goal Percentage - Field Goal Percentage
![image](https://github.com/user-attachments/assets/7620334f-393c-4d85-b557-838d6724a161)



## Chart data

The demo defaults to 2026–27 and accepts `"season": "2025-26"` for the prior
regular season. GET /health returns game counts and the latest source date.
[ESPN team box scores via hoopR](https://github.com/sportsdataverse/sportsdataverse-data/releases/tag/espn_nba_team_boxscores)
are paired by game ID. Both snapshots are local, and chart requests never
fetch upstream data. The 2025–26 file is frozen.

GitHub Actions runs at 10:17 UTC daily and can also be triggered manually.
Run `python refresh_season.py` locally or pass a team_box_2027.csv path.
The importer skips exhibitions and the Cup final, validates paired scores
and refuses to drop games. Only changed data passing `python -m unittest test_backend`
is pushed to main for Render. Source publication and deployment can lag.
For next season, review the new source, Cup final ID, dates, archive and picker.
