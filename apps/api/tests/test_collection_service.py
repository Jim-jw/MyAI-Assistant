
import unittest
from unittest.mock import patch

from app.agent.jobhunter.database import init_db, get_db
from app.agent.jobhunter.collectors.base import BaseCollector
from app.agent.jobhunter.collectors.registry import CollectorRegistry
from app.agent.jobhunter.collectors.schemas import (
    CollectionTaskInput,
    CollectionTaskStatus,
)
from app.agent.jobhunter.collectors.collection_service import (
    CollectionService,
)
from app.agent.jobhunter.services.collection_task_service import (
    create_task,
    get_task,
)


class MockCollector(BaseCollector):
    platform = "mock_test"

    async def initialize(self):
        pass

    async def search(self, keyword, city="", page=1, **kwargs):
        return [
            {
                "title": "Python开发工程师",
                "company": "测试公司",
                "city": city,
            }
        ]

    async def close(self):
        pass


class ErrorCollector(BaseCollector):
    platform = "mock_error"

    async def initialize(self):
        pass

    async def search(self, keyword, city="", page=1, **kwargs):
        raise RuntimeError("模拟采集异常")

    async def close(self):
        pass


class TestCollectionService(unittest.IsolatedAsyncioTestCase):

    def setUp(self):
        init_db()

        with get_db() as conn:
            conn.execute("DELETE FROM collection_tasks")

        CollectorRegistry._collectors["mock_test"] = MockCollector
        CollectorRegistry._collectors["mock_error"] = ErrorCollector

    def tearDown(self):
        CollectorRegistry._collectors.pop("mock_test", None)
        CollectorRegistry._collectors.pop("mock_error", None)

    def make_task(self, platform="mock_test", max_pages=1):
        return CollectionTaskInput(
            platform=platform,
            keyword="Python",
            city="上海",
            max_pages=max_pages,
        )
        return CollectionTaskInput(
            platform=platform,
            keyword="Python",
            city="上海",
            max_pages=1,
        )

    def create_test_task(self, platform="mock_test", max_pages=1):
        task_input = self.make_task(platform, max_pages)
        task_id = create_task(task_input)
        return task_id, task_input

    @patch(
        "app.agent.jobhunter.collectors.collection_service.save_jobs"
    )
    async def test_successful_collection(self, mock_save):
        mock_save.return_value = {
            "saved_count": 1,
            "duplicate_count": 0,
            "failed_count": 0,
            "data": [],
        }

        task_id, task_input = self.create_test_task()

        result = await CollectionService.execute_task(
            task_id,
            task_input,
        )

        self.assertEqual(result.task_id, task_id)
        self.assertEqual(result.status, CollectionTaskStatus.COMPLETED)
        self.assertEqual(result.total_collected, 1)
        self.assertEqual(result.saved_count, 1)
        mock_save.assert_called_once()

        task = get_task(task_id)
        self.assertEqual(task["status"], "completed")
        self.assertEqual(task["saved_count"], 1)
        self.assertEqual(task["current_page"], 1)
        self.assertEqual(task["total_pages"], 1)
        self.assertEqual(task["progress"], 100)
        self.assertEqual(
            task["progress_message"],
            "采集任务执行完成",
        )


    @patch(
        "app.agent.jobhunter.collectors.collection_service.save_jobs"
    )
    async def test_multi_page_progress(self, mock_save):
        task_id, task_input = self.create_test_task(
            max_pages=3
        )

        progress_during_save = {}

        def save_with_progress(jobs):
            task = get_task(task_id)

            progress_during_save["progress"] = task["progress"]
            progress_during_save["message"] = task["progress_message"]

            return {
                "saved_count": len(jobs),
                "duplicate_count": 0,
                "failed_count": 0,
                "data": [],
            }

        mock_save.side_effect = save_with_progress

        result = await CollectionService.execute_task(
            task_id,
            task_input,
        )

        self.assertEqual(
            result.status,
            CollectionTaskStatus.COMPLETED,
        )

        # 验证进入保存阶段时进度为 85%
        self.assertEqual(
            progress_during_save["progress"],
            85,
        )
        self.assertEqual(
            progress_during_save["message"],
            "采集完成，正在保存岗位数据",
        )

        # 验证任务最终进度
        task = get_task(task_id)

        self.assertEqual(task["current_page"], 3)
        self.assertEqual(task["total_pages"], 3)
        self.assertEqual(task["progress"], 100)
        self.assertEqual(
            task["progress_message"],
            "采集任务执行完成",
        )


    @patch(
        "app.agent.jobhunter.collectors.collection_service.save_jobs"
    )
    async def test_empty_collection(self, mock_save):
        class EmptyCollector(MockCollector):
            async def search(self, keyword, city="", page=1, **kwargs):
                return []

        CollectorRegistry._collectors["mock_test"] = EmptyCollector

        task_id, task_input = self.create_test_task()

        result = await CollectionService.execute_task(
            task_id,
            task_input,
        )

        self.assertEqual(result.status, CollectionTaskStatus.COMPLETED)
        self.assertEqual(result.total_collected, 0)
        mock_save.assert_not_called()

        task = get_task(task_id)
        self.assertEqual(task["status"], "completed")
        self.assertEqual(task["current_page"], 1)
        self.assertEqual(task["progress"], 100)
        self.assertEqual(
            task["progress_message"],
            "采集任务执行完成",
        )

    @patch(
        "app.agent.jobhunter.collectors.collection_service.save_jobs"
    )
    async def test_duplicate_jobs(self, mock_save):
        mock_save.return_value = {
            "saved_count": 0,
            "duplicate_count": 1,
            "failed_count": 0,
            "data": [],
        }

        task_id, task_input = self.create_test_task()

        result = await CollectionService.execute_task(
            task_id,
            task_input,
        )

        self.assertEqual(result.status, CollectionTaskStatus.COMPLETED)
        self.assertEqual(result.duplicate_count, 1)

    @patch(
        "app.agent.jobhunter.collectors.collection_service.save_jobs"
    )
    async def test_partial_failure(self, mock_save):
        mock_save.return_value = {
            "saved_count": 1,
            "duplicate_count": 0,
            "failed_count": 1,
            "data": [
                {
                    "status": "failed",
                    "message": "岗位标题不能为空",
                }
            ],
        }

        task_id, task_input = self.create_test_task()

        result = await CollectionService.execute_task(
            task_id,
            task_input,
        )

        self.assertEqual(result.status, CollectionTaskStatus.PARTIAL)
        self.assertEqual(result.saved_count, 1)
        self.assertEqual(result.failed_count, 1)
        self.assertIn("岗位标题不能为空", result.errors)

        task = get_task(task_id)
        self.assertEqual(task["status"], "partial")

    async def test_collector_exception(self):
        task_id, task_input = self.create_test_task("mock_error")

        result = await CollectionService.execute_task(
            task_id,
            task_input,
        )

        self.assertEqual(result.status, CollectionTaskStatus.FAILED)
        self.assertTrue(result.errors)
        self.assertIn("模拟采集异常", result.errors[0])

        task = get_task(task_id)
        self.assertEqual(task["status"], "failed")

    async def test_unknown_platform(self):
        task_id, task_input = self.create_test_task("unknown_platform")

        result = await CollectionService.execute_task(
            task_id,
            task_input,
        )

        self.assertEqual(result.status, CollectionTaskStatus.FAILED)
        self.assertTrue(result.errors)
        self.assertIn("未找到采集器", result.errors[0])

        task = get_task(task_id)
        self.assertEqual(task["status"], "failed")


if __name__ == "__main__":
    unittest.main(verbosity=2)
