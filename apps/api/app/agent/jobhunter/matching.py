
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

SKILL_ALIASES = {
    "python": [
        "python",
        "python开发",
        "python编程",
    ],
    "mysql": [
        "mysql",
        "mysql数据库",
        "mysql开发",
    ],
    "javascript": [
        "javascript",
        "javascript开发",
        "js",
    ],
    "vue": [
        "vue",
        "vue.js",
        "vue前端",
    ],
    "react": [
        "react",
        "react.js",
        "react前端",
    ],
    "fastapi": [
        "fastapi",
        "fast api",
    ],
}




def normalize_skills(skills: List[str]) -> Set[str]:
    """统一技能名称，支持技能别名"""

    alias_map = {}

    for standard_name, aliases in SKILL_ALIASES.items():
        for alias in aliases:
            alias_map[alias.strip().lower()] = standard_name

    normalized = set()

    for skill in skills:
        if not isinstance(skill, str) or not skill.strip():
            continue

        name = skill.strip().lower()

        normalized.add(
            alias_map.get(name, name)
        )

    return normalized


def normalize_education(value: str) -> Optional[int]:
    """将学历转换为等级"""

    if not value:
        return None

    text = value.strip().lower()

    if "不限" in text:
        return 0

    # 优先匹配更高学历，避免博士研究生被识别为硕士
    if "博士" in text:
        return 5

    if "硕士" in text or "研究生" in text:
        return 4

    if "本科" in text:
        return 3

    if "大专" in text:
        return 2

    if "高中" in text or "中专" in text:
        return 1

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
    """解析月薪，统一转换为 K（千元）"""

    if not value:
        return None

    text = value.strip().lower().replace(",", "")

    if any(word in text for word in ["面议", "薪资不限"]):
        return None

    pattern = (
        r"(\d+(?:\.\d+)?)\s*(万元|万|千元|千|k|元)?"
        r"\s*[-~至到]\s*"
        r"(\d+(?:\.\d+)?)\s*(万元|万|千元|千|k|元)?"
    )

    match = re.search(pattern, text)

    def to_k(number, unit):
        amount = float(number)

        if unit in ("万", "万元"):
            return amount * 10

        if unit in ("元", "千元"):
            return amount / 1000 if unit == "元" else amount

        if unit == "千":
            return amount

        if unit == "k":
            return amount

        # 没有单位时，按数值大小判断
        if amount >= 1000:
            return amount / 1000

        return amount
    
    # 处理开放区间，例如 20K以上、10K起
    open_match = re.fullmatch(
        r"(\d+(?:\.\d+)?)\s*(万元|万|千元|千|k|元)?\s*(以上|及以上|起|\+)",
        text
    )

    if open_match:
        number, unit, _ = open_match.groups()

        min_salary = to_k(number, unit)

        return min_salary, float("inf")

    if match:
        number1, unit1, number2, unit2 = match.groups()

        # 如果只有区间末尾有单位，两端共用该单位
        if not unit1:
            unit1 = unit2

        if not unit2:
            unit2 = unit1

        min_salary = to_k(number1, unit1)
        max_salary = to_k(number2, unit2)

        return min(min_salary, max_salary), max(min_salary, max_salary)

    # 处理单个薪资，例如 20K、15000元、2万
    single_pattern = r"(\d+(?:\.\d+)?)\s*(万元|万|千元|千|k|元)?"
    match = re.fullmatch(single_pattern, text)

    if not match:
        return None

    number, unit = match.groups()
    salary = to_k(number, unit)

    return salary, salary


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

    # 计算有效维度权重
    available_weight = sum(
        weight for _, weight in scores
    )

    # 已知条件下的匹配分数
    match_score = (
        sum(score for score, _ in scores)
        / available_weight * 100
        if available_weight
        else 0
    )

    # 信息完整度：有效权重占总权重的比例
    information_completeness = (
        available_weight / 100 * 100
    )

    # 计算可信度调整后的推荐分数
    recommendation_score = (
        match_score * information_completeness / 100
    )

    if recommendation_score >= 80:
        recommendation = "强烈推荐"
    elif recommendation_score >= 60:
        recommendation = "建议考虑"
    elif recommendation_score >= 40:
        recommendation = "可以尝试"
    else:
        recommendation = "暂不推荐"


    # ==============================
    # 匹配结果解释
    # ==============================

    advantages = []
    condition_gaps = []
    match_reasons = []

    # 1. 技能优势与技能差距
    if matched_skills:
        advantages.append(
            f"已掌握 {len(matched_skills)} 项岗位要求技能："
            + "、".join(sorted(matched_skills))
        )

    if required and not missing_skills:
        advantages.append("已掌握岗位要求的全部技能")
        match_reasons.append("岗位要求的技能全部匹配")
    elif missing_skills:
        match_reasons.append(
            f"尚有 {len(missing_skills)} 项岗位技能未掌握"
        )

    # 2. 工作经验解释
    if experience_score is not None:
        if experience_score >= 20:
            advantages.append("工作经验符合岗位要求")
            match_reasons.append("工作经验满足岗位要求")
        else:
            condition_gaps.append("工作经验可能不足")
            match_reasons.append("工作经验与岗位要求存在差距")

    # 3. 学历解释
    if education_score is not None:
        if education_score >= 10:
            advantages.append("学历符合岗位要求")
            match_reasons.append("学历满足岗位要求")
        else:
            condition_gaps.append("学历可能不符合岗位要求")
            match_reasons.append("学历与岗位要求存在差距")

    # 4. 城市解释
    if city_score is not None:
        if city_score >= 10:
            advantages.append("工作城市符合求职意向")
            match_reasons.append("工作城市符合求职者意向")
        else:
            condition_gaps.append("工作城市与求职意向不一致")
            match_reasons.append("工作城市存在差异")

    # 5. 薪资解释
    if salary_score is not None:
        if salary_score >= 10:
            advantages.append("岗位薪资符合期望")
            match_reasons.append("岗位薪资符合求职者期望")
        else:
            condition_gaps.append("岗位薪资可能不符合期望")
            match_reasons.append("岗位薪资与期望存在差距")

    # 6. 投递建议
    if recommendation == "强烈推荐":
        application_advice = (
            "岗位整体匹配度较高，建议优先投递。"
            "可在简历中重点突出已匹配的技能和工作经验。"
        )
    elif recommendation == "建议考虑":
        application_advice = (
            "岗位整体匹配度较好，建议结合具体岗位职责考虑投递。"
            "投递前可针对技能差距优化简历。"
        )
    elif recommendation == "可以尝试":
        application_advice = (
            "岗位存在一定匹配机会，但仍有部分条件需要确认。"
            "建议评估技能差距和实际岗位要求后再决定是否投递。"
        )
    else:
        application_advice = (
            "当前岗位匹配度较低，建议优先寻找匹配度更高的岗位。"
            "如果对该岗位感兴趣，可以先补充相关技能或确认岗位要求。"
        )

    if not match_reasons:
        match_reasons.append("当前求职者档案或岗位信息不足，暂时无法充分判断匹配情况")


    return {
        "company": job.get("company", ""),
        "title": job.get("title", ""),
        "match_score": round(recommendation_score, 2),
        "raw_match_score": round(match_score, 2),
        "information_completeness": round(
            information_completeness, 2
        ),
        "recommendation": recommendation,
        "matched_skills": sorted(matched_skills),
        "missing_skills": sorted(missing_skills),

        # 新增匹配解释
        "advantages": advantages,
        "skill_gaps": sorted(missing_skills),
        "condition_gaps": condition_gaps,
        "match_reasons": match_reasons,
        "application_advice": application_advice,
        "score_details": {
            "skill": round(
                next(
                    (score for score, weight in scores if weight == 50),
                    0
                ),
                2
            ),
            "experience": experience_score,
            "education": education_score,
            "city": city_score,
            "salary": salary_score,
            "available_weight": available_weight
        }
    }
