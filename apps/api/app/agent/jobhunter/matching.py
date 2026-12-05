
from typing import Dict, List


def normalize_skills(skills: List[str]) -> set:
    return {
        skill.strip().lower()
        for skill in skills
        if skill and skill.strip()
    }


def calculate_match(profile: Dict, job: Dict) -> Dict:
    candidate_skills = normalize_skills(
        profile.get("skills", [])
    )

    required_skills = normalize_skills(
        job.get("required_skills", [])
    )

    matched = candidate_skills & required_skills
    missing = required_skills - candidate_skills

    if required_skills:
        skill_score = (
            len(matched) / len(required_skills)
        ) * 70
    else:
        skill_score = 35

    experience = float(
        profile.get("experience_years", 0)
    )

    experience_score = min(experience * 5, 20)

    city_score = 10 if (
        not profile.get("city")
        or not job.get("city")
        or profile["city"] == job["city"]
    ) else 0

    total_score = min(
        skill_score + experience_score + city_score,
        100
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
        "matched_skills": sorted(matched),
        "missing_skills": sorted(missing),
        "recommendation": recommendation
    }
