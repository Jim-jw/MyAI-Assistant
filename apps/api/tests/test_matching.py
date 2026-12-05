
from app.agent.jobhunter.matching import (
    calculate_match,
    parse_experience,
    parse_salary,
)


def test_parse_experience():
    assert parse_experience("1-3年") == 1
    assert parse_experience("3年以上") == 3
    assert parse_experience("经验不限") == 0


def test_parse_salary():
    assert parse_salary("15K-25K") == (15, 25)
    assert parse_salary("15000-25000元") == (15, 25)


def test_full_match():

    profile = {
        "skills": ["Python", "FastAPI", "MySQL"],
        "experience_years": 3,
        "education": "本科",
        "city": "上海",
        "salary_min": 15000,
        "salary_max": 25000
    }

    job = {
        "company": "测试科技",
        "title": "Python开发工程师",
        "required_skills": ["Python", "FastAPI"],
        "experience": "1-3年",
        "education": "本科",
        "city": "上海",
        "salary": "15K-25K"
    }

    result = calculate_match(profile, job)

    assert result["match_score"] == 100
    assert result["recommendation"] == "强烈推荐"


def test_missing_information():

    profile = {
        "skills": ["Python"],
        "experience_years": 2,
        "education": "",
        "city": "",
        "salary_min": 0,
        "salary_max": 0
    }

    job = {
        "company": "测试科技",
        "title": "Python开发",
        "required_skills": ["Python", "Java"]
    }

    result = calculate_match(profile, job)

    assert result["match_score"] == 50
    assert result["matched_skills"] == ["python"]
    assert result["missing_skills"] == ["java"]


if __name__ == "__main__":
    test_parse_experience()
    test_parse_salary()
    test_full_match()
    test_missing_information()

    print("岗位匹配算法测试全部通过！")
