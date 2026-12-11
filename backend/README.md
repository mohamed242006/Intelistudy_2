# IntelliStudy backend

FastAPI service for the **simplified edition** of IntelliStudy: grounded chat over your own materials ("Ask your
materials") and cited summaries, plus the accounts, courses, upload, processing and indexing they need. Quizzes,
attempts, grading, topics, mastery and personalized practice were removed (migration `0012_remove_quiz_mastery`).
**Security reference:**
[`docs/backend_security_contract.md`](../docs/backend_security_contract.md). Rule ids from that document (OWN-03,
RET-06, ...) are cited in code and tests.

## Status

| Milestone | Scope | State |
|---|---|---|
| M0 | Foundations + security baseline: settings, logging with redaction, RFC 7807 errors, security headers, CORS allowlist, body limits, rate-limit scaffold, SQLAlchemy + Alembic, LLM provider interface (DeepSeek / OpenAI / local), AI service container, `/api/v1/health`, CI | done |
| M1 | Identity, courses, ownership: register/login/refresh/logout/logout-all/me/change-password, Argon2id, HS256 access tokens, rotating refresh tokens with reuse detection, lockout, rate limits, course CRUD through `get_owned`; release gate `docs/SECURITY_MERGE_GATE.md` (79 items, all passing) | done (CI green) |
| M2 | Documents and processing: streaming upload, file validation, ZIP-bomb and encryption checks, ownership-safe storage, sandboxed parser process, job runner; gate M2 section (39 items) | done (CI green) |
| M3 | Grounded chat: conversations, messages, READY-only scoped retrieval, citation validation, answer sanitising, chat states, provider failure handling, token budget; release gate `docs/M3_RELEASE_GATE.md` (52 items, all passing; F-M2-10 closed) | done (CI green) |
| M4 | Summaries: stored per-document summaries (map batches, grounded citations), background generation, deletion rules; combined summaries of several documents (migration 0008); release gate `docs/M4_RELEASE_GATE.md` (38 summary items in the simplified edition) | done |
| M5 | Whole-API security verification (`docs/SECURITY_VERIFICATION.md`) and the end-to-end slice (register → upload → cited chat → summaries → logout); release gate `docs/M5_RELEASE_GATE.md` (13 items in the simplified edition) | done |
| Simplified edition | Quiz generation and taking, topics, mastery and personalized practice removed; migration `0012_remove_quiz_mastery` drops their tables and deletes queued quiz jobs, keeping every other row | done |

## Run locally (demo profile)

From the repository root, with the project `.venv` (Python 3.12, see `requirements.lock.txt`):

```bash
cp .env.example .env                       # .env is git-ignored; never commit it
python -c "import secrets; print(secrets.token_urlsafe(32))"   # paste as INTELLISTUDY_JWT_SECRET in .env
# put the DeepSeek key in INTELLISTUDY_DEEPSEEK_API_KEY (optional in demo: without it, LLM features answer
# "llm_unavailable")

python -m backend.app.db.migrate           # create / upgrade the SQLite database
MALLOC_ARENA_MAX=2 uvicorn --factory backend.app.main:create_app --no-proxy-headers --host 127.0.0.1 --port 8000
```

**One process, and `MALLOC_ARENA_MAX=2`** ([`docs/PERFORMANCE_AND_CAPACITY.md`](../docs/PERFORMANCE_AND_CAPACITY.md)):
- Run one uvicorn process: no `--workers`. Rate limits, admission slots, the job runners and the embedded vector
  store are per process. A second process on the same data directory is refused (override:
  `INTELLISTUDY_ALLOW_MULTIPLE_PROCESSES=true`, for measurements only).
- With 64 API threads, glibc's default malloc arenas kept RSS climbing (761 → 1,017 MiB in a 30-minute soak).
  With `MALLOC_ARENA_MAX=2` it levelled off at about 790 MiB, with the same latency.

Then open `http://127.0.0.1:8000/api/v1/health` or the interactive docs at `/docs` (disabled in `prod`).

**After every pull, run the migrations again.** The service never migrates on startup. If the database is behind the
code (for example, still at `0007` while the code expects `0008_course_summaries`), the service logs an error naming
`python -m backend.app.db.migrate` and does not start its background workers. `/health` then reports
`"database": "outdated"`, and affected requests answer `503 database_outdated` instead of a bare 500. Check with
`alembic -c backend/alembic.ini current` and `heads`; fix with `python -m backend.app.db.migrate` (or
`alembic -c backend/alembic.ini upgrade head`). Back up `data/backend/intellistudy.sqlite3` first.

## Endpoints

| Method and path | Auth | Notes |
|---|---|---|
| `POST /api/v1/auth/register` | - | 201 with the profile; 3 per hour per IP |
| `POST /api/v1/auth/login` | - | access token in the body; refresh token only in the `__Secure-is_refresh` cookie (`HttpOnly; Secure; SameSite=Strict; Path=/api/v1/auth`); 5 per minute per IP and per account; 15-minute lock after 5 failures |
| `POST /api/v1/auth/refresh` | refresh cookie + `X-Requested-With: IntelliStudy` | rotates the refresh token; reuse of an old one revokes the whole session family |
| `POST /api/v1/auth/logout` | refresh cookie + `X-Requested-With: IntelliStudy` | revokes this session family |
| `POST /api/v1/auth/logout-all` | Bearer | revokes every session and every existing access token |
| `POST /api/v1/auth/change-password` | Bearer | revokes everything, returns a fresh session |
| `GET /api/v1/auth/me` | Bearer | own profile |
| `POST/GET /api/v1/courses`, `GET/PATCH/DELETE /api/v1/courses/{id}` | Bearer | owner-scoped; another user's or a malformed id is the same 404; deleting a course removes its documents, vectors and files |
| `POST /api/v1/courses/{id}/documents` | Bearer | multipart field `files` (1-10 PDF/DOCX/PPTX, 100 MB each); 202 with `queued` documents; rejected files listed with reason codes |
| `GET /api/v1/courses/{id}/documents`, `GET /api/v1/documents/{id}` | Bearer | status (`queued`, `extracting`, `embedding`, `indexing`, `ready`, `failed`), progress, page/chunk counts, `error_code` + `error_message` |
| `GET /api/v1/documents/{id}/file` | Bearer | the original, as an attachment |
| `POST /api/v1/documents/{id}/retry`, `DELETE /api/v1/documents/{id}` | Bearer | retry failed documents; delete removes vectors, parents and the file |
| `POST/GET /api/v1/courses/{id}/conversations` | Bearer | create (optional `title`) / list the course's conversations |
| `GET/DELETE /api/v1/conversations/{id}` | Bearer | detail with the message history / delete |
| `POST /api/v1/conversations/{id}/messages` | Bearer | `question` (1-2000 characters), optional `document_ids`; answers only from the course's `ready` documents; `state` is `answered`, `partial`, `low_confidence` or `refused` (with `refusal_reason` and `notice`); numbered citations with document, page/slide and passage. Render `text` as plain text, never as HTML |
| `GET /api/v1/documents/{id}/summary` | Bearer | the stored summary (`status` `ready` / `generating` / `failed`, `pending`, sections with `[n]` citations and page/slide ranges); 404 when none was requested |
| `POST /api/v1/documents/{id}/summary` | Bearer | `{regenerate?}`; 200 with the stored summary, or 202 when a generation is queued; 409 if the document is not ready; 503 without a model provider |
| `POST /api/v1/courses/{id}/summaries` | Bearer | combined summary of 1-20 of the course's `ready` documents (`document_ids`, optional `title`); 202 (an identical request in flight is reused); 404 if any id is not the caller's document in this course; 409 if one is not ready |
| `GET /api/v1/courses/{id}/summaries` | Bearer | the course's combined summaries (`limit` ≤ 100, `offset`) |
| `GET/DELETE /api/v1/summaries/{id}` | Bearer | one combined summary (sections attributed per document, numbered citations) / delete it |

Access tokens are accepted only in `Authorization: Bearer ...` (never query strings or cookies). The browser keeps
the access token in memory and calls `refresh` when it expires (15 minutes). Over plain `http://localhost` browsers
still store `Secure` cookies; other HTTP clients may not.

## Configuration

All settings are environment variables with the prefix `INTELLISTUDY_` (see `.env.example` and
`backend/app/core/config.py`). Secrets are read only from the environment, held as `SecretStr` and masked in logs.

| Variable | Default | Notes |
|---|---|---|
| `INTELLISTUDY_PROFILE` | `demo` | `prod` refuses to start without strong secrets and disables `/docs` |
| `INTELLISTUDY_JWT_SECRET` | (required) | at least 32 random bytes; placeholders are rejected |
| `INTELLISTUDY_LLM_PROVIDER` | `deepseek` | `deepseek`, `openai`, `local`, `none` |
| `INTELLISTUDY_LLM_MODEL` | provider default | `deepseek-chat` for DeepSeek (validated configuration) |
| `INTELLISTUDY_DEEPSEEK_API_KEY` / `INTELLISTUDY_OPENAI_API_KEY` | - | required in `prod` for the selected hosted provider |
| `INTELLISTUDY_DATABASE_URL` | `sqlite:///data/backend/intellistudy.sqlite3` | a PostgreSQL URL works without code changes |
| `INTELLISTUDY_CORS_ORIGINS` | `http://localhost:3000,http://localhost:5173,http://127.0.0.1:5173` | comma-separated; wildcards rejected |
| `INTELLISTUDY_MAX_UPLOAD_BYTES` | 100 MB | per file (used from M2) |
| `INTELLISTUDY_LLM_DAILY_TOKEN_BUDGET` | 200000 | prompt + completion tokens per user per UTC day; 429 before any provider call when spent |
| `INTELLISTUDY_CHAT_RETRIEVAL_K` / `INTELLISTUDY_CHAT_MAX_TOKENS` | 6 / 700 | sources per answer / answer length cap |
| `INTELLISTUDY_SUMMARY_BATCH_TOKENS` / `INTELLISTUDY_SUMMARY_MAX_TOKENS` | 2500 / 900 | source tokens per summary call / output cap per call |

## Tests and checks

```bash
python -m unittest discover -s backend/tests -t .   # backend
python -m unittest discover -s tests -t .           # ai/ (INTELLISTUDY_SKIP_SLOW=1 to skip slow tests)
python -m ruff check ai backend tests evaluation
python -m mypy ai backend
```

CI (`.github/workflows/backend.yml`) also runs gitleaks on the full history and `pip-audit` on the lock file. Ignored
audit findings are recorded with reasons in the contract, Appendix C. Local hooks: `pre-commit install`.

## Layout

```
backend/
  app/
    main.py              create_app() factory (no module-level app: importing reads no environment)
    core/                config, clock, passwords (Argon2id + policy), tokens (JWT), logging (redaction, security
                         events), errors (RFC 7807), middleware, ratelimit
    db/                  base (portable types), session (SQLite pragmas), models, migrate
    providers/           LLMProvider interface; DeepSeek / OpenAI / Local (FutureLocalProvider) providers; factory
    services/            auth, ownership (get_owned), courses, documents, uploads (streaming receiver), storage,
                         sandbox (runs and validates the parser child), jobs (runner), ai_container (the only module
                         touching stores)
    worker/              code that runs inside the sandboxed parser process: preflight checks, parse_child entry point
    api/v1/              routers: health, auth, courses, documents, chat, generation (summaries); every request
                         model forbids unknown fields
  migrations/            Alembic environment and revisions
  tests/                 unittest suites: M0 tests, static architecture rules, and the gate tests test_g1..g6_*.py
                         (one test per gate item; test_g1_m0.py checks the mapping stays one-to-one)
```
