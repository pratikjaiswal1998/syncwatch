from .base import BasePlatform

# Netflix uses an internal JS API — shared accessor to reduce duplication
_PLAYER_ACCESSOR = """\
const p = netflix.appContext.state.playerApp.getAPI().videoPlayer;
const ids = p.getAllPlayerSessionIds();
if (!ids.length) return {fallback};
const v = p.getVideoPlayerBySessionId(ids[0]);"""


def _netflix_js(action: str, fallback: str = "null") -> str:
    """Build a Netflix player JS snippet with error handling."""
    accessor = _PLAYER_ACCESSOR.replace("{fallback}", fallback)
    return f"() => {{ try {{ {accessor} {action} }} catch {{ return {fallback}; }} }}"


class NetflixPlatform(BasePlatform):
    NAME = "netflix"

    @classmethod
    def matches_url(cls, url: str) -> bool:
        return "netflix.com/watch" in url

    async def get_position(self) -> float:
        result = await self.page.evaluate(_netflix_js("return v.getCurrentTime() / 1000;", "0"))
        return result or 0.0

    async def get_is_playing(self) -> bool:
        return await self.page.evaluate(_netflix_js("return !v.isPaused();", "false"))

    async def seek(self, position: float):
        ms = int(position * 1000)
        await self.page.evaluate(_netflix_js(f"v.seek({ms});"))

    async def play(self):
        await self.page.evaluate(_netflix_js("v.play();"))

    async def pause(self):
        await self.page.evaluate(_netflix_js("v.pause();"))
