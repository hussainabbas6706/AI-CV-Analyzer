from pydantic import BaseModel, Field


class RequirementResult(BaseModel):
    requirement_text: str
    importance: str
    status: str = Field(pattern="^(matched|partial|missing)$")
    evidence: str
    reasoning: str
    score: float = Field(ge=0, le=1)


class CandidateAnalysis(BaseModel):
    candidate_name: str | None = None
    candidate_email: str | None = None
    candidate_phone: str | None = None
    extracted_data: dict
    match_score: float = Field(ge=0, le=100)
    requirement_results: list[RequirementResult]
    reasoning_summary: str
    score_breakdown: dict


class AnalysisResponse(BaseModel):
    public_id: str
    score: float | None
    structured_output: dict
    explanation: str | None
    created_at: str | None = None
