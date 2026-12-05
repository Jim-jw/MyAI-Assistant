
import unittest
from unittest.mock import patch

from app.agent.jobhunter.collectors.base import BaseCollector
from app.agent.jobhunter.collectors.registry import CollectorRegistry
from app.agent.jobhunter.collectors.schemas import (
    CollectionTaskInput,
    CollectionTaskStatus,
)
from app.agent.jobhunter.collectors.collection_service import (
    CollectionService,
)


class MockCollector(BaseCollector):
    platform = "mock_test"

    async def initialize(self):
        pass

    async def search(
        self,
        keyword,
        city="",
        page=1,
        **kwargs
    ):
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

    async def search(
        self,
        keyword,
        city="",
        page=1,
        **kwargs
    ):
        raise RuntimeError("模拟采集异常")

    async def close(self):
        pass


class TestCollectionService(unittest.IsolatedAsyncioTestCase):

    def setUp(self):
        CollectorRegistry._collectors["mock_test"] = MockCollector
        CollectorRegistry._collectors["mock_error"] = ErrorCollector

    def tearDown(self):
        CollectorRegistry._collectors.pop("mock_test", None)
        CollectorRegistry._collectors.pop("mock_error", None)

    def make_task(self, platform="mock_test"):
        return CollectionTaskInput(
            platform=platform,
            keyword="Python",
            city="上海",
            max_pages=1,
        )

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

        result = await CollectionService.run_task(self.make_task())

        self.assertEqual(result.status, CollectionTaskStatus.COMPLETED)
        self.assertEqual(result.total_collected, 1)
        self.assertEqual(result.saved_count, 1)
        mock_save.assert_called_once()

    @patch(
        "app.agent.jobhunter.collectors.collection_service.save_jobs"
    )
    async def test_empty_collection(self, mock_save):
        class EmptyCollector(MockCollector):
            async def search(
                self,
                keyword,
                city="",
                page=1,
                **kwargs
            ):
                return []

        CollectorRegistry._collectors["mock_test"] = EmptyCollector

        result = await CollectionService.run_task(self.make_task())

        self.assertEqual(result.status, CollectionTaskStatus.COMPLETED)
        self.assertEqual(result.total_collected, 0)
        mock_save.assert_not_called()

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

        result = await CollectionService.run_task(self.make_task())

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

        result = await CollectionService.run_task(self.make_task())

        self.assertEqual(result.status, CollectionTaskStatus.PARTIAL)
        self.assertEqual(result.saved_count, 1)
        self.assertEqual(result.failed_count, 1)
        self.assertIn("岗位标题不能为空", result.errors)

    async def test_collector_exception(self):
        result = await CollectionService.run_task(
            self.make_task("mock_error")
        )

        self.assertEqual(result.status, CollectionTaskStatus.FAILED)
        self.assertTrue(result.errors)
        self.assertIn("模拟采集异常", result.errors[0])

    async def test_unknown_platform(self):
        result = await CollectionService.run_task(
            self.make_task("unknown_platform")
        )

        self.assertEqual(result.status, CollectionTaskStatus.FAILED)
        self.assertTrue(result.errors)
        self.assertIn("未找到采集器", result.errors[0])


if __name__ == "__main__":
    unittest.main(verbosity=2)
