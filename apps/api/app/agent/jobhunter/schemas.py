
from typing import List, Optional
from pydantic import BaseModel, Field, ConfigDict


class BaseSchema(BaseModel):
    """统一数据模型配置"""

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="ignore"
    )


class CandidateProfile(BaseSchema):
    name: str
    skills: List[str] = Field(default_factory=list)
    experience_years: float = 0
    education: str = ""
    city: str = ""
    salary_min: int = 0
    salary_max: int = 0
    target_roles: List[str] = Field(default_factory=list)
    career_summary: str = ""


class JobInput(BaseSchema):
    company: str
    title: str
    description: str = ""
    required_skills: List[str] = Field(default_factory=list)
    salary: str = ""
    source: str = "manual"
    url: str = ""

    platform_job_id: str = ""
    city: str = ""
    experience: str = ""
    education: str = ""
    company_size: str = ""
    industry: str = ""
    job_hash: str = ""
    match_score: float = 0


class JobSearchRequest(BaseSchema):
    keywords: List[str] = Field(default_factory=list)
    city: str = ""
    salary_min: Optional[int] = None
    salary_max: Optional[int] = None
    experience: str = ""
    education: str = ""
    company_size: str = ""
    industry: str = ""
    limit: int = Field(default=50, ge=1, le=200)


class JobSearchHistory(BaseSchema):
    id: Optional[int] = None
    keywords: str = ""
    city: str = ""
    source: str = "boss"
    search_status: str = "pending"
    result_count: int = 0
    error_message: str = ""
    created_at: Optional[str] = None
    finished_at: Optional[str] = None


class JobMatchResult(BaseSchema):
    company: str
    title: str
    match_score: float
    matched_skills: List[str] = Field(default_factory=list)
    missing_skills: List[str] = Field(default_factory=list)
    recommendation: str


class JobSearchResult(BaseSchema):
    success: bool = True
    total: int = 0
    data: List[JobInput] = Field(default_factory=list)


class JobDetail(BaseSchema):
    id: int
    company: str
    title: str
    description: str = ""
    required_skills: List[str] = Field(default_factory=list)
    salary: str = ""
    source: str = "manual"
    url: str = ""
    platform_job_id: str = ""
    city: str = ""
    experience: str = ""
    education: str = ""
    company_size: str = ""
    industry: str = ""
    match_score: float = 0
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class JobBatchInput(BaseSchema):
    """批量岗位保存请求"""
    jobs: List[JobInput] = Field(
        min_length=1,
        max_length=200
    )


class JobListResponse(BaseSchema):
    """岗位分页响应"""
    success: bool = True
    total: int = 0
    page: int = 1
    page_size: int = 20
    data: List[JobDetail] = Field(default_factory=list)
