
import asyncio
import inspect
import os
import re

import httpx
from band import Agent, AgentConfig
from band.core import SimpleAdapter

from app.config import settings


API_URL = os.getenv(
    "PRECEDENT_API_URL",
    "http://127.0.0.1:8000",
)

BAND_USER_HANDLE = "shahidhussainmohd7869"


class PrecedentBandAdapter(SimpleAdapter):

    async def on_message(
        self,
        msg,
        tools,
        history,
        participants_msg,
        contacts_msg,
        *,
        is_session_bootstrap,
        room_id,
    ):
        content = (msg.content or "").strip()

        if not content:
            return

        # HELP
        if re.search(
            r"(?m)^\s*/help\b",
            content,
            re.IGNORECASE,
        ):
            await self._reply(
                tools,
                "🛡️ PRECEDENT COMMANDS\n\n"
                "/help - Show commands\n\n"
                "/review repo_id :: PR title\n"
                "Submit a Git diff for review.\n\n"
                "/accept review_id fix_id\n"
                "Accept a recommended fix.\n\n"
                "/reject review_id fix_id :: reason\n"
                "Reject a fix and remember why.\n\n"
                "For reviews, include your Git diff in a code block."
            )
            return

        # ACCEPT
        if re.search(
            r"(?m)^\s*/accept\b",
            content,
            re.IGNORECASE,
        ):
            await self._handle_fix_action(
                tools,
                content,
                action="accept",
            )
            return

        # REJECT
        if re.search(
            r"(?m)^\s*/reject\b",
            content,
            re.IGNORECASE,
        ):
            await self._handle_fix_action(
                tools,
                content,
                action="reject",
            )
            return

        # REVIEW
        if re.search(
            r"(?m)^\s*/review\b",
            content,
            re.IGNORECASE,
        ):
            await self._handle_review(
                msg,
                tools,
                content,
            )
            return

        await self._reply(
            tools,
            "I'm Precedent. Send /help to see available commands."
        )

    # ---------------------------------
    # FIX ACCEPTANCE AND REJECTION
    # ---------------------------------
    async def _handle_fix_action(
        self,
        tools,
        content,
        action,
    ):
        try:
            lines = content.splitlines()

            header = next(
                (
                    line.strip()
                    for line in lines
                    if re.match(
                        rf"^\s*/{action}\b",
                        line,
                        re.IGNORECASE,
                    )
                ),
                "",
            )

            if not header:
                raise ValueError(
                    f"Could not find /{action} command."
                )

            # Extract IDs directly, ignoring Band mentions
            # and Markdown formatting.
            review_match = re.search(
                r"\brev-[A-Za-z0-9_-]+\b",
                header,
            )

            fix_match = re.search(
                r"\bfix-[A-Za-z0-9_-]+\b",
                header,
            )

            if not review_match or not fix_match:
                raise ValueError(
                    f"Use: /{action} review_id fix_id"
                )

            review_id = review_match.group(0)
            fix_id = fix_match.group(0)

            rationale = ""

            if action == "reject":

                if "::" not in header:
                    raise ValueError(
                        "Use: /reject review_id fix_id :: reason"
                    )

                rationale = header.split(
                    "::",
                    1,
                )[1].strip()

                if not rationale:
                    raise ValueError(
                        "Please provide a rejection reason."
                    )

        except ValueError as exc:
            await self._reply(
                tools,
                f"Invalid command: {exc}"
            )
            return

        await self._reply(
            tools,
            f"⏳ Processing fix {action}..."
        )

        payload = {
            "review_id": review_id,
            "fix_id": fix_id,
        }

        if action == "reject":
            payload["rationale"] = rationale

        try:
            async with httpx.AsyncClient(
                timeout=60.0
            ) as client:

                response = await client.post(
                    f"{API_URL.rstrip('/')}/api/fix/{action}",
                    json=payload,
                )

                response.raise_for_status()
                result = response.json()

            await self._reply(
                tools,
                "🛡️ PRECEDENT FIX HISTORY\n\n"
                f"Status: {action.upper()}\n"
                f"Review ID: {review_id}\n"
                f"Fix ID: {fix_id}\n\n"
                f"{result.get('message', 'Action completed.')}\n\n"
                "The decision has been submitted to "
                "Precedent's fix-history system."
            )

        except httpx.HTTPStatusError as exc:
            detail = ""

            try:
                detail = exc.response.json().get(
                    "detail",
                    "",
                )
            except Exception:
                pass

            await self._reply(
                tools,
                f"Fix {action} failed. "
                f"HTTP {exc.response.status_code}.\n"
                f"{detail or 'Check the review ID and fix ID.'}"
            )

        except httpx.RequestError as exc:
            print(
                "Fix action connection error:",
                repr(exc),
            )

            await self._reply(
                tools,
                "Cannot reach the Precedent API. "
                "Make sure the backend is running."
            )

        except Exception as exc:
            print(
                "Fix action error:",
                repr(exc),
            )

            await self._reply(
                tools,
                "An unexpected error occurred while processing "
                "the fix action. Check backend logs."
            )

    # ---------------------------------
    # REVIEW PROCESSING
    # ---------------------------------
    async def _handle_review(
        self,
        msg,
        tools,
        content,
    ):
        try:
            lines = content.splitlines()

            header = next(
                (
                    line.strip()
                    for line in lines
                    if re.match(
                        r"^\s*/review\b",
                        line,
                        re.IGNORECASE,
                    )
                ),
                "",
            )

            if not header:
                raise ValueError(
                    "Could not find /review command."
                )

            # Remove Markdown-formatted Band mentions.
            header = re.sub(
                r"<@[^>]+>|[*_]*@[\w.-]+[*_]*",
                "",
                header,
            ).strip()

            command = re.sub(
                r"^/review\b",
                "",
                header,
                flags=re.IGNORECASE,
            ).strip()

            if "::" not in command:
                raise ValueError(
                    "Use: /review repo_id :: PR title"
                )

            repo_id, pr_title = [
                part.strip()
                for part in command.split("::", 1)
            ]

            if not repo_id or not pr_title:
                raise ValueError(
                    "Repository ID and PR title are required."
                )

            # Extract fenced Git diff.
            diff_match = re.search(
                r"```[^\r\n]*\r?\n(.*?)```",
                content,
                flags=re.DOTALL,
            )

            if diff_match:
                diff_text = diff_match.group(1).strip()

            else:
                # Fallback if Band removes Markdown fences.
                diff_start = content.find("diff --git ")

                if diff_start == -1:
                    raise ValueError(
                        "Could not find a Git diff. "
                        "Include a diff --git header."
                    )

                diff_text = content[diff_start:].strip()

                diff_text = re.sub(
                    r"\s*```\s*$",
                    "",
                    diff_text,
                ).strip()

            if not diff_text:
                raise ValueError(
                    "The diff cannot be empty."
                )

            if "diff --git " not in diff_text:
                raise ValueError(
                    "The supplied content is not a valid Git diff."
                )

        except ValueError as exc:
            await self._reply(
                tools,
                f"Invalid review request: {exc}"
            )
            return

        await self._reply(
            tools,
            f"🔍 Precedent is reviewing **{pr_title}**..."
        )

        try:
            async with httpx.AsyncClient(
                timeout=180.0
            ) as client:

                response = await client.post(
                    f"{API_URL.rstrip('/')}/api/review",
                    json={
                        "repo_id": repo_id,
                        "pr_title": pr_title,
                        "diff_text": diff_text,
                        "author": (
                            msg.sender_name or msg.sender_id
                        ),
                        "source": "band",
                    },
                )

                response.raise_for_status()
                result = response.json()

            await self._reply(
                tools,
                self._format_result(result)
            )

        except httpx.HTTPStatusError as exc:
            print(
                "Review API error:",
                exc.response.status_code,
                exc.response.text[:1000],
            )

            await self._reply(
                tools,
                f"Review failed: HTTP "
                f"{exc.response.status_code}."
            )

        except httpx.RequestError as exc:
            print(
                "Review connection error:",
                repr(exc),
            )

            await self._reply(
                tools,
                "Cannot reach the Precedent API. "
                "Make sure the backend is running."
            )

        except Exception as exc:
            print(
                "Unexpected review error:",
                repr(exc),
            )

            await self._reply(
                tools,
                "An unexpected review error occurred. "
                "Check the backend logs."
            )

    # ---------------------------------
    # BAND REPLY
    # ---------------------------------
    async def _reply(
        self,
        tools,
        content,
    ):
        result = tools.send_message(
            content,
            mentions=[BAND_USER_HANDLE],
        )

        if inspect.isawaitable(result):
            await result

    # ---------------------------------
    # REVIEW RESULT FORMATTER
    # ---------------------------------
    def _format_result(self, result):

        confidence = result.get(
            "confidence",
            0,
        ) or 0

        lines = [
            "🛡️ PRECEDENT REVIEW",
            "",
            f"Verdict: {result.get('verdict', 'UNKNOWN')}",
            f"Confidence: {confidence:.0%}",
            "",
            "Risk assessment:",
            result.get("risk_summary")
            or "No risk summary provided.",
        ]

        # Historical precedents
        precedents = result.get(
            "violated_precedents",
            [],
        )

        if precedents:
            lines.extend([
                "",
                "Historical precedents:",
            ])

            lines.extend(
                f"• {item}"
                for item in precedents
            )

        # Evidence citations
        citations = result.get(
            "citation_quotes",
            [],
        )

        if citations:
            lines.extend([
                "",
                "Evidence:",
            ])

            lines.extend(
                f"• {item}"
                for item in citations[:5]
            )

        # Recommended fixes
        fixes = result.get(
            "fixes",
            [],
        )

        if fixes:
            lines.extend([
                "",
                "Recommended fixes:",
            ])

            for fix in fixes[:3]:

                fix_confidence = (
                    fix.get("confidence", 0) or 0
                )

                lines.append(
                    f"• {fix.get('title', 'Suggested fix')} "
                    f"(confidence: {fix_confidence:.0%})"
                )

                lines.append(
                    f"  {fix.get('rationale', '')}"
                )

                fix_id = (
                    fix.get("fix_id")
                    or fix.get("id")
                )

                if fix_id:
                    lines.append(
                        f"  Fix ID: {fix_id}"
                    )

        lines.extend([
            "",
            f"Review ID: {result.get('review_id', 'Unavailable')}",
        ])

        return "\n".join(lines)


# ---------------------------------
# START BAND AGENT
# ---------------------------------
async def main():

    if (
        not settings.BAND_AGENT_ID
        or not settings.BAND_API_KEY
    ):
        raise RuntimeError(
            "Configure BAND_AGENT_ID and BAND_API_KEY in .env"
        )

    adapter = PrecedentBandAdapter()

    agent = Agent.create(
        adapter=adapter,
        agent_id=settings.BAND_AGENT_ID,
        api_key=settings.BAND_API_KEY,
        config=AgentConfig(),
    )

    if inspect.isawaitable(agent):
        agent = await agent

    print("Precedent Band agent starting...")

    result = agent.run()

    if inspect.isawaitable(result):
        await result


if __name__ == "__main__":
    asyncio.run(main())
