
import unittest

from pydantic import ValidationError

from app.agent.jobhunter.collectors.schemas import (
    CollectionTaskInput,
    CollectionTaskStatus,
    CollectionTaskResult,
)


class TestCollectionTaskInput(unittest.TestCase):

    def test_valid_task(self):
        task = CollectionTaskInput(
            platform="mock",
            keyword="Python开发工程师",
            city="上海",
            max_pages=3,
        )

        self.assertEqual(task.platform, "mock")
        self.assertEqual(task.keyword, "Python开发工程师")
        self.assertEqual(task.max_pages, 3)

    def test_default_values(self):
        task = CollectionTaskInput(
            platform="mock",
            keyword="Python",
        )

        self.assertEqual(task.city, "")
        self.assertEqual(task.max_pages, 1)

    def test_reject_empty_keyword(self):
        with self.assertRaises(ValidationError):
            CollectionTaskInput(
                platform="mock",
                keyword="",
            )

    def test_reject_invalid_max_pages(self):
        with self.assertRaises(ValidationError):
            CollectionTaskInput(
                platform="mock",
                keyword="Python",
                max_pages=0,
            )

    def test_reject_too_many_pages(self):
        with self.assertRaises(ValidationError):
            CollectionTaskInput(
                platform="mock",
                keyword="Python",
                max_pages=21,
            )


class TestCollectionTaskResult(unittest.TestCase):

    def test_task_result(self):
        result = CollectionTaskResult(
            task_id="test-task-001",
            platform="mock",
            keyword="Python",
            status=CollectionTaskStatus.COMPLETED,
            total_collected=10,
            saved_count=7,
            duplicate_count=2,
            failed_count=1,
        )

        self.assertEqual(result.total_collected, 10)
        self.assertEqual(result.saved_count, 7)
        self.assertEqual(result.status, "completed")

    def test_default_errors(self):
        result = CollectionTaskResult(
            task_id="test-task-002",
            platform="mock",
            keyword="Python",
            status=CollectionTaskStatus.PENDING,
        )

        self.assertEqual(result.errors, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
