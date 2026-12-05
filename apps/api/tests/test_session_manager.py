
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.agent.jobhunter.browser.session_manager import (
    get_profile_dir,
    ensure_profile_dir,
    get_session_status,
)


class TestSessionManager(unittest.TestCase):

    def test_profile_status_not_exists(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            profile = Path(temp_dir) / "not_exists"

            with patch(
                "app.agent.jobhunter.browser.session_manager.get_profile_dir",
                return_value=profile,
            ):
                status = get_session_status("boss")

            self.assertFalse(status["exists"])
            self.assertFalse(status["is_directory"])

    def test_profile_status_exists(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            profile = Path(temp_dir) / "boss"
            profile.mkdir()

            with patch(
                "app.agent.jobhunter.browser.session_manager.get_profile_dir",
                return_value=profile,
            ):
                status = get_session_status("boss")

            self.assertTrue(status["exists"])
            self.assertTrue(status["is_directory"])

    def test_invalid_platform(self):
        invalid_names = [
            "../boss",
            "boss/test",
            "boss test",
            "",
        ]

        for name in invalid_names:
            with self.subTest(platform=name):
                with self.assertRaises(ValueError):
                    get_profile_dir(name)

    def test_ensure_profile_dir(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            profile = Path(temp_dir) / "boss"

            with patch.dict(
                "os.environ",
                {"JOBHUNTER_BROWSER_PROFILE_DIR": str(profile)},
            ):
                result = ensure_profile_dir()

            self.assertTrue(result.exists())
            self.assertTrue(result.is_dir())


if __name__ == "__main__":
    unittest.main(verbosity=2)
