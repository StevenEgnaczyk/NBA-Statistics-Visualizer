from functools import lru_cache
from pathlib import Path
from threading import Lock
from matplotlib.figure import Figure
from matplotlib.lines import Line2D
import pandas as pd
from io import BytesIO

# Dictionary for renaming stats
stat_rename_dict = {
    'Points': 'PTS',
    'Field Goals Made': 'FGM',
    'Field Goals Attempted': 'FGA',
    'Field Goal Percentage': 'FG_PCT',
    '3 Pointers Made': 'FG3M',
    '3 Pointers Attempted': 'FG3A',
    '3-Point Percentage': 'FG3_PCT',
    'Free Throws Made': 'FTM',
    'Free Throws Attempted': 'FTA',
    'Free Throw Percentage': 'FT_PCT',
    'Offensive Rebounds': 'OREB',
    'Defensive Rebounds': 'DREB',
    'Rebounds': 'REB',
    'Assists': 'AST',
    'Steals': 'STL',
    'Blocks': 'BLK',
    'Turnovers': 'TOV',
    'Personal Fouls': 'PF'
}

nba_teams_colors = {
    'Atlanta Hawks': ['#E03A39', '#F1C30F', '#003A6C'],
    'Boston Celtics': ['#007A33', '#FFFFFF', '#000000'],
    'Brooklyn Nets': ['#000000', '#FFFFFF', '#BDC0C0'],
    'Charlotte Hornets': ['#1D1160', '#A1A9B0', '#00B2A9'],
    'Chicago Bulls': ['#CE1141', '#000000', '#FFFFFF'],
    'Cleveland Cavaliers': ['#6F263D', '#FFB81C', '#000000'],
    'Dallas Mavericks': ['#00538C', '#B8C4CA', '#000000'],
    'Denver Nuggets': ['#0E76A8', '#FEC524', '#B3B3B3'],
    'Detroit Pistons': ['#006BB6', '#C8102E', '#FFFFFF'],
    'Golden State Warriors': ['#006BB6', '#FDB927', '#FFFFFF'],
    'Houston Rockets': ['#CE1141', '#000000', '#A2A9AF'],
    'Indiana Pacers': ['#002D72', '#F7E03C', '#003F6C'],
    'Los Angeles Clippers': ['#ED0A3F', '#002A5C', '#FFFFFF'],
    'Los Angeles Lakers': ['#552583', '#F1C40F', '#FFFFFF'],
    'Memphis Grizzlies': ['#5D76A9', '#121F3E', '#7F8C8D'],
    'Miami Heat': ['#98002E', '#F9A01B', '#000000'],
    'Milwaukee Bucks': ['#00471B', '#EEE1C6', '#AB8A5F'],
    'Minnesota Timberwolves': ['#00471B', '#007A33', '#003A6C'],
    'New Orleans Pelicans': ['#0C2340', '#006BB6', '#F1C30F'],
    'New York Knicks': ['#006BB6', '#F68428', '#FFFFFF'],
    'Oklahoma City Thunder': ['#007AC1', '#F05133', '#F3A800'],
    'Orlando Magic': ['#0077C0', '#0060A0', '#C4CED4'],
    'Philadelphia 76ers': ['#006AB6', '#ED174C', '#FFFFFF'],
    'Phoenix Suns': ['#1D1160', '#E56020', '#F1C40F'],
    'Portland Trail Blazers': ['#E03A39', '#000000', '#C4CED4'],
    'Sacramento Kings': ['#5A2D81', '#000000', '#FFFFFF'],
    'San Antonio Spurs': ['#000000', '#C4CED4', '#E0E0E0'],
    'Toronto Raptors': ['#C8102E', '#000000', '#6F263D'],
    'Utah Jazz': ['#002B5C', '#00471B', '#F9A01B'],
    'Washington Wizards': ['#002F6C', '#E03A39', '#C4CED4'],
}

_render_lock = Lock()


def load_season(filename='season.csv'):
    rows = pd.read_csv(Path(__file__).with_name(filename))
    for code in ('FG', 'FG3', 'FT'):
        attempts = rows[code + 'A']
        rows[code + '_PCT'] = (100 * rows[code + 'M'] / attempts.where(attempts > 0)).round(1).fillna(0)
    if (set(rows.team) != set(nba_teams_colors) or
            not rows.groupby('team').size().between(82 if filename == 'season.csv' else 1, 82).all() or
            not rows.groupby('game_id').size().eq(2).all() or
            rows.duplicated(['game_id', 'team']).any() or
            rows[list(stat_rename_dict.values())].isna().any().any()):
        raise ValueError('Invalid NBA season cache')
    games = rows.merge(rows, on='game_id', suffixes=('', '_opp'))
    return games[games.team != games.team_opp].copy()


GAMES = load_season()
CURRENT = '2026-27'
SEASONS = {'2025-26': GAMES, CURRENT: load_season('current.csv')}
AS_OF = SEASONS[CURRENT].game_date.max()


@lru_cache(maxsize=32)
def render_chart(team, team_stat, opponent_stat, season=CURRENT):
    data = SEASONS[season]
    games = data[data.team == team]
    x = games[stat_rename_dict[team_stat]]
    y = games[stat_rename_dict[opponent_stat] + '_opp']
    wins = games.PTS > games.PTS_opp
    # Use a private figure and serialize Matplotlib work across Waitress threads.
    with _render_lock:
        fig = Figure(figsize=(10, 6.5), dpi=110, layout='constrained')
        ax = fig.subplots()
        ax.set_axisbelow(True)
        ax.grid(color='#e6ebf0')
        ax.axvline(x.mean(), color='#667085', linestyle='--', linewidth=1)
        ax.axhline(y.mean(), color='#667085', linestyle='--', linewidth=1)
        handles = []
        for mask, label, color, marker, size in (
                (wins, 'Wins', '#00756a', 'o', 72),
                (~wins, 'Losses', '#b34022', 'x', 46)):
            # Group identical coordinates. A cross remains visible over a circle.
            points = pd.DataFrame({'x': x[mask], 'y': y[mask]}).value_counts().reset_index(name='n')
            ax.scatter(points.x, points.y, s=size * points.n ** 0.65, marker=marker,
                       color=color, alpha=0.85, linewidths=1.8)
            handles.append(Line2D([], [], color=color, linestyle='', marker=marker,
                                  markersize=8, label=f'{label} ({mask.sum()})'))
        handles.append(Line2D([], [], linestyle='--', color='#667085', label='Season averages'))
        ax.legend(handles=handles, loc='upper center', bbox_to_anchor=(0.5, 1.10),
                  ncol=3, frameon=False, fontsize=12)
        label = season.replace('-', '–') + ' regular season'
        if season == CURRENT:
            label += ' through ' + pd.Timestamp(AS_OF).strftime('%b %d')
        fig.suptitle(f'{team}   |   {label}', fontsize=16, fontweight='bold')
        ax.set_xlabel(f'{team} — {team_stat}', fontsize=14)
        ax.set_ylabel(f'Opponent — {opponent_stat}', fontsize=14)
        ax.tick_params(labelsize=12)
        ax.spines[['top', 'right']].set_visible(False)
        for axis, stat in ((ax.xaxis, team_stat), (ax.yaxis, opponent_stat)):
            if stat.endswith('Percentage'):
                axis.set_major_formatter('{x:g}%')
        buf = BytesIO()
        fig.savefig(buf, format='png')
        return buf.getvalue()


def generate_plot(nba_team, team_stat, opponent_stat, season=CURRENT):
    if nba_team == 'LA Clippers':
        nba_team = 'Los Angeles Clippers'
    return BytesIO(render_chart(nba_team, team_stat, opponent_stat, season))
