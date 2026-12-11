# IntelliStudy — Complete Project Context (AI Knowledge-Transfer Document)

> **Purpose of this file.** A single, self-contained transfer of everything known about the IntelliStudy code base, written so that an AI model with **no access to the repository** can understand, reason about, and continue developing the project. Generated on 2026-12-01 from the working tree of branch `post-eval-quality` at commit `248e564` (plus uncommitted user changes in `data/uploads/` only).
>
> **Conventions in this document.** File paths are relative to the repository root `Intellistudy/` unless stated. "VERIFIED" = read in the code. "DOCUMENTED" = taken from the project's own docs, not re-measured. "UNKNOWN"/"UNVERIFIED" = could not be established. Contract rule ids such as `OWN-03`, `RET-05`, `UPL-12`, `JWT-05` refer to the project's internal security contract (explained in the Glossary); code comments cite them constantly. No secret values appear here.

---

## TABLE OF CONTENTS

1. PROJECT IDENTITY AND OVERVIEW
2. PROJECT PURPOSE AND BUSINESS OBJECTIVES
3. COMPLETE TECHNOLOGY STACK
4. COMPLETE SYSTEM ARCHITECTURE
5. PROJECT DIRECTORY STRUCTURE
6. MODULE-BY-MODULE EXPLANATION
7. DETAILED FEATURE IMPLEMENTATION (code-level flows)
8. COMPLETE BUSINESS LOGIC
9. FRONTEND ARCHITECTURE
10. BACKEND ARCHITECTURE
11. DATABASE SCHEMA AND RELATIONSHIPS
12. COMPLETE API REFERENCE
13. AUTHENTICATION AND AUTHORIZATION
14. EXTERNAL SERVICES AND INTEGRATIONS
15. STATE MANAGEMENT AND DATA FLOW
16. IMPORTANT FUNCTIONS AND ALGORITHMS
17. CONFIGURATION AND ENVIRONMENT VARIABLES
18. DEVELOPMENT AND EXECUTION INSTRUCTIONS
19. CURRENT PROJECT IMPLEMENTATION STATUS (as of 2026-12-01)
20. KNOWN BUGS AND TECHNICAL DEBT
21. IMPORTANT ARCHITECTURAL DECISIONS
22. CRITICAL DEPENDENCIES AND BREAKING-CHANGE RISKS
23. GLOSSARY OF PROJECT-SPECIFIC TERMINOLOGY
24. MISSING OR UNVERIFIED INFORMATION
25. COMPLETE AI KNOWLEDGE TRANSFER INSTRUCTIONS

---

## 1. PROJECT IDENTITY AND OVERVIEW

| Field | Value |
|---|---|
| Name | **IntelliStudy** |
| One-line description | An AI study assistant that works **only from the student's own lecture files** and **always shows where an answer comes from**. |
| Type | Graduation project, Ain Shams University (Egypt), 2026. Supervisor: Prof. Gamal Ebrahim. Backend and AI pipeline lead / project owner: Mohamed Amir Kamal. Frontend: "Frontend Team". |
| Repository | GitHub `mohamed242006/Intellistudy` (public URL appears in CONTRIBUTING.md). Branches: `main`, `post-eval-quality` (integration branch, current), `backup/pre-reconcile-20261130`. Tag `v1.0-backend-mvp`. ~70 commits. |
| Local path | `/home/body/Downloads/Intellistudy-project/Intellistudy` (Linux). Sibling folders `../perf-artifacts`, `../sprint1-artifacts`, `../sprint2-artifacts`, `../sprint3-artifacts`, `../git-history-*`, `../reconcile-backup-20261130` hold evidence/backups, **not** part of the repo. |
| Main languages | Python 3.12 (backend + AI pipeline), TypeScript/React (frontend) |
| Size | ~10.5k lines `ai/`, ~9.9k lines `backend/app/`, ~1k lines migrations, ~11k lines backend tests, ~10k lines AI tests, ~11k lines frontend source (features+lib+design-system+app), ~7.8k lines frontend tests, ~13k lines of docs. |
| Users | Students (role `STUDENT`). An `ADMIN` role value exists in the enum but **no admin feature exists**. Every user only ever sees their own data. |

**What it does (feature list, all implemented unless noted):**
1. Account registration/sign-in with secure sessions (short-lived JWT access token in memory + rotating HttpOnly refresh cookie).
2. Course workspaces (create, rename, archive, delete).
3. Upload of lecture files (PDF, PPTX, DOCX; ≤100 MB each; up to 10 per request) → sandboxed parsing (text, OCR for scans/images, tables, figures, slides, speaker notes) → heading-aware chunking → BGE embeddings → Chroma vector index, per user and course.
4. **Grounded chat**: questions answered only from the student's ready documents in that course, with numbered citations to pages/slides; unrelated or unsupported questions are refused (never guessed).
5. **Summaries**: per-document structured summaries, every sentence cited; **combined summaries** over several selected documents.
6. **Quizzes**: 5–30 multiple-choice / true-false questions, each proven by a verbatim evidence quote from the lecture; deterministic (non-AI) validation; regenerate; invalidation when a source is deleted.
7. **Quiz attempts**: start/resume, save answers (correctness hidden), submit (instant deterministic grading), results with cited explanations, "retry wrong answers".
8. **Mastery model (Sprint 2)**: per-topic explainable mastery (`mastery_v1`) built from graded answers, with evidence counts, confidence, recency, consistency and trend. Read-only APIs + dashboard.
9. **Personalized practice (Sprint 3)**: deterministic practice plan (`personalized_practice_v1`); personalized quiz generation is **built but switched OFF** (`personalized_practice_enabled=False`) pending team decision T-7.
10. **Capacity/overload protection (pre-Sprint-4 perf sprint)**: admission control, token buckets, bounded fair job queues, deadlines, `/internal/metrics`.
11. **Not started:** Sprint 4 audio (MP3/WAV/M4A upload, transcription, timestamp citations); production deployment (TLS, PostgreSQL, Redis, multi-worker); account deletion; privacy notice/consent.

---

## 2. PROJECT PURPOSE AND BUSINESS OBJECTIVES

- **Problem:** students study from long slides/PDFs; general chatbots answer from the internet and hallucinate confidently; students lack reliable self-testing on their own material.
- **Solution principle:** Retrieval-Augmented Generation (RAG) restricted to the student's own uploaded material, with **post-hoc verification** of every citation and claim by the backend before the student sees anything. If the material does not support an answer, the system refuses and points to the closest material.
- **Trust requirements that drive the design (business rules, not just engineering):**
  - Every answer/summary sentence must cite a real passage that was actually retrieved from the user's own ready documents; unsupported sentences are removed; a fully unsupported answer is withheld.
  - Quiz answers must be provable by a verbatim quote; no AI judges or grades anything; answer keys never leave the server before submission; submitted attempts are immutable.
  - Absolute data isolation between users (and between courses of one user for retrieval).
  - Mastery is formative only, explainable, never shown without enough evidence ("insufficient evidence" instead of a fake score), never changes grades.
  - Uploaded files are hostile until proven otherwise (content-type sniffing, ZIP-bomb/macro checks, sandboxed parsing without secrets).
  - Cost control: per-user daily LLM token budget (default 200k tokens/UTC day) recorded in a non-refundable ledger.
- **Measured AI quality (DOCUMENTED):** retrieval relevance policy calibrated on 87 labelled queries over 30 real files; answer layer evaluated on 111 gold cases. With DeepSeek (`deepseek-chat`): refusal recall 37/37, gold source cited 95%, citation precision 0.89, no over-answering. With Qwen2.5-3B (local): refusal/attribution held but correctness failed its criterion → a stronger hosted model (DeepSeek) was chosen. Performance demo: 44-page PDF processed in 10.4 s; 10-question quiz in 18.1 s; grading 10 ms.
- **Engineering process objective:** "security by contract" – a written security contract (`docs/backend_security_contract.md`) preceded the backend; each milestone had a release gate whose every row is an automated test (298 gate items M1–M5).

---

## 3. COMPLETE TECHNOLOGY STACK

### 3.1 Backend (Python 3.12; exact pins in `requirements.lock.txt`; direct deps in `backend/requirements.txt`)
| Area | Library | Notes |
|---|---|---|
| Web framework | FastAPI + Uvicorn | App factory `backend.app.main:create_app` (no module-level `app`). Run with `--factory --no-proxy-headers`. Single process enforced. |
| Settings | pydantic-settings ≥2.4 | `INTELLISTUDY_*` env vars + optional `.env` |
| HTTP client | httpx ≥0.27 | LLM provider calls; also test client |
| Passwords | argon2-cffi | Argon2id m=64 MiB, t=3, p=1 |
| Tokens | PyJWT ≥2.9 | HS256 only |
| Multipart | python-multipart ≥0.0.20 | callback (streaming) parser |
| ORM / migrations | SQLAlchemy 2.1.x (2.1.9 in env) + Alembic 1.x (1.20.1) | SQLite (WAL) for demo; PostgreSQL intended |
| Document parsing | PyMuPDF (`pymupdf`), pdfplumber, python-pptx, python-docx, Pillow (13.0.0), pytesseract (+ system Tesseract OCR) | run only inside the sandbox child |
| AI | sentence-transformers (6.0.0), torch **CPU** (2.15.0+cpu, deliberately CPU), transformers tokenizer, chromadb 1.5.9 (embedded `PersistentClient`) | models: `BAAI/bge-small-en-v1.5` (384-d embeddings), `cross-encoder/ms-marco-MiniLM-L-6-v2` (re-ranker) |
| LLM provider | DeepSeek hosted API (OpenAI-compatible `/chat/completions`), default model `deepseek-chat`; alternatives `openai` (default `gpt-4.1-mini`), `local` (Ollama/vLLM, default `http://localhost:11434/v1`, `qwen2.5:3b-instruct`), `none` |
| Quality | ruff (line length 110, py312), mypy (pydantic plugin, `check_untyped_defs`), unittest (stdlib), coverage, gitleaks, pip-audit, pre-commit (gitleaks, ruff, large files, private keys, submodules) |
| Load/security tooling | Locust (only in a scratch tools venv), custom scripts in `security/` |

### 3.2 Frontend (`frontend/package.json`, exact versions)
Next.js 15.5.29 (App Router), React 19.1.10, TypeScript 5.9.3, Tailwind CSS 4.3.5 (`@tailwindcss/postcss`), @tanstack/react-query 5.108.4, react-hook-form 7.92.0 + @hookform/resolvers 5.9.2 + zod 4.6.7, Vitest 5.1.2 + Testing Library + jsdom 26, Playwright 1.65.1 + @axe-core/playwright 4.14.1, openapi-typescript 7.13.0, ESLint 9 (eslint-config-next). Override: `next → postcss 8.5.33`. Node ≥22.12 (CI 24.22.3).

### 3.3 Infrastructure / CI
- GitHub Actions: `.github/workflows/backend.yml` (gitleaks full history; pip-audit on lock with 4 ignored chromadb-server advisories; ruff; mypy; backend unittest; AI unittest; `INTELLISTUDY_SKIP_SLOW=1`; installs Tesseract and CPU torch index) and `frontend.yml` (npm ci, lint, typecheck, vitest incl. static security scan, `npm audit --audit-level=high`, build; then E2E job: Python env + Tesseract + cached HF models, OpenAPI drift check, Playwright against a real throwaway backend using a deterministic stub LLM).
- `docker-compose.yml` exists at root but is **empty** (VERIFIED: 0 meaningful lines) – no containerisation.
- Dev environment (from project memory): Linux, `.venv` with uv-managed CPython 3.12.16, CPU torch; system Python is 3.14 (do not use it); `uv`/`pip-audit` live in a throwaway tools venv.

---

## 4. COMPLETE SYSTEM ARCHITECTURE

### 4.1 Topology (single machine, demo profile)

```
Browser ──HTTP──> Next.js server (frontend, :3000)
                   ├─ pages (client components, CSP nonce per request)
                   └─ /api/v1/* route handler = streaming proxy  ──HTTP──> FastAPI (uvicorn, 127.0.0.1:8000, ONE process)
                                                                         ├─ ASGI middleware stack
                                                                         ├─ /api/v1 routers (sync handlers on anyio thread pool, 64 threads)
                                                                         ├─ JobRunner thread (document processing, 1 job at a time)
                                                                         │     └─ spawns sandbox child: python -m backend.app.worker.parse_child
                                                                         ├─ GenerationRunner thread (summaries/quizzes, 1 job at a time)
                                                                         ├─ AIContainer (lazy BGE embedder, MiniLM reranker, Chroma, parent store, LLM provider)
                                                                         ├─ SQLite DB data/backend/intellistudy.sqlite3 (WAL)
                                                                         ├─ files data/backend/storage/{owner}/{doc}/original.*
                                                                         ├─ Chroma data/backend/index/chroma/, parents data/backend/index/parents.sqlite3
                                                                         └─ HTTPS ──> DeepSeek API (LLM)  [only external service]
```
- The browser **never** talks to FastAPI directly; CORS origins exist only for local dev convenience.
- The backend is a **modular monolith**: `api/v1` (HTTP, schemas) → `services` (business logic, ownership, transactions) → `db` (ORM) and `ai/` (pure-Python AI library, framework-free). `ai/` never imports `backend`; backend reaches `ai/` only via `services/ai_container.py`, `services/retrieval.py`, `services/sources.py` and the sandbox.

### 4.2 Request pipeline (backend, VERIFIED in `main.py`)
Starlette runs last-added middleware first:
`RequestIdMiddleware` → `SecurityHeadersMiddleware` → `BodySizeLimitMiddleware` (64 KiB JSON; upload route exempt by exact regex) → `CORSMiddleware` → `UnhandledErrorMiddleware` (any exception → 500 problem, or 503 `database_outdated` for schema errors) → `CapacityMiddleware` (token bucket → admission slot) → router → dependencies (`get_session`, `get_current_user`, …) → route → service.
- Request id: accepts a well-formed `X-Request-ID` (`[A-Za-z0-9-]{8,64}`) or generates one; echoed in the response and every problem body and log line.
- Security headers on every response: `nosniff`, `Referrer-Policy: no-referrer`, `X-Frame-Options: DENY`, `CSP default-src 'none'; frame-ancestors 'none'` (docs pages get a looser CSP), `Cross-Origin-Resource-Policy: same-origin`; `Cache-Control: no-store` on all `/api/` responses.
- CORS: explicit origins (default `http://localhost:3000, http://localhost:5173, http://127.0.0.1:5173`), credentials allowed, methods GET/POST/PUT/PATCH/DELETE, headers `Authorization, Content-Type, X-Requested-With, X-Request-ID, Idempotency-Key`, exposes `X-Request-ID, Retry-After, RateLimit-*`. Wildcards are rejected at config load.

### 4.3 Startup / shutdown (`create_app` lifespan)
1. `configure_logging(secret_values)` – JSON logs with secret redaction.
2. Build engine (pool = threads+4), instrument metrics, `LoopLagSampler`, `AIContainer`, `PasswordService`, `TokenService`, `AuthService`, `CapacityState`, `FileStorage`, `DocumentService`, `UsageLedger`, `ChatService`, `JobRunner`, `GenerationRunner`, `GenerationService`, `AttemptService`; all stored on `app.state`.
3. Lifespan start: set anyio thread limiter to `api_threads`; start lag sampler; if worker enabled take the **single-process file lock**; sweep abandoned `.incoming/*.part` > 1 h; detect outdated schema; if worker enabled and schema current → `jobs.start()` and `generation_runner.start()` (each first `recover()`s jobs left `running`).
4. Shutdown: stop runners (join ≤30 s), close AI container (provider client, parent store), dispose engine, stop sampler, release lock.
- `GET /internal/metrics` (outside `/api/v1`): 404 unless `metrics_enabled` and the peer is loopback **and** no `X-Forwarded-For` header (so it can't be reached through the Next proxy). Returns counters, histograms, gauges and a 12-char config fingerprint.

### 4.4 Concurrency model
- Sync route handlers run in anyio's thread pool (64). Capacity middleware runs in the event loop. Two daemon background threads (processing, generation), each one job at a time, woken by `notify()` or every 2 s. The sandbox parser runs as a subprocess. Embedded Chroma is single-process → **one uvicorn process only** (`--workers` forbidden; a second process on the same data dir fails at startup).
- SQLite is single-writer; WAL lets readers proceed. Critical races are resolved by **atomic conditional UPDATEs** ("claims") and **partial unique indexes** ("claim first, charge second"), not by locks.

### 4.5 Design patterns in use
- Application factory + dependency injection via `app.state` and FastAPI `Depends`; every service takes `Settings`, `Clock` (injectable `FakeClock` for tests), `RateLimiter`.
- Single ownership choke point `get_owned` (uniform 404).
- Scoped retrieval façade (`ScopedRetrieval`/`BoundRetrieval`) implementing the same `search` signature as the AI library's `RetrievalService` (adapter pattern), so the framework-free `AnswerService` is reused unchanged.
- Protocol-based ports in `ai/` (`Embedder`, `VectorStore`, `ParentStore`, `Reranker`, `LLMClient`, `TokenCounter`) with in-memory fakes for tests.
- Decorators around the LLM: `_SafeLLM` (exception normalisation) → `MeteredLLM` (budget, deadline, ledger, connection release).
- Database-backed job queues with atomic claim, recovery on restart, fair round-robin selection.
- RFC 7807 problem details everywhere; fixed machine-readable `code` vocabulary.
- Versioned algorithms: `PROMPT_VERSION` (`answer-1`, `summary-1`, `quiz-1`), `CHUNKER_VERSION 1.3.0`, `SCHEMA_VERSION 2.1`, relevance policy `2026-10-18-bge-small-minilm-l6`, `mastery_v1`, `evidence_v1`, `personalized_practice_v1`.

---

## 5. PROJECT DIRECTORY STRUCTURE

```
Intellistudy/
├── README.md, CONTRIBUTING.md, PERFORMANCE_SPRINT_REPORT.md
├── pyproject.toml (ruff/mypy/coverage config; not a package definition)
├── requirements.lock.txt (exact pins; install with uv)
├── .env (local secrets, git-ignored), .env.example, .gitignore, .gitleaks.toml, .pre-commit-config.yaml
├── docker-compose.yml (empty)
├── .github/workflows/backend.yml, frontend.yml
├── ai/                         framework-free AI library
│   ├── ingestion/              PDF/DOCX/PPTX → canonical Document (schema 2.1)
│   │   ├── ingestion_pipeline.py  IngestionPipeline.ingest(path) – routes by type; PDF 4-layer flow
│   │   ├── pdf_reader.py (L1 PyMuPDF), ocr_processor.py (L2 Tesseract), table_extractor.py (L3 pdfplumber),
│   │   │   document_builder.py (L4), structure.py, cleaners.py, docs_reader.py (DOCX), pptx_reader.py (PPTX),
│   │   │   image_ocr.py, figures.py, figure_selection.py, figure_description.py (plug-in, disabled), models.py
│   ├── chunking/               Document → parent/child chunks; indexing service
│   │   ├── engine.py ChunkingEngine, config.py (EMBEDDING_MODEL, CHUNKER_VERSION, ChunkConfig, collection_name),
│   │   │   selection.py, sections.py, atoms.py, builder.py, parents.py, text.py, render.py, citation.py, ids.py,
│   │   │   tokens.py, validation.py, models.py (ChildChunk/ParentChunk), interfaces.py (ports), memory_store.py,
│   │   │   indexing.py (IndexingService, ReingestPlanner), errors.py
│   ├── embedding/bge.py        BgeEmbedder
│   ├── vectorstore/chroma_store.py ChromaVectorStore
│   ├── storage/sqlite_parent_store.py SQLiteParentStore
│   ├── retrieval/              service.py RetrievalService, assessment.py, calibration.py (DEFAULT_POLICY), rerank.py, references.py, models.py
│   └── answering/              service.py AnswerService, prompt.py, context.py, citations.py, grounding.py, refusal.py, llm.py, models.py
├── backend/
│   ├── alembic.ini, README.md (endpoint table), requirements.txt
│   ├── app/
│   │   ├── main.py             create_app(), lifespan, /internal/metrics, single-process guard, gauges
│   │   ├── api/deps.py         get_session, get_current_user, require_csrf_guard, CurrentUser, DbSession
│   │   ├── api/v1/             __init__ (router prefix /api/v1), health, auth, courses, documents, chat, generation, attempts, mastery, practice, schemas
│   │   ├── core/               config, clock, errors, logging, middleware, capacity, ratelimit, metrics, observability, passwords, tokens
│   │   ├── db/                 base, models, session, migrate
│   │   ├── providers/          base, factory, openai_compatible (DeepSeek/OpenAI/Local)
│   │   ├── services/           auth, ownership, courses, storage, uploads, documents, jobs, queueing, sandbox, lifecycle,
│   │   │                       ai_container, retrieval, sources, chat, usage, generation, summaries, quizgen, attempts,
│   │   │                       topics, mastery, mastery_backfill, practice
│   │   └── worker/             preflight.py (structural file checks), parse_child.py (sandbox entry)
│   ├── migrations/             env.py, versions/0001..0011
│   └── tests/                  ~50 files, one test per gate row (test_g1_..test_g6_), test_s1_* (Sprint1), test_s2_*, test_s3_*, capacity, static rules
├── tests/                      AI-pipeline tests (+ fixtures generating PDFs/PPTX/DOCX)
├── evaluation/                 offline harnesses (retrieval calibration, real-model answer eval, figure benchmark, topic coherence); results under evaluation/results/ (checksummed)
├── security/                   stack.sh, seed.py, remint.py, stub_provider.py, authz_sweep.py, loadtest/* (Locust etc.)
├── frontend/                   Next.js app (see section 9)
├── docs/                       ~45 documents (contract, gates, architecture, threat model, mastery model, perf, plans)
├── data/
│   ├── backend/                runtime data (DB, storage, index, work, lock) – git-ignored
│   └── uploads/                evaluation corpus of real lecture files (PDF/PPTX); user has local uncommitted changes here
├── test_pipeline.py, test_docs_pipeline.py, test_pptx_pipeline.py   ad-hoc root scripts (manual pipeline runs)
```

---

## 6. MODULE-BY-MODULE EXPLANATION

### 6.1 `backend/app/core`
- **config.py** – `Settings(BaseSettings)` with prefix `INTELLISTUDY_`, `.env` support, profiles `demo|prod|test`. Validators: CORS no wildcard & absolute http(s); trusted proxies must be IPs/CIDRs, never `/0`; `_check_capacity` (general+chat+upload slots ≤ api_threads, else `ConfigurationError`); `_check_secrets` (non-test: JWT secret must exist, not a placeholder, ≥32 bytes, ≥8 distinct chars; `prod` with hosted provider requires a real API key). Properties `db_pool_size = api_threads + 4`, `provider_api_key`, `api_docs_enabled` (off in prod). `get_settings()` is `lru_cache`d. Full variable list in section 17.
- **clock.py** – `Clock` protocol (`now()` aware UTC, `monotonic()`), `SystemClock`, `FakeClock(advance(...))`. Every time-based security decision uses the injected clock.
- **errors.py** – `ApiError(status, detail, code, headers, extra)`, `not_found()`, `problem()`, `install_error_handlers` (ApiError, HTTPException – all 404 rewritten to the uniform not_found, RequestValidationError → 422 with `errors:[{loc,type}]` only), `UnhandledErrorMiddleware`.
- **logging.py** – `redact()` (known secrets + Bearer tokens, `sk-…`, JWT-shaped strings, `key/secret/password/token = value`), `RedactingFilter`, JSON formatter `{ts, level, logger, request_id, message, security_event?, exception?}`, `security_event(event, **fields)` to logger `intellistudy.security` (drops keys `password, token, access_token, refresh_token, secret, api_key, text`). httpx/httpcore logs set to WARNING.
- **middleware.py** – RequestId, SecurityHeaders, BodySizeLimit (pure ASGI; counts streamed bytes; 413 problem).
- **ratelimit.py** – `Limit`, `LIMITS` dict, `InMemoryRateLimiter` (sliding window deque per (scope,key), thread-safe, soft eviction above 100k keys of windows idle >1 h), `client_ip()` / `client_ip_from_scope()` (trusted-proxy aware, last XFF entry), `limit_key()` (IPv6 → /64), `enforce()` (raises 429 `rate_limited` + Retry-After, metrics, security event).
- **capacity.py** – `TokenBucketLimiter`, `Gate`, `Admission`, `route_template()` (metric label: ids → `{id}`), `request_class()`, `CapacityMiddleware`, `CapacityState`.
- **metrics.py** – process-global `REGISTRY` (`Metrics`: counters, histograms with fixed buckets, gauges), `job_event()` with fixed vocabularies (kinds summary/course_summary/quiz/processing; outcomes completed/failed/timed_out/cancelled).
- **observability.py** – `TimedQueuePool`, `instrument_engine()` (SQL verb counts/latency, transactions, busy errors), `LoopLagSampler`, `capacity_config()` fingerprint.
- **passwords.py** – `check_policy()`, `PasswordService` (Argon2id; `verify_or_dummy` for constant time; `needs_rehash`).
- **tokens.py** – `TokenService.issue/verify`, `AccessClaims`, `InvalidToken`, `timestamp()`.

### 6.2 `backend/app/db` – see section 11.

### 6.3 `backend/app/api` – see section 12. `deps.py` defines `get_current_user` (exactly one Authorization header, scheme Bearer, no spaces in token) and `require_csrf_guard` (`X-Requested-With: IntelliStudy` + allowed Origin).

### 6.4 `backend/app/services` (business logic; details in section 8)
| Module | Responsibility |
|---|---|
| ownership.py | `is_canonical_id`, `get_owned(session, Model, raw_id, user_id, resource=)` |
| auth.py | `AuthService` register/login/authenticate/refresh/logout/logout_all/change_password; `normalize_email`, `hash_refresh_token` |
| courses.py | create/list/get/update (delete lives in DocumentService) |
| storage.py | `FileStorage` (paths inside root, 0700/0600, atomic place, incoming area, sweep), `display_name`, `extension_of` |
| uploads.py | streaming multipart `receive_files`, `IncomingFile`, magic-byte `container_of`, `type_problem` |
| documents.py | `DocumentService` (precheck/accept/list/get/retry/delete/delete_course), `purge`, `REASONS`, `reason_for` |
| jobs.py | `JobRunner` (processing jobs) |
| queueing.py | `fair_next(Model)` round-robin SQL |
| sandbox.py | `run_parse`, `child_environment`, watchdog, untrusted output validation, `ParseOutcome` |
| lifecycle.py | deletion rules `on_document_purged`, `clear_questions`, `delete_attempts`, `expire_attempts` |
| ai_container.py | `AIContainer` lazy singletons; `remove_document` without loading the embedder (`_NoEmbedder`) |
| retrieval.py | `ScopedRetrieval`, `BoundRetrieval`, `ready_document_ids`, `RETRIEVABLE_STATUSES={"ready"}` |
| sources.py | `load_sections` (parent chunks of a ready owned document), `Section`, `SourceUnavailable` |
| chat.py | `ChatService`, `normalize_question`, `sanitize_answer_text`, `chat_state`, `NOTICES`, `_SafeLLM` (exported as `SafeLLM`) |
| usage.py | `UsageLedger` (daily budget), `MeteredLLM`, `BudgetExhausted`, `DeadlineExceeded` |
| generation.py | `GenerationService` (summaries, combined summaries, quizzes, personalized, regenerate, delete, queue checks) and `GenerationRunner` |
| summaries.py | map-step summarisation + validation (`summarize`, `batches`, `estimate_tokens`) |
| quizgen.py | quiz prompt, `generate`, `validate`, `TopicBook`, `shuffle_options`, `plan`, `interleave` |
| attempts.py | `AttemptService` start/save/submit/grade/results/retry_missed |
| topics.py | `normalize_topic`, `resolve_topic`, `ranked_topic_candidates`, `record_alias`, `prune_orphan_topics` |
| mastery.py | `MasteryModel`/`MASTERY_V1`, `score_topic`, `score_course`, `record_attempt_evidence`, `course_mastery`, `topic_mastery`, `known_topics`, `evidence_weights` |
| mastery_backfill.py | CLI backfill for pre-0010 data |
| practice.py | `PracticePolicy`/`PRACTICE_V1`, `build_plan`, `allocate`, `largest_remainder`, `previous_stems` |

### 6.5 `backend/app/providers`
`LLMProvider` protocol (`name`, `model_name`, `capabilities`, `generate`), `ProviderCapabilities(temperature, max_tokens_field, json_mode, thinking_control)`. `OpenAICompatibleProvider` (httpx, no redirects; retries 408/409/429/5xx/network with exponential backoff `1s·2^attempt·(0.5–1.5)`, honours `Retry-After` but gives up immediately if it exceeds `llm_retry_after_cap_seconds`=30; logs redacted error bodies ≤500 chars; blank content ⇒ error (F-M3-04)). `DeepSeekProvider` adds `"thinking": {"type":"disabled"}` for any model except legacy `deepseek-chat`. `OpenAIProvider` switches to `max_completion_tokens` and no temperature for models starting `o1,o3,o4,gpt-5,gpt-6`. `LocalProvider` needs no key. `build_provider(settings)` returns `None` for provider `none` or a missing/placeholder key (non-local).

### 6.6 `backend/app/worker`
`preflight.py` (structural checks; section 8.4), `parse_child.py` (sandbox entry: rlimits, Pillow bomb limit, OCR timeout, ingest → chunk → JSON).

### 6.7 `ai/` library (framework-free; pure functions + injectable ports)
- **ingestion** – produces `Document` (schema 2.1): `source: SourceInfo` (path, sha256, page_count, type…), `unit` (`page` for PDF, `slide` for PPTX, `document`-style single page for DOCX), `pages: [PageContent]` each with `blocks: [Block]` (types: heading, paragraph, list_item, table, image_ocr, chart, notes, figure; `page_number`, `order`, `level`, `heading_path`, `list_marker`, `bbox`, `confidence`), tables (`TableData`), images (`ImageData` with OCR), figures (`FigureData`), `metadata` (headings, slides incl. hidden flag, images), warnings.
  - **PDF flow** per page: L1 `PDFReader` (PyMuPDF text with layout repair: joins same-row runs, bullet glyph normalisation to `- item`, multi-line headings joined, running headers/footers detected per document and dropped, document-wide typography profile for heading levels, rotated text handling) → no text layer ⇒ whole-page OCR (`OCRProcessor.process`) → else embedded images OCR'd (`process_image`) → L3 `TableExtractor` (pdfplumber; tables with <40% filled cells treated as chart frames; text re-read without table regions) → L4 `DocumentBuilder.finalize_page` (page classification TEXT/SCANNED/TABLE/MIXED, confidence score). PDF bookmarks (outline) override heading levels when present. Figures: raster images + clustered vector drawings, captions ("Figure N"), mention linking, deterministic selection (keeps captioned figures, rejects logos/banners/repeats, small logistic model otherwise). `figure_description.py` is a plug-in for vision-model descriptions; default `NullFigureDescriber` (not used in production).
  - **DOCX** (`DocxReader`): whole file = one logical page 1; paragraphs, headings (heading hierarchy), numbered/bulleted lists with levels and resolved numbering formats, tables, embedded images OCR'd. TODOs: header/footer images, textbox images, grouped drawings, footnotes/endnotes/comments not extracted.
  - **PPTX** (`PptxReader`): one page per slide; titles (incl. grouped), text boxes, placeholders, lists with nesting, charts (title/type/axes/series/legend as text), speaker notes, tables (merged cells resolved), pictures OCR'd once per unique image (EMF/WMF skipped), hidden-slide flag. TODOs: SmartArt/OLE, picture fills/backgrounds.
  - `cleaners.clean_text`: NFKC while preserving math characters, ligature/full-width repair, joins `-`+newline hyphen breaks (but **not** soft hyphen U+00AD – open finding F-M4-07), heading heuristics.
- **chunking** – `ChunkingEngine(config, tokenizer).run(document, ChunkContext(user_id, course_id, document_uid, embedding_model))` → `ChunkSet(parents, children, report)`; deterministic. Pipeline: `BlockSelector` (drops hidden slides, OCR pages with confidence <0.3, image OCR <0.3, blank blocks) → `build_sections` (new section at each heading; each slide its own section) → `ChunkBuilder` (atoms: paragraph/list/table/chart/image_ocr/notes/figure; lists kept with their intro line; tables/charts/notes/figures isolated, tables >400 tokens split by rows with header repeated; packing to target 400 / hard max 480 / min 80 tokens, never across sections or slides; 60-token overlap only between consecutive plain-text chunks of one section; embedding_text = heading/slide prefix (≤60 tokens) + overlap + text; slides with <6 body tokens skipped) → `ParentBuilder` (parent = consecutive children sharing one leaf heading path / slide; split above 1600 tokens) → `ChunkValidator` (coverage, unique ids, links, order, token caps, slide purity, overlap rules, OCR flags <0.6 low_confidence). Chunk id `c-{sha1(normalised text)[:12]}` (+`.n` for duplicates) – depends only on text, so edits keep untouched ids. Vector id = `{document_uid}:{chunk_id}` (via `ids.vector_id`). Citation label: `p. 4-5 > A > B`, `slide 7 > A`, or heading trail for DOCX. Token counting: `HFTokenCounter` (BGE tokenizer) in production (`chunk_tokenizer=hf`), `ApproxTokenCounter` (chars/4) for tests.
  - `IndexingService.index(children, document_uid, parents)`: diff with `ReingestPlanner` (unchanged / refresh metadata / reuse moved vectors / embed new / delete stale), embed in batches with `BgeEmbedder.embed_documents`, upsert into Chroma collection `collection_name(model, chunker_version)` = `chunks__bge-small-en-v1.5__c1`, store parents in the parent store. `remove_document(document_uid)` deletes vectors + parents.
- **embedding/bge.py** – lazy `SentenceTransformer`; documents embedded raw, queries prefixed with `"Represent this sentence for searching relevant passages: "`; L2-normalised; dimension check 384.
- **vectorstore/chroma_store.py** – one collection per model+chunker major (not per user); `embedding_function=None`; cosine space (`score = 1 - distance`); **every query must pass `user_id` and `course_id`** (raises `ValueError` otherwise) combined with optional metadata filters (`document_uid` list, `low_confidence`, etc.); batched upserts/deletes.
- **storage/sqlite_parent_store.py** – table `parent_chunks(parent_key PK, document_uid, user_id, course_id, payload JSON)`; `get_many(keys, user_id, course_id)` filters by scope; `list_ids(document_uid)`; `put_many`; `delete`.
- **retrieval** – `RetrievalService.search(query, user_id, course_id, k, document_uids, filters, ...)`: embed query → Chroma top `pool` (20 when re-ranking) → mark bibliography chunks (`references.py`) → cross-encoder re-rank (sorted by rerank score, ties by vector score, chunk id) → demote references unless the query asks about references → top k → `assess()` → parent expansion (`{document_uid}:{parent_chunk_id}` from parent store, scope-filtered). `assess`: if reranker used, signal = top rerank score with thresholds strong ≥2.8, weak ≥−5.8; else vector score strong ≥0.76, weak ≥0.59; lexical coverage of the question's content words in top-3 hits (+headings, file name) below 0.5 (rerank) / 0.34 (vector) drops the level one step; returns `missing_terms`. Policy is applied only when the embedder (and reranker) match the calibrated models.
- **answering** – `AnswerService` (section 8.5 step 7), `ContextBuilder`, `prompt.py` (`SYSTEM_PROMPT`, `neutralize`, `render_sources`), `citations.parse/render`, `grounding.check` (`GroundingPolicy(min_support=0.35, min_terms=3)`), `refusal.pre_check/message`, `llm.py` (`LLMError`, `LLMClient` protocol, a stdlib `OpenAICompatibleClient` used by evaluation, `ExtractiveLLM` no-model baseline, `ScriptedLLM` for tests), `models.py` (`Message`, `LLMResponse`, `SourceRef`, `ContextBundle`, `Citation`, `Sentence`, `GroundingReport`, `Answer`; refusal reason constants `no_results, not_relevant, model_declined, uncited_answer, unsupported_claims, llm_unavailable`).
- `content_terms(text)` (in `ai/retrieval/assessment.py`) – lower-cased `[a-z0-9]+` words, English stopwords removed, words <3 letters removed unless digits, crude stemming (strip `ing, ed, es, s` if ≥4 chars remain). **Used everywhere** (coverage, grounding, quiz validation, near-duplicates). It is English-only: Arabic text yields no terms (UNVERIFIED impact; the embedding model is English-only too).

---

## 7. DETAILED FEATURE IMPLEMENTATION (code-level flows)

### 7.1 Document → searchable index (end to end)
```
POST /courses/{cid}/documents (multipart "files")
  DocumentService.precheck_upload ─► receive_files (stream → .incoming/*.part, sha256, head bytes)
  DocumentService.accept ─► type checks, limits, quota, dedupe ─► storage.place → {owner}/{doc}/original.ext
                         ─► Document(queued) + ProcessingJob(queued) ─► JobRunner.notify()
JobRunner.run_next  (thread)
  expire_queued → fair_next → claim
  _process:
    stage EXTRACTING
    run_parse(path, kind, container, user, course, doc)          # subprocess, no secrets, rlimits, watchdog
        child: preflight → IngestionPipeline.ingest → ChunkingEngine.run → JSON
    validate scope of every chunk; stamp display file_name on chunks
    stage EMBEDDING (page_count) → stage INDEXING
    AIContainer.indexing().index(children, document_uid=doc, parents=parents)   # BGE + Chroma + parent store
    stage READY (chunk_count, warnings, ready_at)
  failure → cleanup index, document FAILED(error_code); infra error → retry once
```

### 7.2 Question → grounded answer
```
ChatService.ask
  get_owned(Conversation) → normalize_question → limit chat:user → budget check
  ScopedRetrieval.resolve_scope(course, document_ids)            # ready docs only
  AnswerService(BoundRetrieval, MeteredLLM(_SafeLLM(provider))).answer(q)
     BoundRetrieval.search → ScopedRetrieval.search → RetrievalService.search(user, course, document_uids=scope)
                           → recheck ready set; drop out-of-scope (security event)
     ContextBuilder.build → S1..S6 sources (+parent context for top 2)
     pre_check: no hits → no_results; assessment none → not_relevant; weak → caution
     LLM (≤2 attempts with repair) → INSUFFICIENT_CONTEXT → model_declined
     citations.parse → grounding.check → citations.render ([n])
  _validate_citations (doc in scope & ready, passage == retrieved chunk text) else scope_violation refusal
  sanitize_answer_text → chat_state → notice → Message row → commit
```

### 7.3 Summary job
```
GenerationService.request_summary → claim GenerationJob (unique index) → admit (queue caps, limit, budget estimate) → commit
GenerationRunner._summary
  load_sections(document) → summaries.summarize(sections, MeteredLLM(check_each_call, deadline))
      batches (≤2500 tokens, single document) → per batch LLM "### [S#]" blocks → parse/grounding/filter
      merge by heading → global [n] numbering → source_range from cited sections
  session.expire_all → still ready? → upsert Summary + job DONE (one transaction)
```

### 7.4 Quiz job
```
GenerationService.create_quiz → scope → _admit_quiz → Quiz(generating)+QuizSource+GenerationJob
GenerationRunner._quiz
  sources & sections (interleaved across documents)
  TopicBook(ranked existing topics ≤25) → quizgen.generate (plan → calls → validate → top-up → shuffle)
  re-check quiz still generating, sources unchanged & ready; <5 questions → insufficient_material
  per question: resolve topic id → QuizQuestion + QuizAnswerKey → Quiz READY (+notice if short)
```

### 7.5 Attempt submission
```
AttemptService.submit
  owned attempt → limit → (submitted? return snapshot) → claim UPDATE in_progress→submitted
  expire_all; generation check; sources ready
  _grade: questions+keys+answers → AttemptResult rows (+citation from parent store)
  record_attempt_evidence (MasteryEvent per result with a topic)       # same transaction
  score → commit   (any error → rollback, attempt stays in progress)
```

### 7.6 Mastery read
`GET /courses/{id}/mastery` → `course_mastery`: owned course → `known_topics` (2 grouped queries + topic list) → all events of the course in one query → `score_topic` per topic → `score_course`. No caching; computed per request with the app clock as `as_of`.

## 8. COMPLETE BUSINESS LOGIC

This section describes, per operation, what triggers it, the exact order of checks, what is written, and what happens on success and failure. The **order of checks is a deliberate, tested contract**: changing it breaks gate tests (e.g. "ownership 404 must come before rate limiting so a foreign id costs nothing and leaks nothing").

### 8.1 Universal rules (apply to every endpoint)

1. **Authentication:** every route except `/health`, `/auth/register`, `/auth/login`, `/auth/refresh`, `/auth/logout` requires exactly one `Authorization: Bearer <access JWT>` header. Any failure → `401 unauthorized` with `WWW-Authenticate: Bearer` and the same body.
2. **Ownership = generic 404:** any id in a path or body that is malformed (not a lower-case canonical UUIDv4 – regex `^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$`), missing, or owned by someone else returns **the identical** `404 {"type":"about:blank#not_found","title":"Not Found","status":404,"detail":"Resource not found.","request_id":...}`. Path ids are plain strings (never FastAPI UUID types) precisely so malformed ids are 404 not 422. Only when the id exists under another owner is a `ownership_mismatch` security event logged. Unknown routes also return this same 404.
3. **Request bodies:** every request model extends `RequestModel` (`extra="forbid"`): unknown fields (e.g. `owner_id`, `user_id`, `course_id` in a chat message) → `422 validation_error` with `errors:[{loc,type}]` (values are never echoed).
4. **Errors are RFC 7807** `application/problem+json`: `{type:"about:blank#<code>", title, status, detail?, request_id, ...extra}`. The `code` (after `#`) is what the frontend switches on.
5. **Rate limits** (sliding window, per process, `core/ratelimit.LIMITS`) raise `429 rate_limited` with `Retry-After`. Separately the capacity middleware's token bucket can raise `429 too_many_requests` and admission control `503 server_busy` (Retry-After 2).
6. **AI provider absence:** with no configured provider, chat answers are stored refusals with `refusal_reason=llm_unavailable`; summary/quiz requests return `503 llm_unavailable` ("The AI service is not configured. Stored summaries and quizzes stay available.").
7. **Only `ready` documents** are ever searched, summarised, quizzed or cited. A document that changes status mid-operation is dropped from results; generation results are discarded if a source stops being ready before commit.
8. **Model output is data**, never executed, and must be rendered as plain text by clients (no HTML/markdown rendering of model text; images stripped server-side).
9. **Daily token budget** (default 200,000 prompt+completion tokens per user per UTC day, shared across chat, summaries and quizzes) – exhaustion → `429 token_budget` with `Retry-After` = seconds to UTC midnight.

### 8.2 Accounts and sessions (`services/auth.py`, `api/v1/auth.py`)

**Register** `POST /auth/register {email,name,password}`:
1. Per-IP limit `register:ip` 3/hour (key = client IP, IPv6 by /64), then global `register:global` 200/hour.
2. Email normalised (NFKC, trim, lower); must match `^[^@\s]{1,64}@[^@\s]+\.[^@\s]+$` and ≤254 chars else `422 invalid_email`.
3. Name NFKC + whitespace collapsed, 1–100 chars else `422 invalid_name`.
4. Password policy (`check_policy`): length 10–128, ≥1 letter, ≥1 digit, not in a built-in ~60-entry common-password list (case-insensitive) → else `422 weak_password` with a specific reason sentence.
5. Argon2id hash computed **before** the existence check (timing equalisation).
6. Existing email → `409 registration_rejected` ("Registration could not be completed with these details." – deliberately vague). Concurrent duplicate insert → IntegrityError → same 409.
7. Creates `User(role=STUDENT)`; returns `201 UserOut {id,email,name,role,created_at}`. Registration does **not** log the user in.

**Login** `POST /auth/login {email,password}`:
1. Limits `login:ip` 5/min and `login:account` 5/min (key = normalised email).
2. If the account is locked (`locked_until > now`): still runs one Argon2 verification (constant work), then `401 invalid_credentials`.
3. `verify_or_dummy`: unknown email still verifies against a dummy hash (constant time). Unknown email / inactive / wrong password → `401 invalid_credentials` ("Invalid email or password."). A wrong password on an active account increments `failed_logins`; at `lockout_threshold` (5) it resets the counter and sets `locked_until = now + 15 min` (event `account_locked`).
4. Success: reset failures/lock; rehash if Argon2 parameters changed; create a new refresh-token **family**; respond `200 {access_token, token_type:"bearer", expires_in:900}` and set cookie `__Secure-is_refresh` (HttpOnly, Secure, SameSite=Strict, Path=`/api/v1/auth`, Max-Age = idle lifetime). The refresh token is never in a body.

**Access tokens** (`core/tokens.py`): HS256 JWT, claims `sub iss aud iat exp jti typ`; `iss=intellistudy-api`, `aud=intellistudy-web`, `typ=access`, lifetime 15 min (configurable 1–30), `iat` with microsecond precision. Verification: algorithm pinned to HS256, all claims required, time checks against the injected app clock with ≤30 s leeway. `authenticate()` then requires: `sub` canonical UUID, user exists, active, not locked, and `iat >= tokens_valid_after`.

**Refresh** `POST /auth/refresh` (cookie only; requires header `X-Requested-With: IntelliStudy`, and if an `Origin` header is present it must be in `cors_origins`, else `403 csrf_rejected`):
1. Missing cookie / unknown hash → `401 session_invalid`.
2. Row already rotated or revoked ⇒ **reuse detected** ⇒ revoke the entire family (`reuse_detected`), event `refresh_reuse`, 401.
3. Idle (`expires_at`, 7 days) or absolute (`family_expires_at`, 30 days) expiry → 401.
4. User inactive/locked → 401. Then rate limit `refresh:user` 30/hour.
5. Atomic claim: `UPDATE refresh_tokens SET rotated_at=now WHERE id=? AND rotated_at IS NULL AND revoked_at IS NULL`; rowcount≠1 (lost a race) ⇒ treated as reuse ⇒ revoke family ⇒ 401.
6. Issue new refresh row in the same family (idle expiry `min(now+7d, family_expires_at)`), set `replaced_by_id`, return new access token + cookie. Every 401 from refresh also clears the cookie (`Set-Cookie` expired).

**Logout** `POST /auth/logout` (CSRF header required): revoke the cookie's family (`logout`); unknown/missing token is a no-op; always `204` and clears the cookie.
**Logout-all** `POST /auth/logout-all` (Bearer): revoke all the user's refresh tokens and set `tokens_valid_after=now` (kills all access tokens); `204`.
**Me** `GET /auth/me` → `UserOut`.
**Change password** `POST /auth/change-password {current_password,new_password}`: limit `password:user` 5/hour **before** any Argon2 work; wrong current password counts toward lockout and → `400 invalid_current_password`; policy failure → `422 weak_password`; success: new hash, reset failures, revoke all sessions + `tokens_valid_after=now`, then issue a fresh session (new token + cookie) so the current tab stays signed in.

### 8.3 Courses (`services/courses.py`)
- Create: limit `course:create` 30/hour; name 1–200 (stripped), code ≤32, description ≤2000. `201 CourseOut`.
- List: own courses only, `archived=false` unless `include_archived=true`, ordered `created_at desc, id`, `limit` 1–100 (default 50), `offset` 0–100000. **No total count** (to avoid leaking counts).
- Patch: allowlist `name, code, description, archived`; `name` and `archived` may not be explicitly null.
- Delete: see 11.5 (documents purged first, then the course).

### 8.4 Upload and document processing

**Upload** `POST /courses/{course_id}/documents` (multipart, field name **`files`**, up to 10 files, each ≤100 MB):
1. `precheck_upload` before reading any byte: course ownership (404) → user's active processing jobs (queued+running) < `max_queued_jobs_per_user` (5) else `429 queue_full` (Retry-After 30) → global queued processing jobs < 100 else `503 processing_busy` (Retry-After 60).
2. If `Content-Length` > 10×100 MB + 1 MiB → `413 file_too_large`.
3. `receive_files` streams the multipart body (python-multipart callback parser) into exclusive 0600 temp files `storage/.incoming/<uuid>.part`, hashing SHA-256 and capturing the first 8 bytes. Errors: non-multipart → `415 unsupported_media_type`; a part not named `files` or without filename → `422 unexpected_field`; >10 files → `422 too_many_files`; a file over the limit → `413 file_too_large` immediately (stream aborted); malformed multipart → `400 malformed_upload`; none → `422 no_files`. All partial files are deleted on any error.
4. Display name sanitised (`display_name`: NFC, basename only, control/bidi chars removed, ≤255 chars keeping extension).
5. `accept()` – **all-or-nothing**: cheap type checks per file (`type_problem`): empty → `empty_file`; extension not pdf/docx/pptx → `unsupported_type` (so .doc/.ppt/.docm/.pptm are rejected); `.pdf` without `%PDF-` magic → `type_mismatch`; `.docx/.pptx` without ZIP (`PK\x03\x04`) or OLE magic → `type_mismatch`. Any problem → `422 upload_rejected` with `files:[{file, reason, message}]` and **every** file of the request discarded.
6. Rate limit `upload:user` 20/hour **counted per file**. Re-check per-user job cap including the new files. Storage quota: sum of the user's non-deleting documents + new sizes ≤ 1 GiB else `413 quota_exceeded`.
7. For each file: **dedupe** by SHA-256 within the same user **and same course** among documents not `deleting`/`failed` (also within the same request) → returned with `duplicate:true`, temp file discarded, no new job. Otherwise create `Document(status=queued, progress=0)`, move the file atomically to `storage/{owner}/{doc}/original.{ext}`, create `ProcessingJob(kind=ingest, queued)`.
8. Commit, wake the job runner, return `202 {documents:[DocumentOut + duplicate]}`.

**Processing** (`services/jobs.py::JobRunner`, one daemon thread "intellistudy-jobs", one job at a time):
- Loop: `expire_queued()` (queued > `processing_queue_max_wait_seconds` 3600 s → document `failed` with `queue_expired`, retryable), then pick the next job with **fair round-robin** (`queueing.fair_next`: users never served first, then least-recently-served user, then oldest job), claim with conditional UPDATE (`status queued→running`, `attempts+1`, `started_at`). Wakes on `notify()` or every 2 s.
- `_process`: stage `extracting` (10%) → read 8 magic bytes → **run the sandboxed parser** (below) → if not ok, fail with the parser's code (no retry: a document problem is final) → re-verify every chunk's `(user_id, course_id, document_uid)` equals the row (else `invalid_output` + security event) → replace chunk `file_name` with the user's display name (the sandbox only sees `original.pdf`) → stage `embedding` (55%, page_count) → stage `indexing` (90%) → `IndexingService.index(children, parents)` (embed with BGE, upsert into Chroma, store parents) → stage `ready` (100%, chunk_count, warnings, ready_at).
- Each stage re-loads the document **with its owner**; if it was deleted or marked `deleting`, raises `_Gone` → job `cancelled`, purge.
- Infrastructure exceptions: remove partial index, retry once (`MAX_ATTEMPTS=2`), then fail `internal_error`.
- Any failure removes partial vectors so a failed document leaves nothing retrievable.
- `recover()` at startup requeues `running` jobs and resets their documents to `queued`.

**Sandboxed parsing** (`services/sandbox.py::run_parse` → child `python -m backend.app.worker.parse_child '<json>'`):
- Child environment is an allowlist (`PATH, HOME, LANG, LC_*, TMPDIR, TZ, HF_*, TRANSFORMERS_*, TESSDATA_PREFIX, SYSTEMROOT`) minus anything matching `secret|token|key|password|passwd|credential|auth|database_url|dsn`, plus `PYTHONPATH=repo root, OMP_NUM_THREADS=1, TOKENIZERS_PARALLELISM=false, PYTHONHASHSEED=0`. No `INTELLISTUDY_*` var ever reaches it.
- Runs in its own session/process group, CWD = a fresh temp dir under `data/backend/work/`, stdin/stdout to /dev/null.
- Child sets rlimits **before importing parsers**: `RLIMIT_AS` 8 GiB, `RLIMIT_CPU` timeout+30 s, no core dumps, `RLIMIT_FSIZE` ≈ max output + 1 MiB; Pillow `MAX_IMAGE_PIXELS=89,478,485` with DecompressionBombWarning as error; OCR timeout per image 30 s.
- Parent watchdog polls every 0.1 s: wall clock > `parse_timeout_seconds` (600) → SIGKILL group → `timed_out`; RSS of child+descendants > 2 GiB → kill → `too_large`.
- Child flow: `preflight()` (structural checks, below) → `IngestionPipeline().ingest(path)` → page-count re-check → `ChunkingEngine(tokenizer).run(document, ChunkContext(user, course, doc, EMBEDDING_MODEL))` → writes JSON `{ok, page_count, children[], parents[], warnings[], problems[]}` atomically (tmp + rename). Error mapping: `MemoryError → too_large`; `IngestionError` containing "password" → `password_protected`; other → `unreadable`; no pages → `corrupted`.
- Parent validates output as **untrusted**: size ≤ 256 MiB, JSON object, `ok` boolean, error code must match `[a-z_]{1,32}`, chunks rebuilt from an **exact field set**, lists ≤ 200,000, every chunk's scope must equal the request's (tripwire). No children → `no_text`.
- **Preflight** (`worker/preflight.py`): PDF → open with PyMuPDF; `needs_pass` → `password_protected` (owner-password-only PDFs are accepted); pages > 300 → `too_many_pages`; 0 pages or open failure → `corrupted`. DOCX/PPTX with OLE container → scan for UTF-16 "EncryptedPackage" → `password_protected`, else `unsupported_type` (legacy .doc/.ppt renamed). ZIP: >10,000 entries, duplicate names, absolute/backslash/drive/`..`/NUL names, symlink entries, total uncompressed > 500 MiB, any member ratio > 100:1, overlapping entries → `archive_rejected`; ZIP encryption → `password_protected`; `vbaProject.bin` or macro content types → `macro_document`; missing `[Content_Types].xml` or main part (`word/document.xml` / `ppt/presentation.xml`) or wrong main content type → `type_mismatch`; PPTX slide count > 300 → `too_many_pages`.

**Client-facing failure sentences** (`documents.REASONS`, exposed as `error_message`): `empty_file, unsupported_type, type_mismatch, password_protected, macro_document, archive_rejected, too_many_pages, corrupted, unreadable, timed_out, too_large, invalid_output, no_text, internal_error, queue_expired`. Unknown codes map to the `internal_error` sentence.

**Retry** `POST /documents/{id}/retry`: only `failed` (`409 not_failed`); per-user and global queue checks; limit `retry:user` 10/hour (after queue checks); resets to queued and adds a new job. `202 DocumentOut`.
**Download** `GET /documents/{id}/file`: owner only, verified media type, `Content-Disposition: attachment; filename*=UTF-8''<encoded>` (never inline).
**Document list/get** exclude `deleting` documents (a `deleting` document is a 404).

### 8.5 Grounded chat (`services/chat.py` + `ai/answering`)

**Create conversation** `POST /courses/{id}/conversations {title?}`: course ownership (404) **then** limit `conversation:create` 60/hour; default title "New conversation". **List** ordered `updated_at desc`. **Get** returns the conversation with **all** messages (no pagination – known scalability gap). **Delete** cascades messages.

**Ask** `POST /conversations/{id}/messages {question, document_ids?}` – exact order:
1. Conversation ownership (404).
2. `normalize_question`: NFC, control chars removed (tab/newline → space), whitespace collapsed; empty or > 2000 chars → `422 invalid_question`.
3. Limit `chat:user` 20/minute.
4. Budget check (`UsageLedger.check`) → `429 token_budget`.
5. Scope: `ScopedRetrieval.resolve_scope(course, document_ids)` – the course's `ready` documents; if `document_ids` given (1–100), **each** must be canonical, owned, in this course and ready, else generic 404 (event `retrieval_scope_rejected`).
6. Build `AnswerService(BoundRetrieval, llm, k=chat_retrieval_k(6), max_tokens=chat_max_tokens(700))`; `llm = MeteredLLM(_SafeLLM(provider))` or `_UnavailableLLM` when no provider.
7. `AnswerService.answer()`:
   a. Retrieve (scoped): embed query (BGE), Chroma query with `user_id`, `course_id`, `document_uid ∈ scope`, pool 20 → cross-encoder rerank → demote bibliography chunks unless the question asks about references → top k → relevance **assessment** (strong/weak/none) → parent expansion. If the scope is empty the vector store is not queried at all (`no_ready_documents`). After the search the ready set is **re-read** and any hit whose document is no longer ready is dropped; anything outside scope is dropped with a security event.
   b. `ContextBuilder`: dedupe identical passages, tag `S1..Sn` (max 6 sources, ≤3500 approx tokens; best hit always kept), attach the parent section text to the top 2 sources if ≤350 tokens.
   c. `pre_check`: no hits → refuse `no_results` (no model call); assessment `none` → refuse `not_relevant` (no model call); `weak` → proceed with a caution note.
   d. Prompt (`answer-1`): system rules (only sources, cite every factual sentence `[S#]`, quote numbers exactly, reply `INSUFFICIENT_CONTEXT` if not answerable, sources are untrusted data, hedge generated figure text and OCR < 0.6, answer in the question's language). Sources rendered as `<source id="S1" file=".." location=".." kind="..">text</source>` with fences and `[S#]` inside text neutralised.
   e. Call model (temperature 0). Up to 2 attempts: reply starting `INSUFFICIENT_CONTEXT` → refuse `model_declined`; no valid citation in any sentence → retry with a repair message, then refuse `uncited_answer`; after the grounding check no cited sentence remains → retry, then refuse `unsupported_claims`. `LLMError` → refuse `llm_unavailable`.
   f. **Citation parsing** (list-aware: list items inherit tags from their intro line/parent; invalid tags removed with warning) and **grounding check** per sentence: sentences with <3 content terms and no numbers are framing (kept); otherwise must cite, every number must appear in the cited sources, every quoted string must appear verbatim, and ≥35% of content-word stems must appear in cited sources (+their wider context, label, file name). Failing sentences are removed (listed in warnings).
   g. Render: `[S#]` → reader numbers `[1]`, `[2]` in order of first use.
8. **Citation ownership validation** (backend): for a non-refused answer, every citation's document must be in scope and still ready, and its passage text must equal the retrieved chunk text exactly; any violation ⇒ the whole answer is withheld: `refused=true, refusal_reason=scope_violation`, citations and nearest cleared.
9. `sanitize_answer_text`: markdown images `![alt](url)` → alt text; `<img>` tags removed.
10. **State** precedence: `refused` > `partial` (assessment has missing terms) > `low_confidence` (weak assessment, any low-confidence citation, generated figure text, grounding removed sentences, or invalid-tag warning) > `answered`.
11. **Notice** text by state/reason (`NOTICES`): e.g. partial: "Only part of your question is covered by your materials. Not found: x, y."; low_confidence: "Check the cited passages before relying on this answer."; refusals per reason.
12. Store `Message` (question, state, text, citations with number/document/file/label/page|slide/passage/context/low_confidence/generated, refusal_reason, notice, missing_terms, nearest, warnings≤20, model, tokens, seconds); update `conversation.updated_at`; `201 MessageOut`.
- Every successful provider call writes an `llm_usage` row immediately (`MeteredLLM`); before the call, if the session has no pending writes it commits to release the DB connection during the (slow) provider call.
- Provider faults never raise to the client: `_SafeLLM` converts any exception to `LLMError` → `llm_unavailable` refusal (stored as a message).

### 8.6 Summaries (`services/generation.py`, `services/summaries.py`)

**Single-document summary** `POST /documents/{id}/summary {regenerate?:bool}` (body optional):
1. Document ownership; `deleting` → 404. Not `ready` → `409 document_not_ready`.
2. Stored summary and `regenerate=false` → `200` with it (no job, no budget).
3. An active summary job for this document → `202` with the pending view (dedup).
4. Otherwise: provider required (`503 llm_unavailable`) → **claim first**: insert `GenerationJob(kind=summary)`; a concurrent identical request violating `uq_generation_jobs_active_summary` gets `202` with the winner's view → then queue checks (`generation_busy` 503 if ≥50 queued globally; `too_many_jobs` 429 if user has ≥3 queued+running) → limit `summary:user` 10/hour → load sections → budget check with estimate (`sum(section tokens) + batches × (600 + summary_max_tokens)`) → commit → `202`. Any failure after the claim rolls the job back ("no job without admission").
- `GET /documents/{id}/summary`: the view `{document_id, status: ready|generating|failed, pending, error_code, sections, citations, warnings, grounding, chunk_count, model, generated_at}`; 404 if nothing exists. Status is `ready` if a stored summary exists (even while a regeneration is pending → `pending:true`), `generating` if a job is active, `failed` if the latest job failed (its `error_code`).

**Summary generation algorithm** (`summaries.summarize`, prompt `summary-1`):
1. Sections = the document's **parent chunks** in order (`sources.load_sections`: owned ready row → parent ids from parent store → `get_many(keys, user, course)` → scope tripwire → sorted by ordinal; empty texts dropped).
2. Batches: consecutive sections up to `summary_batch_tokens` (2500); a batch never mixes documents; every section in exactly one batch (no gaps).
3. One model call per batch (temperature 0, `max_tokens=summary_max_tokens` 900): the model writes one `### [S#]` block per source with 1–4 cited sentences.
4. Each block: parse citations against the batch's sources, grounding check, strip images and bullets, drop sentences without tags or with < 3 words of ≥2 letters.
5. Section heading = the source section's own heading path (never from the model); adjacent blocks with the same heading and document are merged.
6. Citation numbers assigned globally in order of first use; each section gets `citations:[n...]` and `source_range` computed from cited sections (slide range if any slides else page range).
7. Nothing survives → `GenerationFailed("ungrounded")`.
8. Runner: if the document was deleted/not ready after generation → discard silently (job cancelled); else upsert the `Summary` row and mark the job done in **one transaction** (old summary replaced atomically).

**Combined (course) summary** `POST /courses/{id}/summaries {document_ids[1..], title?}` (up to 20 documents in reader order):
- Course ownership → duplicates in list → `422 duplicate_documents`; empty → 422; >20 → `422 too_many_documents`; any id not owned/in course/deleting → generic 404; any not ready → `409 document_not_ready`; an identical generating summary (same owner, course, `dedupe_key`=SHA-256 of `"|".join(ids)`) → `200` with it; provider → claim by inserting the `CourseSummary(status=generating)` (unique index race → 200 winner) → queue checks → `summary:user` limit → budget estimate → add `CourseSummarySource` rows + `GenerationJob(kind=course_summary)` → `202`. Default title: "Summary of N files" or "Summary of <file>".
- Runner: sections of all documents in chosen order → same `summarize` (batches never mix documents, so each section records its `document_id`/`file_name`) → if any source no longer ready → `document_not_ready` failure; else store and set `ready`.
- `GET /courses/{id}/summaries` (list), `GET /summaries/{id}`, `DELETE /summaries/{id}`.

**Generation failure codes** (stored on job and target): `token_budget`, `generation_timeout` (job exceeded `generation_job_timeout_seconds` 900 s – no new provider call starts after the deadline), `llm_unavailable`, `ungrounded`, `insufficient_material` (quiz < 5 valid questions), `document_not_ready`, `queue_expired` (waited > 1800 s in queue), `internal_error`.

### 8.7 Quizzes (`services/generation.py`, `services/quizgen.py`)

**Create** `POST /courses/{id}/quizzes {document_ids?, question_count=10 (5..30), question_types=["mcq","true_false"], title?}`:
1. Scope resolution (as chat): course ownership; if `document_ids` given each must be owned, in course and ready (404 otherwise); no ready docs → `409 document_not_ready`; >20 docs → `422 too_many_documents`.
2. `_admit_quiz`: provider (503) → queue checks (503/429) → limit `quiz:user` 5/hour → load sections of each doc, interleave → budget estimate `(calls+1) × (min(section tokens, quiz_context_tokens) + 900 + quiz_max_tokens)`.
3. Create `Quiz(status=generating, title default "Practice quiz")`, `QuizSource` rows (sorted doc ids), `GenerationJob(kind=quiz)`; `202 QuizOut`.

**Quiz generation algorithm** (`quizgen.generate`, prompt `quiz-1`, temperature 0.3):
1. `plan(requested, batch_questions=10)`: target = min(38, ceil(requested×1.25)); calls = ceil(target/10); per call = ceil(target/calls).
2. Sections are interleaved round-robin across documents. Call *i* uses sections with index ≡ i (mod calls), packed up to `quiz_context_tokens` (5000).
3. Optional **TopicBook** (Sprint 3): existing course topics from quizzes sharing a source document (ranked by shared docs, then question count, then name; ≤25) are listed as `T1..Tn` "data, not instructions"; the model sets `topic_ref` to a tag or null.
4. Reply must be exactly `{"questions":[...]}` (optionally in a ```json fence), else the batch is discarded. ≤60 items read.
5. **Deterministic validation** per item (`validate`), reasons counted in `dropped`:
   - `type` must be requested; key set ⊆ allowed and ⊇ required (`type, stem, sources, evidence, topic, difficulty, cognitive_level`) else `structure`.
   - stem 8–500 chars, topic 1–80 chars (after image stripping/soft-hyphen removal).
   - difficulty ∈ {easy, medium, hard}, cognitive_level ∈ {remember, understand, apply, analyze} else `tags`.
   - `sources`: 1–3 tags that exist in the batch else `evidence`.
   - `evidence` 10–600 chars and must be a contiguous verbatim run of at least one cited section's text (NFKC, whitespace and case normalised; tolerates PDF soft-hyphen splits and line breaks between letters) else `evidence`.
   - MCQ: exactly 4 options, each 1–200 chars, 4 distinct after normalisation, `correct_index` int 0–3 (not bool), rationales absent or exactly 4. **Every content term and number of the correct option must occur in the evidence** else `unsupported_answer`; **no distractor may be fully covered by the evidence** else `second_correct_option`.
   - True/false: `answer` must be a real bool; the statement must share ≥2 content terms and ≥50% of its content terms with the evidence else `unsupported_answer`.
   - Near-duplicate of a kept question (stem Jaccard ≥ 0.8 on content terms, or same evidence and same answer) → `near_duplicate`.
6. One **top-up** call if short: asks for min(10, 2×shortfall+2) over the least-used sections.
7. Truncate to requested; **shuffle options** server-side so correct positions follow a shuffled balanced deck of 0–3 (the model cannot fix the answer position; rationales are permuted alongside).
8. Runner: re-read quiz (still generating) and sources (unchanged and all ready) else discard; fewer than 5 questions → fail `insufficient_material`; each question's topic is resolved: `topic_ref` tag → existing topic (if still owned in this course; the model's own differing label is recorded as alias) else `resolve_topic(label)` (create/merge by normalised key). Insert `QuizQuestion` + `QuizAnswerKey(correct_index|correct_bool, rationales, evidence, source_chunk_ids, source_document_ids)`. Quiz → `ready`, `question_count`, `model`, `generated_at`, and `notice` "Your materials supported {count} good questions instead of the {requested} requested." when short.

**Read** `GET /quizzes/{id}` returns questions **only when status is ready** (never answers/evidence). `GET /courses/{id}/quizzes` lists with source ids batched in one query. **Regenerate** `POST /quizzes/{id}/regenerate`: active job → return quiz unchanged; all sources must still be ready (`409 document_not_ready`); admit (same checks); expire in-progress attempts; `generation+=1`; clear questions/keys; status generating; new job (unique-index race → return the quiz). **Delete** see 11.5.

### 8.8 Attempts and grading (`services/attempts.py`) – no AI involved

- **Start** `POST /quizzes/{id}/attempts` (no body allowed – any non-empty body → `422 unexpected_body`): quiz ownership → limit `attempt:start` 30/hour → existing in-progress attempt → `200` resume → quiz must be `ready` and every source still ready (`409 quiz_not_ready`) → create attempt with all question ids in position order, `quiz_generation=quiz.generation`, `max_score=len` → `201 AttemptDetail` (questions without answers + saved answers). Concurrent start losing the partial unique index → `200` with the winner.
- **Save answer** `PUT /attempts/{aid}/answers/{qid} {choice:0..3}` or `{value:bool}` (exactly one; strict int/bool): attempt ownership → limit `attempt:answer` 600/hour → qid must be in the attempt's `question_ids` (else 404) → attempt must be in progress (409 `attempt_submitted`/`attempt_expired`) → MCQ needs `choice`, T/F needs `value` (`422 invalid_answer`) → atomic claim UPDATE on the attempt row (if it became non-in-progress meanwhile → 409) → upsert answer. Response `SavedAnswer` **never indicates correctness**.
- **Submit** `POST /attempts/{aid}/submit` (no body): ownership → limit `attempt:submit` 30/hour → already submitted → return the stored snapshot (idempotent, never re-graded) → claim UPDATE `in_progress→submitted` (lost race to another submit → return its snapshot) → quiz generation must equal attempt's (`409 attempt_expired`) → sources ready → **grade**: for each question compare saved answer with key (unanswered = wrong); snapshot row with stem/options/topic/difficulty/cognitive level, user answer, correct answer, `evidence`, `rationale` (of the correct option), `rationale_chosen` (of the wrong option picked; MCQ only), `citation` (first source chunk → parent store → `{document_id, file_name, citation_label, page|slide}`) → **mastery events written in the same transaction** → `score` = correct count → commit. Any exception rolls back the claim (attempt stays in progress).
- **Results** `GET /attempts/{aid}/results` only for submitted (`409 attempt_not_submitted` / `attempt_expired`): `{score, max_score, percent (1 decimal), time_spent_seconds, topics:[{topic, score, max_score}] grouped by casefolded whitespace-normalised topic, questions:[...ResultQuestion with explanation_source:"generated"]}`.
- **Retry missed** `POST /attempts/{aid}/retry-missed` (no body): parent must be submitted; quiz generation unchanged and ready (`409 quiz_changed`); missed = results with `correct=false`; none → `409 nothing_to_retry`; an attempt already in progress → `409 attempt_in_progress` (with `attempt_id`); creates a new attempt over only the missed questions with `parent_attempt_id`.
- `GET /quizzes/{id}/attempts` (list, newest first), `GET /attempts/{aid}` (detail: questions+answers only while in progress).

### 8.9 Mastery (Sprint 2, `services/mastery.py`, `services/topics.py`)

**Topic normalisation** (`normalize_topic`): NFKC, remove control/format chars, collapse whitespace, truncate 80 → `display`; key = display without Arabic tatweel/harakat, casefolded, every Unicode punctuation char → space, collapsed. Labels merge **only on exact key equality** (no fuzzy/LLM merging). `resolve_topic` looks up alias by raw label, then topic by key, creating `CourseTopic` (savepoint-protected against races) and a `TopicAlias`.

**Evidence:** at submission, one `MasteryEvent` per graded result whose question maps to a topic (`earned 1/0, possible 1`, `observed_at = submitted_at`, `evidence_version=evidence_v1`, `event_type=graded_answer`). Unmappable labels get no event. Unique per `attempt_result_id`.

**Scoring model `mastery_v1`** (`score_topic`, pure and deterministic):
- Sort evidence by (observed_at, attempt_id, question_id, event_id). Weight per item = difficulty weight (easy 0.8, medium 1.0, hard 1.2, unknown 1.0) × (0.5 if the question was already answered before = repeat, else 1).
- Fewer than **3 distinct questions** ⇒ `status=insufficient_evidence`, `score=null`, `confidence=null`.
- `accuracy` = weighted share correct. `recent` = same with each weight × 0.5^(age_days/30) (falls back to accuracy if all weights decay to 0).
- `consistency` only if ≥3 attempts and ≥6 items: weighted std-dev σ of per-attempt accuracies; `consistency = 1 − min(1, σ/0.5)`. `stability = accuracy × consistency` (or accuracy if consistency is null).
- **`mastery = 0.6·accuracy + 0.2·recent + 0.2·stability`**, clamped 0–1; `score = round(100·mastery)`.
- Confidence: low (<6 distinct), medium (6–11), high (≥12 and ≥2 attempts, else medium); minus one level if the latest answer is >90 days old.
- Status: `strong` if score ≥ 80 and confidence ≥ medium; `needs_review` if score < 60; else `developing`.
- Trend: attempts ordered by time split into halves; each half needs ≥3 items; Δaccuracy ≥ +0.15 `improving`, ≤ −0.15 `declining`, else `stable`; otherwise `insufficient_evidence`.
- `freshness = 0.5^(age_of_latest/30)`; `contributions` = each weighted term.
**Course score** (`score_course`): known topics = active topics with ≥1 current question or event. No topics → `no_topics`; <3 measured → `not_enough_topics`; coverage (measured/known) < 0.5 → `low_coverage`; else weighted mean of topic scores with weight = min(distinct questions, 12). Confidence high if coverage ≥0.8 and ≥ half measured topics are high-confidence; medium if coverage ≥0.5 and a score exists; else low. `strongest_topics` (≤3, status strong, best first) and `needs_review_topics` (≤5, worst first) are **topic ids**. Always `formative_only: true`.
- Computed **on read** (no stored score, no cache). Backfill for pre-0010 data: `python -m backend.app.services.mastery_backfill [URL] [--dry-run] [--batch-size N]` (idempotent, resumable, prints counts only).

### 8.10 Personalized practice (Sprint 3, `services/practice.py`) – built, **switched off**

- Feature flag `personalized_practice_enabled` (default **False**) pending team decision **T-7** (still "Proposed"). Do **not** enable without a recorded team decision, the P1 privacy precondition and one bounded real-provider check.
- `GET /courses/{id}/practice/plan?question_count&mode&question_types&topic_ids&document_ids` → deterministic plan, no model call, nothing written. `POST /courses/{id}/quizzes/personalized` → `409 decision_not_enabled` while off.
- **Eligibility per topic:** needs a mastery score (≥3 distinct questions) and ≥1 source document = ready documents (∩ selected docs) that belong to quizzes containing questions of that topic. Reason precedence for the whole plan: `no_evidence` → `insufficient_evidence` → `source_unavailable` → `no_eligible_topics` (focused) → `too_few_topics` (<2 eligible in balanced/weakest) → `decision_not_enabled` → `eligible`. The preview still computes allocations when only the flag blocks it.
- **Allocation `personalized_practice_v1`:** eligible topics sorted by score asc, then more distinct questions, then id. Modes: `focused` (selected topics, spread evenly, max 6); `weakest` (needs_review then developing, max 6, spread); `balanced`: buckets needs_review / developing / spaced_review (measured topics not in the first two, last practised ≥14 days ago, oldest first) with shares 50/30/20 over the non-empty buckets via **largest-remainder rounding**; each bucket takes up to `quota` topics within a 6-topic budget; questions spread round-robin. If no bucket is non-empty, spread over the best topics as spaced review.
- `Plan.key()` = SHA-256 of `{mode, count, types, [(topic_id, questions)]}`; identical in-flight request returns the same quiz (200). The snapshot (`strategy_version`, `scoring_model_version`, mode, counts, `planned_at`, allocations, document ids) is stored on `quizzes.practice_plan`; after generation `generated:{topic_id:count}` is added.
- Generation: one topic-strict `quizgen.generate` per allocation over that topic's documents with `TopicBook(required=True)` and up to 12 existing stems to avoid; off-topic or repeated stems discarded; never falls back to a normal quiz.

### 8.11 Capacity, fairness and overload (Pre-Sprint-4 perf sprint)

- **CapacityMiddleware** (event loop, before any thread): classify request → `chat` (POST `/conversations/*/messages`), `upload` (POST `/courses/*/documents`), `general` (all other `/api/v1/*`), exempt (`/api/v1/health`, OPTIONS, non-API).
- **Token bucket** per user (verified JWT `sub`, no DB) capacity 60, refill 10/s; without a valid token per client address (IPv6 /64) 120, 20/s. Over → `429 too_many_requests` with `Retry-After` and `RateLimit-Limit/Remaining/Reset` headers (also on successful responses). LRU-bounded at 50,000 keys.
- **Admission:** per-class slots general 28 / chat 24 / upload 4 (sum must be ≤ `api_threads` 64, enforced at config load); FIFO wait up to 2 s with ≤256 waiters total; then `503 server_busy` (`Retry-After: 2`).
- **Thread pool** set to `api_threads` at startup; DB pool = threads + 4, no overflow ⇒ no thread/connection deadlock.
- **Generation queues:** ≤3 active (queued+running) generations per user (`429 too_many_jobs`, Retry-After 30), ≤50 queued globally (`503 generation_busy`, Retry-After 60); processing: ≤5 active per user (`429 queue_full`, Retry-After 30), ≤100 queued globally (`503 processing_busy`, Retry-After 60). Fair round-robin pick across users. Queue-wait expiry (`queue_expired`) and per-job execution deadline (`generation_timeout`). Provider `Retry-After` honoured up to 30 s; longer ⇒ give up immediately.
- **Single process enforced:** `fcntl` exclusive lock on `data/backend/intellistudy.process.lock` when the worker is enabled; a second process fails at startup with `ConfigurationError` unless `INTELLISTUDY_ALLOW_MULTIPLE_PROCESSES=true` (which multiplies every in-memory limit and breaks embedded Chroma).

## 9. FRONTEND ARCHITECTURE

### 9.1 Stack and principles (verified: `frontend/package.json`, `next.config.ts`, `lib/`)

- **Next.js 15.5.29 (App Router), React 19.1, TypeScript 5.9**, Tailwind CSS 4.3 (via `@tailwindcss/postcss`), **TanStack Query 5.108** for all server state, **react-hook-form 7.92 + zod 4.6** for forms. Node ≥ 22.12 (CI uses 24.22.3). Font: Inter (400/500/600/700) self-hosted by `next/font`.
- Testing: **Vitest 5** + Testing Library + jsdom (unit/integration, `tests/unit/`), **Playwright 1.65** + `@axe-core/playwright` (E2E against a real backend with a deterministic stub LLM, `tests/e2e/`).
- **Every page is a client component rendered per request** (`await connection()` in `app/layout.tsx`) so the CSP nonce reaches Next.js scripts.
- **The browser only ever talks to its own origin**: `/api/v1/*` is a Next.js route handler that streams to FastAPI. There is no `NEXT_PUBLIC_*` config; `INTELLISTUDY_API_ORIGIN` (server-side, default `http://127.0.0.1:8000`) names the backend.
- **The backend is the single source of truth.** Frontend never invents data (no mastery %, no streaks, no "recent activity" without backend data), never re-judges correctness, never renders model text as HTML.
- **Types are generated, never hand-written:** `npm run api:schema` runs `scripts/export_openapi.py` (builds the FastAPI app in test profile, dumps `/openapi.json` → `lib/api/openapi.json`) then `openapi-typescript` → `lib/api/schema.d.ts`; `lib/api/types.ts` re-exports `components["schemas"][...]`. CI fails if regenerating changes either file (OpenAPI drift check).
- UI copy is centralised per feature in `strings.ts` (objects `FIGMA` = copy from the approved Figma design, `PROVISIONAL` = copy not in the design yet). Error-to-sentence mapping per feature in `messages.ts`.

### 9.2 Directory layout (`frontend/`)

```
app/                          App Router
  layout.tsx                  html/body, Inter font, Providers; per-request render (CSP nonce)
  providers.tsx               QueryClientProvider → AuthProvider → ToastProvider
  globals.css                 Tailwind + design tokens CSS
  api/v1/[...path]/route.ts   streaming proxy to FastAPI (GET/POST/PUT/PATCH/DELETE/HEAD), runtime nodejs, force-dynamic
  (auth)/layout.tsx           RedirectIfAuthenticated + AuthShell
  (auth)/signin/page.tsx      SignInForm
  (auth)/signup/page.tsx      SignUpForm
  (app)/layout.tsx            RequireAuth (client-side guard)
  (app)/(sidebar)/layout.tsx  SidebarShell (264 px sidebar ≥1024 px; top bar below)
    page.tsx                  "/"  Dashboard
    courses/page.tsx          "/courses" → redirect("/#courses")
    courses/[courseId]/upload/page.tsx   UploadPage
    settings/page.tsx         SettingsPage
  (app)/(rail)/layout.tsx     RailShell (72 px rail)
    courses/[courseId]/page.tsx                          Workspace (?file=<docId> previews a file)
    courses/[courseId]/chat/page.tsx                     ChatPage (?c=<conversationId>, ?from=workspace)
    courses/[courseId]/summaries/page.tsx                CreateSummaryPage (?document=<id> preselect)
    courses/[courseId]/documents/[documentId]/summary/page.tsx  SummaryPage (?source=n opens a citation)
    courses/[courseId]/quizzes/page.tsx                  QuizListPage (create quiz; ?from=workspace)
    courses/[courseId]/mastery/page.tsx                  MasteryPage (+ PracticePanel)
    summaries/[summaryId]/page.tsx                       CourseSummaryPage (combined summary)
    quizzes/[quizId]/page.tsx                            QuizPage (status, start/continue, regenerate, delete, history)
    quizzes/[quizId]/attempts/[attemptId]/page.tsx       AttemptPage (taking)
    attempts/[attemptId]/review/page.tsx                 ReviewPage (results)
middleware.ts                 nonce-based CSP for every page (not /api, not static)
next.config.ts                security headers; validates backend origin at build; htmlLimitedBots: /.*/ (blocking <title>)
lib/
  api/client.ts               apiRequest(), apiDownload(), query(); one-refresh-one-retry rule
  api/errors.ts               ApiError + apiErrorFromBody (RFC 7807 → typed kinds)
  api/upload.ts               XHR upload with progress (one file per request)
  api/types.ts, schema.d.ts, openapi.json   generated types
  auth/token-store.ts         access token in module memory ONLY
  auth/refresh.ts             single-flight refresh (Web Lock across tabs)
  auth/coordination.ts        Web Lock "intellistudy-refresh", BroadcastChannel "intellistudy-auth"
  auth/session.ts             login/register/logout/fetchMe
  auth/auth-provider.tsx      AuthContext: status loading|authenticated|anonymous, user, endReason
  auth/guards.tsx             RequireAuth, RedirectIfAuthenticated
  query/query-client.ts       QueryClient defaults + retryDelay
  query/keys.ts               queryKeys factory + page sizes
  server/api-proxy.ts         proxy implementation (precheck, header allowlist, streaming, limits)
  server/csp.ts               contentSecurityPolicy(nonce), newNonce()
  citations/parse.ts          parseCitations / splitStatements for "[n]" markers
  navigation/safe-next.ts     open-redirect-safe ?next=
  hooks/use-retry-after.ts, use-media-query.ts; format/format.ts, use-now.ts
features/<feature>/           api.ts (calls) · hooks.ts (TanStack) · components/ · strings.ts · messages.ts
  account, auth, chat, courses, dashboard, documents, mastery, quiz, shell, sources, summary, upload, workspace
design-system/                tokens (tokens.ts → tokens.css via scripts/generate-tokens.ts), components, compositions, icons
tests/unit/ (Vitest), tests/e2e/ (Playwright), tests/helpers/ (fake backend, fake XHR, render helpers)
scripts/ e2e-backend.sh, e2e-frontend.sh, export_openapi.py, generate-tokens.ts
```

### 9.3 The `/api/v1` proxy (`lib/server/api-proxy.ts`) – critical security piece

`proxy(request, origin)`:
1. `precheck`: path must start with `/api/v1/` and contain no dot segments, backslashes or encoded `%2e %5c %2f` → else 404. Declared `Content-Length` non-numeric or above the limit → 413 `file_too_large`. Limit = 100 MiB + 1 MiB for `POST /api/v1/courses/*/documents`, else 64 KiB + 1 MiB. **Uploads without `Authorization: Bearer x` are refused with 401 before reading the body.**
2. Forward only allowlisted request headers (`accept, accept-language, authorization, content-type, cookie, if-none-match, origin, x-request-id, x-requested-with`) plus `x-forwarded-for` = the **last** entry of the incoming XFF (the address Next.js recorded).
3. Body streamed through a byte-counting `TransformStream` (errors above the limit → 413), `duplex: "half"`, `redirect: "manual"`, `cache: "no-store"`, abort propagates.
4. Response streamed back; hop-by-hop headers, `server`, `content-length`, `content-encoding` dropped; multiple `set-cookie` re-appended individually. Upstream unreachable → 502 `backend_unavailable`; client aborted → 499.
- The backend trusts XFF only from `INTELLISTUDY_TRUSTED_PROXIES` (default loopback). Deployment requirement **R1**: an edge proxy must *overwrite* XFF, otherwise a client can spoof its IP when Next.js is directly reachable.
- `/internal/metrics` is outside `/api/v1`, so the proxy never exposes it.

### 9.4 Security headers & CSP
- `next.config.ts` adds to all routes: `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, `X-Frame-Options: DENY`, `Permissions-Policy: camera=(), microphone=(), geolocation=()`; `poweredByHeader: false`.
- `middleware.ts` (matcher excludes `api/`, `_next/static`, `_next/image`, `brand/`, `images/`, `favicon.ico`): fresh 128-bit nonce per request; CSP `default-src 'self'; script-src 'self' 'nonce-X' 'strict-dynamic' ['unsafe-eval' dev only]; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self'; connect-src 'self' [ws: dev]; object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'; frame-src 'none'; worker-src 'self'; manifest-src 'self'`. Enforced (not report-only); whole E2E suite runs under it.

### 9.5 Authentication on the client
- **Access token only in JS module memory** (`tokenStore`), never in localStorage/sessionStorage/cookies/URLs. Reload loses it; startup performs exactly **one** `POST /api/v1/auth/refresh` (cookie + `X-Requested-With: IntelliStudy`), then `GET /auth/me`.
- `apiRequest(path, {method, body, auth=true, cookies=false, csrf=false, login=false, signal})`: adds Bearer when a token exists and `auth!==false`; `credentials: "omit"` unless `cookies` (only login/refresh/logout/change-password). On **401** of an authenticated call → one coordinated `refreshSession()` → one retry → second 401 or failed refresh ⇒ `endSession()` (clear token, notify listeners → AuthProvider `reset("expired")` → `/signin?next=...`) and throw `session_expired`.
- `refreshSession()` is single-flight per tab and wrapped in a **Web Lock** across tabs (because the backend revokes the whole family on reuse of a rotated token; two tabs refreshing with the same cookie would sign the user out). Without Web Locks there's a documented residual cross-tab race.
- Proactive refresh 2 min before expiry while the tab is visible. Sign-out: `POST /auth/logout` (errors ignored), clear token, `BroadcastChannel("intellistudy-auth")` `{type:"signed-out"}` so other tabs reset; `queryClient.clear()` and `clearHandoffs()`.
- Registration flow: `register()` then immediately `login()` with the same credentials (backend's register doesn't issue a session).
- Route protection is **client-side only** (`RequireAuth`, since the session is in memory): anonymous → `/signin?next=<path>`; `safeNextPath` accepts only same-origin paths not starting with `//` or `/\` and not `/signin|/signup`.
- `features/auth/schemas.ts` (zod) mirrors backend policy for immediate feedback; the backend's 422 `weak_password` / `invalid_email` / `invalid_name` detail sentences are the only backend texts shown verbatim (`SHOWABLE_DETAIL`).

### 9.6 Error model (`lib/api/errors.ts`)
`ApiError {kind, status, code, field, userMessage, retryAfterSeconds, files}`; kinds: `validation, invalid_credentials (401 on login), registration_rejected, unauthorized, session_expired, forbidden, rate_limited (all 429), not_found, conflict, too_large, unsupported_media, bad_request, network, server, unknown`. `code` = text after `about:blank#`. Bodies are never trusted beyond: code, `Retry-After` (digits ≤6), `files[]` (≤10 items, reason `^[a-z_]{1,40}$`, file ≤255 chars). Each feature's `messages.ts` maps codes to its own sentences.

### 9.7 Server state (TanStack Query)
- Defaults (`createQueryClient`): `staleTime 30 s`, `refetchOnWindowFocus false`, queries retried at most twice except for kinds `session_expired, unauthorized, forbidden, not_found, rate_limited`; `retryDelay` = max(server `Retry-After`, 1 s·2^attempt) capped 30 s with +0–25% jitter; **mutations never retried** (POSTs create things).
- Keys (`lib/query/keys.ts`): `["courses"]`, `["courses",{limit}]`, `["course",id]`, `["documents",courseId,{limit}]`, `["document",id]`, `["summary",docId]`, `["course-summaries",courseId]`, `["course-summary",id]`, `["conversations",courseId,{limit}]`, `["conversation",id]`, `["quizzes",courseId,{limit}]`, `["quiz",id]`, `["attempts",quizId,{limit}]`, `["attempt",id]`, `["attempt-results",id]`, `["mastery",courseId,"course"|"topic",topicId|"plan",params]`. Page sizes: courses/conversations/quizzes/attempts 50, documents 100. Pagination by offset; "next page" exists only when the last page was full (no totals from the backend).
- **Polling** (only while something is in progress, never in background tabs): documents every 2 s while any is queued/validating/extracting/chunking/embedding/indexing; after consecutive failures delay doubles up to 30 s; after 5 consecutive failures polling stops and a "Try again" appears (`features/documents/polling.ts`). Same pattern for summaries (`pending`), course summaries, quizzes (`status==="generating"`).
- **Invalidation:** submit attempt invalidates attempt, attempts list and the whole `["mastery"]` family; regenerate invalidates attempts; creating/deleting invalidates the relevant lists; sign-out clears everything.
- **Hand-off** (`features/documents/handoff.ts`): workspace-checked file ids (≤20) passed to quiz/chat pages via an in-memory Map keyed `target:courseId`, TTL 10 min, cleared on sign-out (no ids in URLs, no web storage). Receiving page still drops non-ready ids.

### 9.8 Pages and their behaviour
- **Dashboard** (`/`): greeting from `/auth/me`, "Your courses" grid from `GET /courses` (CourseCard: name, description, processing line, file count), create course modal (name only), "Upload files" (CoursePickerModal if several courses). Rows for recommendations/streak/weakest topics/recent activity are **not rendered** (no backend data).
- **Upload** (`/courses/[id]/upload`): Dropzone + queue (`features/upload/queue.ts` reducer + `useUploadQueue`). Choosing files only **stages** them; client checks (extension pdf/docx/pptx, non-empty, ≤100 MB) and a **content check** (browser MIME when specific, magic bytes `%PDF-` / `PK\x03\x04`) run before any transfer. "Add this file / Add these files" submits; the scheduler uploads **one file per request, one at a time** via XHR with progress; pauses new starts while the course has ≥5 processing documents (`MAX_ACTIVE=5`); `queue_full` puts the row back to waiting; `rate_limited` pauses until Retry-After. Accepted rows leave the local queue and appear in the polled document list. Leaving the page with staged/uploading files warns.
- **Workspace** (`/courses/[id]`, `?file=` preview): left "Materials" list (checkbox only for ready files, tri-state select-all, clear, count; clicking a name previews), centre focus card (study overview with counts, recent combined summaries & quizzes; or the selection's actions: Create summary (1 file → that file's summary; ≥2 → combined), Create quiz (hand-off → quizzes page), Ask selected materials (hand-off → chat)), right panel `FileDetails` (type, size, pages/slides, uploaded/indexed times; summary action reflecting real state: create / processing / retry / open; Generate quiz, Download (Blob via `apiDownload`, object URL revoked after 1 s), Retry processing, Delete). Course rename/delete. Status mapping: in-progress → "extracting"; `ready` → "indexed"; failed with `no_text|empty_file` → "empty"; `unsupported_type|type_mismatch|macro_document` → "unsupported" (no retry); other failures → "failed" (retry allowed); unknown status → failed without actions.
- **Chat** (`/courses/[id]/chat?c=<id>`): conversation list (auto-opens the first when none requested), create/delete conversations, composer (Enter sends, Shift+Enter newline, ≤2000 chars), optional scope = handed-off files. The answer appears **only after** the backend's 201 (no optimistic text, no streaming). `ChatMessage` renders the backend `state` (answered / partial / low_confidence / refused) exactly, the `notice`, the text with `CitationText` (only `[n]` numbers present in this message's citations become badges), and the source list; refused answers show `nearest` material and clarification suggestions (`chat/clarify.ts` builds suggestions only from real file names / closest material; never sent automatically). Citation badge opens `SourceView` (passage, file, page/slide, wider context for chat). 429 disables send until Retry-After (`useRetryAfter`).
- **Summary** (`/courses/[cid]/documents/[did]/summary?source=n`): loads the document first (a 404 on summary is ambiguous), polls document while processing, then `GET summary` (null when none) → Create/Regenerate (`POST {regenerate}`), polls while `pending`. Sections (`SummarySection` collapsible) with statements split after citation markers, page/slide range, citation badges → `SourceView`.
- **Create summary** (`/courses/[id]/summaries?document=`): `DocumentPicker` (only ready files selectable, reader order kept, max 20), one file → single summary page, several → `POST /courses/{id}/summaries` → `/summaries/{id}`.
- **Combined summary** (`/summaries/[id]`): sections grouped by source file, polled while generating, delete.
- **Quizzes** (`/courses/[id]/quizzes`): list with status tags; create form (title, count 5–30, types mcq/true_false, explicit document selection) – "Select all ready files" sends every ready id explicitly. Names three kinds of practice separately (normal quiz, retry wrong answers, personalized).
- **Quiz page** (`/quizzes/[id]`): status (generating polled / ready / failed with code / invalid with notice), notice for short quizzes, Start or Continue (POST attempts → 201/200), Regenerate, Delete, attempt history, `PersonalizedNote` for personalized quizzes.
- **Attempt** (`/quizzes/[qid]/attempts/[aid]`): only public question fields; `AnswerOption` radios; `useAnswerSaver`: a choice is PUT at once; while a request for that question is in flight a newer choice waits (last choice wins, no racing requests); "Saved" only after 200; failures show "Try again" (no auto-retry). Exit warns if unsaved. Submit (confirmation) → `POST submit` → navigate to review (`router.replace`). A submitted attempt opened here redirects to review.
- **Review** (`/attempts/[aid]/review`): only for submitted attempts (results query enabled only after confirming status). Score, percent, time spent, per-topic scores, per question: Correct / Incorrect / Not answered (the backend's `correct` flag, never recomputed), correct answer, evidence quote, citation, rationales labelled as generated. "Retry wrong answers" (retry-missed) and a link to mastery (answers count as evidence).
- **Mastery** (`/courses/[id]/mastery`): four states – A no evidence; B evidence but no measured topic ("n of 3 different questions"); C measured topics weakest first with score, confidence, trend, "Why this score?" dialog (shows mastery_v1 weights/contributions from the backend; nothing computed client-side); D course overview with coverage shown beside (never inside) the score. `strongest_topics`/`needs_review_topics` are **ids** mapped to names client-side. PracticePanel shows the backend plan; the generate button exists only if `enabled && eligible` (currently never, flag off). "Build evidence" opens the quiz form on that topic's file.
- **Settings** (`/settings`): read-only profile, change password (gets a fresh token; other devices signed out), "Sign out of all devices" (logout-all then local sign-out).
- **Not-found:** `CourseNotFound` / `ResourceNotFound` render the same state for missing, foreign and malformed ids (mirrors backend 404). Pages validate query-string ids as canonical UUIDs before requesting.

### 9.9 Design system
- Tokens in `design-system/tokens/tokens.ts` → generated `tokens.css` (`npm run tokens`); semantic names like `bg/surface`, `accent/subtle`, `border/strong`, `danger/solid`, text styles `text/h2`, `text/label`, etc. Dark tokens are emitted under `:root[data-theme="dark"]` but nothing sets `data-theme`, so only the light theme is used.
- Components (`design-system/components`): AnswerOption, Button/ButtonLink, Card, ChatComposer, Checkbox, CitationBadge (44×44 hit area), EmptyState, FileUploadRow, IconButton, Input, Modal (focus trap, starts on Cancel for destructive), NavItem, Notice, ProgressBar, SourceCard (clamps passages to 5 lines), Tab, Tag, Toast (polite live region, 5 s, danger stays). Compositions: Avatar, Breadcrumb (+ "Back to parent" link), CitationText, QuizBar, StatCard, SummarySection, UserCard, Wordmark. Icons are placeholders (`icons/placeholders.ts`); logo placeholder `public/brand/intellistudy-logo.svg`.
- Accessibility is a gate requirement: axe checks in E2E, live regions, 44 px targets, focus management, reduced-motion support, `htmlLimitedBots` so `<title>` is never streamed late.
- **Rendering-safety rule (F-M4-03):** model/user text is always a React text child; no `dangerouslySetInnerHTML`, no markdown rendering. A static scan test (`tests/unit/static/`) enforces forbidden patterns.

### 9.10 Frontend ↔ backend interaction summary
| UI action | Request(s) | Notes |
|---|---|---|
| App start | `POST /auth/refresh` → `GET /auth/me` | one refresh, cookie-based |
| Sign in / up | `POST /auth/login` (cookies) / `POST /auth/register` + login | token to memory |
| Dashboard | `GET /courses?limit=50` | infinite offset pages |
| Upload | `POST /courses/{id}/documents` (XHR, one file) then polling `GET /courses/{id}/documents?limit=100` | |
| Workspace | `GET /courses/{id}`, documents list, `GET /courses/{id}/quizzes`, `GET /courses/{id}/summaries`, `GET /documents/{id}/summary` for preview | |
| Chat | `GET/POST /courses/{id}/conversations`, `GET /conversations/{id}`, `POST /conversations/{id}/messages` | synchronous answer (seconds) |
| Summary | `GET/POST /documents/{id}/summary`, `POST /courses/{id}/summaries`, `GET /summaries/{id}` | polling while pending |
| Quiz | `POST /courses/{id}/quizzes`, `GET /quizzes/{id}`, `POST /quizzes/{id}/attempts`, `PUT /attempts/{a}/answers/{q}`, `POST /attempts/{a}/submit`, `GET /attempts/{a}/results`, `POST /attempts/{a}/retry-missed` | no body on start/submit/retry/regenerate |
| Mastery | `GET /courses/{id}/mastery`, `GET /courses/{id}/mastery/topics/{t}?limit=10`, `GET /courses/{id}/practice/plan?...` | read only |
| Settings | `POST /auth/change-password` (cookies), `POST /auth/logout-all` | |

## 10. BACKEND ARCHITECTURE

### 10.1 Layers and rules
| Layer | Location | Rules (enforced by tests where noted) |
|---|---|---|
| HTTP / schemas | `backend/app/api/v1/*.py` | Thin. Parse input with `RequestModel` (`extra="forbid"`), call one service method, serialise with explicit response models. Path ids are plain `str`. `generation.py` and `attempts.py` **never import `QuizAnswerKey`** (static test G4-KEY-03 / G5-KEY-05). Every route must be declared in the route map of `backend/tests/test_g5_security.py` (a new route without an entry fails the build). |
| Services | `backend/app/services/*.py` | All ownership via `get_owned` or owner-filtered queries; all commits happen here; raise `ApiError` with fixed client-safe messages. |
| AI access | `ai_container.py`, `retrieval.py`, `sources.py`, `sandbox.py` | Only `AIContainer` touches the vector and parent stores; nothing else imports `chromadb` (static rule `test_static_rules.py`, G1-M0-07); retrieval only through the READY-only scoped layer (G3-RDY-07). |
| Persistence | `backend/app/db/*` | Portable SQLAlchemy; Alembic migrations; never migrate at startup. |
| Background | `JobRunner`, `GenerationRunner` (threads in the API process) | Jobs carry ids only and re-load rows **with their owner** at every stage. |
| Sandbox | `backend/app/worker/*` (subprocess) | No secrets, resource limits, JSON-only output treated as untrusted. |

### 10.2 Dependency wiring (`main.create_app`)
`create_app(settings=None, *, rate_limiter=None, clock=None, ai=None, parser=None)` – tests inject `Settings(profile=test, ...)`, a `FakeClock`, an `AIContainer` with fake embedder / in-memory stores / scripted provider, and a fake parser. Everything is reachable through `request.app.state.<name>`: `settings, schema_outdated, engine, session_factory, storage, documents, chat, ledger, jobs, generation, generation_runner, attempts, ai, clock, rate_limiter, auth, capacity, loop_lag`.

### 10.3 Background processes
| Runner | Thread name | Table | Picks | Deadlines | Recovery |
|---|---|---|---|---|---|
| `JobRunner` | `intellistudy-jobs` | `processing_jobs` | `fair_next` round-robin by user | queue wait > `processing_queue_max_wait_seconds` (3600) → document failed `queue_expired`; parse wall clock `parse_timeout_seconds` (600) | `running` → `queued` at start; document reset to `queued` |
| `GenerationRunner` | `intellistudy-generation` | `generation_jobs` | `fair_next` round-robin by user | queue wait > `generation_queue_max_wait_seconds` (1800) → target failed `queue_expired`; execution > `generation_job_timeout_seconds` (900) → no further provider call, `generation_timeout` | `running` → `queued` at start (targets were never half-written) |
Both: loop `while not stop: run_next() until empty; wait(wake, 2 s)`; `notify()` sets the wake event; `run_pending()` drives them synchronously in tests (`worker_enabled=False`).

### 10.4 Error handling strategy
- Services raise `ApiError` (status, fixed detail, `code`, optional headers/extra). Unknown exceptions → logged with request id → bare `500 internal_error` (no details). Missing table/column while schema outdated → `503 database_outdated`.
- Background job errors never propagate: classified into fixed codes stored on the job/target (`error_code`) and mapped to user sentences (documents: `REASONS`; generation codes are displayed by the frontend's `messages.ts`).
- LLM failures: chat → stored refusal `llm_unavailable`; generation → target failed `llm_unavailable`; request-time absence of provider → `503 llm_unavailable`.

### 10.5 Observability
JSON logs to stdout; security events (`login_failed`, `account_locked`, `ownership_mismatch`, `rate_limited`, `upload_rejected`, `refresh_reuse`, `csrf_rejected`, `retrieval_scope_rejected`, `retrieval_scope_violation`, `citation_scope_violation`, `source_scope_violation`, `sandbox_scope_mismatch`, `chunk_scope_mismatch`, `parse_timeout`, `parse_memory_limit`, `token_budget_exhausted`, `generation_deduplicated`, `user_registered`, `login_succeeded`, `logout`, `logout_all`, `password_changed`, `password_change_failed`). Metrics registry (section 4.3) with counters such as `http_requests_total{route,status,cls}`, `rate_limited_total`, `admission_rejected_total{cls}`, `admitted_total`, `jobs_{admitted,deduplicated,rejected,started,finished,retried}_total{kind,outcome,reason}`, histograms `http_request_ms`, `db_query_ms{verb}`, `db_pool_wait_ms`, `db_transaction_ms`, `job_queue_wait_ms`, `job_execution_ms`, `event_loop_lag_ms`, gauges for queues, pool, RSS, fds, threads.

---

## 11. DATABASE SCHEMA AND RELATIONSHIPS

### 11.1 Engine, portability and conventions (verified: `backend/app/db/base.py`, `session.py`, `migrate.py`)

- **ORM:** SQLAlchemy 2 declarative (`Mapped[...]`, `mapped_column`). **Migrations:** Alembic, files in `backend/migrations/versions/`, config `backend/alembic.ini`.
- **Back ends:** SQLite for the demo/dev (default URL `sqlite:///data/backend/intellistudy.sqlite3`, relative to the process CWD = repo root). Designed so PostgreSQL works by changing only `INTELLISTUDY_DATABASE_URL` (project decision 2026-11-24). PostgreSQL has never been run in this repo (UNVERIFIED in practice).
- **Portability rules:** ids are `String(36)` UUIDv4 strings generated server-side (`new_uuid()`); all datetimes use the custom `UTCDateTime` TypeDecorator (refuses naive datetimes on write with `ValueError("naive datetimes are not allowed; use datetime.now(UTC)")`, re-attaches UTC on read because SQLite drops offsets); JSON columns use generic `sqlalchemy.JSON`; no dialect-specific SQL except partial unique indexes declared with both `sqlite_where` and `postgresql_where`.
- **Naming convention** on `Base.metadata`: `ix_%(column_0_label)s`, `uq_%(table_name)s_%(column_0_name)s`, `ck_...`, `fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s`, `pk_%(table_name)s`.
- **Mixins:** `UUIDPrimaryKey` (`id` String(36) PK default `new_uuid`), `Timestamps` (`created_at`, `updated_at` UTC, `updated_at` has `onupdate=utcnow`).
- **SQLite pragmas on every connection:** `foreign_keys=ON` (cascades are relied upon), `journal_mode=WAL`, `busy_timeout=30000`, `synchronous=NORMAL`; connect args `check_same_thread=False, timeout=30`.
- **Pool:** `create_db_engine(url, pool_size=Settings.db_pool_size, pool_timeout=...)`. For file-backed DBs a `TimedQueuePool` (subclass of `QueuePool` that records wait times into metrics) with `max_overflow=0`; `db_pool_size = api_threads + 4` (default 68). `pool_pre_ping=True`.
- **Sessions:** `sessionmaker(autoflush=False, expire_on_commit=False)`. `session_scope(factory)` yields a session, rolls back on exception, always closes. One session per request (FastAPI dependency `get_session`) or per job step.
- **No auto-migration on startup.** Run `python -m backend.app.db.migrate [URL]` explicitly. At startup `create_app`'s lifespan calls `schema_outdated(engine)` (compares `alembic_version.version_num` with the Alembic head); if behind, it logs an error, does **not** start the background runners, and `/api/v1/health` reports `database: "outdated"`; any request that hits a missing table/column becomes `503 database_outdated` (see `UnhandledErrorMiddleware._is_schema_error`).
- **Alembic head:** `0011_practice_plans`. The dev DB was migrated to 0011 (per project memory).

### 11.2 Migration chain

| Revision | Date | What it does |
|---|---|---|
| `0001_baseline` | 2026-11-24 | Empty (M0). |
| `0002_users_tokens_courses` | 2026-11-24 | M1: `users`, `refresh_tokens` (+ix family_id, user_id), `courses` (+ix owner_id). |
| `0003_documents_jobs` | 2026-11-24 | M2: `documents` (+ix owner_id, course_id, (course_id, sha256)), `processing_jobs` (+ix status, owner_id). |
| `0004_conversations_messages` | 2026-11-24 | M3: `conversations`, `messages`. |
| `0005_llm_usage` | 2026-11-24 | Finding F-M3-05: `llm_usage` ledger; **copies existing messages' token counts** into it so pre-upgrade usage still counts. |
| `0006_summaries_quizzes` | 2026-11-24 | M4: `quizzes`, `generation_jobs`, `quiz_questions`, `quiz_sources`, `summaries`, `quiz_answer_keys`. |
| `0007_quiz_attempts` | 2026-11-25 | M5: `quizzes.generation` (int, server_default 0), `quiz_attempts` (+partial unique `uq_quiz_attempts_in_progress`), `attempt_answers`, `attempt_results`. |
| `0008_course_summaries` | 2026-11-26 | `course_summaries`, `course_summary_sources`, nullable `generation_jobs.course_summary_id` FK. |
| `0009_atomic_generation_dedup` | 2026-11-28 | Sprint 1 S1-05: first **cancels duplicate active jobs** (keeps the oldest, sets others `cancelled`/`error_code='duplicate'`), adds `course_summaries.dedupe_key`, back-fills keys (oldest generating row per (owner, course, key) gets it, others stay NULL), then creates partial unique indexes `uq_generation_jobs_active_summary`, `uq_generation_jobs_active_quiz`, `uq_course_summaries_generating`. Downgrade uses native `DROP COLUMN` (a batch rebuild previously cascaded deletes into child tables – fixed in commit 14428b3). |
| `0010_mastery` | 2026-11-29 | Sprint 2: `course_topics`, `topic_aliases`, `quiz_questions.topic_id` (plain `ADD COLUMN`, **deliberately not a FK** – adding a FK in SQLite rebuilds the table and the DROP cascades into `quiz_answer_keys`), `mastery_events`. Additive; data backfill is a separate command. |
| `0011_practice_plans` | 2026-11-29 | Sprint 3: `quizzes.generation_mode` (String16, NOT NULL, server_default 'standard'), `quizzes.practice_plan` (JSON), `quizzes.plan_key` (String64) + partial unique `uq_quizzes_generating_plan`. |

**Critical migration rule learned the hard way:** never use Alembic `batch_alter_table` (table rebuild) on a table that is a FK parent in SQLite with `foreign_keys=ON` – the rebuild's `DROP TABLE` cascades and deletes child rows. Use native `ADD COLUMN`/`DROP COLUMN` (SQLite ≥ 3.35).

### 11.3 Tables (all from `backend/app/db/models.py`)

Legend: PK = primary key; FK→x (CASCADE) = `ForeignKey(x.id, ondelete="CASCADE")`; all `*_id` are `String(36)` unless noted; `UTC` = `UTCDateTime`.

#### `users` (User) – UUIDPrimaryKey + Timestamps
| Column | Type | Notes |
|---|---|---|
| email | String(254) UNIQUE NOT NULL | normalised: NFKC, trimmed, lower-cased ⇒ case-insensitive uniqueness |
| name | String(100) NOT NULL | NFKC, whitespace collapsed |
| password_hash | String(255) NOT NULL | Argon2id |
| role | String(16) NOT NULL default `STUDENT` | enum `Role`: STUDENT, ADMIN (ADMIN unused anywhere – no admin features exist) |
| is_active | Boolean default True | inactive ⇒ cannot log in / authenticate |
| failed_logins | Integer default 0 | reset on success and when lockout triggers |
| locked_until | UTC nullable | lockout end |
| tokens_valid_after | UTC nullable | access tokens with `iat` < this are rejected (logout-all, password change) |

#### `refresh_tokens` (RefreshToken)
`id` PK; `user_id` FK→users CASCADE; `family_id` String(36) (index); `token_hash` String(64) UNIQUE (SHA-256 hex of the plaintext token; plaintext never stored); `created_at`, `expires_at` (idle expiry, ≤ family expiry), `family_expires_at` (absolute), `last_used_at`, `rotated_at`, `replaced_by_id`, `revoked_at`, `revoke_reason` (String32: `reuse_detected`, `logout`, `logout_all`, `password_changed`). Indexes `ix_refresh_tokens_family_id`, `ix_refresh_tokens_user_id`.

#### `courses` (Course) – UUID + Timestamps
`owner_id` FK→users CASCADE (ix); `name` String(200) NOT NULL; `code` String(32) nullable; `description` Text nullable; `archived` Boolean default False.

#### `documents` (Document) – UUID + Timestamps
`id` is also the `document_uid` used in the vector store and parent store.
`owner_id` FK→users CASCADE; `course_id` FK→courses CASCADE; `file_name` String(255) (display only, never a path); `file_type` String(8) `pdf|docx|pptx` (verified from content); `size_bytes` Integer; `sha256` String(64); `status` String(16) default `queued`; `progress` Integer 0–100; `error_code` String(32) nullable; `page_count`, `chunk_count` nullable ints; `warnings` JSON list nullable; `ready_at` UTC nullable.
Indexes: owner_id, course_id, (course_id, sha256).
**DocumentStatus enum:** `queued → validating → extracting → chunking → embedding → indexing → ready`, plus `failed`, `deleting`. Only `ready` is retrievable. (In practice the runner jumps queued→extracting→embedding→indexing→ready; `validating`/`chunking` exist in the enum and progress map but the runner does not set them – parsing+chunking happen inside the sandbox during `extracting`.) Progress map: validating 5, extracting 10, chunking 40, embedding 55, indexing 90, ready 100.

#### `processing_jobs` (ProcessingJob) – UUID + Timestamps
`owner_id` FK→users CASCADE; `document_id` FK→documents CASCADE; `kind` String(16) default `ingest`; `status` (JobStatus: `queued|running|done|failed|cancelled`); `attempts` int; `error_code`; `started_at`, `finished_at`. Indexes status, owner_id.

#### `conversations` (Conversation) – UUID + Timestamps
`owner_id`, `course_id` (both FK CASCADE, indexed); `title` String(200) (default "New conversation"). A conversation is bound to one course forever.

#### `messages` (Message) – UUID + Timestamps
One row = one question + its answer. `conversation_id` FK CASCADE; `owner_id` FK CASCADE; `question` Text (normalised); `state` String(16) (`refused|partial|low_confidence|answered`); `text` Text (answer, sanitised); `citations` JSON list of `{number, document_id, file_name, citation_label, page, slide, passage, context, low_confidence, generated}`; `refusal_reason` String(32); `notice` Text; `missing_terms` JSON list[str]; `nearest` JSON list of sources (shown on refusal); `warnings` JSON list[str] (≤20, each ≤300 chars); `model` String(100); `prompt_tokens`, `completion_tokens` ints; `seconds` Float.

#### `llm_usage` (LlmUsage) – UUID only
The **single source of truth for the per-user daily token budget**. `owner_id` FK→users CASCADE (linked to nothing else on purpose: deleting content never refunds budget); `feature` String(16) (`chat|summary|quiz`); `model`; `prompt_tokens`; `completion_tokens`; `created_at` UTC. Index (owner_id, created_at). No content stored.

#### `generation_jobs` (GenerationJob) – UUID + Timestamps
`owner_id`, `course_id` FK CASCADE; `kind` String(16) (`summary|quiz|course_summary`); `document_id` FK→documents CASCADE nullable (summary jobs); `quiz_id` FK→quizzes CASCADE nullable (quiz jobs); `course_summary_id` FK→course_summaries CASCADE nullable; `status`, `attempts`, `error_code`, `started_at`, `finished_at`.
Indexes: status, owner_id; **partial unique** `uq_generation_jobs_active_summary` on (document_id) WHERE `kind='summary' AND status IN ('queued','running')`; **partial unique** `uq_generation_jobs_active_quiz` on (quiz_id) WHERE `quiz_id IS NOT NULL AND status IN ('queued','running')`.

#### `summaries` (Summary) – single-document summary, UUID + Timestamps
`owner_id`, `course_id` FK CASCADE; `document_id` FK→documents CASCADE **UNIQUE** (one summary per document); `sections` JSON list of `{heading, text, citations:[int], source_range:{kind:'page'|'slide', start, end}|null, document_id, file_name}`; `citations` JSON list of `{number, document_id, file_name, citation_label, page, slide, passage}`; `warnings` JSON; `grounding` JSON `{checked, supported, removed}`; `chunk_count` int; `model`; `generated_at`. Exists only after a successful generation; regenerated content replaces it atomically.

#### `course_summaries` (CourseSummary) – combined multi-document summary, UUID + Timestamps
`owner_id`, `course_id` FK CASCADE (indexed); `title` String(200); `status` (`generating|ready|failed`); `error_code`; `sections`, `citations`, `warnings` JSON (default []); `grounding` JSON nullable; `chunk_count`, `model`, `generated_at` nullable; `dedupe_key` String(64) nullable = SHA-256 of `"|".join(ordered document ids)`.
Partial unique `uq_course_summaries_generating` on (owner_id, course_id, dedupe_key) WHERE `status='generating' AND dedupe_key IS NOT NULL`.

#### `course_summary_sources` (CourseSummarySource) – UUID
`summary_id` FK→course_summaries CASCADE; `owner_id` FK CASCADE; `document_id` String(36) **not a FK** (deleting a document triggers service-level deletion of the combined summary); `position` int (reader-chosen order).

#### `quizzes` (Quiz) – UUID + Timestamps
`owner_id`, `course_id` FK CASCADE; `title` String(200); `status` (`generating|ready|failed|invalid`); `invalid_reason` String(32) (`source_deleted`); `error_code`; `notice` Text (e.g. "Your materials supported 8 good questions instead of the 10 requested."); `requested_count`; `question_count` default 0; `question_types` JSON list (`mcq`, `true_false`); `model`; `generated_at`; `generation` int default 0 (incremented on each regeneration; attempts bind to one generation); `generation_mode` String(16) default/server_default `standard` (or `personalized`); `practice_plan` JSON nullable (plan snapshot for personalized quizzes); `plan_key` String(64) nullable.
Partial unique `uq_quizzes_generating_plan` on (owner_id, course_id, plan_key) WHERE `status='generating' AND plan_key IS NOT NULL`.

#### `quiz_sources` (QuizSource) – UUID
`quiz_id` FK CASCADE; `owner_id` FK CASCADE; `document_id` String(36) **not a FK** (so document deletion runs rules T-2/T-3 instead of silent cascade).

#### `quiz_questions` (QuizQuestion) – UUID (public part only)
`quiz_id` FK CASCADE (ix); `owner_id`; `position` int (1-based); `type` (`mcq|true_false`); `stem` Text; `options` JSON list[4] or null; `topic` String(80) (label shown to user); `difficulty` (`easy|medium|hard`); `cognitive_level` (`remember|understand|apply|analyze`); `topic_id` String(36) nullable **indexed, not a FK** (canonical course topic).

#### `quiz_answer_keys` (QuizAnswerKey) – UUID (secret part; never serialised by any API before submission)
`question_id` FK→quiz_questions CASCADE UNIQUE; `quiz_id` FK CASCADE (ix); `owner_id`; `correct_index` int nullable (MCQ 0–3); `correct_bool` bool nullable (T/F); `rationales` JSON list[str]; `evidence` Text (verbatim quote from source); `source_chunk_ids` JSON list (parent-store keys); `source_document_ids` JSON list.

#### `quiz_attempts` (QuizAttempt) – UUID + Timestamps
`owner_id`, `course_id`, `quiz_id` FK CASCADE; `quiz_generation` int; `parent_attempt_id` String nullable (retry-missed source attempt; not FK); `status` (`in_progress|submitted|expired`); `expired_reason` (`quiz_regenerated`, …); `question_ids` JSON list (position order; for retry-missed, only the missed ones); `started_at`, `submitted_at`; `score` int nullable; `max_score` int.
Indexes: (owner_id, quiz_id); **partial unique** `uq_quiz_attempts_in_progress` on (owner_id, quiz_id) WHERE `status='in_progress'` ⇒ at most one in-progress attempt per user per quiz.

#### `attempt_answers` (AttemptAnswer) – UUID
`attempt_id` FK CASCADE; `owner_id`; `question_id` String (not FK); `choice` int nullable; `value` bool nullable; `saved_at`. UNIQUE (attempt_id, question_id) `uq_attempt_answers_attempt_question` – saving again overwrites.

#### `attempt_results` (AttemptResult) – UUID, immutable graded snapshot
`attempt_id` FK CASCADE; `owner_id`; `question_id` (not FK); `position`; `type`; `stem`; `options`; `topic`; `difficulty`; `cognitive_level`; `answer_choice`, `answer_value`; `answered` bool; `correct_choice`, `correct_value`; `correct` bool; `evidence` Text; `rationale` Text (for the correct option); `rationale_chosen` Text (for the chosen wrong option); `citation` JSON `{document_id, file_name, citation_label, page, slide}`. UNIQUE (attempt_id, question_id). Written once at submission; never updated.

#### `course_topics` (CourseTopic) – UUID + Timestamps (Sprint 2)
`owner_id`, `course_id` FK CASCADE; `canonical_name` String(80); `normalized_key` String(80); `description` nullable; `status` default `active`. UNIQUE (course_id, normalized_key); index (owner_id, course_id).

#### `topic_aliases` (TopicAlias) – UUID
`topic_id` FK→course_topics CASCADE (ix); `course_id`, `owner_id` FK CASCADE; `raw_label` String(80); `normalized_key`; `created_at`. UNIQUE (course_id, raw_label).

#### `mastery_events` (MasteryEvent) – UUID, immutable evidence
`owner_id`, `course_id`, `topic_id` (FK course_topics), `quiz_id`, `attempt_id`, `attempt_result_id` (all FK CASCADE); `question_id` String; `observed_at` UTC (= attempt submitted_at); `correct`, `answered` bool; `earned_points`, `possible_points` Float; `question_type`, `difficulty`, `cognitive_level`; `event_type` String(24); `evidence_version` String(24); `created_at`.
UNIQUE `uq_mastery_events_attempt_result` (attempt_result_id) ⇒ exactly-once evidence. Index (owner_id, course_id, topic_id, observed_at); index attempt_id.

### 11.4 Relationship diagram (text)

```
users 1─* refresh_tokens
users 1─* courses 1─* documents 1─* processing_jobs
                  │            ├─1 summaries (unique per document)
                  │            └─* generation_jobs(kind=summary)
                  ├─* conversations 1─* messages
                  ├─* quizzes 1─* quiz_questions 1─1 quiz_answer_keys
                  │        ├─* quiz_sources (document_id soft ref)
                  │        ├─* generation_jobs(kind=quiz)
                  │        └─* quiz_attempts 1─* attempt_answers
                  │                          1─* attempt_results 1─1 mastery_events
                  ├─* course_summaries 1─* course_summary_sources (document_id soft ref)
                  │                    └─* generation_jobs(kind=course_summary)
                  └─* course_topics 1─* topic_aliases
                                    1─* mastery_events
users 1─* llm_usage (no other link)
quiz_questions.topic_id ··> course_topics.id (soft ref, indexed)
```
Every user-data row carries `owner_id` (contract OWN-01) and every query filters by it.

### 11.5 Deletion semantics (service-level, not just FK cascades)

- **Delete document** (`DocumentService.delete` → `purge`): mark `deleting` (+ cancel queued processing jobs), then if no running job: remove vectors & parent chunks (`AIContainer.remove_document`), delete stored file dir, run `lifecycle.on_document_purged` (below), delete row. If a job is running, the `JobRunner` purges after the job notices (`_Gone`).
- **`on_document_purged(session, document)`** (team decisions T-1..T-3, D5-5):
  - T-1: delete the document's `Summary` and its summary generation jobs; delete every `CourseSummary` that used it (jobs, sources, summary).
  - For each quiz sourced from it: delete all attempts (answers + results + mastery events cascade). If the quiz had **only** this source → delete the quiz (T-2). Otherwise → delete questions + answer keys, remove that `QuizSource`, delete queued jobs, set quiz `status=invalid`, `invalid_reason=source_deleted`, `question_count=0`, notice "A source document was deleted. Regenerate this quiz to use it again." (T-3).
  - Finally `prune_orphan_topics(course_id)`.
- **Delete course**: all documents marked deleting and purged as above, then the course row (FK cascade removes the rest).
- **Delete quiz**: delete attempts explicitly, delete quiz (cascade questions/keys/sources/jobs), prune orphan topics.
- **Regenerate quiz**: expire in-progress attempts (`expired_reason=quiz_regenerated`), `generation += 1`, clear questions+keys, status generating. Submitted attempts and their snapshots remain.
- **Delete conversation**: messages cascade. **Never** touches `llm_usage`.
- There is **no account deletion** feature (listed as pre-production work).

### 11.6 Data stored outside the relational DB

| Store | Location (default) | Contents |
|---|---|---|
| Original files | `data/backend/storage/{owner_id}/{document_id}/original.{pdf,docx,pptx}` (dirs 0700, files 0600); temp uploads in `storage/.incoming/*.part` | uploaded originals |
| Chroma vector store | `data/backend/index/chroma/` (embedded `PersistentClient`) | child-chunk embeddings + metadata, collection per embedding model |
| Parent store | `data/backend/index/parents.sqlite3` (`SQLiteParentStore`) | parent chunks (sections) as JSON keyed `{document_uid}:{chunk_id}` |
| Sandbox work dirs | `data/backend/work/parse-*/` (deleted after each parse) | child request/result JSON |
| Process lock | `data/backend/intellistudy.process.lock` | PID; `fcntl` exclusive lock |

Note: a second DB file exists at `backend/data/backend/intellistudy.sqlite3` (created when something ran with CWD=`backend/`); the canonical one is `Intellistudy/data/backend/intellistudy.sqlite3`.

## 12. COMPLETE API REFERENCE

Base path `/api/v1` (through the Next.js proxy the browser uses the same path on the frontend origin). JSON in/out unless noted. Auth column: **B** = `Authorization: Bearer <access token>`; **C** = refresh cookie + `X-Requested-With: IntelliStudy` (+ allowed `Origin` if sent); **–** = none. All errors are `application/problem+json` (section 8.1). "404" always means the uniform not-found. Pagination: `limit` 1–100 (default 50), `offset` 0–100000; list responses `{items, limit, offset}` (no totals). Every request is also subject to the capacity layer (429 `too_many_requests`, 503 `server_busy`) except `/health`.

### 12.1 Health
| Method Path | Auth | Response | Notes |
|---|---|---|---|
| GET `/health` | – | `{status:"ok"|"degraded", database:"ok"|"error"|"outdated", llm:{configured:bool, provider:str}, models:{embedder_loaded, reranker_loaded, vector_store_open}}` | Booleans/names only. Re-checks schema each call. |

### 12.2 Auth (`api/v1/auth.py`)
| Method Path | Auth | Body | Success | Errors / limits |
|---|---|---|---|---|
| POST `/auth/register` | – | `{email (3–320), name (1–200), password (1–1024)}` | 201 `UserOut {id,email,name,role,created_at}` | 422 `invalid_email|invalid_name|weak_password` (detail shown), 409 `registration_rejected`; limits register:ip 3/h, register:global 200/h |
| POST `/auth/login` | – | `{email, password}` | 200 `TokenResponse {access_token, token_type:"bearer", expires_in}` + `Set-Cookie: __Secure-is_refresh` | 401 `invalid_credentials`; login:ip 5/min, login:account 5/min |
| POST `/auth/refresh` | C | – | 200 TokenResponse + new cookie | 401 `session_invalid` (+ cookie cleared), 403 `csrf_rejected`, refresh:user 30/h |
| POST `/auth/logout` | C | – | 204, cookie cleared | 403 `csrf_rejected` |
| POST `/auth/logout-all` | B | – | 204, cookie cleared; all sessions and access tokens revoked | 401 |
| GET `/auth/me` | B | – | 200 UserOut | 401 |
| POST `/auth/change-password` | B | `{current_password, new_password}` | 200 TokenResponse + new cookie (all other sessions revoked) | 400 `invalid_current_password` (counts toward lockout), 422 `weak_password`, password:user 5/h |

### 12.3 Courses (`api/v1/courses.py`)
| Method Path | Auth | Body / Query | Success | Errors |
|---|---|---|---|---|
| POST `/courses` | B | `{name (1–200, stripped), code? (≤32), description? (≤2000)}` | 201 `CourseOut {id,name,code,description,archived,created_at,updated_at}` | 422; course:create 30/h |
| GET `/courses` | B | `include_archived=false, limit, offset` | 200 `CourseList` (newest first) | |
| GET `/courses/{course_id}` | B | | 200 CourseOut | 404 |
| PATCH `/courses/{course_id}` | B | any of `name, code, description, archived` (`name`/`archived` not null) | 200 CourseOut | 404, 422 |
| DELETE `/courses/{course_id}` | B | | 204 (documents purged first) | 404 |

### 12.4 Documents (`api/v1/documents.py`)
`DocumentOut {id, course_id, file_name, file_type, size_bytes, status, progress, error_code, error_message, page_count, chunk_count, created_at, updated_at, ready_at}`.
| Method Path | Auth | Input | Success | Errors |
|---|---|---|---|---|
| POST `/courses/{course_id}/documents` | B | `multipart/form-data`, ≤10 parts named `files`, each ≤100 MB | 202 `{documents:[DocumentOut + duplicate:bool]}` | 404, 429 `queue_full` (Retry-After 30), 503 `processing_busy` (60), 413 `file_too_large|quota_exceeded`, 415 `unsupported_media_type`, 422 `unexpected_field|too_many_files|no_files|upload_rejected {files:[{file,reason,message}]}`, 400 `malformed_upload`, 429 `rate_limited` (upload:user 20 files/h) |
| GET `/courses/{course_id}/documents` | B | limit, offset | 200 `{items, limit, offset}` (excludes `deleting`, newest first) | 404 |
| GET `/documents/{document_id}` | B | | 200 DocumentOut | 404 (also for `deleting`) |
| GET `/documents/{document_id}/file` | B | | 200 file bytes, verified media type, `Content-Disposition: attachment; filename*=UTF-8''…` | 404 |
| POST `/documents/{document_id}/retry` | B | | 202 DocumentOut (queued) | 409 `not_failed`, 429 `queue_full`/`rate_limited` (retry:user 10/h), 503 `processing_busy` |
| DELETE `/documents/{document_id}` | B | | 204 | 404 |

### 12.5 Chat (`api/v1/chat.py`)
`MessageOut {id, conversation_id, question, state, text, citations:[CitationOut], refusal_reason, notice, missing_terms[], nearest:[SourceOut], warnings[], model, seconds, created_at}`; `SourceOut {document_id, file_name, citation_label, page|null, slide|null, passage}`; `CitationOut = SourceOut + {number, context, low_confidence, generated}`.
| Method Path | Auth | Body / Query | Success | Errors |
|---|---|---|---|---|
| POST `/courses/{course_id}/conversations` | B | `{title? (≤200)}` | 201 `ConversationOut {id,course_id,title,created_at,updated_at}` | 404; conversation:create 60/h |
| GET `/courses/{course_id}/conversations` | B | limit, offset | 200 list (most recently updated first) | 404 |
| GET `/conversations/{conversation_id}` | B | | 200 `ConversationDetail` (+ **all** messages, oldest first) | 404 |
| DELETE `/conversations/{conversation_id}` | B | | 204 | 404 |
| POST `/conversations/{conversation_id}/messages` | B | `{question (1–2000), document_ids? (1–100 ids)}` | 201 MessageOut (refusals are also 201 with `state:"refused"`) | 404 (also for any bad `document_ids`), 422 `invalid_question`, 429 `rate_limited` (chat:user 20/min) / `token_budget` |

### 12.6 Summaries (`api/v1/generation.py`)
`SummaryOut {document_id, status: generating|ready|failed, pending, error_code, sections:[{heading,text,citations:[int],source_range:{kind,start,end}|null,document_id?,file_name?}], citations:[{number,document_id,file_name,citation_label,page,slide,passage}], warnings, grounding:{checked,supported,removed}|null, chunk_count, model, generated_at}`.
`CourseSummaryOut {id, course_id, title, status, pending, error_code, source_documents:[{document_id,file_name}], sections, citations, warnings, grounding, chunk_count, model, generated_at, created_at}`.
| Method Path | Auth | Body | Success | Errors |
|---|---|---|---|---|
| GET `/documents/{document_id}/summary` | B | | 200 SummaryOut | 404 (also "no summary yet") |
| POST `/documents/{document_id}/summary` | B | `{regenerate?: bool}` (body optional) | 200 stored summary, or 202 queued/running | 404, 409 `document_not_ready`, 503 `llm_unavailable|generation_busy`, 429 `too_many_jobs|rate_limited (summary:user 10/h)|token_budget` |
| POST `/courses/{course_id}/summaries` | B | `{document_ids: [1..100, each ≤64 chars], title?}` (service caps at 20) | 202 new, or 200 identical in-flight | 404, 422 `duplicate_documents|too_many_documents|validation_error`, 409 `document_not_ready`, 503/429 as above |
| GET `/courses/{course_id}/summaries` | B | limit, offset | 200 `{items, limit, offset}` | 404 |
| GET `/summaries/{summary_id}` | B | | 200 CourseSummaryOut | 404 |
| DELETE `/summaries/{summary_id}` | B | | 204 | 404 |

### 12.7 Quizzes (`api/v1/generation.py`)
`QuizOut {id, course_id, title, status: generating|ready|failed|invalid, invalid_reason, error_code, notice, requested_count, question_count, question_types, source_document_ids, model, generated_at, created_at, generation_mode: standard|personalized, practice_plan: PracticePlanSnapshot|null}`; `QuizDetail = QuizOut + questions:[QuestionOut {id, position, type, stem, options|null, topic, difficulty, cognitive_level}]` (questions only when ready; **never** answers).
| Method Path | Auth | Body | Success | Errors |
|---|---|---|---|---|
| POST `/courses/{course_id}/quizzes` | B | `{document_ids? (1–20), question_count=10 (5–30), question_types=["mcq","true_false"] (1–2), title?}` | 202 QuizOut | 404, 409 `document_not_ready`, 422 `too_many_documents`, 503 `llm_unavailable|generation_busy`, 429 `too_many_jobs|rate_limited (quiz:user 5/h)|token_budget` |
| GET `/courses/{course_id}/quizzes` | B | limit, offset | 200 `QuizList` | 404 |
| GET `/quizzes/{quiz_id}` | B | | 200 QuizDetail | 404 |
| DELETE `/quizzes/{quiz_id}` | B | | 204 | 404 |
| POST `/quizzes/{quiz_id}/regenerate` | B | – | 202 QuizOut (or current quiz if a job is active) | 404, 409 `document_not_ready`, admission errors |

### 12.8 Attempts (`api/v1/attempts.py`)
`AttemptOut {id, quiz_id, course_id, status: in_progress|submitted|expired, expired_reason, parent_attempt_id, question_count, answered_count, score (submitted only), max_score, started_at, submitted_at}`; `AttemptDetail = AttemptOut + questions (in-progress only) + answers:[SavedAnswer {question_id, answer:{choice?,value?}, saved_at}]`; `AttemptResults {attempt_id, quiz_id, parent_attempt_id, score, max_score, percent, time_spent_seconds, started_at, submitted_at, topics:[{topic,score,max_score}], questions:[ResultQuestion {question_id, position, type, stem, options, topic, difficulty, cognitive_level, answered, answer|null, correct, correct_answer, evidence, citation:{document_id,file_name,citation_label,page,slide}|null, rationale, rationale_chosen, explanation_source:"generated"}]}`.
| Method Path | Auth | Body | Success | Errors |
|---|---|---|---|---|
| POST `/quizzes/{quiz_id}/attempts` | B | **none** (non-empty → 422 `unexpected_body`) | 201 new / 200 resumed AttemptDetail | 404, 409 `quiz_not_ready`, attempt:start 30/h |
| GET `/quizzes/{quiz_id}/attempts` | B | limit, offset | 200 `AttemptList` | 404 |
| GET `/attempts/{attempt_id}` | B | | 200 AttemptDetail | 404 |
| PUT `/attempts/{attempt_id}/answers/{question_id}` | B | `{choice: 0–3}` xor `{value: bool}` (strict types) | 200 SavedAnswer | 404, 409 `attempt_submitted|attempt_expired`, 422 `invalid_answer|validation_error`, attempt:answer 600/h |
| POST `/attempts/{attempt_id}/submit` | B | none | 200 AttemptResults (idempotent) | 404, 409 `attempt_expired|quiz_not_ready`, attempt:submit 30/h |
| GET `/attempts/{attempt_id}/results` | B | | 200 AttemptResults | 404, 409 `attempt_not_submitted|attempt_expired` |
| POST `/attempts/{attempt_id}/retry-missed` | B | none | 201 AttemptDetail (only missed questions) | 404, 409 `attempt_not_submitted|attempt_expired|quiz_changed|nothing_to_retry|attempt_in_progress {attempt_id}|quiz_not_ready` |

### 12.9 Mastery (`api/v1/mastery.py`) – read-only, no model call
| Method Path | Auth | Query | Success |
|---|---|---|---|
| GET `/courses/{course_id}/topics` | B | limit, offset | `{items:[{id,name,question_count,evidence_count}], limit, offset}` |
| GET `/courses/{course_id}/mastery` | B | | `CourseMasteryOut {course_id, scoring_model_version:"mastery_v1", computed_at, formative_only:true, score|null, score_reason: no_topics|not_enough_topics|low_coverage|null, confidence, coverage, total_topics, measured_topics, insufficient_evidence_topics, latest_evidence_at, strongest_topics:[topic_id], needs_review_topics:[topic_id], topics:[TopicMasteryOut]}` |
| GET `/courses/{course_id}/mastery/topics/{topic_id}` | B | limit, offset | `TopicDetailOut {course_id, scoring_model_version, computed_at, formative_only, topic: TopicMasteryOut, items:[EvidenceOut {observed_at, quiz_id, attempt_id, question_id, earned_points, possible_points, question_type, difficulty, difficulty_weight, repeat, repeat_weight}] (newest first), items_total, limit, offset}` |
`TopicMasteryOut {topic_id, name, status: insufficient_evidence|needs_review|developing|strong, score|null, confidence|null, evidence_count, distinct_questions, minimum_questions(3), earned_points, possible_points, weighted_earned, weighted_possible, weighted_accuracy, recent_accuracy, consistency, freshness, trend: improving|stable|declining|insufficient_evidence, attempt_count, quiz_count, question_count, last_practiced_at, contributions:{accuracy,recency,stability}}`. Errors: 404 for foreign/other-course/no-longer-known topics.

### 12.10 Practice (`api/v1/practice.py`)
| Method Path | Auth | Input | Success | Errors |
|---|---|---|---|---|
| GET `/courses/{course_id}/practice/plan` | B | `question_count (5–30, default 10)`, `mode=balanced|weakest|focused`, repeated `question_types`, `topic_ids` (≤20), `document_ids` (≤20) | `PracticePlanOut {course_id, enabled, eligible, reason, message, strategy_version, scoring_model_version, formative_only, mode, question_count, question_types, allocations:[PlannedTopic {topic_id,name,questions,reason,score,confidence,evidence_count,document_ids}], topics:[TopicEligibilityOut], document_ids}` | 404 (any foreign id) |
| POST `/courses/{course_id}/quizzes/personalized` | B | `{question_count, question_types, mode, topic_ids[], document_ids[], title?}` | 202 `{quiz: QuizOut, plan: PracticePlanOut}` (200 if identical in flight) | **409 `decision_not_enabled` while the flag is off** (other 409 codes = plan reason), 404, 503/429 admission |

### 12.11 Non-API endpoints
- `GET /internal/metrics` (loopback only, flag `metrics_enabled`).
- `/docs`, `/redoc`, `/openapi.json` – only when docs are enabled (demo/test profiles; never prod).

---

## 13. AUTHENTICATION AND AUTHORIZATION

**Model:** stateless short-lived access JWT + stateful rotating refresh token in an HttpOnly cookie. Details of each flow are in section 8.2; essentials:

| Item | Value |
|---|---|
| Access token | HS256 JWT, claims `sub(user id) iss=intellistudy-api aud=intellistudy-web iat exp jti typ=access`, 15 min (1–30 configurable), leeway ≤30 s, `iat` microsecond precision |
| Signing secret | `INTELLISTUDY_JWT_SECRET` (≥32 bytes, not a placeholder, ≥8 distinct chars) |
| Revocation of access tokens | `users.tokens_valid_after` (logout-all, password change); locked/inactive users rejected |
| Refresh token | 256-bit random (`secrets.token_urlsafe(32)`), only SHA-256 stored; families; idle 7 d, absolute 30 d; rotation on every use; reuse ⇒ whole family revoked |
| Cookie | `__Secure-is_refresh`, `HttpOnly; Secure; SameSite=Strict; Path=/api/v1/auth`, Max-Age = idle remaining |
| CSRF | cookie endpoints require `X-Requested-With: IntelliStudy`; if `Origin` present it must be an allowed CORS origin |
| Passwords | Argon2id (64 MiB, t=3, p=1, 32-byte hash, 16-byte salt), policy 10–128 chars + letter + digit + not common; constant-time unknown-email path; rehash on login if params changed |
| Lockout | 5 consecutive failures (incl. failed change-password) → 15 min lock (blocks login, refresh and existing access tokens) – known abuse vector S1-10 (attacker can lock a known email) |
| Authorization | **Ownership only** – every resource has `owner_id`; `get_owned` uniform 404; ids are canonical UUIDv4; no roles/permissions beyond that (ADMIN unused) |
| Frontend | token in memory only; one refresh on startup; Web-Lock coordinated refresh; BroadcastChannel sign-out; client-side route guard |

Authorization matrix (DOCUMENTED, docs/THREAT_MODEL.md §7; VERIFIED in code pattern): every id-bearing route answers 404 to another user, to random ids and to malformed ids; a live sweep (`security/authz_sweep.py`) checked 44 operations with 0 violations.

## 14. EXTERNAL SERVICES AND INTEGRATIONS

| Service | Used for | How | Failure behaviour |
|---|---|---|---|
| **DeepSeek API** (`https://api.deepseek.com`, model `deepseek-chat`) | chat answers, summary map calls, quiz generation | `POST {base}/chat/completions` via httpx; `Authorization: Bearer <INTELLISTUDY_DEEPSEEK_API_KEY>`; payload `{model, messages, max_tokens, temperature, [thinking:{type:disabled}]}`; usage tokens read from `usage.prompt_tokens/completion_tokens` | timeout 60 s, 2 retries on transient errors; chat → stored refusal `llm_unavailable`; jobs → `llm_unavailable` failure; no provider configured → 503 for generation |
| OpenAI API (optional) | same | `INTELLISTUDY_LLM_PROVIDER=openai`, key `INTELLISTUDY_OPENAI_API_KEY` | same |
| Local OpenAI-compatible server (optional) | same / E2E stub | `INTELLISTUDY_LLM_PROVIDER=local`, `INTELLISTUDY_LLM_BASE_URL` | same |
| Hugging Face Hub (model download only) | `BAAI/bge-small-en-v1.5`, its tokenizer, `cross-encoder/ms-marco-MiniLM-L-6-v2` | downloaded on first use to `~/.cache/huggingface`; CI caches and then runs offline (`HF_HUB_OFFLINE`) | without models the processing/chat fails (embedding needed) |
| Tesseract OCR (system binary) | OCR of scanned pages and embedded images | `pytesseract`, per-image timeout 30 s in sandbox | OCR text missing / lower confidence |
| GitHub Actions | CI | workflows | – |

**Privacy:** document passages and questions are sent to DeepSeek (third party, abroad). The required privacy notice/consent (P1, finding F-M5-02) is **not implemented** – a blocker before any non-team user.
**Prompt-injection defences:** sources fenced in `<source>` tags with fences and `[S#]` tags neutralised inside source text; system prompts say sources are untrusted data; citations validated against offered sources; grounding check; image/HTML stripping; quiz answers validated deterministically and options shuffled server-side; retrieval strictly scoped so injected text can only affect the uploader's own course (residual F-M3-03).

---

## 15. STATE MANAGEMENT AND DATA FLOW

### 15.1 Where state lives
| State | Location | Lifetime |
|---|---|---|
| Users, sessions, courses, documents, jobs, chats, summaries, quizzes, attempts, topics, mastery events, usage | relational DB | durable |
| Original files | `storage/` | until document deleted |
| Embeddings | Chroma | until document deleted/re-indexed |
| Parent chunks (section text used for summaries, quizzes, citations, parent context) | `parents.sqlite3` | until document deleted |
| Rate-limit windows, token buckets, admission slots, metrics | process memory | lost on restart (by design for the demo) |
| Lazy ML models, provider client | `AIContainer` in process memory | process |
| Access token | browser JS module memory | tab lifetime / 15 min |
| Refresh token | HttpOnly cookie | ≤7 d idle / 30 d absolute |
| Server-state cache | TanStack Query (browser memory) | cleared on sign-out |
| Workspace → quiz/chat hand-off ids | in-memory Map in the browser | 10 min / reload |
| Nothing | localStorage / sessionStorage / IndexedDB | never used (test-enforced rule GF0A-07) |

### 15.2 Document status state machine
```
(upload) → queued → extracting → embedding → indexing → ready
                 ↘──────────── failed(error_code) ←────┘      (retry: failed → queued)
any → deleting → (purged, row gone)
queued too long → failed(queue_expired)
```
(`validating` and `chunking` exist in the enum but are not set by the current runner.)

### 15.3 Generation state machines
- Job: `queued → running → done | failed(error_code) | cancelled`; restart: `running → queued`; queue expiry: `queued → running(claim) → failed(queue_expired)`.
- Quiz: `generating → ready | failed(error_code)`; `ready → generating` (regenerate, generation+1); any → `invalid(source_deleted)` when a source is deleted but others remain.
- CourseSummary: `generating → ready | failed`.
- Summary (single): row exists only when ready; status derived (`generating`/`failed`) from jobs.
- Attempt: `in_progress → submitted` (immutable) | `expired(quiz_regenerated)`.

### 15.4 Key data transformations
1. File bytes → `Document` (pages/blocks, heading paths, tables rendered as markdown/key-value text, OCR text with confidences, figures with captions).
2. `Document` → `ChildChunk`s (embedded `embedding_text`, displayed `text`) + `ParentChunk`s (section text), all stamped with `user_id, course_id, document_uid`, citation labels, page/slide ranges.
3. Chunks → Chroma records `{id: "{doc}:{chunk}", embedding, document: text, metadata: flat scalars (user_id, course_id, document_uid, file_name, page_*, slide_number(-1 if none), heading_path, kind, low_confidence, parent_chunk_id, …)}`.
4. Query → hits → `SourceRef` S1..Sn → LLM text with `[S#]` → validated sentences → `[n]` text + citations JSON → `Message` row.
5. Sections (parents) → summary JSON (sections with `[n]` markers in text; citations list) → `Summary`/`CourseSummary` rows.
6. Sections → LLM JSON questions → validated `Candidate`s → `QuizQuestion` + `QuizAnswerKey` rows.
7. Answers + keys → `AttemptResult` snapshots → `MasteryEvent`s → on-read `TopicScore`/`CourseScore`.
8. Frontend: `[n]` markers parsed by `parseCitations` into text segments and `CitationBadge`s (only for numbers present in that object's `citations`).

---

## 16. IMPORTANT FUNCTIONS AND ALGORITHMS

| Function | File | What to know |
|---|---|---|
| `get_owned(session, Model, raw_id, user_id, resource=)` | services/ownership.py | Canonical-UUID check → `SELECT … WHERE id=? AND owner_id=?` → if none, existence check only to log `ownership_mismatch` → uniform 404. |
| `fair_next(Model)` | services/queueing.py | `SELECT id FROM jobs LEFT JOIN (SELECT owner_id, max(started_at) served … GROUP BY owner_id) WHERE status='queued' ORDER BY served IS NOT NULL, served, created_at, id LIMIT 1` – never-served users first, then least recently served. |
| Atomic claim | jobs.py, generation.py, attempts.py, auth.py | `UPDATE … SET status=… WHERE id=? AND status=<expected>`; `rowcount==1` means you own it. |
| "Claim first, charge second" | generation.py | insert the job/summary/quiz row and `flush()`; an `IntegrityError` from a partial unique index means a concurrent identical request won → roll back, return the winner (200/202) **without** charging rate limit or budget; only then check queues, rate limit, budget; any failure rolls back the claim. |
| `TokenBucketLimiter.take(key)` | core/capacity.py | refill `min(cap, tokens + elapsed·rate)` (elapsed never negative), take 1 if ≥1; returns (allowed, left, wait). LRU bound 50k keys. |
| `Admission.enter(cls)` | core/capacity.py | FIFO gate; wait ≤`admission_wait_seconds` with `asyncio.shield`; slot handed directly to next waiter; on timeout/cancel returns slot correctly. |
| `InMemoryRateLimiter.hit` | core/ratelimit.py | sliding window deque; returns seconds to wait. |
| `client_ip` / `_resolve` | core/ratelimit.py | peer address unless peer ∈ trusted proxies → last XFF entry (IPv4-mapped normalised); malformed → peer. |
| `run_parse` | services/sandbox.py | subprocess with allowlisted env, process group kill, RSS watchdog, strict JSON validation. |
| `preflight` | worker/preflight.py | ZIP/OLE/PDF structural checks (section 8.4). |
| `ChunkingEngine.run` | ai/chunking/engine.py | deterministic chunking (section 6.7). |
| `RetrievalService.search` + `assess` | ai/retrieval | re-rank + calibrated relevance levels. |
| `AnswerService.answer` | ai/answering/service.py | refusal-first RAG with repair attempt. |
| `citations.parse` | ai/answering/citations.py | sentence split (abbreviation and inline-enumeration aware), tag extraction, list tag inheritance, `"x. [S1]"`→`"x [S1]."` normalisation. |
| `grounding.check` | ai/answering/grounding.py | per-sentence: cite required, numbers ⊆ sources, quotes verbatim, support ≥0.35. |
| `summaries.summarize` | services/summaries.py | map over ordered batches; headings from document structure; global numbering; page/slide ranges from citations. |
| `quizgen.generate` / `validate` / `_quoted` / `shuffle_options` | services/quizgen.py | over-generate ×1.25, deterministic validation, one top-up, balanced shuffle deck. |
| `score_topic` / `score_course` | services/mastery.py | `mastery_v1` formulas (section 8.9). |
| `normalize_topic` / `resolve_topic` | services/topics.py | exact-key merge, Arabic diacritics removal, savepoint race handling. |
| `build_plan` / `allocate` / `largest_remainder` | services/practice.py | `personalized_practice_v1` (section 8.10). |
| `UsageLedger.check/record`, `MeteredLLM.generate` | services/usage.py | budget = sum(prompt+completion) since UTC midnight; per-call ledger row committed immediately; commit before provider call when nothing pending (releases DB connection). |
| `estimate_tokens` (summaries / quizgen) | services | budget pre-checks: summary `Σtokens + batches·(600+900)`; quiz `(calls+1)·(min(Σtokens,5000)+900+3500)`. |
| `proxy` / `precheck` | frontend/lib/server/api-proxy.ts | section 9.3. |
| `apiRequest` | frontend/lib/api/client.ts | one-refresh-one-retry. |
| `queueReducer`, `pollDelay`, `retryDelay`, `useAnswerSaver` | frontend | upload queue, bounded polling, retry backoff, last-choice-wins answer saving. |

---

## 17. CONFIGURATION AND ENVIRONMENT VARIABLES

All backend settings are `INTELLISTUDY_<NAME>` (case-insensitive), read from the environment or a git-ignored `.env` in the **current working directory** (start uvicorn from the repo root). Values below are defaults (VERIFIED `core/config.py`).

| Variable | Default | Meaning / constraint |
|---|---|---|
| PROFILE | `demo` | `demo` / `prod` (docs off, key required) / `test` (no secret checks) |
| DATABASE_URL | `sqlite:///data/backend/intellistudy.sqlite3` | any SQLAlchemy URL |
| DATA_DIR | `data/backend` | index, work dirs, process lock |
| STORAGE_ROOT | `data/backend/storage` | uploaded originals |
| CORS_ORIGINS | `http://localhost:3000,http://localhost:5173,http://127.0.0.1:5173` | comma list, no wildcard |
| MAX_JSON_BODY_BYTES | 65536 | non-upload body limit |
| TRUSTED_PROXIES | `127.0.0.1,::1` | IPs/CIDRs whose XFF is believed; empty = none |
| DOCS_ENABLED | unset | force docs on/off (never on in prod) |
| JWT_SECRET | **required** (non-test) | ≥32 bytes random |
| JWT_ISSUER / JWT_AUDIENCE | `intellistudy-api` / `intellistudy-web` | |
| ACCESS_TOKEN_MINUTES | 15 (1–30) | |
| REFRESH_IDLE_DAYS / REFRESH_ABSOLUTE_DAYS | 7 (1–30) / 30 (1–90) | |
| JWT_LEEWAY_SECONDS | 30 (0–30) | |
| ARGON2_MEMORY_KIB / TIME_COST / PARALLELISM | 65536 (≥19456) / 3 (≥2) / 1 | |
| LOCKOUT_THRESHOLD / LOCKOUT_MINUTES | 5 / 15 | |
| PASSWORD_MIN_LENGTH / MAX_LENGTH | 10 / 128 | |
| MAX_UPLOAD_BYTES | 104857600 (100 MiB) | per file |
| MAX_PAGES | 300 | PDF pages / PPTX slides |
| MAX_FILES_PER_REQUEST | 10 | |
| STORAGE_QUOTA_BYTES | 1 GiB | per user |
| MAX_QUEUED_JOBS_PER_USER | 5 | processing queued+running |
| ZIP_MAX_UNCOMPRESSED_BYTES / ZIP_MAX_RATIO / ZIP_MAX_ENTRIES | 500 MiB / 100 / 10000 | |
| PARSE_TIMEOUT_SECONDS | 600 | wall clock per document |
| PARSE_RSS_LIMIT_BYTES | 2 GiB | watchdog |
| PARSE_ADDRESS_SPACE_BYTES | 8 GiB | RLIMIT_AS |
| PARSE_MAX_OUTPUT_BYTES | 256 MiB | child JSON |
| OCR_TIMEOUT_SECONDS | 30 | per image |
| CHUNK_TOKENIZER | `hf` | `hf` or `approx` (tests/offline) |
| WORKER_ENABLED | true | background runners (tests set false) |
| LLM_PROVIDER | `deepseek` | `none|deepseek|openai|local` |
| LLM_MODEL / LLM_BASE_URL | provider default | config only, never from requests |
| DEEPSEEK_API_KEY / OPENAI_API_KEY | – | secrets (SecretStr) |
| LLM_TIMEOUT_SECONDS / LLM_MAX_RETRIES | 60 / 2 | |
| LLM_DAILY_TOKEN_BUDGET | 200000 | per user per UTC day |
| CHAT_RETRIEVAL_K / CHAT_MAX_TOKENS | 6 / 700 | |
| SUMMARY_BATCH_TOKENS / SUMMARY_MAX_TOKENS | 2500 / 900 | |
| QUIZ_BATCH_QUESTIONS / QUIZ_CONTEXT_TOKENS / QUIZ_MAX_TOKENS | 10 / 5000 / 3500 | |
| API_THREADS | 64 (8–200) | anyio thread pool |
| DB_POOL_TIMEOUT_SECONDS | 10 | pool size = threads+4 |
| ADMISSION_GENERAL_SLOTS / CHAT_SLOTS / UPLOAD_SLOTS | 28 / 24 / 4 | sum ≤ API_THREADS |
| ADMISSION_MAX_WAITING / ADMISSION_WAIT_SECONDS | 256 / 2.0 | |
| API_RATE_LIMIT_ENABLED | true | token buckets |
| API_RATE_CAPACITY / API_RATE_PER_SECOND | 60 / 10 | per user |
| API_RATE_IP_CAPACITY / API_RATE_IP_PER_SECOND | 120 / 20 | per address without token |
| MAX_QUEUED_GENERATION_JOBS | 50 | global → 503 |
| MAX_ACTIVE_GENERATION_JOBS_PER_USER | 3 | → 429 |
| MAX_QUEUED_PROCESSING_JOBS | 100 | global → 503 |
| GENERATION_JOB_TIMEOUT_SECONDS | 900 | |
| GENERATION_QUEUE_MAX_WAIT_SECONDS / PROCESSING_QUEUE_MAX_WAIT_SECONDS | 1800 / 3600 | |
| LLM_RETRY_AFTER_CAP_SECONDS | 30 | |
| METRICS_ENABLED | false | `/internal/metrics` |
| ALLOW_MULTIPLE_PROCESSES | false | dangerous |
| PERSONALIZED_PRACTICE_ENABLED | **false** | must stay false until T-7 accepted |

Other env: `INTELLISTUDY_SKIP_SLOW=1` (skip slow tests), `MALLOC_ARENA_MAX=2` (documented to keep RSS ≈800 MiB in long runs), HF cache variables. Frontend: `INTELLISTUDY_API_ORIGIN` (server-side; default `http://127.0.0.1:8000`), `INTELLISTUDY_E2E=1` (build refuses without an explicit origin), `NEXT_TELEMETRY_DISABLED`.
Placeholder secrets rejected: `""`, `change-me`, `changeme`, `replace-me`, `replace-with-output-of-secrets.token_urlsafe-32`, `your-api-key-here`, `sk-your-key-here`.
The local `.env` defines PROFILE, JWT_SECRET, LLM_PROVIDER, DEEPSEEK_API_KEY, DATABASE_URL, DATA_DIR, STORAGE_ROOT, CORS_ORIGINS (values not reproduced).

---

## 18. DEVELOPMENT AND EXECUTION INSTRUCTIONS

### 18.1 Backend
```bash
# Linux/macOS, Python 3.12, Tesseract (sudo apt-get install tesseract-ocr)
python3.12 -m venv .venv && source .venv/bin/activate
pip install uv && uv pip install -r requirements.lock.txt \
   --index-url https://pypi.org/simple --extra-index-url https://download.pytorch.org/whl/cpu --index-strategy unsafe-best-match
cp .env.example .env    # set INTELLISTUDY_JWT_SECRET (python -c "import secrets; print(secrets.token_urlsafe(32))"), optional DeepSeek key
python -m backend.app.db.migrate                      # always after pulling new migrations
python -m backend.app.services.mastery_backfill --dry-run   # only for databases created before 0010
uvicorn --factory backend.app.main:create_app --no-proxy-headers --host 127.0.0.1 --port 8000   # ONE process, no --workers
# API docs: http://127.0.0.1:8000/docs (demo profile)
```
### 18.2 Frontend
```bash
cd frontend && npm ci
INTELLISTUDY_API_ORIGIN=http://127.0.0.1:8000 npm run dev      # http://localhost:3000
npm run lint && npm run typecheck && npm test                    # Vitest (incl. static security scan)
npm run api:schema                                               # regenerate OpenAPI types after backend API changes (commit both files)
npx playwright install chromium && npx playwright test           # E2E: scripts/e2e-backend.sh starts a throwaway backend (temp DB, stub LLM via `local` provider), scripts/e2e-frontend.sh builds+starts Next with an explicit origin
npm run tokens                                                   # regenerate tokens.css from tokens.ts
```
### 18.3 Checks (same as CI)
```bash
python -m ruff check ai backend tests evaluation
python -m mypy ai backend
INTELLISTUDY_SKIP_SLOW=1 python -m unittest discover -s backend/tests -t .   # ≈2.5 min
INTELLISTUDY_SKIP_SLOW=1 python -m unittest discover -s tests -t .           # ≈35 s
```
Test-function counts in the tree today (VERIFIED by grep): backend ≈591 `def test_`, AI ≈727, Vitest ≈307 `it/test`, Playwright ≈56. Last documented full run (2026-11-28): 417 backend, 800 AI (12 skipped, 1 expected failure), 268 Vitest, 46 Playwright – all passing; the perf sprint added more since (current pass state on this machine UNVERIFIED in this session).
### 18.4 Security/perf tooling
`security/stack.sh` builds an isolated local stack (backend + stub provider + built frontend), `security/seed.py` seeds test accounts, `security/authz_sweep.py` runs a black-box authorization sweep, `security/loadtest/*` (Locust flows, admission concurrency, probes, query counts, volume, soak, report). Evidence goes to `../perf-artifacts`, `../sprint*-artifacts` (outside the repo, never committed).
### 18.5 Engineering conventions (CONTRIBUTING.md + project memory)
- One topic per branch from the integration branch (`post-eval-quality`); never commit directly to `main`.
- New milestone ⇒ write a release-gate document first (each row a test with expected result), team approves, then implement. Gate tests named `test_g<n>_<area>_<nn>_...`; a traceability test fails on missing/extra gate tests; no skips.
- Cite contract rule ids in comments/tests; MUST rules never waived without a recorded contract change; record implementation findings as `F-M<n>-<nn>` in the contract's Appendix D.
- Adding an endpoint: ownership via `get_owned`; rate limit in `LIMITS` if it writes or calls a model; `RequestModel`; no secret/internal fields in responses; add to `ROUTES` in `backend/tests/test_g5_security.py`; tests for other-user 404, random/malformed ids, 422, happy path; update `backend/README.md` endpoint table; regenerate frontend OpenAPI types.
- Commit messages: imperative subject, body with why + evidence. **The owner wants commits without AI attribution trailers** (project memory) and stages explicit paths only; never stage the user's `data/uploads/` changes; never force-push or touch the remote tag `v1.0-backend-mvp` without explicit approval.
- Dependencies only through `requirements.lock.txt`; pip-audit must stay clean (exceptions in contract Appendix C).
- Frontend: copy in `strings.ts` (`FIGMA` vs `PROVISIONAL`), errors in `messages.ts`, types only from generated schema, no web storage, no `dangerouslySetInnerHTML`.

---

## 19. CURRENT PROJECT IMPLEMENTATION STATUS (as of 2026-12-01)

| Area | Status |
|---|---|
| AI pipeline (ingestion, chunking, embeddings, retrieval, answering) | Complete; evaluated (Oct–Nov 2026). |
| Backend M0–M5 (foundations, identity/courses, uploads/processing, grounded chat, summaries/quizzes, attempts) | Complete and **approved** 2026-11-25 (298 gate items). Tag `v1.0-backend-mvp`. |
| Combined summaries (migration 0008) and schema check at startup | Complete. |
| Frontend F0-A/F0-B (auth, dashboard, courses, uploads), F1 (summaries, chat) | Complete, CI green. |
| Frontend F2 (quizzes, attempts, review) | Implemented; gate `docs/F2_GATE.md` still records CI item GF2-29 open / no sign-off (DOCUMENTED). |
| Multi-file upload, workspace batch actions, "Back to parent" breadcrumb links | Complete. |
| Sprint 1 security & resilience | Complete 2026-11-29 (localhost scope). |
| Sprint 2 mastery data model | Complete 2026-11-29 (not calibrated on real learner data). |
| Sprint 3 adaptive UX | Mastery dashboard, weak-topic review, topic coherence, practice plan: complete. **Personalized quiz generation built but disabled** (T-7 Proposed). Dashboard's "weakest topics" row still hidden. |
| Pre-Sprint-4 performance sprint | Complete 2026-12-01; 6 commits plus 3 follow-ups `6694e6d` (GF1-11 composer-focus flake fix), `73f734e` (Retry-After on `queue_full`), `248e564` (PERFORMANCE_ACCEPTANCE.md). VERIFIED today: local `post-eval-quality` is in sync with `origin/post-eval-quality` at `248e564` (CI result for the last three UNVERIFIED here). |
| Sprint 4 audio MVP | **Not started.** |
| Production hardening (PFW-01..08: shared rate-limit store, trusted edge proxy, TLS/HSTS, PostgreSQL, multiple workers, lockout policy, campus NAT policy, migration rehearsal) | **Not started** (deferred, documented in docs/PRODUCTION_FUTURE_WORK.md). |
| Privacy notice & consent for external LLM (P1), account deletion | **Not started**; required before non-team users. |
| Conversation message pagination | **Not started** (pre-production blocker; one conversation returns all messages, ~823 KiB at 2,000 messages). |
| Caching | Deliberately none (all reads ≤ ~15 ms at tested volumes). |
| Docker/containers, deployment scripts | None (`docker-compose.yml` empty). |
| Uncommitted working-tree changes | Only `data/uploads/`: 2 PDFs deleted, `Lecture1.pdf` and `Lecture2.pptx` untracked (the user's own; never stage). |

---

## 20. KNOWN BUGS AND TECHNICAL DEBT

| Id / item | Description | Status |
|---|---|---|
| F-M4-07 | Ingestion cleaner joins "-"+newline hyphenation but not soft hyphen U+00AD+newline, so some PDFs store split words ("adher", "ence"); hurts grounding/term matching. Quiz evidence check tolerates it (F-M4-06) but stored chunks are wrong. Fix requires re-indexing and re-running retrieval evaluation. | Open (group C) |
| F-M4-02 | Quiz validation is lexical, not semantic (by design: no LLM judge). A wrong-but-quoted T/F statement could pass. | Accepted residual |
| F-M3-03 | An obedient model can repeat injected text from the user's own document with a valid citation. Bounded to the uploader's own course. | Accepted residual |
| S1-10 | Lockout lets anyone who knows an email lock that student out (and revokes their access tokens). | Open decision (PFW-06) |
| S1-15 | Registration 3/h per IP blocks a class behind one campus NAT. | Open decision (PFW-07) |
| S1-01b / PFW-02 | Spoofed `X-Forwarded-For` escapes per-IP limits while Next.js is directly reachable. | Needs edge proxy |
| Rate-limit store bound | `InMemoryRateLimiter` 100k-key bound is soft (only evicts windows idle >1 h). | Open finding (perf sprint) |
| uvicorn concurrency | No `--limit-concurrency` at the server level (admission middleware is the bound). | Open finding |
| Single process | In-memory limits, embedded Chroma and per-process runners ⇒ no horizontal scaling; with 2 processes Chroma returned 404 for documents indexed by the other process. | Architectural limitation |
| SQLite | single writer; fine for demo. PostgreSQL path untested. | PFW-04 |
| Conversation detail | returns all messages; no pagination. | Pre-production blocker |
| `DocumentStatus.VALIDATING/CHUNKING` | defined (and handled by frontend) but never set by the runner. | Cosmetic debt |
| `Role.ADMIN` | defined, unused. | Debt |
| English-only | BGE-small-en and `content_terms` (ASCII regex, English stopwords) ⇒ non-English (e.g. Arabic) documents/questions retrieve and ground poorly; topic normalisation handles Arabic marks but scoring helpers don't. | Limitation (UNVERIFIED magnitude) |
| DOCX/PPTX TODOs | not extracted: DOCX header/footer images, textbox images, grouped drawings, footnotes/endnotes/comments; PPTX SmartArt/OLE objects, picture fills/backgrounds. | Open TODOs in code |
| Figure descriptions | vision-model plug-in exists but disabled (`NullFigureDescriber`). | Future |
| mastery_v1 / practice_v1 | heuristic weights/thresholds, not calibrated on learner data; no learning-outcome claim. | By design |
| Evaluation judge | NLI-based faithfulness metrics (`nli-deberta-v3-small`) recorded as needing validation before trusted. | Open |
| `backend/data/backend/intellistudy.sqlite3` | stray DB created when something ran with CWD=`backend/`. | Harmless clutter |
| `docs/project_context.md` | env lines are stale (still describe old Windows/OneDrive setup and "uncommitted after 1660115"). | Doc debt |
| Endurance | only a 30-minute soak run; 4–8 h run scripted but not run. | Open |

---

## 21. IMPORTANT ARCHITECTURAL DECISIONS

| Decision | Rationale |
|---|---|
| Security contract before code; gate-per-milestone with one test per row | Make security properties testable and non-regressible. |
| Uniform 404 for missing/foreign/malformed ids; plain-string path ids | No IDOR enumeration signal (OWN-04). |
| Access token in memory + rotating HttpOnly refresh cookie with family revocation; same-origin proxy | XSS can't steal long-lived credentials; refresh cookie scoped to `/api/v1/auth`; same origin avoids CORS for cookies. |
| Streaming Next.js route handler instead of rewrite (Sprint 1) | The rewrite buffered bodies, hid client IP, broke early 401/413, cut requests at 30 s. |
| Sandboxed parser subprocess with JSON output | Untrusted documents can't reach secrets or execute code in the API (pickle avoided, F-M2-05). |
| READY-only scoped retrieval with re-check after search (F-M2-10) | Vectors are written before `ready`; never trust the vector store alone. |
| One Chroma collection for all users + mandatory user/course filter | Simpler ops; isolation enforced in adapter and re-checked in backend. |
| Parent/child chunking; summaries and quizzes from parents, chat from children | Precise retrieval + enough context; whole-document coverage for summaries (no gaps). |
| Calibrated relevance policy + refusal before model call | Unrelated questions cost nothing and cannot hallucinate. |
| Post-hoc grounding (lexical) and citation ownership validation | Model output is never trusted; backend proves every citation. |
| No LLM judge; deterministic quiz validation and grading (T-6) | Reproducible, explainable, cheap; answer keys separate table. |
| Usage ledger linked only to user (F-M3-05) | Deleting content can't refund budget. |
| Partial unique indexes for dedupe ("claim first, charge second", S1-05) | DB guarantees one in-flight job; only the winner is charged. |
| Portable models (UUID strings, UTC type, generic JSON) | SQLite now, PostgreSQL later without code change. |
| Never migrate at startup; detect outdated schema | Explicit, auditable migrations. |
| Never batch-rebuild FK-parent tables in SQLite migrations | Rebuild's DROP cascades and deletes child data (learned in 0009/0010). |
| Mastery computed on read, versioned model, formative only | Explainability, no stale scores, no grade impact. |
| Personalized practice behind a flag until team decision T-7 | Governance: team approves decisions, not the owner alone. |
| Admission control before threads; threads ≤ DB connections; one process | Fixed measured congestion collapse (pool deadlock) at ~100 clients. |
| No caching | Reads already ≤ ~15 ms; correctness and `no-store` simplicity. |
| CPU torch | NLI/eval comparability with CPU-measured Qwen numbers; GPU not required. |
| DeepSeek `deepseek-chat` non-thinking | Configuration validated on the 111-case benchmark. |

---

## 22. CRITICAL DEPENDENCIES AND BREAKING-CHANGE RISKS

1. **Ownership/404 contract**: any new query without `owner_id` or any route returning 403/422 for foreign/malformed ids breaks gate tests and leaks existence.
2. **`retrieval.py` / document statuses**: must keep G3-RDY-01..07 (READY allowlist by equality, scope passed as `document_uids`, post-search re-check, no store query on empty scope). Adding a new status requires reviewing `RETRIEVABLE_STATUSES`, frontend `IN_PROGRESS_STATUSES`, and `documentView`.
3. **Answer-key secrecy**: never import `QuizAnswerKey` in API modules; `QuestionOut` must not gain answer fields; results only from submitted snapshots.
4. **Changing embedding model or chunker major version** changes the Chroma collection name → existing vectors become invisible (need re-indexing) and the calibrated relevance policy no longer applies (service warns and falls back to unassessed/`proceed`). Re-run `evaluation/retrieval_eval.py --calibrate`.
5. **Chunk ids depend only on text** – changing `normalize_for_hash` or the id scheme invalidates reuse and parent keys (`{document_uid}:{chunk_id}`), breaking stored quiz `source_chunk_ids` → citations.
6. **Prompt changes** must bump `PROMPT_VERSION` and are coupled to validators (e.g. summary `### [S#]` block format, quiz JSON `{"questions":[…]}` exact shape, `INSUFFICIENT_CONTEXT` sentinel).
7. **`content_terms`** is shared by grounding, quiz validation, coverage and near-duplicate detection – a change shifts every threshold.
8. **Migrations**: SQLite table rebuilds cascade deletes; `dedupe_key` hashing must equal `course_summary_key` (asserted by a test); keep `postgresql_where` on partial indexes.
9. **OpenAPI ↔ frontend types**: backend schema changes require `npm run api:schema` and committing `openapi.json` + `schema.d.ts` (CI drift check).
10. **Capacity invariant**: admission slots ≤ `api_threads` ≤ DB pool; changing one without the others reintroduces the pool deadlock.
11. **Single process**: adding `--workers` or a second instance multiplies limits and breaks Chroma; blocked by the process lock.
12. **Refresh rotation + multi-tab**: removing the Web Lock or single-flight logs users out across tabs (family revocation).
13. **CSP**: adding inline scripts or third-party resources requires updating `lib/server/csp.ts`; pages must stay dynamically rendered for nonces.
14. **Error code vocabulary** (`about:blank#<code>`) is consumed by frontend `messages.ts`/`queue.ts`; renaming codes silently degrades UX.
15. **Token budget** shared by chat/summary/quiz; estimates gate admission – raising `quiz_max_tokens` etc. raises estimates and may cause earlier 429s.
16. **chromadb pinned 1.5.9** with 4 ignored server-mode advisories; running Chroma in server mode is blocked until fixed.
17. **Personalized flag**: enabling `personalized_practice_enabled` is a governance violation without recorded T-7 acceptance, P1 privacy work and a real-provider check.

---

## 23. GLOSSARY OF PROJECT-SPECIFIC TERMINOLOGY

| Term | Meaning |
|---|---|
| Security contract | `docs/backend_security_contract.md` – normative rules with ids: **OWN** (ownership), **ISO** (isolation), **RET** (retrieval), **VEC** (vector store), **FILE** (file storage), **JWT**, **RT** (refresh tokens), **SEC** (secrets), **UPL** (uploads), **HTTP**, **PRV** (provider), **COW** (citation ownership), **CAC/BUD/DEL/QAV/KEY/INJ** (generation gate rules), **9a** (rate limits). |
| Release gate / gate item | Per-milestone checklist (M3_RELEASE_GATE.md etc.); each item = one test (`test_g<n>_...`). G-items for backend milestones M1–M5 (+G6 combined summaries), GF-items for frontend milestones F0A/F0B/F1/F2. |
| M0–M5 | Backend milestones: M0 foundations, M1 identity/courses, M2 uploads/processing, M3 grounded chat, M4 summaries/quizzes (M4.1 quality patch), M5 attempts/grading. M6 = future hardening. |
| F0-A/F0-B/F1/F2 (F3–F5 planned) | Frontend milestones: auth; dashboard/courses/uploads; summaries/chat; quizzes/attempts/review; F3 mobile, F4 settings, F5 mastery UI (partially realised in Sprint 3). |
| Sprint 1/2/3/4, perf sprint | Feature roadmap after M5: security & resilience; mastery model; adaptive UX; (perf/capacity hardening); audio MVP. |
| T-1..T-7 | Team decisions. T-1 summary deleted with its document; T-2 quiz deleted if its only source is deleted; T-3 quiz invalidated if one of several sources deleted; T-4 stored summary returned without regeneration; T-6 scope (MCQ/TF only, no LLM grading, no adaptive exams); T-7 (Proposed) personalized formative practice. |
| D-x / D5-x | Gate decisions (e.g. D5-2 one in-progress attempt, D5-3 attempts bound to quiz generation, D5-11 submitted immutable). |
| F-M<n>-<nn> | Implementation findings recorded in contract Appendix D. |
| S1-xx | Sprint 1 findings (S1-01 client IP behind proxy, S1-05 dedupe race, S1-09 CSP, S1-10 lockout abuse, S1-15 campus NAT). |
| PFW-01..08 | Production future-work items. R1 / P1 / M6 = release-readiness milestones (deployment; privacy; hardening). |
| Ready document | `documents.status == "ready"`; the only searchable/usable state. |
| Scope | The set of ready document ids a request may use (course-wide or a client subset). |
| Child chunk / parent chunk | Embedded retrieval unit (~400 tokens) / section-level context (≤1600 tokens) stored in the parent store. |
| Section (backend) | `sources.Section` = one parent chunk used for summaries/quizzes. |
| `S#` tag / `[n]` citation | Source tag in prompts / reader-facing citation number. |
| Grounding | Lexical per-sentence support check against cited sources. |
| Refusal reasons | `no_results, not_relevant, model_declined, uncited_answer, unsupported_claims, llm_unavailable, scope_violation`. |
| Chat states | `answered, low_confidence, partial, refused`. |
| Relevance assessment | `strong/weak/none` from calibrated reranker/vector thresholds + lexical coverage. |
| Evidence quote | Verbatim sentence from the source proving a quiz answer. |
| Generation (quiz) | Integer incremented on each regeneration; attempts are bound to one. |
| Mastery event | Immutable per-answer evidence row. `mastery_v1` = scoring model; `evidence_v1` = event format. |
| Measured topic | Topic with ≥3 distinct answered questions (has a score). Coverage = measured/known topics. |
| Practice plan | `personalized_practice_v1` allocation of questions to topics. |
| Ledger | `llm_usage` table – daily token budget source of truth. |
| Admission / slots | Capacity middleware's bounded concurrency per request class. |
| Claim | Conditional UPDATE/INSERT that wins ownership of a row/job atomically. |
| Hand-off | Frontend in-memory passing of selected file ids between pages. |
| FIGMA / PROVISIONAL | Frontend copy constants: from the approved design / not yet designed. |
| Stub LLM | `frontend/tests/e2e/fixtures/stub_llm.py`, deterministic OpenAI-compatible server for E2E/load tests. |

---

## 24. MISSING OR UNVERIFIED INFORMATION

- **Production deployment**: no hosting, domain, TLS edge, container images or IaC exist – UNKNOWN target platform (not decided).
- **Whether the current tree passes all tests** was not re-run in this analysis (last documented green CI 2026-12-01; CI state of the newest commits UNKNOWN).
- **PostgreSQL compatibility**: designed for, never executed.
- **Exact behaviour of every ingestion heuristic** (PDF layout repair thresholds, figure-selection logistic weights, table detection parameters, OCR preprocessing): only summarised here from module docstrings; constants not transcribed.
- **Frontend visual details** (exact token values, Figma-derived spacing) are in `docs/DESIGN_SPEC_NEW.md` (Figma extraction, partially incomplete because of a Figma plan quota) and `design-system/tokens/tokens.ts` – not reproduced.
- **Dark mode**: dark tokens are generated under `:root[data-theme="dark"]` in `tokens.css`, but VERIFIED that no code sets `data-theme`, so the app always renders light.
- **Evaluation corpus contents** (`data/uploads/`) and results files (`evaluation/results/`) not inspected in detail.
- **Mobile layouts** below 1024 px are "provisional" (no approved design).
- **Real-provider behaviour of personalized topic-strict generation** – never tested with a real model (only mocked).
- **Team acceptance of T-7, privacy notice wording, data-retention policy** – not decided.
- **Load numbers** are single-machine localhost measurements with a stub provider; not service levels.

---

## 25. COMPLETE AI KNOWLEDGE TRANSFER INSTRUCTIONS

If you are an AI continuing this project from this document alone:

1. **Respect the invariants first.** Before writing any code, re-read sections 8.1, 13, 21 and 22. Every new feature must: filter by `owner_id` / use `get_owned`; return the uniform 404; use `RequestModel`; add a rate limit if it writes or calls the model; go through `ScopedRetrieval`/`load_sections` for any document content; treat model output as untrusted data; never expose answer keys; record token usage through `MeteredLLM`.
2. **Follow the process.** New milestone → gate document with one test per row → implement → run ruff, mypy, both unittest suites, frontend lint/typecheck/vitest/build, Playwright → update `backend/README.md`, regenerate OpenAPI types → commit with an imperative subject and evidence (no AI attribution trailers; stage explicit paths; never touch `data/uploads/` changes, the remote tag, or force-push without approval).
3. **Schema changes:** add an Alembic revision after `0011_practice_plans`; additive; native `ADD/DROP COLUMN` only on FK-parent tables in SQLite; mirror partial indexes for PostgreSQL; provide a downgrade; add migration tests (`test_s*_migration*` style); never auto-migrate.
4. **AI changes:** bump the relevant version constant (prompt, chunker, policy, model); keep validators in sync with prompt formats; re-run `evaluation/` harnesses when retrieval/grounding changes; never weaken grounding or refusal to "improve" answers without measured evidence.
5. **Frontend changes:** use `apiRequest`/`uploadFile` only; generated types only; copy in `strings.ts`; render text as React children; respect polling rules (only while in progress, bounded backoff); keep the token in memory; keep accessibility (axe) green.
6. **Do not:** enable `personalized_practice_enabled`; run multiple uvicorn workers; add caching to API responses; trust `X-Forwarded-For` beyond `TRUSTED_PROXIES`; add an LLM judge to grading; store secrets anywhere but env/.env; use web storage in the browser.
7. **Next planned work (in roadmap order):** Sprint 4 audio MVP (MP3/WAV/M4A upload through the content-checked path, async transcription job like document processing – model/runtime undecided, transcript chunking into the same index, timestamp citations and an audio player; P1 consent required before sending audio to an external provider); conversation pagination; production items PFW-01..08; privacy notice/consent; account deletion; dashboard "weakest topics" row once data supports it; F-M4-07 soft-hyphen fix with re-indexing.
8. **When uncertain**, prefer the more restrictive behaviour (refuse, 404, fail closed) – that is the project's consistent philosophy – and record the decision as a finding or a proposed team decision rather than silently changing a contract rule.

