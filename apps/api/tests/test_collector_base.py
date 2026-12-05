
import unittest

from typing import Any, Dict, List

from app.agent.jobhunter.collectors.base import BaseCollector
from app.agent.jobhunter.collectors.registry import CollectorRegistry


class MockCollector(BaseCollector):

    platform = "mock"

    def __init__(self):
        super().__init__()
        self.initialized = False
        self.closed = False

    async def initialize(self):
        self.initialized = True

    async def search(
        self,
        keyword: str,
        city: str = "",
        page: int = 1,
        **kwargs
    ) -> List[Dict[str, Any]]:

        if page > 2:
            return []

        return [{
            "company": "测试公司",
            "title": "Python开发工程师",
            "page": page,
        }]

    async def close(self):
        self.closed = True


class TestCollectorBase(unittest.IsolatedAsyncioTestCase):

    async def test_collect_multiple_pages(self):
        collector = MockCollector()

        results = await collector.collect(
            keyword="Python",
            city="上海",
            max_pages=3,
        )

        self.assertEqual(len(results), 2)
        self.assertTrue(collector.initialized)
        self.assertTrue(collector.closed)

    async def test_reject_empty_keyword(self):
        collector = MockCollector()

        with self.assertRaises(ValueError):
            await collector.collect(keyword="")

    async def test_reject_invalid_max_pages(self):
        collector = MockCollector()

        with self.assertRaises(ValueError):
            await collector.collect(
                keyword="Python",
                max_pages=0,
            )

    async def test_close_when_search_fails(self):

        class ErrorCollector(MockCollector):

            async def search(self, *args, **kwargs):
                raise RuntimeError("模拟采集失败")

        collector = ErrorCollector()

        with self.assertRaises(RuntimeError):
            await collector.collect(
                keyword="Python"
            )

        self.assertTrue(collector.closed)


class TestCollectorRegistry(unittest.TestCase):

    def setUp(self):
        CollectorRegistry._collectors = {}

    def test_register_collector(self):

        CollectorRegistry.register(MockCollector)

        self.assertIn(
            "mock",
            CollectorRegistry.list_platforms(),
        )

    def test_create_collector(self):

        CollectorRegistry.register(MockCollector)

        collector = CollectorRegistry.create("mock")

        self.assertIsInstance(
            collector,
            MockCollector,
        )

    def test_reject_duplicate_registration(self):

        CollectorRegistry.register(MockCollector)

        with self.assertRaises(ValueError):
            CollectorRegistry.register(MockCollector)

    def test_reject_unknown_platform(self):

        with self.assertRaises(ValueError):
            CollectorRegistry.get("unknown")


if __name__ == "__main__":
    unittest.main(verbosity=2)
