
from typing import Any, Dict
from urllib.parse import urlsplit

from app.agent.jobhunter.services.job_service import (
    save_job,
    normalize_job,
)

def validate_job_url(url: str) -> str:
    """验证岗位链接，仅接受 HTTP/HTTPS URL。"""

    if not isinstance(url, str):
        raise ValueError("岗位链接必须是字符串")

    url = url.strip()

    if not url:
        raise ValueError("岗位链接不能为空")

    try:
        parsed = urlsplit(url)

        if (
            parsed.scheme.lower() not in ("http", "https")
            or not parsed.hostname
        ):
            raise ValueError("岗位链接必须是有效的 HTTP/HTTPS 地址")

        # 检查端口格式是否合法
        parsed.port

    except ValueError:
        raise ValueError("岗位链接格式不正确")

    return url


def import_url_job(raw_job: Dict[str, Any]) -> Dict[str, Any]:
    """
    导入用户提供的岗位链接及岗位元数据。

    第一版只保存用户提供的信息，不主动访问招聘网站。
    """

    if not isinstance(raw_job, dict):
        raise ValueError("岗位数据必须是字典")

    job = dict(raw_job)

    job["url"] = validate_job_url(job.get("url", ""))

    if not job.get("source"):
        job["source"] = "url"

    # 提前执行岗位标准化和必要字段校验
    # 避免无效数据进入数据库保存流程
    normalize_job(job)

    # 保存岗位
    return save_job(job)
