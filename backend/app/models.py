from pydantic import BaseModel, Field
from typing import List, Dict, Optional

class MatchRequest(BaseModel):
    resume_text: Optional[str] = Field(None, description="Raw text of resume")
    job_text: Optional[str] = Field(None, description="Raw text of job description")

class MatchResponse(BaseModel):
    similarity: float
    matched_skills: List[str]
    missing_skills: List[str]
    resume_keywords: Dict[str, int]
    job_keywords: Dict[str, int]

class CoverLetterRequest(BaseModel):
    candidate_name: str = "Candidate"
    role: str
    company: str
    resume_text: str
    job_text: str

class CoverLetterResponse(BaseModel):
    letter: str
