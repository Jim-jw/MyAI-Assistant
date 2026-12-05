
import re
import json
from typing import Any, Dict, List


def clean_text(value: Any) -> str:
    """清理文本字段"""

    if value is None:
        return ""

    text = str(value).strip()

    text = re.sub(r"\s+", " ", text)

    return text


def normalize_list(value: Any) -> List[str]:
    """统一列表字段"""

    if value is None:
        return []

    if isinstance(value, list):
        return [
            clean_text(item)
            for item in value
            if clean_text(item)
        ]

    if isinstance(value, str):
        value = value.strip()

        if not value:
            return []

        # 尝试解析 JSON 数组
        try:
            parsed = json.loads(value)

            if isinstance(parsed, list):
                return normalize_list(parsed)

        except (ValueError, TypeError):
            pass

        # 支持逗号、顿号、分号分隔
        parts = re.split(r"[,，、;；\n]", value)

        return [
            clean_text(item)
            for item in parts
            if clean_text(item)
        ]

    return [clean_text(value)]


def first_value(data: Dict[str, Any], keys: List[str]) -> Any:
    """按优先级获取第一个非空字段"""

    for key in keys:
        value = data.get(key)

        if value is not None and str(value).strip():
            return value

    return ""


def normalize_job(raw: Dict[str, Any]) -> Dict[str, Any]:
    """
    将不同招聘平台的岗位数据转换为统一格式。

    注意：
    这里只做字段标准化，不负责网络访问和页面解析。
    """

    if not isinstance(raw, dict):
        raise ValueError("岗位数据必须是字典")

    company = clean_text(first_value(
        raw,
        [
            "company",
            "company_name",
            "brand_name",
            "enterprise_name"
        ]
    ))

    title = clean_text(first_value(
        raw,
        [
            "title",
            "position_name",
            "job_title",
            "name"
        ]
    ))

    if not company or not title:
        raise ValueError("岗位缺少公司名称或职位名称")

    description = clean_text(first_value(
        raw,
        [
            "description",
            "job_description",
            "detail",
            "content"
        ]
    ))

    required_skills = normalize_list(
        first_value(
            raw,
            [
                "required_skills",
                "skills",
                "skill_tags",
                "tags"
            ]
        )
    )

    salary = clean_text(first_value(
        raw,
        [
            "salary",
            "salary_desc",
            "salary_text",
            "compensation"
        ]
    ))

    city = clean_text(first_value(
        raw,
        [
            "city",
            "work_city",
            "location",
            "area"
        ]
    ))

    experience = clean_text(first_value(
        raw,
        [
            "experience",
            "work_year",
            "experience_requirement"
        ]
    ))

    education = clean_text(first_value(
        raw,
        [
            "education",
            "degree",
            "education_requirement"
        ]
    ))

    company_size = clean_text(first_value(
        raw,
        [
            "company_size",
            "scale",
            "staff_size"
        ]
    ))

    industry = clean_text(first_value(
        raw,
        [
            "industry",
            "industry_name",
            "business_type"
        ]
    ))

    source = clean_text(raw.get("source") or "manual")

    url = clean_text(first_value(
        raw,
        [
            "url",
            "job_url",
            "detail_url"
        ]
    ))

    platform_job_id = clean_text(first_value(
        raw,
        [
            "platform_job_id",
            "job_id",
            "position_id"
        ]
    ))

    return {
        "company": company,
        "title": title,
        "description": description,
        "required_skills": required_skills,
        "salary": salary,
        "source": source,
        "url": url,
        "platform_job_id": platform_job_id,
        "city": city,
        "experience": experience,
        "education": education,
        "company_size": company_size,
        "industry": industry,
        "job_hash": "",
        "match_score": 0
    }
