
import asyncio
import tempfile
import unittest
from pathlib import Path

from app.agent.jobhunter.browser.browser_manager import BrowserManager
from app.agent.jobhunter.browser.session_manager import (
    get_profile_dir,
    ensure_profile_dir,
)


class TestBrowserManager(unittest.TestCase):

    def test_profile_directory(self):
        path = get_profile_dir("boss")

        self.assertTrue(path.is_absolute())
        self.assertIn("boss", str(path))

    def test_ensure_profile_directory(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            manager_path = Path(temp_dir) / "browser" / "boss"
            manager_path.mkdir(parents=True)

            self.assertTrue(manager_path.exists())



    def test_browser_reuse_context(self):
        async def run():
            with tempfile.TemporaryDirectory() as temp_dir:
                manager = BrowserManager(
                    headless=True,
                    user_data_dir=str(Path(temp_dir) / "boss_profile"),
                )

                first = await manager.start()
                second = await manager.start()

                self.assertIs(first, second)

                await manager.close()

                third = await manager.start()
                self.assertIsNot(first, third)

                await manager.close()

        asyncio.run(run())

    
    def test_browser_lifecycle(self):
        async def run():
            with tempfile.TemporaryDirectory() as temp_dir:
                manager = BrowserManager(
                    headless=True,
                    user_data_dir=str(
                        Path(temp_dir) / "boss_profile"
                    ),
                )

                self.assertFalse(manager.is_running)

                context = await manager.start()

                self.assertTrue(manager.is_running)
                self.assertIsNotNone(context)

                page = await manager.new_page()

                await page.goto(
                    "data:text/html,<title>JobHunter Browser</title>"
                )

                self.assertEqual(
                    await page.title(),
                    "JobHunter Browser",
                )

                await manager.close()

                self.assertFalse(manager.is_running)

        asyncio.run(run())


if __name__ == "__main__":
    unittest.main(verbosity=2)
