
import json
import re
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Repository, PullRequest, ReviewAudit, FixHistory
from app.schemas import ReviewRequest, ReviewResponse
from app.groq_runner import run_tool_reasoning, generate_structured_verdict
from app.fix_engine import generate_verified_fixes

router = APIRouter(prefix="/api", tags=["PR Review"])


def has_banned_sync_http_in_async_route(diff_text: str) -> bool:
    """Detect newly added synchronous requests calls in async router code."""

    sections = re.split(
        r"(?=^diff --git )",
        diff_text,
        flags=re.MULTILINE,
    )

    for section in sections:
        header = re.search(
            r"^diff --git a/.+ b/(.+)$",
            section,
            flags=re.MULTILINE,
        )

        if not header:
            continue

        file_path = header.group(1).strip()

        # This guard applies to FastAPI router files, not worker modules.
        if "/routers/" not in file_path.replace("\\", "/"):
            continue

        has_async_route = bool(
            re.search(r"\basync\s+def\s+\w+", section)
        )

        has_new_sync_request = bool(
            re.search(
                r"^\+.*\brequests\.(get|post|put|patch|delete|request)\s*\(",
                section,
                flags=re.MULTILINE,
            )
        )

        if has_async_route and has_new_sync_request:
            return True

    return False


@router.post("/review", response_model=ReviewResponse)
async def review_pull_request(
    request: ReviewRequest,
    db: Session = Depends(get_db),
):
    try:
        repository = (
            db.query(Repository)
            .filter(Repository.repo_id == request.repo_id)
            .first()
        )

        if not repository:
            repository = Repository(
                repo_id=request.repo_id,
                name=request.repo_id,
            )
            db.add(repository)
            db.commit()
            db.refresh(repository)

        pull_request = PullRequest(
            repo_id=repository.id,
            pr_title=request.pr_title,
            author=request.author,
            source=request.source,
            diff_text=request.diff_text,
        )
        db.add(pull_request)
        db.commit()

        # Phase 1: Groq investigates using repository tools.
        investigation = await run_tool_reasoning(
            user_prompt=(
                f"Review pull request: {request.pr_title}\n"
                f"Repository: {request.repo_id}\n\n"
                "Investigate changed code for architectural risks. "
                "Identify historical incidents, rejected fixes, "
                "approved migrations, and architecture standards. "
                "Never invent historical evidence."
            ),
            diff_text=request.diff_text,
        )

        # Phase 2: Groq generates the structured verdict.
        verdict = await generate_structured_verdict(
            user_prompt=(
                f"Review pull request: {request.pr_title}\n"
                f"Repository: {request.repo_id}\n"
                "Analyze the investigation evidence and diff. "
                "Return traceable precedent IDs and citations. "
                "Never invent evidence."
            ),
            investigation=investigation,
        )

        # Deterministic safety guard: Groq cannot override this rule.
        if has_banned_sync_http_in_async_route(request.diff_text):
            verdict.verdict = "BLOCKED"
            verdict.confidence = max(verdict.confidence, 0.98)

            verdict.risk_summary = (
                "A newly added synchronous requests call was detected "
                "inside an async FastAPI router. This violates the "
                "INC-112 architecture precedent. Use httpx.AsyncClient."
            )

            if "INC-112" not in verdict.violated_precedents:
                verdict.violated_precedents.append("INC-112")

            citation = (
                "Do not use synchronous requests.post() inside async "
                "FastAPI routes. Prefer httpx.AsyncClient. (INC-112)"
            )

            if citation not in verdict.citation_quotes:
                verdict.citation_quotes.append(citation)

        # Phase 3: Generate and verify fixes.
        fixes = await generate_verified_fixes(
            user_prompt=(
                f"Review pull request: {request.pr_title}\n"
                f"Repository: {request.repo_id}\n"
                f"Changed files and diff:\n{request.diff_text}"
            ),
            verdict=verdict.model_dump(),
        )

        verdict.fixes = fixes
        verdict.review_id = f"rev-{uuid4().hex}"

        audit = ReviewAudit(
            review_id=verdict.review_id,
            repo_id=repository.id,
            pr_title=request.pr_title,
            verdict=verdict.verdict,
            confidence=verdict.confidence,
            risk_summary=verdict.risk_summary,
            violated_precedents=json.dumps(
                verdict.violated_precedents
            ),
            flaky_test_warnings=json.dumps(
                verdict.flaky_test_warnings
            ),
            citation_quotes=json.dumps(
                verdict.citation_quotes
            ),
        )

        db.add(audit)

        for fix in verdict.fixes:
            fix_record = FixHistory(
                review_id=verdict.review_id,
                fix_id=fix.fix_id,
                title=fix.title,
                rationale=fix.rationale,
                apply_diff=fix.apply_diff,
                status="proposed",
            )
            db.add(fix_record)

        db.commit()
        return verdict

    except Exception as exc:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"PR review failed: {str(exc)}",
        ) from exc


@router.get("/reviews", tags=["PR Review"])
def get_review_history(db: Session = Depends(get_db)):
    reviews = (
        db.query(ReviewAudit)
        .order_by(ReviewAudit.created_at.desc())
        .limit(50)
        .all()
    )

    history = []

    for review in reviews:
        fixes = (
            db.query(FixHistory)
            .filter(FixHistory.review_id == review.review_id)
            .all()
        )

        history.append({
            "review_id": review.review_id,
            "pr_title": review.pr_title,
            "verdict": review.verdict,
            "confidence": review.confidence,
            "risk_summary": review.risk_summary,
            "violated_precedents": json.loads(
                review.violated_precedents
            ),
            "citation_quotes": json.loads(
                review.citation_quotes
            ),
            "fixes": [
                {
                    "fix_id": fix.fix_id,
                    "title": fix.title,
                    "status": fix.status,
                    "apply_diff": fix.apply_diff,
                }
                for fix in fixes
            ],
            "created_at": review.created_at.isoformat(),
        })

    return history
