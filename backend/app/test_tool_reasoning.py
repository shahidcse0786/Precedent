
import asyncio

from app.groq_runner import (
    run_tool_reasoning,
    generate_structured_verdict,
)
from app.fix_engine import generate_verified_fixes
from app.hindsight_client import client


async def main():
    try:
        prompt = (
            "Investigate requests.post() inside an async FastAPI "
            "route in app/routers/orders.py. Find historical "
            "incidents and approved architecture standards."
        )
        sample_diff = """\
        diff --git a/app/routers/orders.py b/app/routers/orders.py
        --- a/app/routers/orders.py
        +++ b/app/routers/orders.py
        @@ -1,4 +1,5 @@
        -import requests
        +import httpx
        +
        +async def reserve_order():
        +    async with httpx.AsyncClient() as client:
        +        await client.post("https://example.com")
        """
        print("Running Phase 1...")
        investigation = await run_tool_reasoning(prompt, diff_text=sample_diff)
        print("\nDIFF CONTEXT:")
        print("Changed file: app/routers/orders.py")
        print("Diff passed to investigation:", bool(sample_diff))
        print("\nRunning Phase 2...")
        verdict = await generate_structured_verdict(
            prompt,
            investigation,
        )

        print("\nRunning Phase 3...")
        fixes = await generate_verified_fixes(
            prompt,
            verdict.model_dump(),
        )

        print("\nFINAL VERDICT:", verdict.model_dump_json(indent=2))
        print("\nINVESTIGATION EVIDENCE:")
        for item in investigation["evidence"]:
            print(item)
        print("VERIFIED FIXES:", len(fixes))

        for fix in fixes:
            print("\n", fix.model_dump_json(indent=2))

    finally:
        await client.aclose()


if __name__ == "__main__":
    asyncio.run(main())
