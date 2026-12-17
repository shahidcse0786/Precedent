
import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import ReviewAudit
from app.schemas import OutcomeRequest
from app.config import settings
from app.hindsight_client import retain_memory

router = APIRouter(prefix="/api", tags=["Outcomes"])


@router.post("/outcome")
async def record_outcome(
    request: OutcomeRequest,
    db: Session = Depends(get_db),
):
    review = (
        db.query(ReviewAudit)
        .filter(ReviewAudit.review_id == request.review_id)
        .first()
    )

    if not review:
        raise HTTPException(status_code=404, detail="Review not found")

    memory_content = (
        f"Review outcome recorded.\n"
        f"Review ID: {request.review_id}\n"
        f"PR: {review.pr_title}\n"
        f"Verdict: {review.verdict}\n"
        f"Event: {request.event_type}\n"
        f"Rationale: {request.rationale}\n"
        f"Affected module: {request.affected_module}\n"
        f"Precedents: {review.violated_precedents}"
    )

    try:
        await retain_memory(
            bank_id=settings.HINDSIGHT_BANK_ID,
            content=memory_content,
            tags=["outcome", request.event_type],
            metadata={
                "review_id": request.review_id,
                "event_type": request.event_type,
                "affected_module": request.affected_module,
            },
        )
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Could not retain outcome in Hindsight: {str(exc)}",
        ) from exc

    return {
        "success": True,
        "message": "Outcome recorded in Hindsight",
        "review_id": request.review_id,
        "event_type": request.event_type,
    }
