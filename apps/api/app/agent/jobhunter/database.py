
import os
import sqlite3
from pathlib import Path
from contextlib import contextmanager

DB_PATH = Path(
    os.getenv(
        "JOBHUNTER_DB_PATH",
        "data/jobhunter/jobhunter.db"
    )
)


def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(str(DB_PATH)) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS candidate_profiles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                skills TEXT NOT NULL,
                experience_years REAL DEFAULT 0,
                education TEXT DEFAULT '',
                city TEXT DEFAULT '',
                salary_min INTEGER DEFAULT 0,
                salary_max INTEGER DEFAULT 0,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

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
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS applications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_id INTEGER NOT NULL,
                status TEXT DEFAULT 'pending',
                applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(job_id)
            )
        """)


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

        # 兼容已有 candidate_profiles 数据库
        columns = {
            row[1]
            for row in conn.execute(
                "PRAGMA table_info(candidate_profiles)"
            ).fetchall()
        }

        if "target_roles" not in columns:
            conn.execute("""
                ALTER TABLE candidate_profiles
                ADD COLUMN target_roles TEXT DEFAULT '[]'
            """)

        if "career_summary" not in columns:
            conn.execute("""
                ALTER TABLE candidate_profiles
                ADD COLUMN career_summary TEXT DEFAULT ''
            """)

        conn.commit()


@contextmanager
def get_db():
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row

    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
