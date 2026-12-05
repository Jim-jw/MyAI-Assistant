
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.agent.jobhunter import database


class TestJobAPI(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        # 使用独立临时数据库，不影响正式数据库
        cls.temp_dir = tempfile.TemporaryDirectory()
        database.DB_PATH = Path(cls.temp_dir.name) / "test_jobhunter.db"

        database.init_db()

        # 必须在替换 DB_PATH 之后导入 app
        from app.main import app
        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls):
        cls.client.close()
        cls.temp_dir.cleanup()

    def setUp(self):
        # 每项测试前清空临时数据库
        with sqlite3.connect(str(database.DB_PATH)) as conn:
            conn.execute("DELETE FROM jobs")
            conn.execute("DELETE FROM candidate_profiles")
            conn.commit()

    def make_job(self, **kwargs):
        job = {
            "company": "测试科技有限公司",
            "title": "Python开发工程师",
            "description": "负责Python后端开发",
            "required_skills": ["Python", "FastAPI", "SQL"],
            "salary": "15-25K",
            "source": "manual",
            "url": "",
            "platform_job_id": "",
            "city": "上海",
            "experience": "1-3年",
            "education": "本科",
            "company_size": "100-499人",
            "industry": "互联网",
        }
        job.update(kwargs)
        return job

    def test_create_job(self):
        response = self.client.post(
            "/api/jobhunter/jobs",
            json=self.make_job(),
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()["data"]

        self.assertTrue(data["saved"])
        self.assertFalse(data["duplicate"])
        self.assertGreater(data["job_id"], 0)

    def test_batch_create_jobs(self):
        payload = {
            "jobs": [
                self.make_job(company="A科技", title="Python工程师"),
                self.make_job(company="B科技", title="Java工程师"),
            ]
        }

        response = self.client.post(
            "/api/jobhunter/jobs/batch",
            json=payload,
        )

        self.assertEqual(response.status_code, 200)

        data = response.json()
        self.assertEqual(data["total"], 2)
        self.assertEqual(data["saved_count"], 2)
        self.assertEqual(data["failed_count"], 0)

    def test_list_jobs(self):
        self.client.post(
            "/api/jobhunter/jobs",
            json=self.make_job(company="上海科技"),
        )
        self.client.post(
            "/api/jobhunter/jobs",
            json=self.make_job(
                company="北京科技",
                title="Java工程师",
                city="北京",
            ),
        )

        response = self.client.get(
            "/api/jobhunter/jobs",
            params={
                "page": 1,
                "page_size": 10,
                "city": "上海",
            },
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()

        self.assertEqual(data["total"], 1)
        self.assertEqual(data["data"][0]["city"], "上海")

    def test_job_statistics(self):
        self.client.post(
            "/api/jobhunter/jobs",
            json=self.make_job(company="统计测试A"),
        )
        self.client.post(
            "/api/jobhunter/jobs",
            json=self.make_job(
                company="统计测试B",
                title="Java工程师",
                city="北京",
                source="boss",
            ),
        )

        response = self.client.get(
            "/api/jobhunter/jobs/statistics"
        )

        self.assertEqual(response.status_code, 200)

        data = response.json()["data"]
        self.assertEqual(data["total"], 2)
        self.assertGreaterEqual(len(data["by_city"]), 2)

    def test_get_job_detail(self):
        create_response = self.client.post(
            "/api/jobhunter/jobs",
            json=self.make_job(),
        )
        job_id = create_response.json()["data"]["job_id"]

        response = self.client.get(
            f"/api/jobhunter/jobs/{job_id}"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()["data"]["company"],
            "测试科技有限公司",
        )

        missing = self.client.get(
            "/api/jobhunter/jobs/999999"
        )
        self.assertEqual(missing.status_code, 404)

    def test_delete_job(self):
        create_response = self.client.post(
            "/api/jobhunter/jobs",
            json=self.make_job(),
        )
        job_id = create_response.json()["data"]["job_id"]

        response = self.client.delete(
            f"/api/jobhunter/jobs/{job_id}"
        )

        self.assertEqual(response.status_code, 200)

        missing = self.client.delete(
            f"/api/jobhunter/jobs/{job_id}"
        )
        self.assertEqual(missing.status_code, 404)

    def test_match_saved_job(self):
        create_response = self.client.post(
            "/api/jobhunter/jobs",
            json=self.make_job(),
        )
        job_id = create_response.json()["data"]["job_id"]

        # 尚未创建求职档案，应返回 400
        response = self.client.post(
            f"/api/jobhunter/jobs/{job_id}/match"
        )
        self.assertEqual(response.status_code, 400)

        # 创建测试求职档案
        with sqlite3.connect(str(database.DB_PATH)) as conn:
            conn.execute(
                """
                INSERT INTO candidate_profiles (
                    name, skills, experience_years,
                    education, city, salary_min, salary_max
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    "测试候选人",
                    json.dumps(["Python", "FastAPI", "SQL"]),
                    2,
                    "本科",
                    "上海",
                    15000,
                    25000,
                ),
            )
            conn.commit()

        response = self.client.post(
            f"/api/jobhunter/jobs/{job_id}/match"
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["success"])
        self.assertIsNotNone(response.json()["data"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
