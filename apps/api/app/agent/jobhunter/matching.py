
import re
from typing import Any, Dict, List, Optional, Set


EDUCATION_LEVELS = {
    "不限": 0,
    "高中": 1,
    "中专": 1,
    "大专": 2,
    "本科": 3,
    "硕士": 4,
    "研究生": 4,
    "博士": 5,
}


def normalize_skills(skills: List[str]) -> Set[str]:
    """统一技能名称"""

    return {
        skill.strip().lower()
        for skill in skills
        if isinstance(skill, str) and skill.strip()
    }


def normalize_education(value: str) -> Optional[int]:
    """将学历转换为等级"""

    if not value:
        return None

    text = value.strip().lower()

    if "不限" in text:
        return 0

    for name, level in EDUCATION_LEVELS.items():
        if name in text:
            return level

    return None


def parse_experience(value: str) -> Optional[float]:
    """解析岗位经验要求，单位：年"""

    if not value:
        return None

    text = value.strip().lower()

    if any(word in text for word in ["不限", "无经验", "应届生"]):
        return 0

    match = re.search(
        r"(\d+(?:\.\d+)?)\s*[-~至到]\s*(\d+(?:\.\d+)?)\s*年",
        text
    )

    if match:
        return float(match.group(1))

    match = re.search(
        r"(\d+(?:\.\d+)?)\s*\+?\s*年",
        text
    )

    if match:
        return float(match.group(1))

    return None


def parse_salary(value: str):
    """解析月薪，统一为 K"""

    if not value:
        return None

    text = value.strip().lower().replace(",", "")

    matches = re.findall(
        r"(\d+(?:\.\d+)?)\s*k?",
        text
    )

    if not matches:
        return None

    numbers = [float(item) for item in matches[:2]]

    # 例如 15000-25000 元
    if "k" not in text and max(numbers) >= 1000:
        numbers = [number / 1000 for number in numbers]

    if len(numbers) == 1:
        return numbers[0], numbers[0]

    return min(numbers), max(numbers)


def calculate_experience_score(
    candidate_years: float,
    job_experience: str
) -> Optional[float]:
    """计算经验匹配分数"""

    required = parse_experience(job_experience)

    if required is None:
        return None

    if required == 0:
        return 20

    if candidate_years >= required:
        return 20

    return round(
        max(0, candidate_years / required * 20),
        2
    )


def calculate_education_score(
    candidate_education: str,
    job_education: str
) -> Optional[float]:
    """计算学历匹配分数"""

    required = normalize_education(job_education)
    candidate = normalize_education(candidate_education)

    if required is None or candidate is None:
        return None

    return 10 if candidate >= required else 0


def calculate_city_score(
    candidate_city: str,
    job_city: str
) -> Optional[float]:
    """计算城市匹配分数"""

    if not candidate_city or not job_city:
        return None

    return 10 if candidate_city.strip() == job_city.strip() else 0


def calculate_salary_score(
    salary_min: int,
    salary_max: int,
    job_salary: str
) -> Optional[float]:
    """计算薪资匹配分数"""

    job_range = parse_salary(job_salary)

    if job_range is None:
        return None

    if salary_min <= 0 and salary_max <= 0:
        return None

    job_min, job_max = job_range

    # 求职者没有设置最低薪资时，只检查最高薪资
    if salary_min <= 0:
        return 10 if job_max >= salary_max / 1000 else 0

    # 岗位薪资区间与求职者期望区间有重叠
    expected_min = salary_min / 1000
    expected_max = (
        salary_max / 1000
        if salary_max > 0
        else float("inf")
    )

    if job_max >= expected_min and job_min <= expected_max:
        return 10

    return 0


def calculate_match(
    profile: Dict[str, Any],
    job: Dict[str, Any]
) -> Dict[str, Any]:
    """计算求职者与岗位的综合匹配度"""

    scores = []
    matched = normalize_skills(
        profile.get("skills", [])
    )

    required = normalize_skills(
        job.get("required_skills", [])
    )

    matched_skills = matched & required
    missing_skills = required - matched

    # 1. 技能匹配：50分
    if required:
        skill_score = (
            len(matched_skills) / len(required)
        ) * 50

        scores.append((skill_score, 50))

    # 2. 工作经验：20分
    experience_score = calculate_experience_score(
        float(profile.get("experience_years", 0)),
        job.get("experience", "")
    )

    if experience_score is not None:
        scores.append((experience_score, 20))

    # 3. 学历匹配：10分
    education_score = calculate_education_score(
        profile.get("education", ""),
        job.get("education", "")
    )

    if education_score is not None:
        scores.append((education_score, 10))

    # 4. 城市匹配：10分
    city_score = calculate_city_score(
        profile.get("city", ""),
        job.get("city", "")
    )

    if city_score is not None:
        scores.append((city_score, 10))

    # 5. 薪资匹配：10分
    salary_score = calculate_salary_score(
        int(profile.get("salary_min", 0)),
        int(profile.get("salary_max", 0)),
        job.get("salary", "")
    )

    if salary_score is not None:
        scores.append((salary_score, 10))

    total_weight = sum(weight for _, weight in scores)

    total_score = (
        sum(score for score, _ in scores) / total_weight * 100
        if total_weight
        else 0
    )

    if total_score >= 80:
        recommendation = "强烈推荐"
    elif total_score >= 60:
        recommendation = "建议考虑"
    elif total_score >= 40:
        recommendation = "可以尝试"
    else:
        recommendation = "暂不推荐"

    return {
        "company": job.get("company", ""),
        "title": job.get("title", ""),
        "match_score": round(total_score, 2),
        "matched_skills": sorted(matched_skills),
        "missing_skills": sorted(missing_skills),
        "recommendation": recommendation,
        "score_details": {
            "skill": round(
                next((score for score, weight in scores if weight == 50), 0),
                2
            ),
            "experience": experience_score,
            "education": education_score,
            "city": city_score,
            "salary": salary_score,
            "available_weight": total_weight
        }
    }
