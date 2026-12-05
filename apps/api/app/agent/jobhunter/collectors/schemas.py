
from enum import Enum
from typing import Optional, List
from pydantic import BaseModel, Field


class CollectionTaskStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    PARTIAL = "partial"
    FAILED = "failed"


class CollectionTaskInput(BaseModel):
    """岗位采集任务输入参数。"""

    platform: str = Field(
        ...,
        min_length=1,
        description="招聘平台标识",
    )

    keyword: str = Field(
        ...,
        min_length=1,
        description="岗位搜索关键词",
    )

    city: str = ""

    max_pages: int = Field(
        default=1,
        ge=1,
        le=20,
    )


class CollectionJobResult(BaseModel):
    """岗位采集及保存统计。"""

    total_collected: int = 0
    saved_count: int = 0
    duplicate_count: int = 0
    failed_count: int = 0


class CollectionTaskResult(BaseModel):
    """采集任务执行结果。"""

    task_id: str
    platform: str
    keyword: str
    city: str = ""

    status: CollectionTaskStatus

    total_collected: int = 0
    saved_count: int = 0
    duplicate_count: int = 0
    failed_count: int = 0

    errors: List[str] = Field(default_factory=list)
