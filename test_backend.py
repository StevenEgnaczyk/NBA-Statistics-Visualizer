import unittest
from io import BytesIO
from unittest.mock import Mock, patch

import pandas as pd

from app import app
from nba_api.library.http import NBAHTTP
from scripts.nba_api import generate_plot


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
        plot.assert_called_once_with("Los Angeles Clippers", "Points", "Rebounds")

    @patch("nba_api.library.http.requests.get")
    def test_public_client_does_not_use_hardcoded_proxy(self, get):
        get.return_value = Mock(url="https://example.com", status_code=200, text="{}")
        client = NBAHTTP()
        client.base_url = "https://example.com/{endpoint}"
        client.send_api_request("test", {}, timeout=15)
        self.assertIsNone(get.call_args.kwargs["proxies"])
        self.assertEqual(get.call_args.kwargs["timeout"], 15)
        get.return_value.raise_for_status.assert_called_once()

    @patch("scripts.nba_api.leaguegamefinder.LeagueGameFinder")
    def test_real_plot_with_mocked_game_records(self, finder):
        home = pd.DataFrame([{"GAME_ID": "1", "PTS": 100, "WL": "W"}, {"GAME_ID": "2", "PTS": 110, "WL": "W"}])
        away = pd.DataFrame([{"GAME_ID": "1", "REB": 45}, {"GAME_ID": "2", "REB": 40}])
        finder.side_effect = [Mock(get_data_frames=lambda: [home]), Mock(get_data_frames=lambda: [away])]
        result = generate_plot("Boston Celtics", "Points", "Rebounds")
        self.assertIsNotNone(result)
        self.assertEqual(result.read(8), b"\x89PNG\r\n\x1a\n")


if __name__ == "__main__":
    unittest.main()
