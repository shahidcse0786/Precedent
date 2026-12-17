import asyncio

from app.config import settings
from app.hindsight_client import (
    create_memory_bank,
    close_hindsight_client,
)


async def main():
    try:
        result = await create_memory_bank(
            bank_id=settings.HINDSIGHT_BANK_ID,
            name="Precedent Repository Memory",
            mission=(
                "You are the long-term architectural memory for Precedent. "
                "Remember repository incidents, historical PRs, production "
                "failures, root causes, resolutions, accepted and rejected "
                "fixes, architectural decisions, and stack migrations. "
                "Preserve traceable incident IDs, PR numbers, file paths, "
                "and technical context. Help prevent repeated engineering "
                "mistakes while accounting for newer evidence."
            ),
        )

        print("Memory bank created successfully!")
        print(result)

    finally:
        await close_hindsight_client()


if __name__ == "__main__":
    asyncio.run(main())