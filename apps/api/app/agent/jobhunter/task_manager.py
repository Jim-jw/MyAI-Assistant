
import asyncio
import logging

from typing import Any, Awaitable, Callable, Set


logger = logging.getLogger(__name__)


class TaskManager:
    """管理 JobHunter 后台异步任务。"""

    def __init__(
        self,
        max_concurrent: int = 3,
        shutdown_timeout: int = 30,
    ):
        self.max_concurrent = max_concurrent
        self.shutdown_timeout = shutdown_timeout

        self._semaphore = None
        self._tasks: Set[asyncio.Task] = set()
        self._accepting = False

    async def start(self):
        """启动任务管理器。"""

        if self._accepting:
            return

        self._semaphore = asyncio.Semaphore(
            self.max_concurrent
        )
        self._accepting = True

        logger.info(
            "JobHunter TaskManager 已启动，最大并发数=%s",
            self.max_concurrent,
        )

    def submit(
        self,
        func: Callable[..., Awaitable[Any]],
        *args,
        **kwargs
    ):
        """提交一个后台异步任务。"""

        if not self._accepting or self._semaphore is None:
            raise RuntimeError("TaskManager 尚未启动或正在关闭")

        task = asyncio.create_task(
            self._execute(func, *args, **kwargs)
        )

        self._tasks.add(task)
        task.add_done_callback(self._on_task_done)

        return task

    async def _execute(self, func, *args, **kwargs):
        """执行任务，并控制并发数量。"""

        async with self._semaphore:
            try:
                await func(*args, **kwargs)

            except asyncio.CancelledError:
                logger.warning("后台任务被取消")
                raise

            except Exception:
                logger.exception("后台任务执行异常")

    def _on_task_done(self, task):
        """清理已完成任务。"""

        self._tasks.discard(task)

        if task.cancelled():
            return

        exception = task.exception()

        if exception:
            logger.error(
                "后台任务异常退出",
                exc_info=(
                    type(exception),
                    exception,
                    exception.__traceback__,
                ),
            )

    async def shutdown(self):
        """关闭任务管理器，等待任务完成。"""

        self._accepting = False

        if not self._tasks:
            self._semaphore = None
            logger.info("JobHunter TaskManager 已关闭")
            return

        tasks = list(self._tasks)

        logger.info(
            "等待 %s 个后台任务完成",
            len(tasks),
        )

        _, pending = await asyncio.wait(
            tasks,
            timeout=self.shutdown_timeout,
        )

        if pending:
            logger.warning(
                "仍有 %s 个任务未完成，准备取消",
                len(pending),
            )

            for task in pending:
                task.cancel()

            await asyncio.gather(
                *pending,
                return_exceptions=True,
            )

        self._semaphore = None

        logger.info("JobHunter TaskManager 已关闭")


# 全局任务管理器，最大并发 3 个采集任务
task_manager = TaskManager(
    max_concurrent=3,
    shutdown_timeout=30,
)
