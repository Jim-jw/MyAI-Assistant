
import logging
import asyncio

from app.agent.jobhunter.collectors.registry import CollectorRegistry
from app.agent.jobhunter.collectors.schemas import (
    CollectionTaskInput,
    CollectionTaskResult,
    CollectionTaskStatus,
)
from app.agent.jobhunter.services.job_service import save_jobs
from app.agent.jobhunter.services.collection_task_service import (
    start_task,
    complete_task,
    fail_task,
)

logger = logging.getLogger(__name__)


class CollectionService:
    """岗位采集任务执行服务。"""

    @staticmethod
    async def execute_task(
        task_id: str,
        task_input: CollectionTaskInput,
    ) -> CollectionTaskResult:
        """执行已经创建并持久化的采集任务。"""

        result = CollectionTaskResult(
            task_id=task_id,
            platform=task_input.platform,
            keyword=task_input.keyword,
            city=task_input.city,
            status=CollectionTaskStatus.RUNNING,
        )

        try:
            # 1. 更新任务状态
            start_task(task_id)

            # 2. 创建采集器
            collector = CollectorRegistry.create(
                task_input.platform
            )

            # 3. 执行采集
            raw_jobs = await collector.collect(
                keyword=task_input.keyword,
                city=task_input.city,
                max_pages=task_input.max_pages,
            )

            result.total_collected = len(raw_jobs)

            # 4. 补充平台来源
            for job in raw_jobs:
                job.setdefault(
                    "source",
                    task_input.platform,
                )

            # 5. 保存岗位
            if raw_jobs:
                save_result = save_jobs(raw_jobs)

                result.saved_count = save_result.get(
                    "saved_count", 0
                )
                result.duplicate_count = save_result.get(
                    "duplicate_count", 0
                )
                result.failed_count = save_result.get(
                    "failed_count", 0
                )

                for item in save_result.get("data", []):
                    if item.get("status") == "failed":
                        message = item.get("message")
                        if message:
                            result.errors.append(str(message))

            # 6. 确定最终状态
            if result.failed_count == 0:
                result.status = CollectionTaskStatus.COMPLETED
            elif (
                result.saved_count > 0
                or result.duplicate_count > 0
            ):
                result.status = CollectionTaskStatus.PARTIAL
            else:
                result.status = CollectionTaskStatus.FAILED

            # 7. 保存执行结果
            complete_task(task_id, result)

        except asyncio.CancelledError:
            logger.warning(
                "岗位采集任务被取消，task_id=%s",
                task_id,
            )

            fail_task(task_id, "采集任务被取消")
            raise

        except Exception as exc:
            logger.exception(
                "岗位采集任务执行失败，task_id=%s",
                task_id,
            )

            result.status = CollectionTaskStatus.FAILED
            result.errors.append(str(exc))

            fail_task(task_id, exc)

        return result
