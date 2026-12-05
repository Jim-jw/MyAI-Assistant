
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
                started_at = CURRENT_TIMESTAMP,
                updated_at = CURRENT_TIMESTAMP
            WHERE task_id = ?
            """,
            (task_id,)
        )


def complete_task(task_id, result):
    """保存任务执行结果"""
    errors = getattr(result, "errors", []) or []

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
                finished_at = CURRENT_TIMESTAMP,
                updated_at = CURRENT_TIMESTAMP
            WHERE task_id = ?
            """,
            (
                result.status.value if hasattr(result.status, "value") else result.status,
                result.total_collected,
                result.saved_count,
                result.duplicate_count,
                result.failed_count,
                json.dumps(errors, ensure_ascii=False),
                task_id
            )
        )


def fail_task(task_id, error):
    """记录任务异常"""
    with get_db() as conn:
        conn.execute(
            """
            UPDATE collection_tasks
            SET status = 'failed',
                errors_json = ?,
                finished_at = CURRENT_TIMESTAMP,
                updated_at = CURRENT_TIMESTAMP
            WHERE task_id = ?
            """,
            (
                json.dumps([str(error)], ensure_ascii=False),
                task_id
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
