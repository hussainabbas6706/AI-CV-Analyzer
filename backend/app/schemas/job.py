from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class RequirementInput(BaseModel):
    requirement_text: str = Field(min_length=1, max_length=2000)
    requirement_type: str = Field(min_length=1, max_length=50)
    importance: str = Field(pattern="^(mandatory|preferred)$")


class CriteriaInput(BaseModel):
    minimum_years_experience: int = Field(default=0, ge=0)
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    education: str | None = Field(default=None, max_length=1000)
    other_requirements: list[RequirementInput] = Field(default_factory=list)
    not_required: list[str] = Field(default_factory=list)


class JobCreate(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    description: str | None = Field(default=None, max_length=5000)
    criteria: CriteriaInput


class JobUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=300)
    description: str | None = Field(default=None, max_length=5000)
    criteria: CriteriaInput | None = None


class RequirementResponse(BaseModel):
    public_id: UUID
    requirement_text: str
    requirement_type: str
    importance: str


class CriteriaResponse(BaseModel):
    public_id: UUID
    version: int
    criteria: dict
    is_active: bool
    requirements: list[RequirementResponse]


class JobResponse(BaseModel):
    public_id: UUID
    title: str
    description: str | None
    status: str
    created_at: datetime
    updated_at: datetime
    criteria: CriteriaResponse | None = None
