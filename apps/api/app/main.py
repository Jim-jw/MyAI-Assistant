
from fastapi import FastAPI
from app.api.v1.chat import router as chat_router
from app.api.v1.models import router as models_router

app = FastAPI(
    title="MyAI Assistant",
    description="Personal AI Agent Platform",
    version="0.1.0",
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


from app.agent.jobhunter.router import router as jobhunter_router

app.include_router(jobhunter_router)