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

The demo compares team and opponent statistics in all 1,230 games of the
2025–26 NBA regular season. The source is [ESPN team box scores via hoopR](https://github.com/sportsdataverse/sportsdataverse-data/releases/tag/espn_nba_team_boxscores).
The committed snapshot is loaded once per process. Requests have no external
API dependency. Percentages are computed from makes and attempts. Larger
markers indicate repeated games at the same coordinates.

Run `python refresh_season.py` to rebuild from the source, or pass the downloaded
team_box_2026.csv path as an argument. The importer validates the full season
before replacing the file. Run `python -m unittest test_backend` and review the
CSV diff before committing. This is a fixed season, with no scheduled updates.
