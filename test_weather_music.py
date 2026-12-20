import io
import tempfile
import json
import os
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import player
from weather_music import Weather, history, recommend, current_weather


RAIN = Weather("서울특별시 (KR)", "2026-06-15T20:15", "비", 21, False)
TRACK = {"title": "Peace Piece", "id": "abc123abc12"}


def response(name, **args):
    fn = {"name": name, "arguments": json.dumps(args)}
    return {"choices": [{"message": {"tool_calls": [{"function": fn}]}}]}


class WeatherTests(unittest.TestCase):
    @patch("weather_music.urlopen")
    def test_seoul(self, fetch):
        place = {"name": "서울특별시", "country_code": "KR", "feature_code": "PPLC",
                 "latitude": 37.56, "longitude": 126.98}
        now = {"time": RAIN.time, "weather_code": 61, "temperature_2m": 21, "is_day": 0}
        fetch.side_effect = [
            io.BytesIO(json.dumps(data).encode())
            for data in ({"results": [place]}, {"current": now})
        ]
        self.assertEqual(current_weather("서울").details, now)
        geo, forecast = [parse_qs(urlsplit(c.args[0].full_url).query) for c in fetch.call_args_list]
        self.assertEqual(geo["name"], ["서울특별시"])
        self.assertEqual(forecast["latitude"], ["37.56"])
        self.assertEqual(forecast["timezone"], ["auto"])

    @patch("weather_music.request_json", return_value={})
    def test_unknown_city(self, fetch):
        with self.assertRaisesRegex(RuntimeError, "도시를 찾지"):
            current_weather("없는도시")


    def test_history(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"XDG_STATE_HOME": tmp}):
            self.assertEqual(history(), [])
            for i in range(21):
                history(dict(TRACK, title=str(i)))
            self.assertEqual(len(history()), 20)
            self.assertEqual(history()[0]["title"], "20")


@patch("weather_music.current_weather", return_value=RAIN)
@patch("weather_music.request_json")
class AgentTests(unittest.TestCase):
    @patch("player.search_youtube", side_effect=[[], [TRACK]])
    @patch("player.play_track")
    def test_search_again_and_reject_unknown_id(self, play, search, api, weather):
        api.side_effect = [
            response("get_weather"), response("search_youtube", query="rain jazz"),
            response("search_youtube", query="Bill Evans"),
            response("play_music", video_id="fake"), response("play_music", video_id=TRACK["id"]),
        ]
        player.main(["--weather", "서울", "--no-history"])
        self.assertEqual(search.call_count, 2)
        play.assert_called_once_with(TRACK, False, remember=False, preview=False)
        self.assertIn("127.0.0.1", api.call_args.args[0])

    @patch.dict(os.environ, {"OPENAI_API_KEY": "test"})
    @patch("weather_music.history", return_value=[TRACK])
    @patch("player.search_youtube", return_value=[TRACK])
    @patch("player.webbrowser.open")
    @patch("player.history")
    def test_preview(self, save, browser, search, read, api, weather):
        api.side_effect = [
            response("get_listening_history"), response("get_weather"),
            response("search_youtube", query="jazz"), response("recommend_music", video_id=TRACK["id"]),
        ]
        player.main(["--weather", "서울", "--ai", "openai", "--taste", "jazz",
                     "--browser", "--recommend-only"])
        read.assert_called_once()
        browser.assert_not_called()
        save.assert_not_called()
        self.assertEqual(api.call_args.kwargs["token"], "test")
        self.assertIn("api.openai.com", api.call_args.args[0])

    def test_search_limit(self, api, weather):
        api.side_effect = [response("get_weather")] + [
            response("search_youtube", query=str(i)) for i in range(3)]
        with self.assertRaisesRegex(RuntimeError, "검색 결과"):
            recommend("서울", "ollama", None, lambda q, n: [], use_history=False)
        self.assertEqual(api.call_count, 4)

    def test_invalid_tool_limit(self, api, weather):
        api.return_value = response("play_music", video_id="fake")
        with self.assertRaisesRegex(RuntimeError, "한도"):
            recommend("서울", "ollama", None, None)
        self.assertEqual(api.call_count, 8)

    @patch.dict(os.environ, {"OPENAI_API_KEY": ""})
    def test_missing_key(self, api, weather):
        with self.assertRaisesRegex(SystemExit, "OPENAI_API_KEY"):
            player.main(["--weather", "서울", "--ai", "openai"])
        api.assert_not_called()

    @patch("player.play")
    def test_direct(self, play, api, weather):
        player.main(["아이유", "밤편지"])
        play.assert_called_once_with("아이유 밤편지", False, remember=True)
        api.assert_not_called()
