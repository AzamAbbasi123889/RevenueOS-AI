from __future__ import annotations

from typing import Any, Literal
from pydantic import BaseModel, Field, HttpUrl


class EvidenceItem(BaseModel):
    statement: str = Field(min_length=1, max_length=1200)
    source_url: HttpUrl | None = None
    source_title: str | None = Field(default=None, max_length=300)
    confidence: float = Field(ge=0, le=1)
    evidence_type: Literal["verified", "inferred", "unverified"] = "verified"


class AgentOutput(BaseModel):
    agent_key: str
    status: Literal["completed", "needs_review", "blocked", "failed"]
    summary: str = Field(max_length=4000)
    data: dict[str, Any] = Field(default_factory=dict)
    evidence: list[EvidenceItem] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    prompt_version: str = "v1"
    model: str | None = None


class LeadQualificationEvidence(BaseModel):
    icp_match: float = Field(ge=0, le=25)
    intent_signals: float = Field(ge=0, le=20)
    pain_points: float = Field(ge=0, le=15)
    hiring_activity: float = Field(ge=0, le=10)
    technology_compatibility: float = Field(ge=0, le=10)
    decision_maker_availability: float = Field(ge=0, le=10)
    contact_verification: float = Field(ge=0, le=5)
    data_freshness: float = Field(ge=0, le=5)
    evidence: list[EvidenceItem] = Field(default_factory=list)
