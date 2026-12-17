
import asyncio

from app.hindsight_client import client


STANDARDS = [
    {
        "document_id": "precedent-approved-stack-v1",
        "filename": "approved_stack.md",
        "tags": ["approved-libraries", "technology-stack"],
        "text": """
# Precedent Approved Technology Stack

## Backend
- Python 3.11+
- FastAPI
- Pydantic
- SQLAlchemy
- SQLite for development, with PostgreSQL compatibility.

## Frontend
- React
- Vite
- TypeScript
- Tailwind CSS

## AI and Memory
- Groq API is mandatory for LLM reasoning.
- Primary model: openai/gpt-oss-120b
- Configurable alternative: qwen/qwen3-32b
- Hindsight Cloud is the architectural memory provider.
- Ollama is optional local support and must never replace Groq.

## Integrations
- Band AI Desktop with band-sdk.
- OpenClaw using @vectorize-io/hindsight-openclaw.

Do not silently replace approved technologies or providers.
""",
    },
    {
        "document_id": "precedent-banned-patterns-v1",
        "filename": "banned_patterns.md",
        "tags": ["banned-patterns", "architecture"],
        "text": """
# Banned Patterns and Safer Alternatives

## Async HTTP
- Do not use synchronous requests.post() inside async FastAPI routes.
- Prefer httpx.AsyncClient.
- Alternatively move blocking work into app/workers/ when appropriate.

## Webhook Idempotency
- Never retry payment or webhook processing without idempotency protection.
- Use a stable event identifier such as stripe_event_id.
- Enforce uniqueness and appropriate locking.

## Database Queries
- Avoid unbounded SELECT * queries in production endpoints.
- Prefer explicit columns and cursor pagination for large datasets.

## SQLAlchemy Sessions
- Never share synchronous or asynchronous database sessions across
  incompatible execution boundaries.
- Use properly scoped async sessions.

## Tests
- Avoid time.sleep() in asynchronous tests.
- Prefer pytest-asyncio and asynchronous waiting mechanisms.

## Context Matters
A pattern is not universally banned if a newer architectural decision
has resolved the original risk. Check historical precedents and the
execution context before blocking.
""",
    },
    {
        "document_id": "precedent-coding-conventions-v1",
        "filename": "coding_conventions.md",
        "tags": ["coding-conventions", "python", "architecture"],
        "text": """
# Precedent Coding Conventions

## Python
- Use type hints for function parameters and return values.
- Use Pydantic models for API request and response validation.
- Keep route handlers focused on HTTP concerns.
- Put business logic in dedicated service modules.
- Use environment variables for secrets and configuration.
- Never hardcode API keys or credentials.

## FastAPI
- Use async route handlers for asynchronous I/O.
- Avoid blocking the event loop.
- Keep dependency injection and database session lifetimes explicit.

## Database
- Define SQLAlchemy models consistently.
- Use transactions for related database writes.
- Preserve repository and review history.

## Architecture
- Keep app/routers/ separate from app/workers/.
- Document architectural exceptions and their rationale.
- Verify proposed fixes against historical incidents and these standards.
- Never override a newer approved migration using an outdated precedent.

## Security
- Do not expose secrets in logs or API responses.
- Validate external input.
- Restrict file operations to authorized repository paths.
""",
    },
]

async def verify_standards():
    try:
        result = await client.asearch_knowledge_bank(
            bank_id="repo_standards",
            query="What HTTP client should async FastAPI routes use?",
            budget="mid",
            max_tokens=2000,
        )
        print("\nKnowledge Bank Retrieval:")
        print(result)
    finally:
        await client.aclose()

async def main():
    try:
        result = await client.aingest_knowledge_texts(
            bank_id="repo_standards",
            items=STANDARDS,
            ingest_async=False,
        )

        print("Standards ingested successfully!")
        print(result)

    finally:
        await client.aclose()


if __name__ == "__main__":
    asyncio.run(verify_standards())