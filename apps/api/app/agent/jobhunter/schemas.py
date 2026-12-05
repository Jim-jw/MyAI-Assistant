
from typing import List, Optional
from pydantic import BaseModel, Field


class CandidateProfile(BaseModel):
    name: str
    skills: List[str] = Field(default_factory=list)
    experience_years: float = 0
    education: str = ""
    city: str = ""
    salary_min: int = 0
    salary_max: int = 0


class JobInput(BaseModel):
    company: str
    title: str
    description: str = ""
    required_skills: List[str] = Field(default_factory=list)
    salary: str = ""
    source: str = "manual"
    url: str = ""


class JobMatchResult(BaseModel):
    company: str
    title: str
    match_score: float
    matched_skills: List[str]
    missing_skills: List[str]
    recommendation: str
