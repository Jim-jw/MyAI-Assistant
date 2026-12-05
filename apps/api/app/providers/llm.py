
import logging
from typing import Optional, Dict, List

from openai import AsyncOpenAI, OpenAIError

from app.providers.config import get_provider_config

logger = logging.getLogger(__name__)

# 缓存客户端，避免每次请求都重新创建
_clients: Dict[str, AsyncOpenAI] = {}


def get_client(provider: str):
    if provider not in _clients:
        config = get_provider_config(provider)

        _clients[provider] = AsyncOpenAI(
            api_key=config.api_key,
            base_url=config.base_url,
            timeout=60.0,
            max_retries=1,
        )

    return _clients[provider]


async def chat_completion(
    message: str,
    provider: Optional[str] = None,
    fallback_provider: Optional[str] = None,
):
    """
    统一聊天接口：
    1. 优先调用主模型
    2. 主模型失败时尝试备用模型
    """

    primary = provider or "deepseek"

    candidates: List[str] = [primary]

    if fallback_provider and fallback_provider != primary:
        candidates.append(fallback_provider)

    errors = []

    for name in candidates:
        try:
            config = get_provider_config(name)
            client = get_client(name)

            response = await client.chat.completions.create(
                model=config.model,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "你是 MyAI-Assistant，"
                            "一个专业、友好、可靠的个人 AI 助手。"
                            "请使用中文回答用户问题。"
                        ),
                    },
                    {
                        "role": "user",
                        "content": message,
                    },
                ],
            )

            reply = response.choices[0].message.content or ""

            return {
                "reply": reply,
                "provider": name,
                "model": config.model,
            }

        except (OpenAIError, ValueError) as exc:
            logger.exception("Provider %s failed", name)
            errors.append(f"{name}: {type(exc).__name__}")

    raise RuntimeError(
        "All configured AI providers failed: "
        + "; ".join(errors)
    )
