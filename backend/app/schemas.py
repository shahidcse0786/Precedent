
from typing import Literal
from pydantic import BaseModel, Field


# Review request

class ReviewRequest(BaseModel):
    repo_id: str
    pr_title: str
    diff_text: str
    author: str = ""
    source: str = "web"


# Fix verification

class VerificationResult(BaseModel):
    passed: bool
    checks: list[str] = Field(default_factory=list)


# Proposed fix

class Fix(BaseModel):
    fix_id: str
    rank: int
    confidence: float
    title: str
    rationale: str
    avoids_precedents: list[str] = Field(default_factory=list)
    introduces_risk: list[str] = Field(default_factory=list)
    apply_diff: str = ""
    verification: VerificationResult
    estimated_effort: str = ""
    files_touched: list[str] = Field(default_factory=list)


# Review response

class ReviewResponse(BaseModel):
    review_id: str
    verdict: str
    confidence: float
    risk_summary: str
    violated_precedents: list[str] = Field(default_factory=list)
    flaky_test_warnings: list[str] = Field(default_factory=list)
    citation_quotes: list[str] = Field(default_factory=list)
    fixes: list[Fix] = Field(default_factory=list)


# Outcome feedback

class OutcomeRequest(BaseModel):
    review_id: str
    event_type: Literal[
        "incident",
        "rejected",
        "override",
        "ci_flake"
    ]
    rationale: str = ""
    affected_module: str = ""


# Fix actions

class FixActionRequest(BaseModel):
    review_id: str
    fix_id: str


class FixRejectRequest(FixActionRequest):
    rationale: str


# Demo controls

class DemoSeedRequest(BaseModel):
    phase: Literal["incidents", "migration"]


# General response

class MessageResponse(BaseModel):
    message: str
    success: bool = True
