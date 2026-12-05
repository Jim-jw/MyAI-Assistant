
from app.agent.jobhunter.tools.job_parser import normalize_job


def test_normalize_job():

    raw = {
        "company_name": "测试科技有限公司",
        "position_name": "Python后端开发工程师",
        "salary_desc": "15-25K",
        "work_city": "上海",
        "work_year": "1-3年",
        "degree": "本科",
        "skills": ["Python", "FastAPI", "MySQL"],
        "job_description": "负责后端 API 开发"
    }

    result = normalize_job(raw)

    assert result["company"] == "测试科技有限公司"
    assert result["title"] == "Python后端开发工程师"
    assert result["city"] == "上海"
    assert result["salary"] == "15-25K"
    assert "Python" in result["required_skills"]

    print("岗位标准化测试通过！")


if __name__ == "__main__":
    test_normalize_job()
