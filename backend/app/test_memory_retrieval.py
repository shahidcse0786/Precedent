import asyncio
from app.tools import search_repo_memories
from app.hindsight_client import client

async def main():
    try:
        result = await search_repo_memories(
            "fix-3ff1f0be accepted httpx.AsyncClient",
            ["fix-history"],
        )
        print(result)
    finally:
        await client.aclose()

asyncio.run(main())
