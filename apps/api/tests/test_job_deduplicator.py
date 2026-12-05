
from app.agent.jobhunter.tools.job_deduplicator import (
    normalize_url,
    generate_job_hash,
    is_duplicate,
    prepare_job,
)


def test_duplicate_by_platform_id():

    job1 = {
        "source": "boss",
        "platform_job_id": "123456",
        "company": "测试科技",
        "title": "Python开发",
    }

    job2 = {
        "source": "boss",
        "platform_job_id": "123456",
        "company": "另一家公司",
        "title": "Java开发",
    }

    assert is_duplicate(job1, job2)


def test_different_source_same_platform_id():

    job1 = {
        "source": "boss",
        "platform_job_id": "123456",
        "company": "测试科技",
        "title": "Python开发",
    }

    job2 = {
        "source": "other",
        "platform_job_id": "123456",
        "company": "测试科技",
        "title": "Python开发",
    }

    assert not (
        is_duplicate(job1, job2)
    )


def test_duplicate_by_url():

    job1 = {
        "source": "boss",
        "url": "https://example.com/job/123?utm_source=test",
        "company": "测试科技",
        "title": "Python开发",
    }

    job2 = {
        "source": "boss",
        "url": "https://example.com/job/123",
        "company": "其他公司",
        "title": "Java开发",
    }

    assert is_duplicate(job1, job2)


def test_duplicate_by_content():

    job1 = {
        "company": "测试科技",
        "title": "Python开发工程师",
        "city": "上海",
        "description": "负责 Python 后端开发",
    }

    job2 = {
        "company": " 测试科技 ",
        "title": "Python开发工程师",
        "city": "上海",
        "description": "负责 Python 后端开发",
    }

    assert is_duplicate(job1, job2)


def test_generate_hash():

    job = {
        "company": "测试科技",
        "title": "Python开发",
        "city": "上海",
        "description": "负责后端开发",
    }

    hash1 = generate_job_hash(job)
    hash2 = generate_job_hash(job)

    assert hash1 == hash2
    assert len(hash1) == 64


def test_prepare_job():

    job = {
        "company": "测试科技",
        "title": "Python开发",
        "city": "上海",
        "description": "负责后端开发",
    }

    result = prepare_job(job)

    assert result["job_hash"]
    assert len(result["job_hash"]) == 64


if __name__ == "__main__":
    test_duplicate_by_platform_id()
    test_different_source_same_platform_id()
    test_duplicate_by_url()
    test_duplicate_by_content()
    test_generate_hash()
    test_prepare_job()

    print("岗位去重测试全部通过！")
