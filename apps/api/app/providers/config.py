
import os
from pathlib import Path
from dataclasses import dataclass
from dotenv import load_dotenv

# 项目根目录：MyAI-Assistant
ROOT_DIR = Path(__file__).resolve().parents[4]

load_dotenv(ROOT_DIR / ".env")


@dataclass
class ProviderConfig:
    name: str
    api_key: str
    base_url: str
    model: str


PROVIDERS = {
    "deepseek": {
        "api_key": "DEEPSEEK_API_KEY",
        "base_url": "DEEPSEEK_BASE_URL",
        "model": "DEEPSEEK_MODEL",
        "default_url": "https://api.deepseek.com",
    },
    "openai": {
        "api_key": "OPENAI_API_KEY",
        "base_url": "OPENAI_BASE_URL",
        "model": "OPENAI_MODEL",
        "default_url": "https://api.openai.com/v1",
    },
    "qwen": {
        "api_key": "QWEN_API_KEY",
        "base_url": "QWEN_BASE_URL",
        "model": "QWEN_MODEL",
        "default_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
    },
    "siliconflow": {
        "api_key": "SILICONFLOW_API_KEY",
        "base_url": "SILICONFLOW_BASE_URL",
        "model": "SILICONFLOW_MODEL",
        "default_url": "https://api.siliconflow.cn/v1",
    },
}


def get_provider_config(name: str):
    name = name.lower()

    if name not in PROVIDERS:
        raise ValueError(f"Unsupported provider: {name}")

    item = PROVIDERS[name]

    api_key = os.getenv(item["api_key"], "").strip()
    base_url = os.getenv(
        item["base_url"],
        item["default_url"]
    ).strip()
    model = os.getenv(item["model"], "").strip()

    if not api_key or not model:
        raise ValueError(
            f"{name} API Key or model is not configured"
        )

    return ProviderConfig(
        name=name,
        api_key=api_key,
        base_url=base_url,
        model=model,
    )
