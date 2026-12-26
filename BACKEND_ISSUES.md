# Backend Issues Audit

Checklist of all identified issues in `backend/`, ordered by criticality level.

---

## Critical / Security

- [x] **1. Unrestricted LaTeX compilation (Arbitrary File Read / RCE risk)** — `backend/app/services/latex_compiler.py:61-84`
  - Both user-edited LaTeX (`POST /api/resume/compile`) and prompt-injection-influenced LLM output (`POST /api/resume/generate`) are compiled directly with `pdflatex`/`tectonic` without sandboxing.
  - `pdflatex` is missing `-no-shell-escape`. Even with shell escape disabled, primitives like `\input{/path/to/.env}` can read local files and leak secrets (`JWT_SECRET_KEY`, `API_KEY`, `DATABASE_URL`) into the PDF or error log.
  - `subprocess.run` inherits the full parent environment (`os.environ`).

- [x] **2. Prompt injection via Job Description (chains with #1)** — `backend/app/services/resume_agent.py:82-89`
  - `jd_text` is interpolated straight into `user_prompt` without delimiters or untrusted-data framing. A malicious JD can instruct the model to ignore zero-hallucination rules or inject dangerous LaTeX commands (`\input{...}`).

- [x] **3. Insecure default `JWT_SECRET_KEY`** — `backend/app/config.py:8`
  - Defaults to `"dev-secret-key-change-in-production"`. If forgotten in production, anyone can forge valid JWTs for any `user_id`.

- [x] **4. Unbounded file uploads & request payloads (DoS / OOM / API cost)** — `backend/app/routers/jd.py:15`, `backend/app/services/jd_parser.py`, `backend/app/schemas.py:90-97`
  - `await file.read()` reads entire uploads into memory with no size limit and no PDF page-count / DOCX zip-bomb checks.
  - `GenerateResumeRequest.jd_text` and `CompileResumeRequest.latex_code` have `min_length=10` but no `max_length`, and `MasterProfile` has no string-length or list-count caps.

- [x] **5. No rate limiting on auth, LLM, or compile endpoints** — `backend/app/routers/auth.py`, `backend/app/routers/resume.py`
  - No throttling on `/api/auth/login` or `/api/auth/register` (brute-force), `/api/resume/generate` (LLM cost exhaustion), or `/api/resume/compile` (CPU/subprocess exhaustion).

---

## High / Functional Bugs

- [x] **6. Tightening pass can discard an already-valid PDF** — `backend/app/routers/resume.py:103-106`
  - If the first compile succeeded (`page_count > 1`) and `tighten_latex_to_one_page` returns broken LaTeX, the `except LatexCompileError` handler throws away the valid PDF, saves the broken LaTeX, and returns `compile_error` with `pdf_base64=None`.
  - It also does not fall back to the previous valid compile or retry with `fix_latex_compile_error`.

- [x] **7. Wrong system prompt & hardcoded engine name in helper LLM calls** — `backend/app/services/resume_agent.py:51-117`
  - `tighten_latex_to_one_page` and `fix_latex_compile_error` both go through `_call_llm`, which unconditionally sends the full generation `SYSTEM_PROMPT` (referencing `USER_PROFILE` and `JOB_DESCRIPTION` that aren't provided in those calls).
  - Line 111 hardcodes `"failed to compile with pdflatex"` even when `tectonic` is used.

- [x] **8. Unhandled LLM SDK exceptions → raw 500s** — `backend/app/routers/resume.py:90-106`
  - Only `RuntimeError` (missing `API_KEY`) is caught on the first `generate_tailored_latex` call. Rate limits (`429`), auth errors, timeouts, or network failures from `google-genai`/`openai` bubble up as unhandled 500s.
  - `fix_latex_compile_error` and `tighten_latex_to_one_page` aren't wrapped in `try/except` at all.

- [x] **9. Registration race condition** — `backend/app/routers/auth.py:20-35`
  - Check-then-insert without catching `IntegrityError` on `db.commit()` causes concurrent duplicate signups to return `500` instead of `409 Conflict`.

- [x] **10. Password > 72 bytes silently truncated by `bcrypt`** — `backend/app/schemas.py:9`, `backend/app/auth.py:17-18`
  - `RegisterRequest.password` allows `max_length=128`, but `bcrypt==4.0.1` only hashes the first 72 bytes.

- [x] **11. `subprocess.run(..., text=True)` can crash with `UnicodeDecodeError`** — `backend/app/services/latex_compiler.py:76-83`
  - Missing `encoding="utf-8", errors="replace"`; non-UTF-8 bytes in `pdflatex` logs crash the compiler handler instead of returning the log tail.

- [x] **12. Fragile provider detection heuristic (`startswith("sk-")`)** — `backend/app/services/resume_agent.py:54`
  - Any non-OpenAI key starting with `sk-` (e.g., Anthropic `sk-ant-`, OpenRouter `sk-or-`) is misrouted to the OpenAI SDK. Should use an explicit `LLM_PROVIDER` config.

- [x] **13. `_has_meaningful_profile` can throw `AttributeError`** — `backend/app/routers/auth.py:12-16`
  - If `profile_json` contains `{"personal": null}` or `{"personal": {"full_name": null}}`, `.get("personal", {})` returns `None` and crashes login with a 500.

- [x] **14. Whitespace-only `name` passes validation** — `backend/app/schemas.py:7`, `backend/app/routers/auth.py:26`
  - `"   "` satisfies `min_length=1` and becomes `""` after `.strip()`.

---

## Medium / Reliability, Data & Performance

- [x] **15. Blocking CPU-bound parsing inside `async def` route** — `backend/app/routers/jd.py:11-16`
  - `parse_jd` is `async def` but calls synchronous `parse_jd_file` directly on the event loop, blocking all concurrent requests during PDF/DOCX parsing.

- [x] **16. Threadpool saturation risk on `/generate`** — `backend/app/routers/resume.py:77-115`
  - One request can execute up to 3 sequential LLM calls + 3 sequential 120s LaTeX compiles synchronously inside a worker thread.

- [ ] **17. No database migrations (Alembic)** — `backend/app/main.py:12` *(deferred — requires live PostgreSQL to initialize & verify migrations)*
  - `Base.metadata.create_all` won't evolve existing tables and can race under multi-worker startup.

- [x] **18. Silent `resume_id` drop in `POST /api/resume/compile`** — `backend/app/routers/resume.py:163-176`
  - Passing a non-existent or another user's `resume_id` silently succeeds and returns `resume_id=None` instead of `404`.

- [x] **19. `.docx` parser ignores tables** — `backend/app/services/jd_parser.py:45-50`
  - Only `doc.paragraphs` is read; job descriptions with requirements inside tables silently lose that text.

- [x] **20. Single-pass `pdflatex` invocation** — `backend/app/services/latex_compiler.py:64-83`
  - Only runs `pdflatex` once; references/layout in packages like `hyperref` or `tabularx` may need a second pass.

- [x] **21. Fragile `.env` path resolution** — `backend/app/config.py:16-20`
  - `env_file=(".env", "../.agent/skills/resume-maker/.env")` depends on working directory and couples app config to `.agent/skills/...`.

- [x] **22. Invalid `LATEX_ENGINE` silently ignored** — `backend/app/services/latex_compiler.py:24-28`
  - Unsupported values silently fall through to auto-detection instead of raising a clear error. Also re-runs `shutil.which` on every compile.

- [x] **23. `_strip_markdown_fences` fails on LLM preamble/epilogue** — `backend/app/services/resume_agent.py:43-48`
  - Only strips fences at the start/end of the entire response; extra text before ```` ```latex ```` or `\documentclass` breaks compilation.

- [x] **24. No logging or observability** — across all modules
  - No `logging` usage anywhere; LLM failures, fallback fix attempts, tighten retries, and compile errors leave zero server logs.

- [ ] **25. Inconsistent error contracts** — `backend/app/routers/resume.py:140-159` *(kept intentionally for now: `/generate` returns HTTP 200 with generated `latex_code` + `compile_error` for UX, while `/compile` returns HTTP 400 with `{message, log}`)*
  - `/generate` returns HTTP `200` with `compile_error`, while `/compile` returns HTTP `400` with `detail: {message, log}`.

- [x] **26. Unnecessary `allow_credentials=True` with wildcard methods/headers** — `backend/app/main.py:18-24`
  - Auth uses `Authorization: Bearer` headers, not cookies, so `allow_credentials=True` isn't needed.

- [x] **27. Corrupt/stale `profile_json` returns 500** — `backend/app/routers/profile.py:17`, `backend/app/routers/resume.py:89`
  - `MasterProfile.model_validate(...)` isn't guarded against schema evolution mismatches. `/generate` also allows generating from an empty profile.

---

## Low / Dependencies, Tests & Hygiene

- [x] **28. Aging/unmaintained security dependencies** — `backend/requirements.txt:8-10`
  - `python-jose` has known maintenance/CVE concerns (`PyJWT` is preferred).
  - `passlib` is effectively unmaintained and forces pinning `bcrypt==4.0.1` (`bcrypt` directly or `pwdlib` is preferred).
  - Test dependencies (`pytest`, `httpx`) are mixed into runtime `requirements.txt`, with no lockfile.

- [x] **29. Remaining SQLite coupling & test gaps** — `backend/app/database.py:6`, `backend/tests/test_api.py`
  - `database.py` still carries SQLite `check_same_thread` logic despite PostgreSQL-only runtime.
  - SQLite in-memory tests don't enforce `ON DELETE CASCADE` (without `PRAGMA foreign_keys=ON`), `VARCHAR` lengths, or `JSONB` semantics.
  - `os.environ.setdefault("DATABASE_URL", ...)` won't override a real `DATABASE_URL` exported in the shell (`lifespan` still calls `create_all` on `app.database.engine`).
  - Missing tests for `/generate`, `/compile`, invalid login / duplicate email / 401 unauthorized, cross-user history isolation, and `latex_compiler.py` error paths.

- [x] **30. Minor auth/schema polish**
  - No `GET /api/auth/me` endpoint to verify tokens or refresh `has_profile`.
  - `create_access_token` (`backend/app/auth.py:25-28`) omits `iat` and `type` claims.
  - `models.py` uses Python-side `default`/`onupdate` instead of PostgreSQL `server_default=func.now()`.
