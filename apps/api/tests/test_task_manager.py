
import asyncio
import unittest

from app.agent.jobhunter.task_manager import TaskManager


class TestTaskManager(unittest.IsolatedAsyncioTestCase):

    async def test_max_concurrent_tasks(self):
        manager = TaskManager(max_concurrent=3)

        await manager.start()

        running = 0
        max_running = 0

        async def mock_task():
            nonlocal running, max_running

            running += 1
            max_running = max(max_running, running)

            await asyncio.sleep(0.05)

            running -= 1

        tasks = [
            manager.submit(mock_task)
            for _ in range(10)
        ]

        await asyncio.gather(*tasks)
        await manager.shutdown()

        self.assertLessEqual(max_running, 3)
        self.assertEqual(max_running, 3)

    async def test_task_exception_does_not_crash_manager(self):
        manager = TaskManager(max_concurrent=2)

        await manager.start()

        async def failing_task():
            raise RuntimeError("模拟后台任务异常")

        async def normal_task():
            return "success"

        failed = manager.submit(failing_task)
        normal = manager.submit(normal_task)

        await asyncio.gather(
            failed,
            normal,
            return_exceptions=True,
        )

        self.assertTrue(manager._accepting)

        await manager.shutdown()

    async def test_shutdown_waits_for_tasks(self):
        manager = TaskManager(
            max_concurrent=2,
            shutdown_timeout=2,
        )

        await manager.start()

        completed = False

        async def mock_task():
            nonlocal completed

            await asyncio.sleep(0.1)
            completed = True

        manager.submit(mock_task)

        await manager.shutdown()

        self.assertTrue(completed)
        self.assertFalse(manager._accepting)
        self.assertEqual(len(manager._tasks), 0)

    async def test_shutdown_cancels_pending_tasks(self):
        manager = TaskManager(
            max_concurrent=1,
            shutdown_timeout=0.05,
        )

        await manager.start()

        cancelled = False

        async def long_task():
            nonlocal cancelled

            try:
                await asyncio.sleep(10)
            except asyncio.CancelledError:
                cancelled = True
                raise

        manager.submit(long_task)

        await asyncio.sleep(0.01)
        await manager.shutdown()

        self.assertTrue(cancelled)
        self.assertFalse(manager._accepting)
        self.assertEqual(len(manager._tasks), 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
