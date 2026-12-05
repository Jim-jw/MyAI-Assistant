
import os
import sqlite3

from pathlib import Path
from contextlib import contextmanager


# 数据库路径
BASE_DIR = Path(__file__).resolve().parents[5]

DB_PATH = Path(
    os.getenv(
        "JOBHUNTER_DB_PATH",
        str(BASE_DIR / "data/jobhunter/jobhunter.db")
    )
)


def init_db():
    """初始化数据库及执行安全迁移"""

    DB_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with sqlite3.connect(str(DB_PATH)) as conn:

        conn.execute("PRAGMA foreign_keys = ON")

        # 1. 求职者档案
        conn.execute("""
            CREATE TABLE IF NOT EXISTS candidate_profiles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                skills TEXT NOT NULL DEFAULT '[]',
                experience_years REAL DEFAULT 0,
                education TEXT DEFAULT '',
                city TEXT DEFAULT '',
                salary_min INTEGER DEFAULT 0,
                salary_max INTEGER DEFAULT 0,
                target_roles TEXT DEFAULT '[]',
                career_summary TEXT DEFAULT '',
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # 2. 岗位信息
        conn.execute("""
            CREATE TABLE IF NOT EXISTS jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                company TEXT NOT NULL,
                title TEXT NOT NULL,
                description TEXT DEFAULT '',
                required_skills TEXT DEFAULT '[]',
                salary TEXT DEFAULT '',
                source TEXT DEFAULT 'manual',
                url TEXT DEFAULT '',
                platform_job_id TEXT DEFAULT '',
                city TEXT DEFAULT '',
                experience TEXT DEFAULT '',
                education TEXT DEFAULT '',
                company_size TEXT DEFAULT '',
                industry TEXT DEFAULT '',
                job_hash TEXT DEFAULT '',
                match_score REAL DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # 3. 投递记录
        conn.execute("""
            CREATE TABLE IF NOT EXISTS applications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_id INTEGER NOT NULL,
                status TEXT DEFAULT 'pending',
                applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(job_id)
            )
        """)

        # 4. 简历分析记录
        conn.execute("""
            CREATE TABLE IF NOT EXISTS resume_analyses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                analysis_json TEXT NOT NULL,
                provider TEXT DEFAULT '',
                model TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # 5. 岗位搜索历史
        conn.execute("""
            CREATE TABLE IF NOT EXISTS job_search_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                keywords TEXT DEFAULT '',
                city TEXT DEFAULT '',
                source TEXT DEFAULT 'boss',
                search_status TEXT DEFAULT 'pending',
                result_count INTEGER DEFAULT 0,
                error_message TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                finished_at TIMESTAMP
            )
        """)


        # 6. 岗位采集任务
        conn.execute("""
            CREATE TABLE IF NOT EXISTS collection_tasks (
                task_id TEXT PRIMARY KEY,
                platform TEXT NOT NULL,
                keyword TEXT NOT NULL,
                city TEXT DEFAULT '',
                max_pages INTEGER DEFAULT 1,
                status TEXT NOT NULL DEFAULT 'pending',
                total_collected INTEGER DEFAULT 0,
                saved_count INTEGER DEFAULT 0,
                duplicate_count INTEGER DEFAULT 0,
                failed_count INTEGER DEFAULT 0,
                errors_json TEXT DEFAULT '[]',
                started_at TIMESTAMP,
                finished_at TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # 7. 兼容旧版 jobs 表
        existing_columns = {
            row[1]
            for row in conn.execute(
                "PRAGMA table_info(jobs)"
            ).fetchall()
        }

        new_columns = {
            "platform_job_id": "TEXT DEFAULT ''",
            "city": "TEXT DEFAULT ''",
            "experience": "TEXT DEFAULT ''",
            "education": "TEXT DEFAULT ''",
            "company_size": "TEXT DEFAULT ''",
            "industry": "TEXT DEFAULT ''",
            "job_hash": "TEXT DEFAULT ''",
            "match_score": "REAL DEFAULT 0",
            "updated_at": "TIMESTAMP DEFAULT CURRENT_TIMESTAMP"
        }

        for column, definition in new_columns.items():

            if column not in existing_columns:
                conn.execute(
                    "ALTER TABLE jobs ADD COLUMN {} {}".format(
                        column,
                        definition
                    )
                )

        # 8. 兼容旧版 candidate_profiles 表
        profile_columns = {
            row[1]
            for row in conn.execute(
                "PRAGMA table_info(candidate_profiles)"
            ).fetchall()
        }

        profile_new_columns = {
            "target_roles": "TEXT DEFAULT '[]'",
            "career_summary": "TEXT DEFAULT ''"
        }

        for column, definition in profile_new_columns.items():

            if column not in profile_columns:
                conn.execute(
                    "ALTER TABLE candidate_profiles ADD COLUMN {} {}".format(
                        column,
                        definition
                    )
                )


        # 9. 兼容旧版 collection_tasks 表
        task_columns = {
            row[1]
            for row in conn.execute(
                "PRAGMA table_info(collection_tasks)"
            ).fetchall()
        }

        task_new_columns = {
            "current_page": "INTEGER DEFAULT 0",
            "total_pages": "INTEGER DEFAULT 0",
            "progress": "INTEGER DEFAULT 0",
            "progress_message": "TEXT DEFAULT '等待执行'",
        }

        for column, definition in task_new_columns.items():
            if column not in task_columns:
                conn.execute(
                    "ALTER TABLE collection_tasks ADD COLUMN {} {}".format(
                        column,
                        definition
                    )
                )

        # 10. 建立索引
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_jobs_city
            ON jobs(city)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_jobs_match_score
            ON jobs(match_score)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_jobs_hash
            ON jobs(job_hash)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_jobs_platform_id
            ON jobs(source, platform_job_id)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_search_history_created
            ON job_search_history(created_at)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_collection_tasks_created
            ON collection_tasks(created_at)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_collection_tasks_status
            ON collection_tasks(status)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_collection_tasks_platform
            ON collection_tasks(platform)
        """)

        conn.commit()


@contextmanager
def get_db():

    conn = sqlite3.connect(str(DB_PATH))

    conn.row_factory = sqlite3.Row

    conn.execute("PRAGMA foreign_keys = ON")

    try:
        yield conn
        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()
