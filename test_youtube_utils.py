import sys
import types
import unittest
from unittest import mock

from youtube_utils import extract_video_id, fetch_transcript_text

VID = "dQw4w9WgXcQ"


class ExtractVideoIdTests(unittest.TestCase):
    def test_supported_formats(self):
        urls = [
            f"https://www.youtube.com/watch?v={VID}",
            f"https://youtube.com/watch?v={VID}&t=42s",
            f"https://m.youtube.com/watch?v={VID}",
            f"https://youtu.be/{VID}?si=abc",
            f"https://www.youtube.com/embed/{VID}",
            f"https://www.youtube.com/shorts/{VID}",
            f"youtube.com/watch?v={VID}",
            VID,
        ]
        for url in urls:
            self.assertEqual(extract_video_id(url), VID, url)

    def test_rejects_bad_input(self):
        for bad in ("", "https://example.com/watch?v=" + VID, "https://www.youtube.com/watch", "not a url"):
            with self.assertRaises(ValueError, msg=bad):
                extract_video_id(bad)


def fake_module(api_cls):
    module = types.ModuleType("youtube_transcript_api")
    module.YouTubeTranscriptApi = api_cls
    return mock.patch.dict(sys.modules, {"youtube_transcript_api": module})


class FetchTranscriptTests(unittest.TestCase):
    def test_new_api(self):
        class Api:
            def fetch(self, video_id, languages):
                return [types.SimpleNamespace(text="hello"), types.SimpleNamespace(text=" world ")]

        with fake_module(Api):
            self.assertEqual(fetch_transcript_text(VID), "hello world")

    def test_old_api(self):
        class Api:
            @staticmethod
            def get_transcript(video_id, languages):
                return [{"text": "one"}, {"text": "two"}]

        with fake_module(Api):
            self.assertEqual(fetch_transcript_text(VID), "one two")

    def test_empty_transcript(self):
        class Api:
            @staticmethod
            def get_transcript(video_id, languages):
                return [{"text": "  "}]

        with fake_module(Api):
            with self.assertRaises(ValueError):
                fetch_transcript_text(VID)


if __name__ == "__main__":
    unittest.main()
