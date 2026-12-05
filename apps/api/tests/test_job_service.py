
import tempfile
from pathlib import Path

from app.agent.jobhunter import database
from app.agent.jobhunter.services.job_service import (
    save_job,
    save_jobs,
    get_job,
    list_jobs,
    delete_job,
    get_job_statistics,
)


def reset_test_db():
    """创建独立的临时测试数据库。"""
    temp_dir = tempfile.TemporaryDirectory()
    db_path = Path(temp_dir.name) / "test_jobhunter.db"

    original_path = database.DB_PATH
    database.DB_PATH = db_path
    database.init_db()

    return temp_dir, original_path


def restore_db(temp_dir, original_path):
    database.DB_PATH = original_path
    temp_dir.cleanup()


def test_save_and_get_job():
    temp_dir, original_path = reset_test_db()

    try:
        result = save_job({
            "company": "测试科技",
            "title": "Python开发工程师",
            "city": "上海",
            "salary": "15K-25K",
            "required_skills": ["Python", "FastAPI"],
        })

        assert result["saved"] is True

        job = get_job(result["job_id"])

        assert job is not None
        assert job["company"] == "测试科技"
        assert job["title"] == "Python开发工程师"
        assert job["required_skills"] == ["Python", "FastAPI"]

    finally:
        restore_db(temp_dir, original_path)


def test_duplicate_job():
    temp_dir, original_path = reset_test_db()

    try:
        job = {
            "company": "测试科技",
            "title": "Python开发工程师",
            "city": "上海",
            "description": "负责后端开发",
        }

        first = save_job(job)
        second = save_job(job)

        assert first["saved"] is True
        assert second["duplicate"] is True
        assert second["saved"] is False

    finally:
        restore_db(temp_dir, original_path)


def test_batch_save():
    temp_dir, original_path = reset_test_db()

    try:
        jobs = [
            {
                "company": "A科技",
                "title": "Python工程师",
                "city": "上海",
            },
            {
                "company": "B科技",
                "title": "Java工程师",
                "city": "北京",
            },
            {
                "company": "A科技",
                "title": "Python工程师",
                "city": "上海",
            },
        ]

        result = save_jobs(jobs)

        assert result["total"] == 3
        assert result["saved_count"] == 2
        assert result["duplicate_count"] == 1
        assert result["failed_count"] == 0

    finally:
        restore_db(temp_dir, original_path)


def test_list_jobs():
    temp_dir, original_path = reset_test_db()

    try:
        save_jobs([
            {
                "company": "上海科技",
                "title": "Python工程师",
                "city": "上海",
                "source": "manual",
            },
            {
                "company": "北京科技",
                "title": "Java工程师",
                "city": "北京",
                "source": "boss",
            },
        ])

        result = list_jobs(page=1, page_size=10)

        assert result["total"] == 2
        assert len(result["data"]) == 2

        shanghai = list_jobs(city="上海")

        assert shanghai["total"] == 1
        assert shanghai["data"][0]["city"] == "上海"

    finally:
        restore_db(temp_dir, original_path)


def test_delete_job():
    temp_dir, original_path = reset_test_db()

    try:
        result = save_job({
            "company": "删除测试公司",
            "title": "测试岗位",
        })

        job_id = result["job_id"]

        assert delete_job(job_id) is True
        assert get_job(job_id) is None
        assert delete_job(job_id) is False

    finally:
        restore_db(temp_dir, original_path)


def test_job_statistics():
    temp_dir, original_path = reset_test_db()

    try:
        save_jobs([
            {
                "company": "A科技",
                "title": "Python工程师",
                "city": "上海",
                "source": "boss",
            },
            {
                "company": "B科技",
                "title": "Java工程师",
                "city": "北京",
                "source": "manual",
            },
        ])

        stats = get_job_statistics()

        assert stats["total"] == 2
        assert len(stats["by_source"]) == 2
        assert len(stats["by_city"]) == 2

    finally:
        restore_db(temp_dir, original_path)


if __name__ == "__main__":
    test_save_and_get_job()
    test_duplicate_job()
    test_batch_save()
    test_list_jobs()
    test_delete_job()
    test_job_statistics()

    print("岗位数据服务集成测试全部通过！")
