
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.agent.jobhunter import database


class TestBatchMatchingAPI(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.temp_dir = tempfile.TemporaryDirectory()
        database.DB_PATH = Path(cls.temp_dir.name) / "test_batch_matching.db"

        database.init_db()

        from app.main import app
        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls):
        cls.client.close()
        cls.temp_dir.cleanup()

    def setUp(self):
        with sqlite3.connect(str(database.DB_PATH)) as conn:
            conn.execute("DELETE FROM jobs")
            conn.execute("DELETE FROM candidate_profiles")
            conn.commit()

        # 创建统一的测试求职档案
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

    def create_job(self, **kwargs):
        response = self.client.post(
            "/api/jobhunter/jobs",
            json=self.make_job(**kwargs),
        )
        self.assertEqual(response.status_code, 200)
        return response.json()["data"]["job_id"]

    def test_batch_match_sorted_by_score(self):
        # 高匹配岗位
        self.create_job(
            company="高匹配科技",
            title="Python后端工程师",
        )

        # 低匹配岗位
        self.create_job(
            company="低匹配科技",
            title="Java高级工程师",
            required_skills=["Java", "C++"],
            experience="5-10年",
            education="博士",
            city="北京",
            salary="50-80K",
        )

        response = self.client.post(
            "/api/jobhunter/match/batch"
        )

        self.assertEqual(response.status_code, 200)

        data = response.json()
        self.assertTrue(data["success"])

        jobs = data["data"]
        self.assertEqual(len(jobs), 2)

        scores = [job["match_score"] for job in jobs]
        self.assertEqual(scores, sorted(scores, reverse=True))

        self.assertEqual(jobs[0]["company"], "高匹配科技")
        self.assertEqual(jobs[1]["company"], "低匹配科技")

    def test_batch_match_pagination(self):
        self.create_job(company="测试公司A")
        self.create_job(company="测试公司B")
        self.create_job(company="测试公司C")

        response = self.client.post(
            "/api/jobhunter/match/batch",
            params={
                "page": 1,
                "page_size": 2,
            },
        )

        self.assertEqual(response.status_code, 200)

        data = response.json()
        pagination = data["pagination"]

        self.assertEqual(pagination["total"], 3)
        self.assertEqual(pagination["page"], 1)
        self.assertEqual(pagination["page_size"], 2)
        self.assertEqual(pagination["total_pages"], 2)
        self.assertEqual(len(data["data"]), 2)

        second_page = self.client.post(
            "/api/jobhunter/match/batch",
            params={
                "page": 2,
                "page_size": 2,
            },
        )

        self.assertEqual(second_page.status_code, 200)
        self.assertEqual(len(second_page.json()["data"]), 1)

    def test_batch_match_filters(self):
        self.create_job(
            company="上海目标科技",
            city="上海",
            source="manual",
        )

        self.create_job(
            company="北京目标科技",
            city="北京",
            source="boss",
        )

        self.create_job(
            company="上海其他科技",
            city="上海",
            source="boss",
        )

        response = self.client.post(
            "/api/jobhunter/match/batch",
            params={
                "city": "上海",
                "source": "manual",
                "keyword": "目标",
            },
        )

        self.assertEqual(response.status_code, 200)

        data = response.json()
        self.assertEqual(data["pagination"]["total"], 1)
        self.assertEqual(data["data"][0]["company"], "上海目标科技")

    def test_batch_match_recommendation_filter(self):
        self.create_job(
            company="强烈推荐公司",
        )

        self.create_job(
            company="暂不推荐公司",
            title="Java高级工程师",
            required_skills=["Java", "C++"],
            experience="5-10年",
            education="博士",
            city="北京",
            salary="50-80K",
        )

        response = self.client.post(
            "/api/jobhunter/match/batch",
            params={
                "recommendation": "强烈推荐",
            },
        )

        self.assertEqual(response.status_code, 200)

        data = response.json()

        for job in data["data"]:
            self.assertEqual(job["recommendation"], "强烈推荐")

        self.assertGreater(data["pagination"]["total"], 0)

    def test_batch_match_statistics(self):
        self.create_job(company="统计测试A")
        self.create_job(
            company="统计测试B",
            required_skills=["Java"],
        )

        response = self.client.post(
            "/api/jobhunter/match/batch"
        )

        self.assertEqual(response.status_code, 200)

        statistics = response.json()["statistics"]

        self.assertEqual(statistics["total_matched"], 2)
        self.assertGreaterEqual(
            statistics["average_match_score"], 0
        )
        self.assertLessEqual(
            statistics["average_match_score"], 100
        )

        recommendation_counts = statistics["recommendation_counts"]

        self.assertEqual(
            sum(recommendation_counts.values()), 2
        )

    def test_batch_match_without_profile(self):
        with sqlite3.connect(str(database.DB_PATH)) as conn:
            conn.execute("DELETE FROM candidate_profiles")
            conn.commit()

        response = self.client.post(
            "/api/jobhunter/match/batch"
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.json()["detail"],
            "请先创建求职档案",
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
