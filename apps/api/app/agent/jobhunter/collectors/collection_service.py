
import logging
import uuid
from typing import Dict, Any

from app.agent.jobhunter.collectors.registry import CollectorRegistry
from app.agent.jobhunter.collectors.schemas import (
    CollectionTaskInput,
    CollectionTaskResult,
    CollectionTaskStatus,
)
from app.agent.jobhunter.services.job_service import save_jobs

logger = logging.getLogger(__name__)


class CollectionService:
    """岗位采集任务服务。"""

    @staticmethod
    async def run_task(
        task_input: CollectionTaskInput,
    ) -> CollectionTaskResult:
        task_id = str(uuid.uuid4())

        result = CollectionTaskResult(
            task_id=task_id,
            platform=task_input.platform,
            keyword=task_input.keyword,
            city=task_input.city,
            status=CollectionTaskStatus.RUNNING,
        )

        try:
            # 1. 创建对应平台的采集器
            collector = CollectorRegistry.create(task_input.platform)

            # 2. 执行岗位采集
            raw_jobs = await collector.collect(
                keyword=task_input.keyword,
                city=task_input.city,
                max_pages=task_input.max_pages,
            )

            result.total_collected = len(raw_jobs)

            # 3. 补充平台来源
            for job in raw_jobs:
                job.setdefault("source", task_input.platform)

            # 4. 保存岗位
            if raw_jobs:
                save_result = save_jobs(raw_jobs)

                result.saved_count = save_result.get("saved_count", 0)
                result.duplicate_count = save_result.get(
                    "duplicate_count", 0
                )
                result.failed_count = save_result.get("failed_count", 0)

                # 收集单条岗位保存失败原因
                for item in save_result.get("data", []):
                    if item.get("status") == "failed":
                        message = item.get("message")
                        if message:
                            result.errors.append(str(message))

            # 5. 确定任务状态
            if result.failed_count == 0:
                result.status = CollectionTaskStatus.COMPLETED
            elif result.saved_count > 0 or result.duplicate_count > 0:
                result.status = CollectionTaskStatus.PARTIAL
            else:
                result.status = CollectionTaskStatus.FAILED

        except Exception as exc:
            logger.exception(
                "岗位采集任务执行失败，task_id=%s",
                task_id,
            )
            result.status = CollectionTaskStatus.FAILED
            result.errors.append(str(exc))

        return result
