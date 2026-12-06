import json
import uuid

from pathlib import Path

from app.agent.jobhunter.collectors.collection_service import (
    CollectionService,
)
from app.agent.jobhunter.collectors.registry import CollectorRegistry
from app.agent.jobhunter.collectors.schemas import (
    CollectionTaskInput,
)

from app.agent.jobhunter.services.job_file_import_service import (
    import_job_file,
    MAX_FILE_SIZE,
)

from app.agent.jobhunter.services.job_import_service import (
    import_url_job,
)

from app.agent.jobhunter.schemas import JobBatchInput
from app.agent.jobhunter.services.job_service import (
    save_job,
    save_jobs,
    get_job,
    list_jobs,
    delete_job,
    get_job_statistics,
)

from app.agent.jobhunter.services.collection_task_service import (
    create_task,
    fail_task,
    get_task,
    list_tasks,
)

from app.agent.jobhunter.task_manager import task_manager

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


# ==============================
# 岗位管理 API
# ==============================

@router.post("/jobs")
def create_job(job: JobInput):
    """保存单个岗位"""
    try:
        result = save_job(job.model_dump())

        return {
            "success": True,
            "data": result,
        }

    except (ValueError, TypeError) as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@router.post("/jobs/batch")
def create_jobs(payload: JobBatchInput):
    """批量保存岗位"""
    result = save_jobs([
        job.model_dump()
        for job in payload.jobs
    ])

    return result

@router.post("/jobs/import/url")
def import_job_from_url(job: JobInput):
    """通过岗位 URL 导入岗位信息"""

    try:
        result = import_url_job(job.model_dump())

        return {
            "success": True,
            "data": result,
        }

    except (ValueError, TypeError) as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        )

@router.post("/jobs/import/file")
async def import_jobs_from_file(
    file: UploadFile = File(...),
):
    """通过 JSON / CSV 文件批量导入岗位"""

    try:
        content = await file.read(MAX_FILE_SIZE + 1)

        result = import_job_file(
            filename=file.filename or "",
            content=content,
        )

        return {
            "success": True,
            "data": result,
        }

    except (ValueError, TypeError) as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        )

    finally:
        await file.close()

@router.get("/jobs/statistics")
def job_statistics():
    """岗位统计"""
    return {
        "success": True,
        "data": get_job_statistics(),
    }


@router.get("/jobs")
def query_jobs(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    city: str = Query(default=""),
    source: str = Query(default=""),
    keyword: str = Query(default=""),
):
    """分页查询岗位"""
    result = list_jobs(
        page=page,
        page_size=page_size,
        city=city,
        source=source,
        keyword=keyword,
    )

    return {
        "success": True,
        **result,
    }


@router.get("/jobs/{job_id}")
def query_job_detail(job_id: int):
    """查询岗位详情"""
    job = get_job(job_id)

    if not job:
        raise HTTPException(
            status_code=404,
            detail="岗位不存在",
        )

    return {
        "success": True,
        "data": job,
    }


@router.delete("/jobs/{job_id}")
def remove_job(job_id: int):
    """删除岗位"""
    deleted = delete_job(job_id)

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail="岗位不存在",
        )

    return {
        "success": True,
        "message": "岗位删除成功",
    }


@router.post("/jobs/{job_id}/match")
def match_saved_job(job_id: int):
    """计算已保存岗位与求职档案的匹配度"""

    job = get_job(job_id)

    if not job:
        raise HTTPException(
            status_code=404,
            detail="岗位不存在",
        )

    with get_db() as conn:
        row = conn.execute(
            """
            SELECT *
            FROM candidate_profiles
            ORDER BY id DESC
            LIMIT 1
            """
        ).fetchone()

    if not row:
        raise HTTPException(
            status_code=400,
            detail="请先创建求职档案",
        )

    profile = dict(row)

    try:
        profile["skills"] = json.loads(
            profile.get("skills") or "[]"
        )
    except (ValueError, TypeError):
        profile["skills"] = []

    result = calculate_match(profile, job)

    return {
        "success": True,
        "data": result,
    }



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


@router.post("/match/batch")
def match_jobs_batch(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    city: str = Query(default=""),
    source: str = Query(default=""),
    keyword: str = Query(default=""),
    recommendation: str = Query(default=""),
):
    """批量匹配已保存岗位，并按匹配分数排序"""

    # 1. 查询求职者档案
    with get_db() as conn:
        row = conn.execute("""
            SELECT *
            FROM candidate_profiles
            ORDER BY id DESC
            LIMIT 1
        """).fetchone()

    if not row:
        raise HTTPException(
            status_code=400,
            detail="请先创建求职档案"
        )

    profile = dict(row)

    try:
        profile["skills"] = json.loads(
            profile.get("skills") or "[]"
        )
    except (ValueError, TypeError):
        profile["skills"] = []

    # 2. 校验推荐等级
    allowed_recommendations = {
        "强烈推荐",
        "建议考虑",
        "可以尝试",
        "暂不推荐",
    }

    if recommendation and recommendation not in allowed_recommendations:
        raise HTTPException(
            status_code=422,
            detail="无效的推荐等级"
        )

    # 3. 查询全部符合条件的岗位
    # 每次最多查询 200 条，循环读取，保证全局排序正确
    jobs = []
    query_page = 1
    query_page_size = 200

    while True:
        result = list_jobs(
            page=query_page,
            page_size=query_page_size,
            city=city,
            source=source,
            keyword=keyword,
        )

        jobs.extend(result["data"])

        if len(jobs) >= result["total"]:
            break

        query_page += 1

    # 4. 批量计算匹配结果
    matched_jobs = []

    for job in jobs:
        match_result = calculate_match(profile, job)

        # 保留岗位 ID，方便后续收藏和投递管理
        match_result["job_id"] = job.get("id")

        matched_jobs.append(match_result)

    # 5. 按匹配分数降序排列
    matched_jobs.sort(
        key=lambda item: item["match_score"],
        reverse=True
    )

    # 6. 统计全部匹配结果
    total_matched = len(matched_jobs)

    average_score = (
        sum(item["match_score"] for item in matched_jobs)
        / total_matched
        if total_matched else 0
    )

    recommendation_counts = {
        level: sum(
            1 for item in matched_jobs
            if item["recommendation"] == level
        )
        for level in allowed_recommendations
    }

    # 7. 按推荐等级筛选
    filtered_jobs = matched_jobs

    if recommendation:
        filtered_jobs = [
            item for item in matched_jobs
            if item["recommendation"] == recommendation
        ]

    # 8. 对排序和筛选后的结果分页
    total = len(filtered_jobs)
    start = (page - 1) * page_size
    end = start + page_size

    page_data = filtered_jobs[start:end]

    return {
        "success": True,
        "data": page_data,
        "pagination": {
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": (
                (total + page_size - 1) // page_size
            ),
        },
        "statistics": {
            "total_matched": total_matched,
            "average_match_score": round(average_score, 2),
            "recommendation_counts": recommendation_counts,
        },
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



@router.post("/collect")
async def collect_jobs(payload: CollectionTaskInput):
    """创建岗位采集任务并提交后台执行。"""

    # 1. 创建持久化任务，获得唯一 task_id
    task_id = create_task(payload)

    try:
        # 2. 提交后台执行
        task_manager.submit(
            CollectionService.execute_task,
            task_id,
            payload,
        )
    except Exception as exc:
        # 3. 提交失败时，避免任务永久停留在 pending
        fail_task(task_id, exc)
        raise HTTPException(
            status_code=503,
            detail=f"采集任务提交失败：{str(exc)}",
        )

    # 4. 立即返回，不等待采集完成
    return {
        "success": True,
        "message": "采集任务已提交",
        "data": {
            "task_id": task_id,
            "platform": payload.platform,
            "keyword": payload.keyword,
            "city": payload.city,
            "max_pages": payload.max_pages,
            "status": "pending",
        },
    }


@router.get("/collect/platforms")
def list_collection_platforms():
    """查询已注册的岗位采集平台"""
    return {
        "success": True,
        "data": CollectorRegistry.list_platforms(),
    }


@router.get("/collect/tasks")
def query_collection_tasks(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    status: str = Query(default=""),
    platform: str = Query(default=""),
):
    """分页查询采集任务历史"""

    result = list_tasks(
        page=page,
        page_size=page_size,
        status=status,
        platform=platform,
    )

    return {
        "success": True,
        **result,
    }


@router.get("/collect/tasks/{task_id}")
def query_collection_task_detail(task_id: str):
    """查询采集任务详情"""

    task = get_task(task_id)

    if not task:
        raise HTTPException(
            status_code=404,
            detail="采集任务不存在",
        )

    return {
        "success": True,
        "data": task,
    }
