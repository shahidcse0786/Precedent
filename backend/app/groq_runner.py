from app.diff_parser import parse_diff, get_changed_paths
import re
from groq import AsyncGroq

from app.config import settings

import json

from app.tools import (
    get_module_commit_history,
    check_flaky_tests,
    search_repo_memories,
    inspect_knowledge_standard,
)
# Mandatory Groq connection for Precedent.
groq_client = AsyncGroq(
    api_key=settings.GROQ_API_KEY,
    timeout=60.0,
    max_retries=2,
)


def get_model() -> str:
    """Return the configured Groq model."""
    return settings.GROQ_MODEL

TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "get_module_commit_history",
            "description": "Retrieve recent Git commits affecting a repository file.",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "Repository-relative file path.",
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Maximum number of commits, between 1 and 20.",
                    },
                },
                "required": ["file_path"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_flaky_tests",
            "description": "Check recorded CI failures for a repository module.",
            "parameters": {
                "type": "object",
                "properties": {
                    "module_name": {
                        "type": "string",
                        "description": "Repository module or file path.",
                    },
                },
                "required": ["module_name"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_repo_memories",
            "description": "Search historical incidents, architectural decisions, accepted fixes and rejected fixes.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Question about historical repository experience.",
                    },
                    "tags": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Optional memory tags.",
                    },
                },
                "required": ["query"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "inspect_knowledge_standard",
            "description": "Search approved libraries, banned patterns and architectural standards.",
            "parameters": {
                "type": "object",
                "properties": {
                    "topic": {
                        "type": "string",
                        "description": "Architecture or coding standard to investigate.",
                    },
                },
                "required": ["topic"],
                "additionalProperties": False,
            },
        },
    },
]


async def generate_response(
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0,
    max_completion_tokens: int = 2000,
) -> str:
    """Generate a text response using the configured Groq model."""

    response = await groq_client.chat.completions.create(
        model=get_model(),
        messages=[
            {
                "role": "system",
                "content": system_prompt,
            },
            {
                "role": "user",
                "content": user_prompt,
            },
        ],
        temperature=temperature,
        max_completion_tokens=max_completion_tokens,
    )

    message = response.choices[0].message
    content = message.content

    if not content:
        raise RuntimeError(
            f"Groq returned no text. "
            f"Finish reason: {response.choices[0].finish_reason}"
        )

    return content.strip()


async def test_groq_connection() -> str:
    """Verify Groq text generation."""

    return await generate_response(
        system_prompt="You are Precedent, an AI architecture guardian.",
        user_prompt="Reply with exactly: PRECEDENT ONLINE",
        max_completion_tokens=500,
    )

async def execute_tool(name: str, arguments: dict):
    """Execute one of Precedent's four deterministic tools."""

    tool_functions = {
        "get_module_commit_history": get_module_commit_history,
        "check_flaky_tests": check_flaky_tests,
        "search_repo_memories": search_repo_memories,
        "inspect_knowledge_standard": inspect_knowledge_standard,
    }

    if name not in tool_functions:
        raise ValueError(f"Unknown Precedent tool: {name}")

    result = tool_functions[name](**arguments)

    if hasattr(result, "__await__"):
        result = await result

    return result

async def run_tool_reasoning(user_prompt: str, diff_text: str = "") -> dict:
    diff_context = build_diff_context(diff_text) if diff_text.strip() else {}

    if diff_context:
        user_prompt = (
            f"{user_prompt}\n\n"
            f"PR diff summary:\n"
            f"{json.dumps(diff_context, indent=2)}\n\n"
            f"Raw PR diff:\n{diff_text}"
        )
    """
    Phase 1: Let Groq investigate a PR using Precedent's four tools.

    Maximum: 3 tool rounds.
    Bad-request recovery: 2 retries.
    """

    messages = [
        {
            "role": "system",
            "content": (
                "You are Precedent, an AI architecture guardian. "
                "Investigate proposed code changes using the available "
                "repository tools. Search historical incidents and "
                "approved architecture standards when relevant. "
                "Consider newer migrations and accepted overrides. "
                "Never invent incident IDs or repository evidence. "
                "After gathering evidence, summarize your findings."
            ),
        },
        {
            "role": "user",
            "content": user_prompt,
        },
    ]

    collected_evidence = []
    tool_rounds = 0
    fallback_required = False

    while tool_rounds < 3:
        response = None

        for attempt in range(3):
            try:
                response = await groq_client.chat.completions.create(
                    model=get_model(),
                    messages=messages,
                    tools=TOOL_DEFINITIONS,
                    tool_choice="auto",
                    temperature=0,
                    max_completion_tokens=4000,
                )
                break

            except Exception as error:
                from groq import BadRequestError

                if not isinstance(error, BadRequestError):
                    raise

                if attempt >= 2:
                    fallback_required = True
                    messages.append({
                        "role": "user",
                        "content": (
                            "Tool reasoning could not continue. "
                            "Stop requesting tools and summarize only "
                            "the evidence already collected. Do not "
                            "invent missing evidence."
                        ),
                    })
                    break

                messages.append({
                    "role": "user",
                    "content": (
                        "The previous tool request was rejected. "
                        "Correct the tool call using the declared "
                        "tool schemas, or provide a text-only summary."
                    ),
                })

        if response is None:
            break

        message = response.choices[0].message

        messages.append(
            message.model_dump(exclude_none=True)
        )

        tool_calls = message.tool_calls or []

        if not tool_calls:
            break

        tool_rounds += 1

        for tool_call in tool_calls:
            tool_name = tool_call.function.name

            try:
                arguments = json.loads(
                    tool_call.function.arguments or "{}"
                )

                result = await execute_tool(
                    tool_name,
                    arguments,
                )

                evidence = {
                    "tool": tool_name,
                    "arguments": arguments,
                    "result": result,
                    "success": True,
                }

            except Exception as error:
                evidence = {
                    "tool": tool_name,
                    "success": False,
                    "error": str(error),
                }

            collected_evidence.append(evidence)

            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": json.dumps(
                    evidence,
                    default=str,
                ),
            })

    return {
        "messages": messages,
        "evidence": collected_evidence,
        "tool_rounds": tool_rounds,
        "fallback_required": fallback_required,
    }


from app.schemas import ReviewResponse


async def generate_structured_verdict(
    user_prompt: str,
    investigation: dict,
) -> ReviewResponse:
    """Phase 2: Convert investigation evidence into a validated verdict."""

    evidence_text = json.dumps(
        investigation["evidence"],
        default=str,
        indent=2,
    )

    system_prompt = """
You are Precedent's architecture verdict engine.

Return a JSON object matching this exact structure:
{
  "review_id": "string",
  "verdict": "APPROVED or WARNING or BLOCKED",
  "confidence": 0.0,
  "risk_summary": "string",
  "violated_precedents": [],
  "flaky_test_warnings": [],
  "citation_quotes": [],
  "fixes": []
}

Rules:
- BLOCKED requires concrete historical evidence and a traceable incident or PR ID.
- Do not invent incident IDs or citations.
- Consider newer migrations and approved exceptions.
- Use WARNING when evidence is incomplete or risk is uncertain.
- Use APPROVED when no applicable violation is established.
- Never invent flaky-test results.
- Phase 2 must not generate fixes. Return an empty fixes list.
- Confidence must be between 0 and 1.
- Return JSON only.
"""

    response = await groq_client.chat.completions.create(
        model=get_model(),
        messages=[
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": (
                    f"PR investigation:\n{user_prompt}\n\n"
                    f"Collected evidence:\n{evidence_text}"
                ),
            },
        ],
        response_format={"type": "json_object"},
        temperature=0,
        max_completion_tokens=4000,
    )

    content = response.choices[0].message.content

    if not content:
        raise RuntimeError("Groq returned an empty structured verdict.")

    verdict_data = json.loads(content)

        # Normalize precedent references to canonical IDs.
    normalized_precedents = []

    # First, extract IDs explicitly returned by Groq.
    for precedent in verdict_data.get("violated_precedents", []):
        match = re.search(r"\b(?:INC|PR|CI)-\d+\b", str(precedent))
        if match:
            normalized_precedents.append(match.group(0))

    # Also extract IDs from the risk summary and citation quotes.
    evidence_text = " ".join([
        str(verdict_data.get("risk_summary", "")),
        " ".join(str(item) for item in verdict_data.get("citation_quotes", [])),
    ])

    evidence_ids = re.findall(
        r"\b(?:INC|PR|CI)-\d+\b",
        evidence_text,
    )

    normalized_precedents.extend(evidence_ids)

    verdict_data["violated_precedents"] = list(
        dict.fromkeys(normalized_precedents)
    )

    return ReviewResponse.model_validate(verdict_data)

def build_diff_context(diff_text: str) -> dict:
    """Extract structured information from a PR diff."""

    parsed = parse_diff(diff_text)
    changed_paths = get_changed_paths(diff_text)

    return {
        "changed_paths": changed_paths,
        "changed_file_count": parsed["changed_file_count"],
        "total_additions": parsed["total_additions"],
        "total_deletions": parsed["total_deletions"],
        "files": parsed["files"],
    }
