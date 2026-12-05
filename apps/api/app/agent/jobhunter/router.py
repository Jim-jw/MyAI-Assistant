import json
import uuid

from pathlib import Path

from fastapi import (
    UploadFile,
    File,
    HTTPException,
    Query
)

from app.agent.jobhunter.resume_service import (
    process_resume
)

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


RESUME_DIR = Path("data/uploads/resumes")
MAX_RESUME_SIZE = 10 * 1024 * 1024

ALLOWED_EXTENSIONS = {
    ".pdf",
    ".docx",
    ".txt"
}


@router.post("/resume/analyze")
async def upload_and_analyze_resume(
    file: UploadFile = File(...),
    provider: str = Query(default=None)
):
    extension = Path(file.filename or "").suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="仅支持 PDF、DOCX、TXT 格式"
        )

    RESUME_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    filename = f"{uuid.uuid4().hex}{extension}"
    file_path = RESUME_DIR / filename

    try:
        content = await file.read(
            MAX_RESUME_SIZE + 1
        )

        if len(content) > MAX_RESUME_SIZE:
            raise HTTPException(
                status_code=413,
                detail="简历文件不能超过 10MB"
            )

        if not content:
            raise HTTPException(
                status_code=400,
                detail="上传文件为空"
            )

        # 保存文件，原始文件名不用于磁盘路径
        file_path.write_bytes(content)

        result = await process_resume(
            str(file_path),
            provider=provider
        )

        analysis = result["analysis"]
        model_info = analysis.get("_model_info", {})

        # 保存 AI 分析结果
        with get_db() as conn:
            conn.execute("""
                INSERT INTO resume_analyses (
                    filename,
                    analysis_json,
                    provider,
                    model
                )
                VALUES (?, ?, ?, ?)
            """, (
                file.filename,
                json.dumps(
                    analysis,
                    ensure_ascii=False
                ),
                model_info.get("provider", ""),
                model_info.get("model", "")
            ))

            # 同步个人求职档案
            conn.execute("""
                DELETE FROM candidate_profiles
            """)

            conn.execute("""
                INSERT INTO candidate_profiles (
                    name,
                    skills,
                    experience_years,
                    education,
                    city,
                    target_roles,
                    career_summary
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                analysis.get("name") or "未识别",
                json.dumps(
                    analysis.get("skills", []),
                    ensure_ascii=False
                ),
                analysis.get("experience_years") or 0,
                analysis.get("education") or "",
                analysis.get("city") or "",
                json.dumps(
                    analysis.get("target_roles", []),
                    ensure_ascii=False
                ),
                analysis.get("career_summary", "")
            ))

        return {
            "success": True,
            "message": "简历分析成功",
            "data": result
        }

    except HTTPException:
        raise

    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc)
        )

    except Exception:
        # 避免向用户暴露文件内容或模型异常细节
        raise HTTPException(
            status_code=500,
            detail="简历分析失败，请检查模型配置和服务日志"
        )

    finally:
        await file.close()


@router.get("/resume/history")
def get_resume_history():
    with get_db() as conn:
        rows = conn.execute("""
            SELECT
                id,
                filename,
                provider,
                model,
                created_at
            FROM resume_analyses
            ORDER BY id DESC
            LIMIT 50
        """).fetchall()

    return {
        "success": True,
        "total": len(rows),
        "data": [dict(row) for row in rows]
    }


@router.get("/resume/history/{analysis_id}")
def get_resume_analysis(analysis_id: int):
    with get_db() as conn:
        row = conn.execute("""
            SELECT *
            FROM resume_analyses
            WHERE id = ?
        """, (analysis_id,)).fetchone()

    if not row:
        raise HTTPException(
            status_code=404,
            detail="分析记录不存在"
        )

    result = dict(row)
    result["analysis"] = json.loads(
        result.pop("analysis_json")
    )

    return {
        "success": True,
        "data": result
    }
