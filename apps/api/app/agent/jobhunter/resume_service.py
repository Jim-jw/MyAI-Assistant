
from pathlib import Path
from typing import Dict, Any

from app.agent.jobhunter.tools.resume_parser import (
    extract_resume_text
)

from app.agent.jobhunter.nodes.resume_analyzer import (
    analyze_resume
)


async def process_resume(
    file_path: str,
    provider: str = None
) -> Dict[str, Any]:

    # 1. 提取简历文本
    resume_text = extract_resume_text(file_path)

    if not resume_text.strip():
        raise ValueError(
            "未提取到简历文本，请检查文件是否为扫描件"
        )

    # 2. 调用 AI 分析
    analysis = await analyze_resume(
        resume_text=resume_text,
        provider=provider
    )

    # 3. 返回结构化结果
    return {
        "success": True,
        "filename": Path(file_path).name,
        "text_length": len(resume_text),
        "analysis": analysis
    }
