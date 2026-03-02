from .base import BasePlatform


class HTMLMediaPlatform(BasePlatform):
    """Shared base for platforms using standard HTML5 <video>/<audio> elements."""

    SELECTOR = "video"

    async def get_position(self) -> float:
        sel = self.SELECTOR
        return await self.page.evaluate(
            f"() => {{ const v = document.querySelector('{sel}'); return v ? v.currentTime : 0; }}"
        )

    async def get_is_playing(self) -> bool:
        sel = self.SELECTOR
        return await self.page.evaluate(
            f"() => {{ const v = document.querySelector('{sel}'); return v ? !v.paused : false; }}"
        )

    async def seek(self, position: float):
        sel = self.SELECTOR
        await self.page.evaluate(
            f"(pos) => {{ const v = document.querySelector('{sel}'); if (v) v.currentTime = pos; }}",
            float(position),
        )

    async def play(self):
        sel = self.SELECTOR
        await self.page.evaluate(
            f"() => {{ const v = document.querySelector('{sel}'); if (v && v.paused) v.play(); }}"
        )

    async def pause(self):
        sel = self.SELECTOR
        await self.page.evaluate(
            f"() => {{ const v = document.querySelector('{sel}'); if (v && !v.paused) v.pause(); }}"
        )
