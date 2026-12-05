
import csv
import io
import json

from pathlib import Path
from typing import Any, Dict, List

from app.agent.jobhunter.services.job_service import save_jobs


MAX_FILE_SIZE = 2 * 1024 * 1024
MAX_JOB_COUNT = 200


def parse_required_skills(value: Any) -> List[str]:
    """解析岗位技能字段，支持英文分号分隔。"""

    if isinstance(value, list):
        return [
            str(item).strip()
            for item in value
            if str(item).strip()
        ]

    if isinstance(value, str):
        return [
            item.strip()
            for item in value.split(";")
            if item.strip()
        ]

    if value is None:
        return []

    raise ValueError("required_skills 格式不正确")


def _prepare_jobs(jobs: List[Any], source: str) -> List[Any]:
    """统一处理导入岗位数据。"""

    if len(jobs) > MAX_JOB_COUNT:
        raise ValueError(
            "单个文件最多允许导入 200 条岗位"
        )

    prepared = []

    for job in jobs:
        if not isinstance(job, dict):
            prepared.append(job)
            continue

        item = dict(job)

        item["required_skills"] = parse_required_skills(
            item.get("required_skills", [])
        )

        if not item.get("source"):
            item["source"] = source

        prepared.append(item)

    return prepared


def parse_json_jobs(content: bytes) -> List[Dict[str, Any]]:
    """解析 JSON 岗位文件。"""

    try:
        text = content.decode("utf-8-sig")
        jobs = json.loads(text)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("JSON 文件格式不正确") from exc

    if not isinstance(jobs, list):
        raise ValueError("JSON 文件根节点必须是数组")

    return _prepare_jobs(jobs, "file_json")


def parse_csv_jobs(content: bytes) -> List[Dict[str, Any]]:
    """解析 CSV 岗位文件。"""

    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError("CSV 文件编码不正确，请使用 UTF-8") from exc

    reader = csv.DictReader(io.StringIO(text))

    if not reader.fieldnames:
        raise ValueError("CSV 文件缺少表头")

    jobs = list(reader)

    if not jobs:
        raise ValueError("CSV 文件没有岗位数据")

    return _prepare_jobs(jobs, "file_csv")


def import_job_file(
    filename: str,
    content: bytes,
) -> Dict[str, Any]:
    """
    导入 JSON / CSV 岗位文件。

    文件解析完成后复用现有 save_jobs，
    由原有逻辑负责岗位标准化、去重和保存。
    """

    if not isinstance(content, bytes):
        raise ValueError("文件内容必须是 bytes")

    if not content:
        raise ValueError("上传文件不能为空")

    if len(content) > MAX_FILE_SIZE:
        raise ValueError("文件大小不能超过 2 MB")

    suffix = Path(filename or "").suffix.lower()

    if suffix == ".json":
        jobs = parse_json_jobs(content)

    elif suffix == ".csv":
        jobs = parse_csv_jobs(content)

    else:
        raise ValueError("仅支持 JSON 和 CSV 文件")

    result = save_jobs(jobs)

    return {
        "success": True,
        "file_name": Path(filename).name,
        "file_type": suffix.lstrip("."),
        **result,
    }
