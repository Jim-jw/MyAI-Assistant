
import unittest
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.agent.jobhunter.router import router


app = FastAPI()
app.include_router(router)
client = TestClient(app)


class TestCollectionAPI(unittest.TestCase):

    @patch(
        "app.agent.jobhunter.router.CollectionService.run_task"
    )
    def test_collect_success(self, mock_run):
        from app.agent.jobhunter.collectors.schemas import (
            CollectionTaskResult,
            CollectionTaskStatus,
        )

        async def mock_result(task_input):
            return CollectionTaskResult(
                task_id="test-task-001",
                platform="mock",
                keyword="Python",
                city="上海",
                status=CollectionTaskStatus.COMPLETED,
                total_collected=5,
                saved_count=4,
                duplicate_count=1,
                failed_count=0,
            )

        mock_run.side_effect = mock_result

        response = client.post(
            "/api/jobhunter/collect",
            json={
                "platform": "mock",
                "keyword": "Python",
                "city": "上海",
                "max_pages": 2,
            },
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()["data"]
        self.assertEqual(data["status"], "completed")
        self.assertEqual(data["total_collected"], 5)
        self.assertEqual(data["saved_count"], 4)

    @patch(
        "app.agent.jobhunter.router.CollectionService.run_task"
    )
    def test_collect_failed(self, mock_run):
        from app.agent.jobhunter.collectors.schemas import (
            CollectionTaskResult,
            CollectionTaskStatus,
        )

        async def mock_result(task_input):
            return CollectionTaskResult(
                task_id="test-task-002",
                platform="unknown",
                keyword="Python",
                status=CollectionTaskStatus.FAILED,
                errors=["未找到采集器: unknown"],
            )

        mock_run.side_effect = mock_result

        response = client.post(
            "/api/jobhunter/collect",
            json={
                "platform": "unknown",
                "keyword": "Python",
            },
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()["data"]
        self.assertEqual(data["status"], "failed")
        self.assertTrue(data["errors"])

    def test_collect_invalid_input(self):
        response = client.post(
            "/api/jobhunter/collect",
            json={
                "platform": "mock",
                "keyword": "",
                "max_pages": 0,
            },
        )

        self.assertEqual(response.status_code, 422)

    @patch(
        "app.agent.jobhunter.router.CollectorRegistry.list_platforms"
    )
    def test_list_platforms(self, mock_list):
        mock_list.return_value = ["mock", "boss"]

        response = client.get(
            "/api/jobhunter/collect/platforms"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()["data"],
            ["mock", "boss"],
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
