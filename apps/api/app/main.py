
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.v1.chat import router as chat_router
from app.api.v1.models import router as models_router

from app.agent.jobhunter.router import router as jobhunter_router
from app.agent.jobhunter.task_manager import task_manager
from app.agent.jobhunter.services.collection_task_service import (
    fail_interrupted_tasks,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """管理应用启动和关闭时的后台任务生命周期。"""

    # 1. 清理上次服务退出后遗留的任务
    interrupted_count = fail_interrupted_tasks()

    if interrupted_count:
        print(
            f"[JobHunter] 已将 {interrupted_count} 个遗留任务标记为失败"
        )

    # 2. 启动后台任务管理器
    await task_manager.start()

    print("[JobHunter] TaskManager 已启动")

    try:
        yield
    finally:
        # 3. 关闭时等待后台任务完成
        await task_manager.shutdown()
        print("[JobHunter] TaskManager 已关闭")


app = FastAPI(
    title="MyAI Assistant",
    description="Personal AI Agent Platform",
    version="0.1.0",
    lifespan=lifespan,
)


app.include_router(
    chat_router,
    prefix="/api/v1",
    tags=["AI Chat"],
)

app.include_router(
    models_router,
    prefix="/api/v1",
    tags=["Model Management"],
)

app.include_router(jobhunter_router)


@app.get("/")
async def root():
    return {
        "name": "MyAI Assistant",
        "version": "0.1.0",
        "status": "running",
    }


@app.get("/health")
async def health():
    return {"status": "healthy"}
