
import unittest
import tempfile

from pathlib import Path

from fastapi.testclient import TestClient

from app.agent.jobhunter import database


class TestJobImportAPI(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.temp_dir = tempfile.TemporaryDirectory()

        database.DB_PATH = (
            Path(cls.temp_dir.name) / "test_jobhunter.db"
        )

        database.init_db()

        from app.main import app

        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls):
        cls.temp_dir.cleanup()

    def setUp(self):
        with database.get_db() as conn:
            conn.execute("DELETE FROM jobs")

    def test_import_url_job(self):
        response = self.client.post(
            "/api/jobhunter/jobs/import/url",
            json={
                "company": "测试科技",
                "title": "Python开发工程师",
                "url": "https://example.com/job/123",
                "city": "上海",
            },
        )

        self.assertEqual(response.status_code, 200)

        result = response.json()

        self.assertTrue(result["success"])

    def test_reject_invalid_url(self):
        response = self.client.post(
            "/api/jobhunter/jobs/import/url",
            json={
                "company": "测试科技",
                "title": "Python开发工程师",
                "url": "javascript:alert(1)",
            },
        )

        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main(verbosity=2)
