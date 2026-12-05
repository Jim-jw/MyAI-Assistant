
import json
import unittest
import tempfile

from pathlib import Path

from fastapi.testclient import TestClient

from app.agent.jobhunter import database


class TestJobFileImportAPI(unittest.TestCase):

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

    def test_import_json_file(self):
        jobs = [
            {
                "company": "测试科技",
                "title": "Python开发工程师",
                "required_skills": [
                    "Python",
                    "FastAPI",
                ],
                "city": "上海",
            }
        ]

        content = json.dumps(
            jobs,
            ensure_ascii=False,
        ).encode("utf-8")

        response = self.client.post(
            "/api/jobhunter/jobs/import/file",
            files={
                "file": (
                    "jobs.json",
                    content,
                    "application/json",
                )
            },
        )

        self.assertEqual(response.status_code, 200)

        result = response.json()

        self.assertTrue(result["success"])
        self.assertEqual(
            result["data"]["saved_count"],
            1,
        )

    def test_import_csv_file(self):
        content = (
            "company,title,required_skills,city\n"
            "测试科技,Python开发工程师,Python;FastAPI,上海\n"
        ).encode("utf-8")

        response = self.client.post(
            "/api/jobhunter/jobs/import/file",
            files={
                "file": (
                    "jobs.csv",
                    content,
                    "text/csv",
                )
            },
        )

        self.assertEqual(response.status_code, 200)

        result = response.json()

        self.assertTrue(result["success"])
        self.assertEqual(
            result["data"]["saved_count"],
            1,
        )

    def test_import_duplicate_and_invalid_jobs(self):
        jobs = [
            {
                "company": "测试科技",
                "title": "Python开发工程师",
                "city": "上海",
            },
            {
                "company": "测试科技",
                "title": "Python开发工程师",
                "city": "上海",
            },
            {
                "company": "无效测试公司",
                "title": "",
                "city": "北京",
            },
        ]

        content = json.dumps(
            jobs,
            ensure_ascii=False,
        ).encode("utf-8")

        response = self.client.post(
            "/api/jobhunter/jobs/import/file",
            files={
                "file": (
                    "integration.json",
                    content,
                    "application/json",
                )
            },
        )

        self.assertEqual(response.status_code, 200)

        result = response.json()["data"]

        self.assertEqual(result["total"], 3)
        self.assertEqual(result["saved_count"], 1)
        self.assertEqual(result["duplicate_count"], 1)
        self.assertEqual(result["failed_count"], 1)

        with database.get_db() as conn:
            count = conn.execute(
                "SELECT COUNT(*) FROM jobs"
            ).fetchone()[0]

        self.assertEqual(count, 1)

    def test_reject_invalid_file_extension(self):
        response = self.client.post(
            "/api/jobhunter/jobs/import/file",
            files={
                "file": (
                    "jobs.xlsx",
                    b"test",
                    "application/octet-stream",
                )
            },
        )

        self.assertEqual(response.status_code, 422)

    def test_reject_invalid_json_file(self):
        response = self.client.post(
            "/api/jobhunter/jobs/import/file",
            files={
                "file": (
                    "jobs.json",
                    b"invalid json",
                    "application/json",
                )
            },
        )

        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main(verbosity=2)
