from abc import ABC, abstractmethod
from playwright.async_api import Page


class BasePlatform(ABC):
    NAME: str = ""

    def __init__(self, page: Page):
        self.page = page

    @classmethod
    @abstractmethod
    def matches_url(cls, url: str) -> bool: ...

    @abstractmethod
    async def get_position(self) -> float: ...

    @abstractmethod
    async def get_is_playing(self) -> bool: ...

    @abstractmethod
    async def seek(self, position: float): ...

    @abstractmethod
    async def play(self): ...

    @abstractmethod
    async def pause(self): ...
