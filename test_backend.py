import unittest
from io import BytesIO
from unittest.mock import Mock, patch

from scripts.nba_api import GAMES, nba_teams_colors, stat_rename_dict

from app import app
from nba_api.library.http import NBAHTTP


class BackendTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        self.payload = {"team": "Boston Celtics", "stat1": "Points", "stat2": "Rebounds"}

    def test_health_and_invalid_payload(self):
        self.assertEqual(self.client.get("/health").status_code, 200)
        for payload in [None, [], {}, dict(self.payload, team="Invalid"), dict(self.payload, stat1=[])]:
            with self.subTest(payload=payload):
                with patch("app.generate_plot") as plot:
                    response = self.client.post("/submit", json=payload)
                    self.assertEqual(response.status_code, 400)
                    plot.assert_not_called()

    @patch("app.generate_plot", return_value=None)
    def test_unavailable_data(self, plot):
        response = self.client.post("/submit", json=self.payload)
        self.assertEqual(response.status_code, 503)
        self.assertIn("temporarily unavailable", response.json["error"])

    @patch("app.generate_plot", return_value=BytesIO(b"test image"))
    def test_clippers_alias(self, plot):
        response = self.client.post("/submit", json=dict(self.payload, team="LA Clippers"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, "image/png")
        plot.assert_called_once_with("Los Angeles Clippers", "Points", "Rebounds", "2026-27")

    @patch("nba_api.library.http.requests.get")
    def test_public_client_does_not_use_hardcoded_proxy(self, get):
        get.return_value = Mock(url="https://example.com", status_code=200, text="{}")
        client = NBAHTTP()
        client.base_url = "https://example.com/{endpoint}"
        client.send_api_request("test", {}, timeout=15)
        self.assertIsNone(get.call_args.kwargs["proxies"])
        self.assertEqual(get.call_args.kwargs["timeout"], 15)
        get.return_value.raise_for_status.assert_called_once()

    def test_season_selection(self):
        def chart(**options):
            r = self.client.post('/submit', json={**self.payload, **options})
            self.assertEqual(r.status_code, 200)
            return r.data
        self.assertEqual(chart(), chart(season='2026-27'))
        self.assertNotEqual(chart(), chart(season='2025-26'))
        self.assertEqual(self.client.post('/submit', json=dict(self.payload, season=[])).status_code, 400)

    def test_reject_partial_refresh(self):
        import tempfile
        from refresh_season import publish, OUTPUT
        from pathlib import Path
        import pandas as pd
        with tempfile.TemporaryDirectory() as folder:
            dest = Path(folder) / 'current.csv'
            dest.write_bytes(OUTPUT.read_bytes())
            with self.assertRaises(ValueError):
                publish(pd.read_csv(OUTPUT).iloc[2:], dest)
            self.assertEqual(dest.read_bytes(), OUTPUT.read_bytes())

    def test_complete_snapshot(self):
        self.assertEqual(len(GAMES), 2460)
        self.assertEqual(GAMES.game_id.nunique(), 1230)
        self.assertEqual(set(GAMES.team), set(nba_teams_colors))
        self.assertTrue(GAMES.groupby('team').size().eq(82).all())
        self.assertFalse(GAMES.PTS.eq(GAMES.PTS_opp).any())
        for stat in stat_rename_dict.values():
            for suffix in ('', '_opp'):
                self.assertTrue(GAMES[stat + suffix].notna().all())

    @patch('requests.sessions.Session.request', side_effect=AssertionError('Unexpected network call'))
    def test_chart_from_snapshot(self, request):
        for team, x, y in [('Boston Celtics', 'Points', 'Rebounds'),
                           ('LA Clippers', '3-Point Percentage', 'Assists'),
                           ('Dallas Mavericks', 'Points', 'Points')]:
            response = self.client.post('/submit', json=dict(team=team, stat1=x, stat2=y))
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.mimetype, 'image/png')
            self.assertTrue(response.data.startswith(b'\x89PNG\r\n\x1a\n'))
            response.close()
        request.assert_not_called()


if __name__ == '__main__':
    unittest.main()
