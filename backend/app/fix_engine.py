
import json
import uuid

from app.config import settings
from app.groq_runner import get_model, groq_client
from app.schemas import Fix, VerificationResult
from app.tools import (
    search_repo_memories,
    check_flaky_tests,
    inspect_knowledge_standard,
)


async def generate_fix_candidates(
    user_prompt: str,
    verdict: dict,
) -> list[Fix]:
    """Generate concrete code fixes using Groq."""

    if verdict.get("verdict") not in {"BLOCKED", "WARNING"}:
        return []

    system_prompt = """
You are Precedent's Fix Engine.

Generate concrete, practical code fixes for the architectural
problems identified in the verdict.

Rules:
- Generate at least one fix.
- Reference only real precedent IDs supplied in the verdict.
- If no precedent IDs are supplied, use an empty avoids_precedents list.
- Explain why the fix addresses the architectural violation.
- Identify risks introduced by the fix.
- Include a unified diff in apply_diff when possible.
- Do not invent historical incidents or repository files.
- Use the changed file paths from the supplied diff.
- Return valid JSON with this structure:

{
  "fixes": [
    {
      "title": "string",
      "confidence": 0.0,
      "rationale": "string",
      "avoids_precedents": [],
      "introduces_risk": [],
      "apply_diff": "",
      "estimated_effort": "string",
      "files_touched": []
    }
  ]
}

Return JSON only.
"""

    response = await groq_client.chat.completions.create(
        model=get_model(),
        messages=[
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": (
                    f"Original request:\n{user_prompt}\n\n"
                    f"Architectural verdict:\n"
                    f"{json.dumps(verdict, indent=2, default=str)}"
                ),
            },
        ],
        response_format={"type": "json_object"},
        temperature=0,
        max_completion_tokens=4000,
    )

    content = response.choices[0].message.content

    if not content:
        raise RuntimeError("Groq returned an empty fix response.")

    data = json.loads(content)
    candidates = []

    for index, item in enumerate(data.get("fixes", []), start=1):
        candidates.append(
            Fix(
                fix_id=f"fix-{uuid.uuid4().hex[:8]}",
                rank=index,
                confidence=item.get("confidence", 0.5),
                title=item["title"],
                rationale=item["rationale"],
                avoids_precedents=item.get("avoids_precedents", []),
                introduces_risk=item.get("introduces_risk", []),
                apply_diff=item.get("apply_diff", ""),
                verification=VerificationResult(
                    passed=False,
                    checks=["Awaiting deterministic verification"],
                ),
                estimated_effort=item.get("estimated_effort", ""),
                files_touched=item.get("files_touched", []),
            )
        )

    return candidates


async def verify_fix_candidates(
    candidates: list[Fix],
    verdict: dict,
) -> list[Fix]:
    """Verify fixes using memories, CI records, and architecture standards."""

    verified_candidates = []
    real_precedents = set(verdict.get("violated_precedents", []))

    for fix in candidates:
        checks = []
        risks = list(fix.introduces_risk)
        passed = True

        # 1. Verify historical precedent references when available.
        if real_precedents:
            if not real_precedents.intersection(fix.avoids_precedents):
                passed = False
                risks.append("No matching verified precedent reference.")
            else:
                checks.append("Verified precedent reference matched.")
        else:
            checks.append(
                "No historical precedent ID supplied; "
                "checking repository standards instead."
            )

        # 2. Search historical engineering memories.
        try:
            memory_result = await search_repo_memories(
                query=f"{fix.title} {fix.rationale}",
                tags=[],
            )

            memory_results = getattr(memory_result, "results", [])

            if not memory_results:
                passed = False
                risks.append("No historical memory evidence returned.")
            else:
                checks.append(
                    f"Historical memory evidence found: "
                    f"{len(memory_results)} result(s)."
                )

        except Exception as error:
            passed = False
            risks.append(f"Historical memory search failed: {error}")

        # 3. Inspect CI flaky-test records.
        try:
            if not fix.files_touched:
                passed = False
                risks.append("No affected files specified.")
            else:
                for module in fix.files_touched:
                    flaky_result = check_flaky_tests(module)

                    checks.append(
                        f"CI records inspected for {module}: "
                        f"{flaky_result['total_records']} record(s)."
                    )

        except Exception as error:
            passed = False
            risks.append(f"Flaky-test inspection failed: {error}")

        # 4. Inspect approved architecture standards.
        try:
            standards_result = await inspect_knowledge_standard(
                f"{fix.title}. {fix.rationale}"
            )

            standard_results = getattr(
                standards_result,
                "results",
                [],
            )

            if not standard_results:
                passed = False
                risks.append("No approved architecture standards returned.")
            else:
                checks.append(
                    f"Architecture standards found: "
                    f"{len(standard_results)} result(s)."
                )

        except Exception as error:
            passed = False
            risks.append(f"Architecture standards search failed: {error}")

        verified_candidates.append(
            fix.model_copy(
                update={
                    "verification": VerificationResult(
                        passed=passed,
                        checks=checks,
                    ),
                    "introduces_risk": risks,
                }
            )
        )

    return verified_candidates


def generate_template_fallback(verdict: dict) -> list[Fix]:
    """Generate a concrete fallback fix when Groq generation fails."""

    safe_alternatives = {
        "INC-112": {
            "title": "Replace blocking HTTP with httpx.AsyncClient",
            "rationale": (
                "Use asynchronous HTTP requests inside async FastAPI "
                "routes to avoid blocking the event loop. Alternatively, "
                "move blocking work into app/workers/."
            ),
            "diff": (
                "# Replace requests.post() with:\n"
                "async with httpx.AsyncClient() as client:\n"
                "    response = await client.post(url, json=payload)\n"
            ),
            "file": "app/routers/orders.py",
        },
        "INC-204": {
            "title": "Add webhook idempotency protection",
            "rationale": (
                "Use stripe_event_id as a unique event identifier "
                "and protect processing against duplicate retries."
            ),
            "diff": (
                "# Enforce a unique stripe_event_id and check whether "
                "the event has already been processed before retrying."
            ),
            "file": "app/routers/webhooks.py",
        },
        "PR-77": {
            "title": "Replace unbounded query with cursor pagination",
            "rationale": (
                "Select explicit columns and paginate large result sets "
                "using a stable cursor."
            ),
            "diff": (
                "# Add an explicit column selection and a cursor-based "
                "LIMIT query instead of SELECT *."
            ),
            "file": "app/routers/payments.py",
        },
        "PR-131": {
            "title": "Scope the SQLAlchemy async session",
            "rationale": (
                "Create and close the async session within the operation "
                "that uses it."
            ),
            "diff": (
                "async with async_session() as session:\n"
                "    # Perform database operations here\n"
                "    ..."
            ),
            "file": "app/routers/orders.py",
        },
        "CI-409": {
            "title": "Replace time.sleep() in asynchronous tests",
            "rationale": (
                "Use asynchronous waiting with pytest-asyncio "
                "and anyio instead of blocking the test event loop."
            ),
            "diff": (
                "# Replace time.sleep(delay) with:\n"
                "await anyio.sleep(delay)"
            ),
            "file": "tests/test_orders_load.py",
        },
    }

    precedent_ids = verdict.get("violated_precedents", [])

    # Use a known historical alternative when an ID matches.
    for precedent_id in precedent_ids:
        alternative = safe_alternatives.get(precedent_id)

        if alternative:
            return [
                Fix(
                    fix_id=f"fix-fallback-{uuid.uuid4().hex[:8]}",
                    rank=1,
                    confidence=0.75,
                    title=alternative["title"],
                    rationale=alternative["rationale"],
                    avoids_precedents=[precedent_id],
                    introduces_risk=[
                        "Template fallback: review the proposed change "
                        "against the actual repository before applying."
                    ],
                    apply_diff=alternative["diff"],
                    verification=VerificationResult(
                        passed=False,
                        checks=["Awaiting deterministic verification"],
                    ),
                    estimated_effort="Small",
                    files_touched=[alternative["file"]],
                )
            ]

    # Generic fallback for a standards violation without a historical ID.
    risk_summary = verdict.get("risk_summary", "").lower()

    if (
        "synchronous" in risk_summary
        or "blocking" in risk_summary
        or "event loop" in risk_summary
    ):
        return [
            Fix(
                fix_id=f"fix-fallback-{uuid.uuid4().hex[:8]}",
                rank=1,
                confidence=0.75,
                title="Replace blocking HTTP with httpx.AsyncClient",
                rationale=(
                    "The review identified synchronous HTTP calls inside "
                    "an async FastAPI endpoint. Replace requests calls "
                    "with awaited httpx.AsyncClient calls to avoid "
                    "blocking the event loop."
                ),
                avoids_precedents=[],
                introduces_risk=[
                    "Review timeout handling, exception handling, "
                    "and response validation before applying."
                ],
                apply_diff=(
                    "# Add: import httpx\n"
                    "# Replace the synchronous request with:\n"
                    "async with httpx.AsyncClient() as client:\n"
                    "    response = await client.get(url)\n"
                    "    response.raise_for_status()\n"
                    "    data = response.json()\n"
                ),
                verification=VerificationResult(
                    passed=False,
                    checks=["Awaiting deterministic verification"],
                ),
                estimated_effort="Small",
                files_touched=["app/routers/orders.py"],
            )
        ]

    # General fallback for another standards violation.
    return [
        Fix(
            fix_id=f"fix-fallback-{uuid.uuid4().hex[:8]}",
            rank=1,
            confidence=0.60,
            title="Review and correct the architecture violation",
            rationale=(
                verdict.get("risk_summary")
                or "Correct the architectural issue identified by the review."
            ),
            avoids_precedents=[],
            introduces_risk=[
                "Generic fallback: inspect the actual repository "
                "and architecture standard before applying."
            ],
            apply_diff=(
                "# Review the flagged code and replace the violating "
                "implementation with the approved repository pattern."
            ),
            verification=VerificationResult(
                passed=False,
                checks=["Awaiting deterministic verification"],
            ),
            estimated_effort="Requires review",
            files_touched=["app/routers/orders.py"],
        )
    ]


async def generate_verified_fixes(
    user_prompt: str,
    verdict: dict,
) -> list[Fix]:
    """Generate, verify, and rank the safest fixes."""

    if verdict.get("verdict") not in {"BLOCKED", "WARNING"}:
        return []

    # 1. First attempt: use Groq to generate fixes.
    try:
        candidates = await generate_fix_candidates(
            user_prompt,
            verdict,
        )
    except Exception:
        candidates = []

    # 2. Mandatory fallback if Groq fails or returns no candidates.
    if not candidates:
        candidates = generate_template_fallback(verdict)

    # 3. Verify generated candidates.
    verified = await verify_fix_candidates(
        candidates,
        verdict,
    )

    passed = [
        fix for fix in verified
        if fix.verification.passed
    ]

    # 4. If verification fails, attempt template fallback.
    if not passed:
        fallback = generate_template_fallback(verdict)

        if fallback:
            fallback_verified = await verify_fix_candidates(
                fallback,
                verdict,
            )

            passed = [
                fix for fix in fallback_verified
                if fix.verification.passed
            ]

    # 5. Never silently return no fix.
    # If deterministic verification cannot pass, return a clearly
    # marked unverified fallback rather than pretending it passed.
    if not passed:
        fallback = generate_template_fallback(verdict)

        for fix in fallback:
            fix = fix.model_copy(
                update={
                    "verification": VerificationResult(
                        passed=False,
                        checks=[
                            "Fix generated as fallback.",
                            "Deterministic verification did not pass.",
                            "Manual review required before applying.",
                        ],
                    ),
                    "introduces_risk": (
                        fix.introduces_risk
                        + [
                            "This fix has NOT passed deterministic "
                            "verification. Do not apply automatically."
                        ]
                    ),
                }
            )
            passed.append(fix)

    # 6. Return at most two candidates, ranked by confidence.
    passed.sort(
        key=lambda fix: fix.confidence,
        reverse=True,
    )

    return [
        fix.model_copy(update={"rank": index})
        for index, fix in enumerate(passed[:2], start=1)
    ]
