from urllib.parse import parse_qs, urlparse


def extract_youtube_id(url):
    """Return the YouTube video ID from a URL, or None if it isn't a YouTube link."""
    try:
        parsed = urlparse(url)
    except ValueError:
        return None

    host = parsed.netloc.lower()
    if host.startswith("www."):
        host = host[4:]

    if host in ("youtube.com", "m.youtube.com"):
        if parsed.path == "/watch":
            video_id = parse_qs(parsed.query).get("v", [None])[0]
            return video_id or None
        if parsed.path.startswith("/embed/"):
            return parsed.path[len("/embed/"):].split("/")[0] or None
        if parsed.path.startswith("/shorts/"):
            return parsed.path[len("/shorts/"):].split("/")[0] or None
        return None

    if host == "youtu.be":
        return parsed.path.lstrip("/").split("/")[0] or None

    return None
