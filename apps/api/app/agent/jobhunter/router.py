
import json

from fastapi import APIRouter, HTTPException

from .database import get_db, init_db
from .schemas import CandidateProfile, JobInput
from .matching import calculate_match

router = APIRouter(
    prefix="/api/jobhunter",
    tags=["JobHunter AI"]
)

init_db()


@router.post("/profile")
def save_profile(profile: CandidateProfile):
    with get_db() as conn:
        conn.execute("""
            DELETE FROM candidate_profiles
        """)

        conn.execute("""
            INSERT INTO candidate_profiles (
                name, skills, experience_years,
                education, city, salary_min, salary_max
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            profile.name,
            json.dumps(profile.skills, ensure_ascii=False),
            profile.experience_years,
            profile.education,
            profile.city,
            profile.salary_min,
            profile.salary_max
        ))

    return {
        "success": True,
        "message": "求职档案保存成功",
        "profile": profile.model_dump()
    }


@router.get("/profile")
def get_profile():
    with get_db() as conn:
        row = conn.execute("""
            SELECT * FROM candidate_profiles
            ORDER BY id DESC LIMIT 1
        """).fetchone()

    if not row:
        raise HTTPException(
            status_code=404,
            detail="请先创建求职档案"
        )

    result = dict(row)
    result["skills"] = json.loads(result["skills"])

    return result


@router.post("/match")
def match_job(job: JobInput):
    with get_db() as conn:
        row = conn.execute("""
            SELECT * FROM candidate_profiles
            ORDER BY id DESC LIMIT 1
        """).fetchone()

    if not row:
        raise HTTPException(
            status_code=400,
            detail="请先创建求职档案"
        )

    profile = dict(row)
    profile["skills"] = json.loads(profile["skills"])

    result = calculate_match(
        profile,
        job.model_dump()
    )

    return {
        "success": True,
        "data": result
    }
