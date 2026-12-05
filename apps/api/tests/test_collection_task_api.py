
import unittest
import uuid

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.agent.jobhunter.router import router
from app.agent.jobhunter.database import init_db, get_db
from app.agent.jobhunter.collectors.schemas import CollectionTaskInput
from app.agent.jobhunter.services.collection_task_service import create_task


class TestCollectionTaskAPI(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        app = FastAPI()
        app.include_router(router)
        cls.client = TestClient(app)

    def setUp(self):
        init_db()

        with get_db() as conn:
            conn.execute("DELETE FROM collection_tasks")

    def test_list_tasks_empty(self):
        response = self.client.get(
            "/api/jobhunter/collect/tasks"
        )

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertTrue(data["success"])
        self.assertEqual(data["total"], 0)
        self.assertEqual(data["data"], [])

    def test_list_tasks(self):
        for keyword in ["Python", "Java", "Go"]:
            create_task(
                CollectionTaskInput(
                    platform="boss",
                    keyword=keyword,
                    city="上海",
                    max_pages=1
                )
            )

        response = self.client.get(
            "/api/jobhunter/collect/tasks?page=1&page_size=2"
        )

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertEqual(data["total"], 3)
        self.assertEqual(len(data["data"]), 2)

    def test_filter_tasks_by_platform(self):
        create_task(
            CollectionTaskInput(
                platform="boss",
                keyword="Python",
                city="上海",
                max_pages=1
            )
        )

        create_task(
            CollectionTaskInput(
                platform="liepin",
                keyword="Java",
                city="北京",
                max_pages=1
            )
        )

        response = self.client.get(
            "/api/jobhunter/collect/tasks?platform=boss"
        )

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertEqual(data["total"], 1)
        self.assertEqual(data["data"][0]["platform"], "boss")

    def test_get_task_detail(self):
        task_id = create_task(
            CollectionTaskInput(
                platform="boss",
                keyword="Python",
                city="上海",
                max_pages=1
            )
        )

        response = self.client.get(
            "/api/jobhunter/collect/tasks/{}".format(task_id)
        )

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertTrue(data["success"])
        self.assertEqual(data["data"]["task_id"], task_id)
        self.assertEqual(data["data"]["keyword"], "Python")

    def test_get_task_not_found(self):
        task_id = str(uuid.uuid4())

        response = self.client.get(
            "/api/jobhunter/collect/tasks/{}".format(task_id)
        )

        self.assertEqual(response.status_code, 404)


if __name__ == "__main__":
    unittest.main()
