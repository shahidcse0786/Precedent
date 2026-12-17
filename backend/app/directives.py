
from hindsight_client_api.models import CreateDirectiveRequest

from app.config import settings
from app.hindsight_client import client


PRECEDENT_DIRECTIVES = [
    {
        "name": "Traceable Historical Citations",
        "content": (
            "Always cite a specific historical PR, incident ID, or postmortem date "
            "when blocking code. Never block without a concrete, traceable citation. "
            "Include the citation in the verdict so the UI can display it as a "
            "clickable precedent card."
        ),
    },
    {
        "name": "Prevent Stale Precedents",
        "content": (
            "Never block a pattern solely because of an old incident when newer "
            "retained memories confirm that a stack migration resolved the root "
            "cause. Scope rules to the correct architectural context. For example, "
            "blocking synchronous HTTP calls in app/routers/ must not automatically "
            "block them in app/workers/ when workers run outside the Uvicorn event loop."
        ),
    },
    {
        "name": "Always Provide a Concrete Fix",
        "content": (
            "Every BLOCKED or WARNING verdict must include at least one concrete "
            "fix. Never return 'no fix available'. Always run the fix-generation "
            "phase for BLOCKED or WARNING verdicts. If LLM fix generation fails, "
            "use a template fallback derived from the violated precedent's stored "
            "safe_alternative."
        ),
    },
    {
        "name": "Verify Every Proposed Fix",
        "content": (
            "Every proposed fix must reference real precedent IDs that it avoids. "
            "Before ranking the top two fixes, verify each fix using "
            "search_repo_memories, check_flaky_tests, and inspect_knowledge_standard. "
            "Drop or demote fixes that fail verification or trigger a different "
            "precedent. Record the relevant risks in introduces_risk."
        ),
    },
    {
        "name": "Respect Rejected Fix History",
        "content": (
            "Never recommend a previously rejected fix for the same pattern unless "
            "newer retained memory establishes that the rejection reason no longer "
            "applies. Store accepted and rejected fix history in Hindsight. Exclude "
            "rejected fixes unless newer evidence invalidates the rejection rationale."
        ),
    },
]


async def create_precedent_directives():
    results = []

    for directive in PRECEDENT_DIRECTIVES:
        request = CreateDirectiveRequest(
            name=directive["name"],
            content=directive["content"],
            priority=100,
            is_active=True,
            tags=["precedent", "architecture-guardrail"],
        )

        result = await client.directives.create_directive(
            bank_id=settings.HINDSIGHT_BANK_ID,
            create_directive_request=request,
        )

        results.append(result)

    return results
import asyncio


async def main():
    try:
        results = await create_precedent_directives()

        print(f"Successfully created {len(results)} Precedent directives!")

        for result in results:
            print(result)

    finally:
        await client.aclose()


if __name__ == "__main__":
    asyncio.run(main())