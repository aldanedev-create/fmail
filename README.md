Here's a full README that matches the current codebase. Save it as `README.md` at the repo root.

```markdown
# fmail

A Gmail-style webmail app built on **Flaxon** (Python), **flaxon-inertia** (server-driven SPA), **TypeScript**, and **React 18**.

Users register, compose rich-text mail, attach files, organize with labels, search, and receive live inbox updates over WebSocket. Local accounts deliver in-app; external addresses go out via SMTP; inbound mail arrives through a signature-verified webhook.

## Status

- 68 backend tests, 35 frontend tests, 1 Playwright e2e test — all green
- `tsc --noEmit` clean, `esbuild` production build clean
- Passes the audit checklist in [`docs/PRODUCTION_CHECKLIST.md`](docs/PRODUCTION_CHECKLIST.md)
- Flaxon 0.4.0 · flaxon-inertia 2.0.0 · React 18 · TypeScript 5

## Stack

| Layer | Choice |
|---|---|
| Framework | Flaxon 0.4.0 |
| SPA glue | flaxon-inertia 2.0.0 + `@inertiajs/react` 2 |
| UI | React 18, Bootstrap 5, Tiptap (rich text), react-dropzone |
| State | Zustand (UI only), Inertia props (server data) |
| Frontend build | esbuild with code-splitting |
| Backend | Flaxon ORM (Tortoise), sessions, CSRF, WebSocket, `flaxon.mail` |
| Sanitizer | `nh3` (inbound HTML) + `DOMPurify` (client render) |
| Tests | pytest + httpx + asgi-lifespan, Vitest + Testing Library, Playwright |

## Quick start

```bash
# 1. Python env
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt

# 2. Node deps + build
npm install
npm run build

# 3. Secret + env
python -c "import secrets; print('FLAXON_SECRET_KEY=' + secrets.token_hex(32))" > .env
echo "FLAXON_DEBUG=1" >> .env

# 4. Migrate + run
python management.py migrate
uvicorn app:app --reload
```

Open <http://127.0.0.1:8000>. Register an account, compose a message to yourself, hit Send.

For full env details see [`.env.example`](.env.example).

## Environment variables

| Variable | Required | Notes |
|---|---|---|
| `FLAXON_ENV` | prod | `development` or `production` |
| `FLAXON_DEBUG` | prod | `0` in production — enables the fail-fast guard |
| `FLAXON_SECRET_KEY` | yes | ≥ 32 bytes; signs sessions, CSRF, WS tokens |
| `FLAXON_ALLOWED_HOSTS` | prod | Comma-separated; must contain the public host |
| `DATABASE_URL` | prod | `sqlite://` only with `ALLOW_SQLITE_IN_PRODUCTION=1`; Postgres recommended |
| `ATTACHMENTS_DIR` | prod | Persistent volume; not container-local in production |
| `MAIL_HOST` | prod | Empty = console-mode dev (no real sends) |
| `MAIL_PORT` | no | Default 587 (STARTTLS) or 465 (implicit TLS) |
| `MAIL_USERNAME`, `MAIL_PASSWORD` | prod | SMTP credentials |
| `MAIL_USE_TLS`, `MAIL_USE_SSL` | no | Set exactly one to `1` |
| `MAIL_FROM` | prod | Verified sender address |
| `MAIL_ALLOW_CONSOLE` | dev | `1` to allow running prod-guard with no SMTP |
| `INBOUND_ENABLED` | no | `0` disables `/webhooks/inbound` (503) |
| `INBOUND_WEBHOOK_SECRET` | prod | Required when `INBOUND_ENABLED=1`; provider uses this to sign payloads |
| `ALLOW_SQLITE_IN_PRODUCTION` | no | `1` to allow SQLite in prod (single instance + disk only) |
| `WS_ALLOWED_ORIGINS` | prod | Extra origins allowed to open WebSockets (same-origin always allowed) |

## Architecture

```text
fmail/
├── app.py                      # factory: settings, middleware, Inertia, modules
├── settings.py                 # all env + derived config
├── models.py                   # User, Thread, Message, Attachment, Label, MessageLabel
├── management.py               # migrations + admin + commands
├── core/
│   ├── app_setup.py            # Inertia + app singletons
│   ├── auth.py                 # current_user, sign_in, client_ip
│   ├── mailer.py               # send_mail (console or SMTP)
│   ├── prod_checks.py          # fail-fast validation for production
│   ├── rate_limit.py           # in-process sliding window (login/register)
│   ├── webhook_csrf.py         # CSRF bypass middleware for /webhooks/*
│   └── ws_auth.py              # short-lived JWT for WebSocket
├── modules/
│   ├── accounts/               # /login, /register, /logout
│   ├── mail/                   # mailbox, threads, compose, drafts, attachments, labels
│   ├── inbound/                # POST /webhooks/inbound (HMAC + nh3)
│   └── realtime/               # @app.websocket("/ws/mail") + broadcast helper
├── frontend/
│   ├── main.tsx                # createInertiaApp (lazy page loaders)
│   ├── pages/                  # Login, Mailbox, Thread, Compose
│   ├── components/             # Layout, Sidebar, MessageList, MessageRow, …
│   ├── hooks/useWebSocket.ts   # WS + Inertia partial reload
│   ├── types/                  # domain.ts, inertia.ts — mirrors models.py
│   └── __tests__/              # Vitest + Testing Library
├── tests/                      # pytest + httpx
├── migrations/                 # Tortoise migrations
├── templates/app.html          # Inertia root template
├── static/js/                  # build output (gitignored)
├── scripts/
│   ├── verify.sh               # typecheck + build + vitest + pytest
│   ├── e2e_server.sh           # Playwright webServer launcher
│   ├── retry_failed.py         # re-send messages with status='failed'
│   ├── backup.sh               # SQLite + attachments backup
│   └── start.sh                # migrate + uvicorn (used by Docker/Render)
├── e2e/                        # Playwright specs
├── docs/PRODUCTION_CHECKLIST.md
├── Dockerfile
├── render.yaml
└── .env.example
```

### Key design choices

- **Inertia is the router.** No React Router, no `fetch` for page data. Handlers call `inertia.render("Component", props, request)`; every POST finishes with `inertia.redirect(request, url, flash=…, errors=…)`.
- **CSRF is automatic in the browser.** `csrf_secret` set on `InertiaPlugin` — Inertia's client router carries the token. Non-Inertia clients (the inbound webhook) get a fresh signed token injected by `WebhookCsrfBypass`.
- **CSRF, sessions, CSRF cookies are all HTTP-layer.** WebSocket auth uses a 5-minute JWT in the query string (`core/ws_auth.py`), since browsers can't send headers on a WS handshake.
- **Attachments live outside `static/`.** Upload creates a DB row owned by the caller (message=None). Send accepts only integer attachment IDs the caller owns; never a path or size from the client.
- **Save then send.** The send handler commits the `Message` rows in a transaction first, then attempts SMTP. Failure leaves `status='failed'` — retryable via `scripts/retry_failed.py`.
- **Local delivery is DB-only.** Sending to a local user's email skips SMTP entirely. Sending to an external address creates a `sent` row only and sends via SMTP.

## Features

- Register, log in, log out (session-based, CSRF-protected)
- Compose new mail, reply, forward, save drafts
- Rich-text editor (Tiptap) with basic formatting toolbar
- File attachments (10 MB limit, owner-scoped download)
- Folders: inbox, sent, starred, drafts, trash
- Labels: create, apply, filter (orthogonal to folder)
- Search: subject, sender, body
- Threading: replies with `Re:`/`Fwd:` join the same thread
- Mark read on open
- Live inbox updates via WebSocket
- Failed-send recovery with `status='failed'` and a retry script

## Testing

```bash
# All four gates
./scripts/verify.sh

# Individual gates
npm run typecheck      # tsc --noEmit
npm run build          # esbuild bundle + split
npm test               # Vitest — 35 tests
pytest -q              # pytest — 68 tests
npm run test:e2e       # Playwright — 1 smoke test
```

The e2e smoke test needs Playwright browsers installed:

```bash
npx playwright install --with-deps chromium
```

CI runs all five on every push (`.github/workflows/ci.yml`).

## Production deploy

Single-worker deploy with persistent disk (Render):

```bash
# Push, then apply render.yaml in the Render dashboard
```

Fill in the two secrets marked `sync: false` in `render.yaml`:

- `MAIL_PASSWORD` — SMTP provider password
- `INBOUND_WEBHOOK_SECRET` — shared secret with your inbound mail provider

Update `FLAXON_ALLOWED_HOSTS` and `WS_ALLOWED_ORIGINS` in `render.yaml` to your real hostname before first deploy.

Docker:

```bash
docker build -t fmail .
docker run -p 8000:8000 \
  -e FLAXON_ENV=production \
  -e FLAXON_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')" \
  -e FLAXON_ALLOWED_HOSTS=you.example.com \
  -e DATABASE_URL=sqlite:///var/data/app.sqlite3 \
  -e ALLOW_SQLITE_IN_PRODUCTION=1 \
  -e ATTACHMENTS_DIR=/var/data/attachments \
  -e INBOUND_WEBHOOK_SECRET=... \
  -e MAIL_HOST=... -e MAIL_USERNAME=... -e MAIL_PASSWORD=... -e MAIL_FROM=... \
  -v fmail-data:/var/data \
  fmail
```

Before going live, run [`docs/PRODUCTION_CHECKLIST.md`](docs/PRODUCTION_CHECKLIST.md) once on the deployed host.

### Why single-worker for launch

WebSocket rooms, the rate limiter, and the default session store are all in-process. With `WEB_CONCURRENCY=1` and a persistent disk, this is fine. **Do not scale to multiple workers** without:

- `RedisBroadcaster` for `app.websocket_manager` (see Flaxon WebSocket docs)
- A shared session backend for Flaxon sessions
- Redis-backed rate limiting
- Shared attachment storage (S3/R2 or shared volume)

`render.yaml` deliberately sets `WEB_CONCURRENCY=1`.

## Security model

- **CSRF**: enforced on every unsafe request by `flaxon-inertia`'s middleware. `/webhooks/*` is exempt and covered by HMAC instead.
- **Session fixation**: `sign_in` regenerates the session ID before setting `user_id`.
- **Attachment path traversal**: attachments live at `ATTACHMENTS_DIR/<uuid>/<safe-filename>`; send validates `id ∈ owned_by_current_user ∧ message IS NULL`. Only integer IDs accepted.
- **Inbound HTML**: sanitized with `nh3` before persistence, `<img>` disallowed (blocks tracking pixels). Client-side `DOMPurify` is defense-in-depth.
- **Rate limiting**: sliding window per IP (`20/5min` login, `10/5min` register) and per account (`10/5min` login).
- **WebSocket auth**: 5-minute JWT in query string; `WebSocketOriginMiddleware` rejects cross-origin handshakes.
- **Prod guard**: `core/prod_checks.py` refuses to start in production when `SECRET_KEY` is short, `DATABASE_URL` is SQLite without an explicit flag, `MAIL_HOST` is empty, `INBOUND_WEBHOOK_SECRET` is missing while inbound is enabled, or `ALLOWED_HOSTS` contains no public host.

If you find a security issue in this app, please open an issue without a public repro and we'll coordinate.

## Backup and restore

```bash
bash scripts/backup.sh
```

Creates `backups/app-<stamp>.sqlite3` (SQLite online backup) and `backups/attachments-<stamp>.tgz`. Copy both off-host. Test a restore periodically — backup without a tested restore is a guess.

## Scripts reference

| Script | Purpose |
|---|---|
| `scripts/verify.sh` | Run all four gates (typecheck, build, vitest, pytest) |
| `scripts/e2e_server.sh` | Start the app on port 8010 for Playwright |
| `scripts/retry_failed.py` | Re-attempt delivery for `status='failed'` sent messages |
| `scripts/backup.sh` | SQLite + attachments backup |
| `scripts/start.sh` | Migrate + start uvicorn (used by Docker/Render) |

## What is not implemented

- **Real SMTP + inbound end-to-end** — code exists and tests mock the send; needs provider credentials to verify live.
- **Multi-worker scale-out** — see the note above; `WEB_CONCURRENCY=1` is enforced for launch.
- **Search at scale** — currently a `LIKE` scan across 3 columns. Fine for a few thousand messages; add FTS5 or a search index if this grows.
- **Delivery guarantees** — SMTP retry is manual (`scripts/retry_failed.py`). A DB outbox with a worker is the natural next step.


