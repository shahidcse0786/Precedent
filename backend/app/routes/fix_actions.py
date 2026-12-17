
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import FixHistory
from app.schemas import FixActionRequest, FixRejectRequest
from app.config import settings
from app.hindsight_client import retain_memory

router = APIRouter(prefix="/api/fix", tags=["Fix Actions"])


async def update_fix(
    review_id: str,
    fix_id: str,
    status: str,
    accepted: bool,
    rationale: str = "",
    db: Session = None,
):
    fix = (
        db.query(FixHistory)
        .filter(
            FixHistory.review_id == review_id,
            FixHistory.fix_id == fix_id,
        )
        .first()
    )

    if not fix:
        raise HTTPException(
            status_code=404,
            detail="Fix not found",
        )

    # Prevent an accepted or rejected decision from being overwritten.
    if fix.status in ("accepted", "rejected"):
        if fix.status == status:
            return {
                "success": True,
                "message": f"Fix is already {status}",
                "review_id": review_id,
                "fix_id": fix_id,
            }

        raise HTTPException(
            status_code=409,
            detail=(
                f"This fix was already {fix.status}. "
                "Its decision cannot be changed."
            ),
        )

    fix.status = status
    fix.accepted = accepted
    fix.rejection_rationale = rationale if not accepted else None

    db.commit()

    memory_content = (
        f"Fix {status} by developer.\n"
        f"Review ID: {review_id}\n"
        f"Fix ID: {fix_id}\n"
        f"Fix title: {fix.title}\n"
        f"Rationale: {rationale}\n"
    )

    await retain_memory(
        bank_id=settings.HINDSIGHT_BANK_ID,
        content=memory_content,
        tags=["fix-history", status],
        metadata={
            "review_id": review_id,
            "fix_id": fix_id,
            "status": status,
            "rationale": rationale,
        },
    )

    return {
        "success": True,
        "message": f"Fix {status} successfully",
        "review_id": review_id,
        "fix_id": fix_id,
    }


@router.post("/accept")
async def accept_fix(
    request: FixActionRequest,
    db: Session = Depends(get_db),
):
    return await update_fix(
        request.review_id,
        request.fix_id,
        "accepted",
        True,
        db=db,
    )


@router.post("/reject")
async def reject_fix(
    request: FixRejectRequest,
    db: Session = Depends(get_db),
):
    return await update_fix(
        request.review_id,
        request.fix_id,
        "rejected",
        False,
        rationale=request.rationale,
        db=db,
    )
