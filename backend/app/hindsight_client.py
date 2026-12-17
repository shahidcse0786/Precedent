
from hindsight_client import Hindsight

from app.config import settings


client = Hindsight(
    base_url=settings.HINDSIGHT_BASE_URL,
    api_key=settings.HINDSIGHT_API_KEY,
    timeout=60.0,
)


async def create_memory_bank(
    bank_id: str,
    name: str,
    mission: str,
):
    return await client.acreate_bank(
        bank_id=bank_id,
        name=name,
        mission=mission,
        disposition_skepticism=4,
        disposition_literalism=5,
        disposition_empathy=2,
        retain_mission=(
            "Retain software architecture incidents, production failures, "
            "root causes, resolutions, rejected fixes, accepted fixes, "
            "architectural decisions, and stack migrations. Preserve "
            "incident IDs, PR numbers, file paths, dates, and technical "
            "context. Distinguish confirmed facts from assumptions."
        ),
        reflect_mission=(
            "Analyze historical engineering memories to identify recurring "
            "failure patterns, applicable architectural precedents, resolved "
            "root causes, rejected fixes, and safe alternatives. Cite the "
            "specific source incident or PR whenever possible. Account for "
            "newer migrations and overrides before applying older rules."
        ),
    )


async def retain_memory(
    bank_id: str,
    content: str,
    tags: list[str] | None = None,
    metadata: dict | None = None,
):
    return await client.aretain(
        bank_id=bank_id,
        content=content,
        tags=tags or [],
        metadata=metadata or {},
    )


async def recall_memories(
    bank_id: str,
    query: str,
    tags: list[str] | None = None,
):
    return await client.arecall(
        bank_id=bank_id,
        query=query,
        tags=tags or [],
        tags_match="any",
        budget="mid",
        max_tokens=4096,
    )


async def reflect_on_memories(
    bank_id: str,
    query: str,
):
    return await client.areflect(
        bank_id=bank_id,
        query=query,
        include_facts=True,
    )


async def close_hindsight_client():
    await client.aclose()
