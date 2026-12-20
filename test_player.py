import unittest
from unittest.mock import patch

import player


@patch("player.YoutubeDL")
class PlayerTests(unittest.TestCase):
    @patch("player.shutil.which", return_value="/usr/bin/ffplay")
    @patch("player.subprocess.run")
    def test_audio(self, run, which, ydl):
        extract = ydl.return_value.__enter__.return_value.extract_info
        extract.side_effect = [
            {"entries": [{"id": "test", "title": "밤편지"}]},
            {"url": "https://example.org/audio"},
        ]
        run.return_value.returncode = 0
        player.play("아이유 밤편지", False, remember=False)
        self.assertEqual(extract.call_args_list[0].args, ("ytsearch1:아이유 밤편지",))
        extract.assert_called_with("https://www.youtube.com/watch?v=test", download=False)
        self.assertEqual(run.call_args.args[0][0], "ffplay")
        self.assertEqual(run.call_args.args[0][-1], "https://example.org/audio")

    @patch("player.webbrowser.open")
    def test_browser(self, launch, ydl):
        extract = ydl.return_value.__enter__.return_value.extract_info
        extract.return_value = {"entries": [{"id": "test"}]}
        player.play("밤편지", True, remember=False)
        launch.assert_called_once_with("https://www.youtube.com/watch?v=test")
        extract.assert_called_once()

    def test_empty(self, ydl):
        ydl.return_value.__enter__.return_value.extract_info.return_value = {"entries": []}
        with self.assertRaisesRegex(RuntimeError, "검색 결과"):
            player.play("없는 곡", True)
