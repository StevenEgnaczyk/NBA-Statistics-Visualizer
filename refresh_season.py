"""Build the 2026-27 regular-season snapshot from hoopR team box scores."""
import sys
from pathlib import Path
import pandas as pd

SOURCE = ('https://github.com/sportsdataverse/sportsdataverse-data/releases/'
          'download/espn_nba_team_boxscores/team_box_2027.csv')
OUTPUT = Path(__file__).parent / 'scripts' / 'current.csv'
FIELDS = dict(PTS='team_score', FGM='field_goals_made', FGA='field_goals_attempted',
              FG3M='three_point_field_goals_made', FG3A='three_point_field_goals_attempted',
              FTM='free_throws_made', FTA='free_throws_attempted', OREB='offensive_rebounds',
              DREB='defensive_rebounds', REB='total_rebounds', AST='assists', STL='steals',
              BLK='blocks', TOV='turnovers', PF='fouls')


def build(source):
    raw = pd.read_csv(source)
    # ESPN tags exhibitions and the Cup final as season type 2 too.
    rows = raw[(raw.season == 2027) & (raw.season_type == 2) &
               raw.team_id.between(1, 30) & (raw.game_id != 401909456)].copy()
    rows['team'] = rows.team_display_name.replace({'LA Clippers': 'Los Angeles Clippers'})
    stats = rows[list(FIELDS.values())].rename(columns={v: k for k, v in FIELDS.items()})
    if (rows.team.nunique() != 30 or
            not rows.groupby('team').size().between(1, 82).all() or
            not rows.groupby('game_id').size().eq(2).all() or
            rows.duplicated(['game_id', 'team']).any() or
            rows.game_date.isna().any() or rows.game_id.isna().any() or
            not rows.groupby('game_id').game_date.nunique().eq(1).all() or
            not pd.to_datetime(rows.game_date).between('2026-10-01', '2027-04-30').all() or
            stats.isna().any().any() or (stats < 0).any().any() or
            not stats.PTS.eq(2 * stats.FGM + stats.FG3M + stats.FTM).all()):
        raise ValueError('Invalid or incomplete regular season')
    paired = rows.merge(rows, on='game_id', suffixes=('', '_other'))
    paired = paired[paired.team_id != paired.team_id_other]
    if len(paired) != len(rows) or not (paired.opponent_team_id.eq(paired.team_id_other) &
            paired.opponent_team_score.eq(paired.team_score_other) &
            paired.team_score.ne(paired.team_score_other)).all():
        raise ValueError('Inconsistent opponents or scores')
    return pd.concat([rows[['game_id', 'game_date', 'team']], stats.astype(int)], axis=1).sort_values(['game_id', 'team'])


def publish(season, output=OUTPUT):
    if output.exists():
        previous = pd.read_csv(output)
        keys = ['game_id', 'team']
        if not previous.set_index(keys).index.isin(season.set_index(keys).index).all():
            raise ValueError('Refusing to drop previously published games')
    temp = output.with_suffix('.tmp')
    season.to_csv(temp, index=False)
    temp.replace(output)


if __name__ == '__main__':
    publish(build(sys.argv[1] if len(sys.argv) > 1 else SOURCE))
