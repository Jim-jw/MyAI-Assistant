
import json
import uuid

from app.agent.jobhunter.database import get_db


def create_task(task_input):
    """创建采集任务，初始状态为 pending"""
    task_id = str(uuid.uuid4())

    with get_db() as conn:
        conn.execute(
            """
            INSERT INTO collection_tasks (
                task_id,
                platform,
                keyword,
                city,
                max_pages,
                status
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                task_id,
                task_input.platform,
                task_input.keyword,
                task_input.city,
                task_input.max_pages,
                "pending"
            )
        )

    return task_id


def start_task(task_id):
    """将任务标记为运行中"""
    with get_db() as conn:
        conn.execute(
            """
            UPDATE collection_tasks
            SET status = 'running',
                current_page = 0,
                total_pages = max_pages,
                progress = 0,
                progress_message = '正在初始化采集器',
                started_at = CURRENT_TIMESTAMP,
                updated_at = CURRENT_TIMESTAMP
            WHERE task_id = ?
            """,
            (task_id,)
        )


def update_task_progress(
    task_id,
    current_page,
    total_pages,
    progress,
    progress_message,
):
    """更新采集任务执行进度。"""

    with get_db() as conn:
        conn.execute(
            """
            UPDATE collection_tasks
            SET current_page = ?,
                total_pages = ?,
                progress = ?,
                progress_message = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE task_id = ?
              AND status = 'running'
            """,
            (
                current_page,
                total_pages,
                progress,
                progress_message,
                task_id,
            )
        )

def complete_task(task_id, result):
    """保存任务执行结果及最终进度。"""
    errors = getattr(result, "errors", []) or []

    status = (
        result.status.value
        if hasattr(result.status, "value")
        else result.status
    )

    if status == "completed":
        progress_message = "采集任务执行完成"
    elif status == "partial":
        progress_message = "采集任务执行完成，部分岗位保存失败"
    else:
        progress_message = "采集任务执行失败"

    with get_db() as conn:
        conn.execute(
            """
            UPDATE collection_tasks
            SET status = ?,
                total_collected = ?,
                saved_count = ?,
                duplicate_count = ?,
                failed_count = ?,
                errors_json = ?,
                progress = CASE
                    WHEN ? IN ('completed', 'partial') THEN 100
                    ELSE progress
                END,
                progress_message = CASE
                    WHEN ? IN ('completed', 'partial') THEN ?
                    ELSE progress_message
                END,
                finished_at = CURRENT_TIMESTAMP,
                updated_at = CURRENT_TIMESTAMP
            WHERE task_id = ?
            """,
            (
                status,
                result.total_collected,
                result.saved_count,
                result.duplicate_count,
                result.failed_count,
                json.dumps(errors, ensure_ascii=False),
                status,
                status,
                progress_message,
                task_id,
            )
        )


def fail_task(task_id, error):
    """记录任务异常，保留最后一次有效进度。"""
    error_message = str(error)

    with get_db() as conn:
        conn.execute(
            """
            UPDATE collection_tasks
            SET status = 'failed',
                errors_json = ?,
                progress_message = ?,
                finished_at = CURRENT_TIMESTAMP,
                updated_at = CURRENT_TIMESTAMP
            WHERE task_id = ?
            """,
            (
                json.dumps([error_message], ensure_ascii=False),
                "任务执行失败：" + error_message,
                task_id,
            )
        )


def get_task(task_id):
    """查询单个任务详情"""
    with get_db() as conn:
        row = conn.execute(
            """
            SELECT *
            FROM collection_tasks
            WHERE task_id = ?
            """,
            (task_id,)
        ).fetchone()

    if row is None:
        return None

    task = dict(row)
    task["errors"] = json.loads(task.pop("errors_json") or "[]")

    return task


def list_tasks(page=1, page_size=20, status=None, platform=None):
    """分页查询采集任务"""
    conditions = []
    params = []

    if status:
        conditions.append("status = ?")
        params.append(status)

    if platform:
        conditions.append("platform = ?")
        params.append(platform)

    where_clause = (
        "WHERE " + " AND ".join(conditions)
        if conditions else ""
    )

    with get_db() as conn:
        total = conn.execute(
            "SELECT COUNT(*) FROM collection_tasks " + where_clause,
            params
        ).fetchone()[0]

        offset = (page - 1) * page_size

        rows = conn.execute(
            """
            SELECT *
            FROM collection_tasks
            {}
            ORDER BY created_at DESC
            LIMIT ? OFFSET ?
            """.format(where_clause),
            params + [page_size, offset]
        ).fetchall()

    data = []

    for row in rows:
        task = dict(row)
        task["errors"] = json.loads(task.pop("errors_json") or "[]")
        data.append(task)

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "data": data
    }


def fail_interrupted_tasks():
    """服务重启时，将上次遗留的未完成任务标记为失败。"""
    error_message = "服务重启，任务未能继续执行"

    with get_db() as conn:
        cursor = conn.execute(
            """
            UPDATE collection_tasks
            SET
                status = 'failed',
                errors_json = ?,
                finished_at = CURRENT_TIMESTAMP,
                updated_at = CURRENT_TIMESTAMP
            WHERE status IN ('pending', 'running')
            """,
            (json.dumps([error_message], ensure_ascii=False),),
        )

        return cursor.rowcount
