# IntelliStudy (simplified edition)

**An AI study assistant that works only from your own lecture files, and always shows where an answer comes from.**

Graduation project, Ain Shams University (2026). This is the **simplified edition**: it keeps two features and
everything they need.

- **Ask your materials.** Ask questions about your uploaded PDFs, slides and Word documents. Answers come only from
  your material, with numbered citations to pages and slides. Questions your lectures don't cover are refused, not
  guessed.
- **Summaries.** A structured summary of a document, or one combined summary of several documents, every sentence
  cited to the file and page or slide it comes from.

Everything they depend on is kept unchanged: accounts and sessions, courses, upload validation, sandboxed parsing,
OCR, chunking, embeddings and the per-user, per-course vector index, background jobs, rate limits and the daily token
budget, error handling and the security checks.

**Removed** from the full edition: quiz generation, quiz taking and grading, attempts and history, retry of missed
questions, topics, mastery, personalized practice and the practice plan, together with their API routes, screens,
components, hooks, API types, tests and documents. Their database tables are dropped by migration
`0012_remove_quiz_mastery`, which keeps every other row (see [Upgrading an existing database](#upgrading-an-existing-database)).

## Engineering highlights

- **Retrieval-Augmented Generation:** BGE embeddings (`BAAI/bge-small-en-v1.5`), ChromaDB search scoped to each user
  and course, cross-encoder re-ranking, and a relevance threshold calibrated on 87 labelled queries.
- **Grounded answers:** every sentence is checked against its cited passage; unsupported sentences are removed. On 111
  gold cases with DeepSeek: refusal recall 37/37, correct source cited 95%.
- **Cited summaries:** map batches per document, every sentence grounding-checked, page and slide ranges taken from the
  citations; combined summaries call the model per document, so documents are never mixed in one prompt.
- **Secure document processing:** file type checked by content, ZIP-bomb and macro detection, parsing in a sandboxed
  process with no access to secrets and with CPU, memory and time limits.
- **Security by contract:** a written security contract enforced by release-gate tests (one test per gate row), a
  whole-API route sweep (every route needs a token, every id route gives the same 404 to other users) and an OWASP
  Top 10 / OWASP Top 10 for LLM Applications review with no open item.

## Quick start

Requirements: Python 3.12, Tesseract OCR, Node.js 22 (frontend), Linux or macOS.

```bash
python3.12 -m venv .venv && source .venv/bin/activate
pip install uv && uv pip install -r requirements.lock.txt
cp .env.example .env        # never commit .env
python -c "import secrets; print(secrets.token_urlsafe(32))"   # put into INTELLISTUDY_JWT_SECRET
# optional: INTELLISTUDY_DEEPSEEK_API_KEY=... (without it, chat answers "llm_unavailable" and summaries return 503)
python -m backend.app.db.migrate
MALLOC_ARENA_MAX=2 uvicorn --factory backend.app.main:create_app --no-proxy-headers --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000/docs` for the interactive API. The web app is in `frontend/`
([`frontend/README.md`](frontend/README.md)): `cd frontend && npm ci && npm run dev`.

### Upgrading an existing database

Run `python -m backend.app.db.migrate` after pulling. On a database of the full edition, migration
`0012_remove_quiz_mastery` deletes queued or finished quiz generation jobs and drops the quiz, attempt, topic and
mastery tables; users, courses, documents, conversations, summaries, combined summaries and the usage ledger keep all
their rows. **Back up `data/backend/intellistudy.sqlite3` first: removed quiz data is not restored by a downgrade.**

## Tests and checks

```bash
python -m unittest discover -s backend/tests -t .   # backend (INTELLISTUDY_SKIP_SLOW=1 skips slow tests)
python -m unittest discover -s tests -t .           # AI pipeline
python -m ruff check ai backend tests evaluation security
python -m mypy ai backend
cd frontend && npm run lint && npm run typecheck && npm test && npm run build
cd frontend && npx playwright test                  # end-to-end, against a throwaway backend and a stub model
```

Local run of the simplified edition (2026-12-11): 421 backend tests and 800 AI-pipeline tests (17 skipped,
1 expected failure) passing; ruff and mypy clean; 250 Vitest tests passing; production build passing;
40 Playwright end-to-end tests passing (real backend, production build, deterministic stub model).

## Repository layout

| Path | Contents |
|---|---|
| `ai/` | AI pipeline: ingestion, chunking, embeddings, vector store, retrieval, answering |
| `backend/` | FastAPI application, migrations and backend tests ([`backend/README.md`](backend/README.md) lists every endpoint) |
| `frontend/` | Next.js web app: accounts, courses, uploads, chat and summaries ([`frontend/README.md`](frontend/README.md)) |
| `tests/` | AI-pipeline tests |
| `evaluation/` | offline retrieval and answer evaluation harnesses |
| `security/` | isolated-stack security sweep and load-test tooling |
| `docs/` | architecture, security contract, release gates, plans |

## Documentation

| Start here | |
|---|---|
| [`docs/SYSTEM_OVERVIEW.md`](docs/SYSTEM_OVERVIEW.md) | one-page summary |
| [`docs/DEMO_SCRIPT.md`](docs/DEMO_SCRIPT.md) | the live demo (chat and summaries) |
| [`docs/SECURITY_VERIFICATION.md`](docs/SECURITY_VERIFICATION.md) | the contract test matrix and the OWASP review |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | engineering process and rules |

The architecture, security contract, threat model, performance records, timeline and design specifications in
`docs/` are kept as records of the project. Each one that mentions the removed features starts with a note saying so;
where they describe quizzes, attempts or mastery, they describe the original full edition.

## Status

- **Backend:** accounts, courses, upload and processing, grounded chat, per-document and combined summaries; whole-API
  security verification and the end-to-end slice (gates M1-M5, trimmed to the kept features).
- **Frontend:** F0 (accounts, dashboard, courses, uploads) and F1 (grounded summaries and chat).
- **Before production or public use:** HTTPS and deployment hardening, a privacy notice and consent for the external AI
  provider, account deletion ([`docs/RELEASE_READINESS_PLAN.md`](docs/RELEASE_READINESS_PLAN.md)), and the production
  items in [`docs/PRODUCTION_FUTURE_WORK.md`](docs/PRODUCTION_FUTURE_WORK.md). Green CI is not evidence of production
  readiness.

## Hardening already done

These sprints were done on the full edition, before the simplification; their measurements were taken there.
Their protections are kept; the security sweep and load-test scripts in `security/` now exercise chat and summaries
instead of quizzes (`query_counts.py` and `volume.py` were re-run on the simplified edition).

### Security and resilience (Sprint 1)

Scope: an authorized, defensive assessment of the local system only. All tests are non-destructive and run on an
isolated local stack with its own test database; no external system or third-party service is tested.
**Complete** (2026-11-28/29; six commits, CI green): findings, fixes and measurements are in
[`docs/SPRINT1_SECURITY_REPORT.md`](docs/SPRINT1_SECURITY_REPORT.md). "Exists" here means built and tested on
localhost; it is not a claim of production readiness. The deferred production items are PFW-01..PFW-08 in
[`docs/PRODUCTION_FUTURE_WORK.md`](docs/PRODUCTION_FUTURE_WORK.md).

| Item | Status | What exists now, and what is left |
|---|---|---|
| Threat model | Exists | [`docs/THREAT_MODEL.md`](docs/THREAT_MODEL.md): data flow, assets, trust boundaries (including the Next.js proxy), attack surface, abuse cases, test plan. |
| Authorization matrix | Exists | In the threat model (section 7). Evidence: the route-wide unit test (`test_g5_security.py`) and a live sweep of the isolated stack (`security/authz_sweep.py`; 44 operations and 0 violations when measured on the full edition, mixed id arrays included). |
| Upload and proxy authentication order | Exists | `/api/v1` goes through a streaming route handler instead of the rewrite: unauthenticated or oversized uploads are refused before a byte is read, bodies are backpressured (with a stalled backend, 4.3 MiB accepted instead of 90 MiB), and the client address reaches the backend. The 100 MB per-file limit is unchanged. |
| Course, conversation and retry limits | Exists | New per-user limits: course creation 30/h, conversation creation 60/h, document retry 10/h, password change 5/h; registration also 200/h site-wide. |
| Rate limiting | Exists (single process) | Per-IP limits now see each browser user's address (they were global behind the proxy: finding S1-01). A forged `X-Forwarded-For` can still escape them while Next.js is reached directly; the deployment's edge proxy must overwrite it (R1). A shared store for several processes is also R1. |
| Atomic generation deduplication | Exists | Migration 0009: partial unique indexes decide which concurrent identical request creates the job; only that one is charged. Measured: 10 logical operations created 45 jobs before, 10 after. One background runner, so no per-user concurrency cap was needed. |
| CSP and security headers | Exists | A nonce-based CSP on every page (`frontend/middleware.ts`), enforced; the whole E2E suite runs under it with no violation. HSTS belongs to the TLS proxy (R1). |
| ZIP-bomb and parser defenses | Exists | M2 defenses plus Sprint 1: symlink entries and NUL-byte member names rejected, low-threshold tests for every archive limit, an output-size test, embedded and nested objects. |
| Security regression tests | Exists | M1-M5 gate tests plus 31 new backend tests (`test_s1_*`), 9 proxy unit tests and 4 browser tests (`security.spec.ts`). |
| Controlled load baseline | Exists | `security/loadtest/` (Locust): read, control and generation-admission flows at 1/10/25/50 users, a 100-user read spike and recovery, with the provider mocked. Every local target met: 0% read errors, read p95 ≤ 9 ms. |
| Before/after report | Exists | [`docs/SPRINT1_SECURITY_REPORT.md`](docs/SPRINT1_SECURITY_REPORT.md). Open decisions: the lockout trade-off (S1-10) and registration behind a shared campus network (S1-15). |

### Performance, capacity and overload hardening

Scope: measured operating limits and graceful overload before audio adds heavier work. Done 2026-11-30 to 2026-12-01, on localhost
only, measured on the final configuration (64 threads, 24 chat slots). The numbers describe the tested envelope of one machine, not a production service level. Record:
[`docs/PERFORMANCE_AND_CAPACITY.md`](docs/PERFORMANCE_AND_CAPACITY.md).

| Item | Status | What exists now, and what is left |
|---|---|---|
| Overload behaviour | Exists | A connection-pool deadlock collapsed the service at about 100 clients without think time (25 requests a second, 30 s timeouts, no recovery within 60 s). Now: admission control before any thread, with threads and connections sized in order. Overload gets a fast 503 with `Retry-After`; normal service within about 5 s of the load dropping. 0 unexpected errors in about 3.4 million requests across the final runs. |
| Rate limiting | Exists | The existing sliding-window security and cost limits are kept. New: a per-user token bucket (burst 60, 10 a second), with `RateLimit-*` headers. Per process. |
| Concurrency and queues | Exists | Separate slots for ordinary requests, chat and uploads. Generation: 3 active jobs per user (429) and 50 queued for all (503). Processing: 100 queued for all (503). Round-robin order across users; a per-job execution deadline (`generation_timeout`) and queue-wait deadlines (`queue_expired`); the provider's `Retry-After` honoured. Spike, capacity and breakpoint measured per class (reads, login, upload, writes, job admission, polling). |
| Database | Exists | Constant query counts per read at the tested volumes. The connection is released while the provider answers. Query p95 ≤ 5 ms and pool wait ≤ 0.1 ms under every load; 0 lock errors. SQLite stays single-writer. |
| Caching | Not added, on purpose | No read costs more than about 15 ms at the tested volumes, and the limit is the CPU of the Python process, not the database. Every API response stays `no-store`. |
| Observability | Exists | `/internal/metrics`: loopback only, off by default, low-cardinality labels. HTTP, database (queries, transactions, pool wait, busy errors), job lifecycle (admitted, deduplicated, rejected, started, finished by outcome, queue wait, execution) and event-loop lag, with a configuration fingerprint. |
| Multi-process / shared store | Not started (PFW-01, PFW-04, PFW-05) | Measured: 2 and 4 processes give about 2.4× and 4.6× read throughput, but multiply in-memory limits (5 → 10 → 19 logins passing a limit of 5) and break the embedded vector store. One process is enforced by default. |
| Endurance | Exists (30 min) | Stable latency (p95 6–7 ms), no stuck jobs, flat file descriptors and WAL; RSS level at about 800 MiB with `MALLOC_ARENA_MAX=2` (now documented). A 4–8 hour run is scripted, not run. |
| Conversation messages | Not started (pre-production blocker) | One conversation returns every message (823 KiB at 2,000). Pagination changes the chat contract and is a follow-up. |

## Possible next step

### Audio MVP (not started)

Scope: study from recorded lectures as well as documents. Nothing audio-related exists; uploads accept PDF, PPTX and
DOCX only.

| Item | Status | Notes |
|---|---|---|
| Audio upload and validation (MP3, WAV, M4A) | Not started | Would extend the content-checked upload path. Duration and size limits are not set; they are to be decided from measurement. |
| Asynchronous transcription | Not started | A background job, like document processing. The transcription model and its runtime (local or hosted) are an open decision. If audio is sent to an external provider, the P1 privacy consent is required before any non-team user. |
| Timestamped transcript | Not started | |
| Indexing into summary and chat flows | Not started | Would reuse chunking, embeddings and the course-scoped vector store. |
| Timestamp citations and audio player | Not started | Citations today point to pages and slides. |

Built by the IntelliStudy team; backend and AI pipeline led by Mohamed Amir Kamal; supervised by Prof. Gamal Ebrahim.
