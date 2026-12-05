
import os
import asyncio
import time

from app.providers.llm import get_client
from fastapi import APIRouter
from app.providers.config import PROVIDERS, get_provider_config

router = APIRouter()


@router.get("/models")
async def list_models():
    """查看所有模型的配置状态"""

    primary = os.getenv("LLM_PROVIDER", "deepseek")
    fallback = os.getenv("LLM_FALLBACK_PROVIDER", "")

    models = []

    for name in PROVIDERS:
        try:
            config = get_provider_config(name)

            models.append({
                "provider": name,
                "model": config.model,
                "configured": True,
                "base_url": config.base_url,
            })

        except ValueError:
            models.append({
                "provider": name,
                "model": None,
                "configured": False,
                "base_url": None,
            })

    return {
        "default_provider": primary,
        "fallback_provider": fallback or None,
        "models": models,
    }


import time
import asyncio

from app.providers.llm import get_client

from pydantic import BaseModel
from fastapi import HTTPException


@router.get("/models/health")
async def check_models_health(provider: str = None):
    """
    检测模型健康状态。
    可选参数：provider，例如 siliconflow。
    不传参数则检测全部已配置模型。
    """
    if provider and provider not in PROVIDERS:
        return {
            "detail": "Unsupported provider",
            "supported_providers": list(PROVIDERS.keys())
        }

    providers_to_check = [provider] if provider else list(PROVIDERS.keys())

    results = []

    for name in providers_to_check:
        try:
            config = get_provider_config(name)
        except ValueError:
            results.append({
                "provider": name,
                "configured": False,
                "status": "not_configured",
                "latency_ms": None,
                "error": "API Key or model is missing"
            })
            continue

        start = time.perf_counter()

        try:
            client = get_client(name)

            await asyncio.wait_for(
                client.chat.completions.create(
                    model=config.model,
                    messages=[
                        {"role": "user", "content": "Reply with OK"}
                    ],
                    max_tokens=10
                ),
                timeout=20
            )

            latency = round(
                (time.perf_counter() - start) * 1000, 2
            )

            results.append({
                "provider": name,
                "configured": True,
                "status": "healthy",
                "latency_ms": latency,
                "error": None
            })

        except Exception as exc:
            latency = round(
                (time.perf_counter() - start) * 1000, 2
            )

            results.append({
                "provider": name,
                "configured": True,
                "status": "unhealthy",
                "latency_ms": latency,
                "error": type(exc).__name__
            })

    return {
        "default_provider": os.getenv("LLM_PROVIDER", "deepseek"),
        "results": results
    }



class DefaultModelRequest(BaseModel):
    provider: str


@router.put("/models/default")
async def update_default_model(request: DefaultModelRequest):
    provider = request.provider.lower().strip()

    if provider not in PROVIDERS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported provider: {provider}"
        )

    try:
        config = get_provider_config(provider)
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc)
        )

    os.environ["LLM_PROVIDER"] = provider

    return {
        "status": "success",
        "message": "Default model updated",
        "default_provider": provider,
        "model": config.model
    }
