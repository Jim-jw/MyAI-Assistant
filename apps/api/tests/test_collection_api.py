
import unittest
from unittest.mock import patch, ANY

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.agent.jobhunter.router import router


app = FastAPI()
app.include_router(router)
client = TestClient(app)


class TestCollectionAPI(unittest.TestCase):

    @patch(
        "app.agent.jobhunter.router.task_manager.submit"
    )
    @patch(
        "app.agent.jobhunter.router.create_task",
        return_value="test-task-001",
    )
    def test_collect_success(self, mock_create, mock_submit):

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

        body = response.json()
        self.assertTrue(body["success"])

        data = body["data"]

        self.assertEqual(data["task_id"], "test-task-001")
        self.assertEqual(data["platform"], "mock")
        self.assertEqual(data["keyword"], "Python")
        self.assertEqual(data["city"], "上海")
        self.assertEqual(data["max_pages"], 2)
        self.assertEqual(data["status"], "pending")

        mock_create.assert_called_once()
        mock_submit.assert_called_once_with(
            ANY,
            "test-task-001",
            ANY,
        )

    @patch(
        "app.agent.jobhunter.router.fail_task"
    )
    @patch(
        "app.agent.jobhunter.router.task_manager.submit",
        side_effect=RuntimeError("TaskManager 未启动"),
    )
    @patch(
        "app.agent.jobhunter.router.create_task",
        return_value="test-task-002",
    )
    def test_collect_submit_failed(
        self,
        mock_create,
        mock_submit,
        mock_fail,
    ):

        response = client.post(
            "/api/jobhunter/collect",
            json={
                "platform": "mock",
                "keyword": "Python",
            },
        )

        self.assertEqual(response.status_code, 503)

        mock_create.assert_called_once()
        mock_submit.assert_called_once()
        mock_fail.assert_called_once_with(
            "test-task-002",
            ANY,
        )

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
