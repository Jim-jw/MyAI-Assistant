
import json
from typing import Any, Dict, List, Optional

from app.agent.jobhunter.database import get_db
from app.agent.jobhunter.tools.job_parser import normalize_job
from app.agent.jobhunter.tools.job_deduplicator import (
    prepare_job,
    is_duplicate,
)


def _decode_job(row) -> Dict[str, Any]:
    """将数据库岗位记录转换为 Python 字典。"""
    job = dict(row)

    try:
        skills = json.loads(job.get("required_skills") or "[]")
        job["required_skills"] = skills if isinstance(skills, list) else []
    except (ValueError, TypeError):
        job["required_skills"] = []

    return job


def _save_one(conn, raw_job: Dict[str, Any]) -> Dict[str, Any]:
    """在当前事务中保存一个岗位。"""
    job = prepare_job(normalize_job(raw_job))

    rows = conn.execute(
        "SELECT * FROM jobs"
    ).fetchall()

    # 检查数据库中是否已经存在相同岗位
    for row in rows:
        existing = _decode_job(row)

        if is_duplicate(job, existing):
            return {
                "success": True,
                "saved": False,
                "duplicate": True,
                "job_id": existing["id"],
                "company": job["company"],
                "title": job["title"],
                "message": "岗位已存在，跳过保存",
            }

    cursor = conn.execute(
        """
        INSERT INTO jobs (
            company, title, description, required_skills,
            salary, source, url, platform_job_id,
            city, experience, education, company_size,
            industry, job_hash, match_score
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            job["company"],
            job["title"],
            job["description"],
            json.dumps(job["required_skills"], ensure_ascii=False),
            job["salary"],
            job["source"],
            job["url"],
            job["platform_job_id"],
            job["city"],
            job["experience"],
            job["education"],
            job["company_size"],
            job["industry"],
            job["job_hash"],
            job["match_score"],
        ),
    )

    return {
        "success": True,
        "saved": True,
        "duplicate": False,
        "job_id": cursor.lastrowid,
        "company": job["company"],
        "title": job["title"],
        "message": "岗位保存成功",
    }


def save_job(raw_job: Dict[str, Any]) -> Dict[str, Any]:
    """保存单个岗位，自动标准化和去重。"""
    with get_db() as conn:
        return _save_one(conn, raw_job)


def save_jobs(raw_jobs: List[Dict[str, Any]]) -> Dict[str, Any]:
    """批量保存岗位，自动去重。"""
    results = []

    with get_db() as conn:
        for raw_job in raw_jobs:
            try:
                result = _save_one(conn, raw_job)
            except (ValueError, TypeError) as exc:
                result = {
                    "success": False,
                    "saved": False,
                    "duplicate": False,
                    "message": str(exc),
                }

            results.append(result)

    saved_count = sum(1 for item in results if item.get("saved"))
    duplicate_count = sum(
        1 for item in results if item.get("duplicate")
    )
    failed_count = sum(1 for item in results if not item.get("success"))

    return {
        "success": failed_count == 0,
        "total": len(raw_jobs),
        "saved_count": saved_count,
        "duplicate_count": duplicate_count,
        "failed_count": failed_count,
        "data": results,
    }


def get_job(job_id: int) -> Optional[Dict[str, Any]]:
    """根据岗位 ID 查询详情。"""
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM jobs WHERE id = ?",
            (job_id,),
        ).fetchone()

    return _decode_job(row) if row else None


def list_jobs(
    page: int = 1,
    page_size: int = 20,
    city: str = "",
    source: str = "",
    keyword: str = "",
) -> Dict[str, Any]:
    """分页查询岗位，支持城市、来源和关键词筛选。"""
    page = max(1, page)
    page_size = min(200, max(1, page_size))
    offset = (page - 1) * page_size

    conditions = []
    params = []

    if city:
        conditions.append("city = ?")
        params.append(city)

    if source:
        conditions.append("source = ?")
        params.append(source)

    if keyword:
        conditions.append("(title LIKE ? OR company LIKE ?)")
        params.extend([f"%{keyword}%", f"%{keyword}%"])

    where_sql = (
        " WHERE " + " AND ".join(conditions)
        if conditions else ""
    )

    with get_db() as conn:
        total = conn.execute(
            "SELECT COUNT(*) FROM jobs" + where_sql,
            params,
        ).fetchone()[0]

        rows = conn.execute(
            """
            SELECT * FROM jobs
            """
            + where_sql
            + " ORDER BY id DESC LIMIT ? OFFSET ?",
            params + [page_size, offset],
        ).fetchall()

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "data": [_decode_job(row) for row in rows],
    }


def delete_job(job_id: int) -> bool:
    """删除岗位，返回是否成功删除。"""
    with get_db() as conn:
        cursor = conn.execute(
            "DELETE FROM jobs WHERE id = ?",
            (job_id,),
        )

    return cursor.rowcount > 0


def get_job_statistics() -> Dict[str, Any]:
    """统计岗位总量、来源和城市分布。"""
    with get_db() as conn:
        total = conn.execute(
            "SELECT COUNT(*) FROM jobs"
        ).fetchone()[0]

        by_source = conn.execute(
            """
            SELECT source, COUNT(*) AS count
            FROM jobs
            GROUP BY source
            ORDER BY count DESC
            """
        ).fetchall()

        by_city = conn.execute(
            """
            SELECT city, COUNT(*) AS count
            FROM jobs
            WHERE city != ''
            GROUP BY city
            ORDER BY count DESC
            """
        ).fetchall()

    return {
        "total": total,
        "by_source": [dict(row) for row in by_source],
        "by_city": [dict(row) for row in by_city],
    }
