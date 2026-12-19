# Precedent 🛡️
### AI-Powered Architecture Guardian

**Remember every mistake. Never repeat it. Always know the fix.**

Precedent is an AI-powered architecture guardian that reviews code changes, remembers historical engineering mistakes, detects recurring architectural violations, and recommends fixes backed by historical evidence and engineering standards.

Unlike a conventional code reviewer, Precedent uses persistent memory to understand what went wrong in the past and prevent the same mistakes from happening again.

---

## 1. The Problem

Software teams repeatedly encounter the same engineering mistakes:

- Blocking synchronous operations inside asynchronous routes.
- Reintroducing previously fixed bugs.
- Violating established architecture standards.
- Repeating flaky-test patterns.
- Applying fixes that were previously rejected.
- Losing valuable engineering knowledge when developers leave a project.

Traditional code review tools primarily inspect the current code change.

They often lack persistent, project-specific knowledge of previous incidents, accepted fixes, rejected fixes, and architectural decisions.

**Precedent addresses this problem through persistent engineering memory and AI-assisted code review.**

## 2. Our Solution

Precedent acts as an architecture guardian between developers and their code changes.

Its primary responsibilities are:

1. Remember historical engineering incidents.
2. Retrieve relevant precedents during code review.
3. Detect recurring architectural violations.
4. Block or warn about risky code changes.
5. Recommend concrete fixes.
6. Verify proposed fixes against available memory, CI records, and architecture standards.
7. Remember whether developers accepted or rejected recommendations.

### Core philosophy

> Every engineering mistake should become reusable knowledge. Every future code review should benefit from that knowledge.

## 3. Key Features

### AI-powered pull request auditing

- Analyze Git diffs.
- Identify potential architectural violations.
- Produce structured review verdicts.
- Provide confidence scores and risk assessments.
- Reference historical incidents.

### Persistent engineering memory

Powered by Hindsight Cloud.

- Retain engineering incidents.
- Recall relevant historical precedents.
- Reflect over accumulated engineering knowledge.
- Maintain separate repository memory and architecture standards banks.

### Historical precedent enforcement

Precedent currently has five active directives:

1. **Traceable Historical Citations** — provide evidence for historical claims.
2. **Prevent Stale Precedents** — avoid applying outdated engineering decisions.
3. **Always Provide a Concrete Fix** — blocked and warning reviews should include actionable recommendations.
4. **Verify Every Proposed Fix** — check available memory, CI records, and architecture standards.
5. **Respect Rejected Fix History** — account for previously rejected recommendations.

### Intelligent fix recommendations

When a review identifies a problem, Precedent can:

- Generate a recommended fix.
- Explain why the fix is necessary.
- Assign confidence and effort estimates.
- Check relevant historical evidence.
- Record developer acceptance or rejection.

### Immutable fix decisions

Precedent protects recorded decisions.

- New fixes can be accepted or rejected.
- Repeating the same decision is idempotent.
- Changing an accepted decision to rejected is blocked.
- Changing a rejected decision to accepted is blocked.
- Contradictory changes return HTTP 409 Conflict.

A reversal workflow is not currently implemented.

### Multiple interaction surfaces

| Surface | Purpose | Status |
|---|---|---|
| Web dashboard | Visual review and incident management | MVP implemented |
| Band AI agent | Conversational code review and fix decisions | Tested |
| OpenClaw | Terminal-based AI agent integration | Pending configuration |

---

## 4. Technology Stack

### Backend

- Python 3.11+ compatible codebase (currently developed using Python 3.13).
- FastAPI
- Pydantic
- SQLAlchemy
- SQLite
- HTTPX
- Uvicorn

### Frontend

- React
- Vite
- TypeScript
- Tailwind CSS

### AI and memory

- Groq API
- Primary model: `openai/gpt-oss-120b`
- Configurable alternative: `qwen/qwen3-32b`
- Hindsight Cloud
- Hindsight Python SDK

### Agent integrations

- Band AI Desktop
- `band-sdk`
- OpenClaw
- `@vectorize-io/hindsight-openclaw` (planned integration)

### Supplementary local model

- Ollama
- `qwen2.5-coder:1.5b`

Ollama is supplementary. Groq remains the mandatory primary reasoning provider.

---

## 5. System Architecture

```text
                 DEVELOPER
                     |
          +----------+----------+
          |          |          |
       WEB UI      BAND      OPENCLAW
          |          |          |
          |          |     [Integration
          |          |      pending]
          +----------+----------+
                     |
                FASTAPI
                     |
          +----------+----------+
          |          |          |
       GROQ      HINDSIGHT    SQLITE
      REASONING    MEMORY      HISTORY
          |          |          |
          +----------+----------+
                     |
              REVIEW ENGINE
                     |
          +----------+----------+
          |          |          |
       VERDICT    FIX ENGINE   AUDIT
          |          |          |
          +----------+----------+
                     |
              DEVELOPER DECISION
                ACCEPT / REJECT
```

### Review processing pipeline

Precedent uses three Groq reasoning phases.

**Phase 1 — Tool reasoning**

The AI investigates the code change using available tools.

Available tools:

- `get_module_commit_history`
- `check_flaky_tests`
- `search_repo_memories`
- `inspect_knowledge_standard`

**Phase 2 — Structured verdict**

The AI produces a structured review containing:

- Verdict
- Confidence
- Risk assessment
- Violated precedents
- Historical citations
- Recommended actions

**Phase 3 — Fix generation**

When the verdict is not APPROVED, the fix engine generates concrete recommendations and checks them against available historical memory, CI records, and architecture standards.

Deterministic verification supplements AI reasoning for known violations.

---

## 6. Hindsight Memory Architecture

Hindsight Cloud is a mandatory component of Precedent.

Configured memory banks:

| Bank | Purpose |
|---|---|
| `repo_demo` | Repository incidents, precedents, and fix history |
| `repo_standards` | Architecture standards and engineering guidance |

Precedent uses three fundamental memory operations:

- **Retain:** Store incidents, outcomes, and developer decisions.
- **Recall:** Retrieve relevant historical engineering knowledge.
- **Reflect:** Reason over accumulated memory.

Memory is used to provide historical context during subsequent reviews.

Official documentation: https://docs.hindsight.ai/cloud/

---

## 7. Architecture Rules and Example

One tested architecture rule is:

**Do not use synchronous HTTP requests inside asynchronous FastAPI routes.**

Problematic example:

```python
import requests

async def get_order(order_id):
    response = requests.get(
        f"https://api.example.com/orders/{order_id}"
    )
    return response.json()
```

Precedent recognizes this as a violation of precedent `INC-112`.

Expected recommendation:

```python
import httpx

async def get_order(order_id):
    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"https://api.example.com/orders/{order_id}"
        )
        response.raise_for_status()

    return response.json()
```

The recommendation uses asynchronous HTTP operations to avoid blocking the event loop.

Precedent's current deterministic guard specifically checks newly added synchronous `requests` calls in async FastAPI router diffs. It is a targeted MVP safeguard, not a complete Python static-analysis engine.

---

## 8. Band AI Agent Integration

Band is a conversational interface for Precedent.

The agent communicates with the FastAPI backend and supports:

| Command | Purpose |
|---|---|
| `/help` | Display available commands |
| `/review` | Review a repository diff |
| `/accept` | Accept a proposed fix |
| `/reject` | Reject a proposed fix |

### Review command format

```text
/review repo_demo :: Test async HTTP blocking regression

```diff
diff --git a/app/routers/orders.py b/app/routers/orders.py
new file mode 100644
--- /dev/null
+++ b/app/routers/orders.py
@@ -0,0 +1,7 @@
+import requests
+
+async def get_order(order_id):
+    response = requests.get(
+        f"https://api.example.com/orders/{order_id}"
+    )
+    return response.json()
```
```

### Accept a fix

```text
/accept REVIEW_ID FIX_ID
```

### Reject a fix

```text
/reject REVIEW_ID FIX_ID :: Rejection rationale
```

The Band SDK requires a participant mention when sending agent replies. The configured participant handle is:

`shahidhussainmohd7869`

### Verified Band functionality

- Review commands.
- Historical precedent detection.
- Structured verdict responses.
- Fix acceptance.
- Fix rejection.
- Immutable decision enforcement.

---

## 9. Backend API

The FastAPI application currently exposes the following main endpoints.

| Endpoint | Method | Purpose |
|---|---|---|
| `/api/review` | POST | Review a pull request diff |
| `/api/outcome` | POST | Record review outcome |
| `/api/fix/accept` | POST | Accept a proposed fix |
| `/api/fix/reject` | POST | Reject a proposed fix |
| `/api/openclaw/ingest` | POST | OpenClaw ingestion endpoint |
| Demo reset/seed routes | As configured | Demo data management |

Additional endpoints include health checks and incident management.

### API documentation

When the backend is running:

http://127.0.0.1:8000/docs

---

## 10. Database Models

Precedent uses SQLite with SQLAlchemy.

Current models include:

| Model | Responsibility |
|---|---|
| `Incident` | Historical engineering incidents |
| `Repository` | Repository information |
| `PullRequest` | Pull request review information |
| `CIFlakeLog` | CI flakiness records |
| `ReviewAudit` | Review decisions and audit history |
| `FixHistory` | Accepted and rejected fix records |

SQLite provides lightweight local persistence for the MVP.

Hindsight Cloud provides the separate long-term engineering memory layer.

---

## 11. Project Structure

```text
Precedent/
│
├── backend/
│   └── app/
│       ├── main.py
│       ├── config.py
│       ├── db.py
│       ├── models.py
│       ├── schemas.py
│       │
│       ├── hindsight_client.py
│       ├── directives.py
│       ├── groq_runner.py
│       ├── fix_engine.py
│       ├── diff_parser.py
│       ├── tools.py
│       ├── band_bridge.py
│       │
│       ├── routes/
│       │   ├── health.py
│       │   ├── incidents.py
│       │   ├── review.py
│       │   ├── outcome.py
│       │   └── fix_actions.py
│       │
│       ├── setup_hindsight.py
│       ├── setup_knowledge_bank.py
│       ├── seed.py
│       ├── test_tool_reasoning.py
│       └── test_memory_retrieval.py
│
├── frontend/
│   ├── src/
│   │   ├── App.tsx
│   │   ├── App.css
│   │   ├── api.ts
│   │   └── tabs/
│   │       └── PRAuditor.tsx
│   ├── package.json
│   └── vite.config.ts
│
├── .env
├── .gitignore
├── requirements.txt
└── README.md
```

---

## 12. Local Development Setup

### Prerequisites

- Windows 11 or another supported operating system.
- Python 3.11 or newer.
- Node.js and npm.
- Git.
- Groq API access.
- Hindsight Cloud account and API access.
- Band agent credentials for the Band integration.

### Clone the repository

```powershell
git clone https://github.com/shahidcse0786/Precedent.git

cd Precedent
```

### Create a Python virtual environment

```powershell
py -3.13 -m venv .venv

.venv\Scripts\Activate.ps1
```

### Install backend dependencies

```powershell
pip install -r requirements.txt
```

### Configure environment variables

Create a `.env` file in the project root.

Configure the required values using the variable names expected by `backend/app/config.py`.

Required configuration categories:

```env
DATABASE_URL=sqlite:///./precedent.db

GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-120b

HINDSIGHT_API_KEY=your_hindsight_api_key
HINDSIGHT_BASE_URL=https://api.hindsight.ai
HINDSIGHT_BANK_ID=repo_demo
