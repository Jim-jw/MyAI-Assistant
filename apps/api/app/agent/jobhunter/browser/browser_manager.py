
from pathlib import Path
from typing import Optional

from playwright.async_api import (
    async_playwright,
    Playwright,
    BrowserContext,
    Page,
)

from .session_manager import ensure_profile_dir


class BrowserManager:
    """JobHunter 浏览器管理器。"""

    def __init__(
        self,
        headless: bool = False,
        platform: str = "boss",
        user_data_dir: Optional[str] = None,
    ):
        self.headless = headless
        self.platform = platform

        self.user_data_dir = (
            Path(user_data_dir).expanduser().resolve()
            if user_data_dir
            else ensure_profile_dir(platform)
        )

        self._playwright: Optional[Playwright] = None
        self._context: Optional[BrowserContext] = None

    @property
    def context(self) -> Optional[BrowserContext]:
        return self._context

    @property
    def is_running(self) -> bool:
        return self._context is not None

    async def start(self) -> BrowserContext:
        """启动 Chromium 持久化浏览器。"""

        if self._context is not None:
            return self._context

        self.user_data_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

        self._playwright = await async_playwright().start()

        try:
            self._context = (
                await self._playwright.chromium.launch_persistent_context(
                    user_data_dir=str(self.user_data_dir),
                    headless=self.headless,
                    # channel="chrome",
                    viewport={
                        "width": 1440,
                        "height": 900,
                    },
                    locale="zh-CN",
                    accept_downloads=False,
                )
            )

            return self._context

        except Exception:
            await self._playwright.stop()
            self._playwright = None
            self._context = None
            raise

    async def new_page(self) -> Page:
        """创建新的浏览器页面。"""

        if self._context is None:
            raise RuntimeError("浏览器尚未启动，请先调用 start()")

        return await self._context.new_page()

    async def close(self):
        """关闭浏览器并释放资源。"""

        try:
            if self._context is not None:
                await self._context.close()
        finally:
            self._context = None

            if self._playwright is not None:
                await self._playwright.stop()

            self._playwright = None

    async def __aenter__(self):
        await self.start()
        return self

    async def __aexit__(self, exc_type, exc_value, traceback):
        await self.close()
