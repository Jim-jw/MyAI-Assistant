import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

ROOT_DIR = Path(__file__).resolve().parent
load_dotenv(ROOT_DIR / ".env")

client = OpenAI(
    api_key=os.getenv("SILICONFLOW_API_KEY"),
    base_url=os.getenv(
        "SILICONFLOW_BASE_URL",
        "https://api.siliconflow.cn/v1"
    ),
)

response = client.chat.completions.create(
    model=os.getenv(
        "SILICONFLOW_MODEL",
        "XingChenAGI/Xing4.1-Preview"
    ),
    messages=[
        {
            "role": "user",
            "content": "你好，请介绍一下你自己。"
        }
    ],
)

print("模型：", response.model)
print("AI 回复：", response.choices[0].message.content)
