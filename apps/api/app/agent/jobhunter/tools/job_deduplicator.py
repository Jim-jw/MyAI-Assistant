
import hashlib
import re
from typing import Any, Dict
from urllib.parse import (
    urlsplit,
    urlunsplit,
    parse_qsl,
    urlencode,
)


TRACKING_PARAMS = {
    "from",
    "source",
    "share",
    "shareid",
    "utm_source",
    "utm_medium",
    "utm_campaign",
    "utm_content",
    "utm_term",
    "spm",
}


def normalize_text(value: Any) -> str:
    """规范化文本"""

    if value is None:
        return ""

    text = str(value).strip().lower()

    text = re.sub(r"\s+", "", text)

    return text


def normalize_url(url: str) -> str:
    """规范化 URL，去除跟踪参数"""

    if not url:
        return ""

    try:
        parsed = urlsplit(url.strip())

        query = [
            (key, value)
            for key, value in parse_qsl(
                parsed.query,
                keep_blank_values=True
            )
            if key.lower() not in TRACKING_PARAMS
        ]

        query.sort()

        return urlunsplit((
            parsed.scheme.lower(),
            parsed.netloc.lower(),
            parsed.path.rstrip("/"),
            urlencode(query),
            ""
        ))

    except (ValueError, TypeError):
        return url.strip()


def generate_job_hash(job: Dict[str, Any]) -> str:
    """根据岗位内容生成唯一指纹"""

    fields = [
        normalize_text(job.get("company")),
        normalize_text(job.get("title")),
        normalize_text(job.get("city")),
        normalize_text(job.get("description")),
    ]

    raw = "|".join(fields)

    return hashlib.sha256(
        raw.encode("utf-8")
    ).hexdigest()



def is_duplicate(
    new_job: Dict[str, Any],
    existing_job: Dict[str, Any]
) -> bool:
    """判断两个岗位是否重复"""

    new_source = normalize_text(
        new_job.get("source")
    )

    old_source = normalize_text(
        existing_job.get("source")
    )

    new_id = normalize_text(
        new_job.get("platform_job_id")
    )

    old_id = normalize_text(
        existing_job.get("platform_job_id")
    )

    # 1. 两边都有平台 ID
    if new_id and old_id:

        # 不同平台不能直接比较平台 ID
        if new_source != old_source:
            return False

        # 同一平台，ID 相同才重复
        return new_id == old_id

    # 2. 规范化 URL
    new_url = normalize_url(
        new_job.get("url", "")
    )

    old_url = normalize_url(
        existing_job.get("url", "")
    )

    if new_url and old_url:
        if new_url == old_url:
            return True

    # 3. 内容 Hash
    new_hash = generate_job_hash(new_job)
    old_hash = generate_job_hash(existing_job)

    return new_hash == old_hash


def prepare_job(job: Dict[str, Any]) -> Dict[str, Any]:
    """标准化岗位并生成去重 Hash"""

    result = dict(job)

    result["job_hash"] = generate_job_hash(result)

    return result
