from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
import os
import logging
from scripts.nba_api import CURRENT, SEASONS, AS_OF, generate_plot, stat_rename_dict, nba_teams_colors

app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": "*"}})


@app.get('/health')
def health():
    return jsonify(status="ok", current_season=CURRENT, through=AS_OF,
                   games={k: len(v) // 2 for k, v in SEASONS.items()})


@app.post('/submit')
def submit():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify(error="A JSON object is required"), 400

    season = payload.get('season', CURRENT)
    if not isinstance(season, str) or season not in SEASONS:
        return jsonify(error="Unknown season"), 400
    team = payload.get('team')
    stat1 = payload.get('stat1')
    stat2 = payload.get('stat2')
    if team == 'LA Clippers':
        team = 'Los Angeles Clippers'

    if not all(isinstance(value, str) for value in (team, stat1, stat2)):
        return jsonify(error="Team, stat1 and stat2 must be strings"), 400
    if team not in nba_teams_colors or stat1 not in stat_rename_dict or stat2 not in stat_rename_dict:
        return jsonify(error="Invalid team or statistic"), 400

    try:
        result = generate_plot(team, stat1, stat2, season)
        if result is None:
            return jsonify(error="NBA game data is temporarily unavailable"), 503
        return send_file(result, mimetype='image/png')
    except Exception:
        logging.error("Could not generate the NBA chart")
        return jsonify(error="NBA game data is temporarily unavailable"), 503


if __name__ == '__main__':
    port = int(os.getenv('PORT', 10000))
    app.run(port=port)
