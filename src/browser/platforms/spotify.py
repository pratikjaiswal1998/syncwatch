from .html_media import HTMLMediaPlatform


class SpotifyPlatform(HTMLMediaPlatform):
    NAME = "spotify"
    SELECTOR = "audio, video"

    @classmethod
    def matches_url(cls, url: str) -> bool:
        return "open.spotify.com" in url
