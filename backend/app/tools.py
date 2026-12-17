
import subprocess
from pathlib import Path

from app.config import settings
from app.db import SessionLocal
from app.hindsight_client import recall_memories, client
from app.models import CIFlakeLog


# Repository root: D:\Precedent
REPO_ROOT = Path(__file__).resolve().parents[2]


def get_module_commit_history(
    file_path: str,
    limit: int = 5,
) -> dict:
    """Retrieve recent Git commits affecting a file."""

    if limit < 1 or limit > 20:
        raise ValueError("Limit must be between 1 and 20.")

    path = Path(file_path)

    if path.is_absolute() or ".." in path.parts:
        raise ValueError("Invalid repository file path.")

    result = subprocess.run(
        [
            "git",
            "-C",
            str(REPO_ROOT),
            "log",
            f"-{limit}",
            "--format=%h | %ad | %s",
            "--date=short",
            "--",
            file_path,
        ],
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )

    if result.returncode != 0:
        return {
            "success": False,
            "error": result.stderr.strip(),
            "commits": [],
        }

    commits = [
        line for line in result.stdout.splitlines() if line.strip()
    ]

    return {
        "success": True,
        "file_path": file_path,
        "commits": commits,
    }


def check_flaky_tests(module_name: str) -> dict:
    """Retrieve recorded CI flakiness for a module."""

    db = SessionLocal()

    try:
        records = (
            db.query(CIFlakeLog)
            .filter(CIFlakeLog.module_name == module_name)
            .order_by(CIFlakeLog.created_at.desc())
            .limit(20)
            .all()
        )

        return {
            "module_name": module_name,
            "total_records": len(records),
            "flaky_tests": [
                {
                    "test_name": record.test_name,
                    "failure_reason": record.failure_reason,
                    "occurrence_count": record.occurrence_count,
                }
                for record in records
            ],
        }

    finally:
        db.close()


async def search_repo_memories(
    query: str,
    tags: list[str] | None = None,
):
    """Search historical engineering memories in Hindsight."""

    return await recall_memories(
        bank_id=settings.HINDSIGHT_BANK_ID,
        query=query,
        tags=tags or [],
    )


async def inspect_knowledge_standard(topic: str):
    """Search approved architecture and coding standards."""

    return await client.asearch_knowledge_bank(
        bank_id="repo_standards",
        query=topic,
        budget="mid",
        max_tokens=2000,
    )
