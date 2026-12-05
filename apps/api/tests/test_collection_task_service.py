
import unittest
import uuid

from types import SimpleNamespace

from app.agent.jobhunter.database import init_db, get_db
from app.agent.jobhunter.collectors.schemas import CollectionTaskInput
from app.agent.jobhunter.services.collection_task_service import (
    create_task,
    start_task,
    complete_task,
    fail_task,
    get_task,
    list_tasks,
    fail_interrupted_tasks,
)


class TestCollectionTaskService(unittest.TestCase):

    def setUp(self):
        init_db()
        
        # 每个测试执行前清理历史任务，避免测试数据互相影响
        with get_db() as conn:
            conn.execute("DELETE FROM collection_tasks")

    def test_create_task(self):
        task_input = CollectionTaskInput(
            platform="boss",
            keyword="Python",
            city="上海",
            max_pages=2
        )

        task_id = create_task(task_input)

        self.assertTrue(task_id)

        task = get_task(task_id)

        self.assertEqual(task["platform"], "boss")
        self.assertEqual(task["keyword"], "Python")
        self.assertEqual(task["city"], "上海")
        self.assertEqual(task["max_pages"], 2)
        self.assertEqual(task["status"], "pending")

    def test_start_task(self):
        task_input = CollectionTaskInput(
            platform="boss",
            keyword="Java",
            city="北京",
            max_pages=1
        )

        task_id = create_task(task_input)
        start_task(task_id)

        task = get_task(task_id)

        self.assertEqual(task["status"], "running")
        self.assertIsNotNone(task["started_at"])

    def test_complete_task(self):
        task_input = CollectionTaskInput(
            platform="boss",
            keyword="Go",
            city="深圳",
            max_pages=1
        )

        task_id = create_task(task_input)
        start_task(task_id)

        result = SimpleNamespace(
            status="completed",
            total_collected=10,
            saved_count=7,
            duplicate_count=2,
            failed_count=1,
            errors=["部分岗位保存失败"]
        )

        complete_task(task_id, result)

        task = get_task(task_id)

        self.assertEqual(task["status"], "completed")
        self.assertEqual(task["total_collected"], 10)
        self.assertEqual(task["saved_count"], 7)
        self.assertEqual(task["duplicate_count"], 2)
        self.assertEqual(task["failed_count"], 1)
        self.assertEqual(task["errors"], ["部分岗位保存失败"])
        self.assertIsNotNone(task["finished_at"])

    def test_fail_task(self):
        task_input = CollectionTaskInput(
            platform="boss",
            keyword="测试",
            city="杭州",
            max_pages=1
        )

        task_id = create_task(task_input)
        fail_task(task_id, "采集器初始化失败")

        task = get_task(task_id)

        self.assertEqual(task["status"], "failed")
        self.assertEqual(task["errors"], ["采集器初始化失败"])
        self.assertIsNotNone(task["finished_at"])

    def test_get_task_not_found(self):
        task = get_task(str(uuid.uuid4()))

        self.assertIsNone(task)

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

        result = list_tasks(page=1, page_size=2)

        self.assertEqual(result["total"], 3)
        self.assertEqual(result["page"], 1)
        self.assertEqual(result["page_size"], 2)
        self.assertEqual(len(result["data"]), 2)

    def test_list_tasks_filter(self):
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

        result = list_tasks(platform="boss")

        self.assertEqual(result["total"], 1)
        self.assertEqual(result["data"][0]["platform"], "boss")

    def test_fail_interrupted_tasks(self):
        pending_id = create_task(
            CollectionTaskInput(
                platform="boss",
                keyword="Python",
            )
        )

        running_id = create_task(
            CollectionTaskInput(
                platform="boss",
                keyword="Java",
            )
        )
        start_task(running_id)

        completed_id = create_task(
            CollectionTaskInput(
                platform="boss",
                keyword="Go",
            )
        )
        start_task(completed_id)

        result = SimpleNamespace(
            status="completed",
            total_collected=1,
            saved_count=1,
            duplicate_count=0,
            failed_count=0,
            errors=[],
        )
        complete_task(completed_id, result)

        affected = fail_interrupted_tasks()

        self.assertEqual(affected, 2)

        pending_task = get_task(pending_id)
        running_task = get_task(running_id)
        completed_task = get_task(completed_id)

        self.assertEqual(pending_task["status"], "failed")
        self.assertEqual(running_task["status"], "failed")
        self.assertEqual(completed_task["status"], "completed")

        self.assertIn(
            "服务重启",
            pending_task["errors"][0],
        )
        self.assertIsNotNone(pending_task["finished_at"])
        self.assertIsNotNone(running_task["finished_at"])

    def test_fail_interrupted_tasks_idempotent(self):
        task_id = create_task(
            CollectionTaskInput(
                platform="boss",
                keyword="Python",
            )
        )

        first_count = fail_interrupted_tasks()
        second_count = fail_interrupted_tasks()

        self.assertEqual(first_count, 1)
        self.assertEqual(second_count, 0)

        task = get_task(task_id)
        self.assertEqual(task["status"], "failed")

if __name__ == "__main__":
    unittest.main()
