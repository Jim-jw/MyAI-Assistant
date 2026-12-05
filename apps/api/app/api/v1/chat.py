
import os
import logging

from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.providers.llm import chat_completion

logger = logging.getLogger(__name__)

router = APIRouter()


class ChatRequest(BaseModel):
    message: str = Field(
        min_length=1,
        max_length=10000
    )
    provider: Optional[str] = None


class ChatResponse(BaseModel):
    reply: str
    model: str
    provider: str


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):

    # 优先使用本次请求指定的模型，否则使用动态默认模型
    provider = request.provider or os.getenv(
        "LLM_PROVIDER",
        "deepseek"
    )

    fallback = os.getenv("LLM_FALLBACK_PROVIDER") or None

    try:
        result = await chat_completion(
            message=request.message,
            provider=provider,
            fallback_provider=fallback,
        )

        return ChatResponse(**result)

    except RuntimeError:
        logger.exception("All AI providers failed")

        raise HTTPException(
            status_code=502,
            detail="AI model request failed. Check server logs.",
        )
