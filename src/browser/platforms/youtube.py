from .html_media import HTMLMediaPlatform


class YouTubePlatform(HTMLMediaPlatform):
    NAME = "youtube"
    SELECTOR = "video"

    @classmethod
    def matches_url(cls, url: str) -> bool:
        return "youtube.com/watch" in url or "youtu.be/" in url
