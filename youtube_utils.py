"""Helpers for the /youtube-rag endpoint: video-id parsing and transcript fetching."""
import re
from urllib.parse import parse_qs, urlparse

_VIDEO_ID = re.compile(r"^[A-Za-z0-9_-]{11}$")


def extract_video_id(url_or_id):
    """Return the 11-character video id from a YouTube URL (or a bare id)."""
    text = (url_or_id or "").strip()
    if _VIDEO_ID.match(text):
        return text
    if "://" not in text:
        text = "https://" + text
    parsed = urlparse(text)
    host = (parsed.hostname or "").lower().removeprefix("www.").removeprefix("m.")
    video_id = None
    if host == "youtu.be":
        video_id = parsed.path.lstrip("/").split("/")[0]
    elif host in ("youtube.com", "music.youtube.com"):
        if parsed.path == "/watch":
            video_id = parse_qs(parsed.query).get("v", [None])[0]
        else:
            parts = [p for p in parsed.path.split("/") if p]
            if len(parts) >= 2 and parts[0] in ("embed", "shorts", "live", "v"):
                video_id = parts[1]
    if not video_id or not _VIDEO_ID.match(video_id):
        raise ValueError("Could not find a valid YouTube video id in that URL")
    return video_id


def fetch_transcript_text(video_id, languages=("en", "hi")):
    """Fetch captions and join them into one string.

    Works with both the old (get_transcript) and new (fetch) versions of
    youtube-transcript-api.
    """
    from youtube_transcript_api import YouTubeTranscriptApi

    if hasattr(YouTubeTranscriptApi, "fetch"):
        fetched = YouTubeTranscriptApi().fetch(video_id, languages=list(languages))
        parts = [snippet.text for snippet in fetched]
    else:
        entries = YouTubeTranscriptApi.get_transcript(video_id, languages=list(languages))
        parts = [entry["text"] for entry in entries]
    text = " ".join(part.strip() for part in parts if part.strip())
    if not text:
        raise ValueError("The transcript is empty")
    return text
