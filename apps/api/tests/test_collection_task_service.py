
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
    update_task_progress,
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

    
    def test_update_task_progress(self):
        task_id = create_task(
            CollectionTaskInput(
                platform="boss",
                keyword="Python",
                max_pages=5,
            )
        )

        start_task(task_id)

        update_task_progress(
            task_id=task_id,
            current_page=3,
            total_pages=5,
            progress=60,
            progress_message="已完成第 3 页采集",
        )

        task = get_task(task_id)

        self.assertEqual(task["status"], "running")
        self.assertEqual(task["current_page"], 3)
        self.assertEqual(task["total_pages"], 5)
        self.assertEqual(task["progress"], 60)
        self.assertEqual(
            task["progress_message"],
            "已完成第 3 页采集",
        )

    def test_update_task_progress_multiple_times(self):
        task_id = create_task(
            CollectionTaskInput(
                platform="boss",
                keyword="Java",
                max_pages=5,
            )
        )

        start_task(task_id)

        for page in range(1, 4):
            update_task_progress(
                task_id=task_id,
                current_page=page,
                total_pages=5,
                progress=page * 20,
                progress_message="正在采集第 {} 页".format(page),
            )

        task = get_task(task_id)

        self.assertEqual(task["current_page"], 3)
        self.assertEqual(task["progress"], 60)
        self.assertEqual(
            task["progress_message"],
            "正在采集第 3 页",
        )

    def test_update_task_progress_non_running(self):
        task_id = create_task(
            CollectionTaskInput(
                platform="boss",
                keyword="Go",
                max_pages=5,
            )
        )

        # pending 状态不允许更新进度
        update_task_progress(
            task_id=task_id,
            current_page=2,
            total_pages=5,
            progress=40,
            progress_message="不应该更新",
        )

        task = get_task(task_id)

        self.assertEqual(task["status"], "pending")
        self.assertEqual(task["current_page"], 0)
        self.assertEqual(task["progress"], 0)


    def test_complete_task_sets_progress_100(self):
        task_id = create_task(
            CollectionTaskInput(
                platform="boss",
                keyword="Python",
                max_pages=5,
            )
        )

        start_task(task_id)

        update_task_progress(
            task_id, 5, 5, 85, "正在保存岗位"
        )

        result = SimpleNamespace(
            status="completed",
            total_collected=10,
            saved_count=10,
            duplicate_count=0,
            failed_count=0,
            errors=[],
        )

        complete_task(task_id, result)

        task = get_task(task_id)

        self.assertEqual(task["progress"], 100)
        self.assertEqual(
            task["progress_message"],
            "采集任务执行完成",
        )

    def test_fail_task_preserves_progress(self):
        task_id = create_task(
            CollectionTaskInput(
                platform="boss",
                keyword="Python",
                max_pages=5,
            )
        )

        start_task(task_id)

        update_task_progress(
            task_id, 3, 5, 48, "已完成第 3 页采集"
        )

        fail_task(task_id, "网络连接失败")

        task = get_task(task_id)

        self.assertEqual(task["status"], "failed")
        self.assertEqual(task["progress"], 48)
        self.assertEqual(task["current_page"], 3)
        self.assertIn("网络连接失败", task["progress_message"])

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
