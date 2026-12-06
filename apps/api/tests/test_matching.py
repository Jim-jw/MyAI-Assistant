
from app.agent.jobhunter.matching import (
    calculate_match,
    parse_experience,
    parse_salary,
)


def test_parse_experience():
    assert parse_experience("1-3年") == 1
    assert parse_experience("3年以上") == 3
    assert parse_experience("经验不限") == 0

from app.agent.jobhunter.matching import normalize_education

def test_normalize_education():
    assert normalize_education("高中") == 1
    assert normalize_education("大专") == 2
    assert normalize_education("本科") == 3
    assert normalize_education("硕士") == 4
    assert normalize_education("硕士研究生") == 4
    assert normalize_education("博士") == 5
    assert normalize_education("博士研究生") == 5
    assert normalize_education("学历不限") == 0

def test_parse_salary():
    assert parse_salary("15K-25K") == (15, 25)
    assert parse_salary("15000-25000元") == (15, 25)
    # 万元格式
    assert parse_salary("1.5万-2万") == (15, 20)
    assert parse_salary("1.5-2万元") == (15, 20)

    # 单个薪资
    assert parse_salary("20K") == (20, 20)

    # 面议
    assert parse_salary("面议") is None
    
    assert parse_salary("20K以上") == (20, float("inf"))
    assert parse_salary("10K起") == (10, float("inf"))
    assert parse_salary("15-20K·13薪") == (15, 20)
    assert parse_salary("10K-15K/月") == (10, 15)


def test_match_explanation():
    profile = {
        "skills": ["Python"],
        "experience_years": 1,
        "education": "大专",
        "city": "杭州",
        "salary_min": 20000,
        "salary_max": 30000
    }

    job = {
        "company": "测试科技",
        "title": "Python开发工程师",
        "required_skills": ["Python", "Java"],
        "experience": "3年以上",
        "education": "本科",
        "city": "上海",
        "salary": "10K-15K"
    }

    result = calculate_match(profile, job)

    # 检查解释字段是否存在
    assert "advantages" in result
    assert "skill_gaps" in result
    assert "condition_gaps" in result
    assert "match_reasons" in result
    assert "application_advice" in result

    # 技能差距应与缺失技能一致
    assert result["skill_gaps"] == ["java"]

    # 应当识别出条件差距
    assert len(result["condition_gaps"]) > 0

    # 应当生成匹配理由和投递建议
    assert len(result["match_reasons"]) > 0
    assert isinstance(result["application_advice"], str)
    assert result["application_advice"]

def test_match_score_with_limited_information():
    profile = {
        "skills": ["Python"],
    }

    job = {
        "company": "测试科技",
        "title": "Python开发工程师",
        "required_skills": ["Python"],
    }

    result = calculate_match(profile, job)

    assert result["match_score"] < 100
    assert result["matched_skills"] == ["python"]

    assert result["match_score"] == 50
    assert result["raw_match_score"] == 100
    assert result["information_completeness"] == 50


def test_skill_alias_matching():
    profile = {
        "skills": ["Python", "MySQL数据库", "JS"],
        "experience_years": 3,
        "education": "本科",
        "city": "上海",
        "salary_min": 15000,
        "salary_max": 25000
    }

    job = {
        "company": "测试科技",
        "title": "Python开发工程师",
        "required_skills": [
            "python开发",
            "MySQL",
            "JavaScript"
        ],
        "experience": "1-3年",
        "education": "本科",
        "city": "上海",
        "salary": "15K-25K"
    }

    result = calculate_match(profile, job)

    assert result["matched_skills"] == [
        "javascript",
        "mysql",
        "python"
    ]

    assert result["missing_skills"] == []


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

    # assert result["match_score"] == 50
    # assert result["matched_skills"] == ["python"]
    # assert result["missing_skills"] == ["java"]
    assert result["match_score"] == 25
    assert result["raw_match_score"] == 50
    assert result["information_completeness"] == 50

    assert result["matched_skills"] == ["python"]
    assert result["missing_skills"] == ["java"]


if __name__ == "__main__":
    test_parse_experience()
    test_parse_salary()
    test_full_match()
    test_missing_information()

    print("岗位匹配算法测试全部通过！")


test_normalize_education()
test_skill_alias_matching()
test_match_score_with_limited_information()
test_match_explanation()