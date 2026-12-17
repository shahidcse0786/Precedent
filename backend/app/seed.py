import asyncio
import json

from app.config import settings
from app.hindsight_client import retain_memory
INCIDENTS = [
    {
        "id": "INC-112",
        "title": "Synchronous HTTP request inside async router",
        "module": "app/routers/orders.py",
        "pattern": "requests.post() inside an async FastAPI route",
        "root_cause": "Synchronous network I/O blocked the Uvicorn event loop.",
        "resolution": "Replace requests.post() with httpx.AsyncClient or move blocking work into app/workers/.",
        "safe_alternative": "Use httpx.AsyncClient for asynchronous HTTP calls inside async routes. Move genuinely blocking work into app/workers/ when appropriate.",
        "tags": ["async", "http", "event-loop", "INC-112"],
    },
    {
        "id": "INC-204",
        "title": "Webhook retry without idempotency protection",
        "module": "app/routers/webhooks.py",
        "pattern": "Retrying webhook processing without an idempotency key",
        "root_cause": "Repeated webhook delivery caused duplicate payment processing.",
        "resolution": "Use a Redis lock and Celery, with a unique stripe_event_id constraint.",
        "safe_alternative": "Use stripe_event_id as a stable idempotency key, enforce a database uniqueness constraint, and coordinate processing with an appropriate Redis lock and Celery worker.",
        "tags": ["webhook", "payments", "idempotency", "INC-204"],
    },
    {
        "id": "PR-77",
        "title": "Unbounded SELECT * query",
        "module": "app/routers/payments.py",
        "pattern": "Unbounded SELECT * in a production endpoint",
        "root_cause": "The endpoint loaded unrestricted database records, increasing memory usage and query latency.",
        "resolution": "Select explicit columns and implement cursor pagination.",
        "safe_alternative": "Select only required columns and implement cursor-based pagination with a stable ordering key.",
        "tags": ["database", "pagination", "performance", "PR-77"],
    },
    {
        "id": "PR-131",
        "title": "SQLAlchemy session leaked across async boundary",
        "module": "app/routers/orders.py",
        "pattern": "Database session shared across incompatible async execution boundaries",
        "root_cause": "The session lifetime and execution context were not properly scoped.",
        "resolution": "Use a properly scoped asynchronous SQLAlchemy session.",
        "safe_alternative": "Use async with async_session() as session: and keep the session within the request or task that owns it.",
        "tags": ["sqlalchemy", "async", "database", "PR-131"],
    },
    {
        "id": "CI-409",
        "title": "Blocking sleep inside asynchronous pytest",
        "module": "tests/test_orders_load.py",
        "pattern": "time.sleep() inside an asynchronous test",
        "root_cause": "Blocking sleep prevented the event loop from scheduling other asynchronous tasks.",
        "resolution": "Use pytest-asyncio and asynchronous waiting.",
        "safe_alternative": "Use pytest-asyncio and await anyio.sleep() or another appropriate asynchronous waiting mechanism.",
        "tags": ["testing", "pytest", "async", "CI-409"],
    },
]
async def seed_incidents():
    for incident in INCIDENTS:
        content = f"""
Historical Precedent: {incident['id']}

Title: {incident['title']}
Affected module: {incident['module']}
Problem pattern: {incident['pattern']}

Root cause:
{incident['root_cause']}

Confirmed resolution:
{incident['resolution']}

Safe alternative:
{incident['safe_alternative']}
"""

        await retain_memory(
            bank_id=settings.HINDSIGHT_BANK_ID,
            content=content,
            tags=incident["tags"],
            metadata={
                "incident_id": incident["id"],
                "module": incident["module"],
                "type": "historical_incident",
                "safe_alternative": incident["safe_alternative"],
            },
        )

        print(f"Stored historical precedent: {incident['id']}")
async def verify_incident_memory():
    from app.hindsight_client import recall_memories

    result = await recall_memories(
        bank_id=settings.HINDSIGHT_BANK_ID,
        query="Have we experienced synchronous HTTP requests inside async FastAPI routes? What was the incident ID and safe alternative?",
        tags=["async"],
    )

    print("\nHistorical Memory Retrieval:")
    print(result)

async def main():
    try:
        await verify_incident_memory()
        print("\nAll five historical incidents stored successfully!")
    finally:
        from app.hindsight_client import client
        await client.aclose()


if __name__ == "__main__":
    asyncio.run(main())
