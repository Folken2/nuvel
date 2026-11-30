# AGENTS.md

Guidance for AI coding agents working in this repository.

## Project Overview

nuvel is a toolkit for generating production-ready AI agents across three frameworks:

- Google ADK, the default framework.
- Hermes Agent (platform gateways).
- Claude Agent SDK.

It ships as:

- Knowledge skills in `nuvel/backends/<framework>/skills/`.
- A CLI scaffolder exposed as `nuvel agent create` (deprecated alias: `nuvel new`).
- A meta-agent exposed as `nuvel run`, implemented as a Google ADK `LlmAgent` in `nuvel/agent.py`.
- A Skills MCP server exposed as `nuvel mcp serve` (stdio or HTTP), in the `nuvel-mcp` package from [Folken2/nuvel-mcp](https://github.com/Folken2/nuvel-mcp) (stdlib only; `nuvel/mcp/` is a deprecated alias).

Generated projects are written to `generated-agents/<name>/` and are standalone runnable FastAPI apps. They should not depend on importing the local `nuvel` package at runtime.

## Common Commands

```bash
make install     # pip install -e .; exposes the nuvel console script
make test        # python -m pytest tests/ -v
make run         # nuvel run
make dev         # nuvel run --dev
make dev-ui      # adk web with all 10 plugins loaded
make skills      # nuvel skills list
```

Run a single test with:

```bash
pytest tests/test_scaffold.py::test_name -v
```

Tests use `pytest-asyncio` auto mode from `pyproject.toml`; do not add unnecessary `@pytest.mark.asyncio` decorators.

## Architecture Notes

Each backend under `nuvel/backends/<framework>/` follows the same broad shape:

- `scaffold.py` orchestrates template copying and placeholder substitution.
- `templates/` contains the project skeleton copied into generated agents.
- `skills/` contains framework-specific Anthropic-format skills.

ADK also has `templates_overlays/` for optional features such as Slack, Telegram, and Teams gateways.

When adding cross-cutting scaffolding behavior, check all three backends. ADK may implement the behavior while the other frameworks may need explicit rejection or compatibility handling.

## Template Rules

Files under backend `templates/` are text templates, not importable Python modules. Preserve placeholders such as:

- `{{agent_package}}`
- `{{agent_name}}`

Placeholders may appear in file contents and paths. Avoid edits that accidentally resolve or remove them.

## Plugin Chains

Do not confuse the two plugin chains:

- `nuvel/plugins/` is for the nuvel meta-agent itself.
- `nuvel/backends/adk/templates/{{agent_package}}/plugins/` is copied into generated ADK agents.

Changes to the generated-agent template plugin chain affect future scaffolded agents, not the running meta-agent.

## Skills

Skills are progressive-disclosure documentation, not Python code. They live under `nuvel/backends/*/skills/<name>/SKILL.md` and follow the Anthropic skills format.

Generated ADK agents should prefer the built-in `SkillToolset` instead of duplicating custom `list_skills` or `read_skill` FunctionTools.

Keep `.claude/skills/nuvel/SKILL.md` in sync with CLI flags, scaffold behavior, and agent architecture changes because it is the primary skill entry point for users driving coding agents against this repo.

## Skills MCP Server

`nuvel mcp serve` starts a stdlib-only MCP (Model Context Protocol) server that exposes a skills hub — the [Nuvel Skills](https://github.com/Folken2/skills) repo, or any directory laid out the same way — to MCP clients such as Claude Code, Cursor, and Codex. It speaks stdio by default, or HTTP so clients can point at a URL with nothing installed locally.

```bash
nuvel mcp serve [--skills-dir <dir>] [--theme <t>] [--require <cap>]... [--with-org-memory <dsn|path>] [--feedback-dir <dir>] [--tools A,B] [--trace-store auto|local|postgres|MODULE:FACTORY] [--recipe-store auto|local|postgres|MODULE:FACTORY]
                [--transport stdio|http] [--host 127.0.0.1] [--port 8080] [--allow-remote]
                [--no-auth] [--require-auth]
nuvel mcp client create --name <n> [--redirect-uri <u>]...
nuvel mcp client list [--json]
nuvel mcp client delete <client-id>
nuvel mcp token revoke <token-or-client-id>
```

- `--skills-dir` points at a skills hub; omit it to serve the feedback tools only (feedback-only mode). It accepts either the skills directory itself (contains `index.json`) or a repo root that contains `skills/index.json`.
- `--transport stdio` (default) speaks JSON-RPC 2.0 over stdio: protocol messages on stdout (one JSON object per line), diagnostics on stderr.
- `--transport http` serves the same dispatcher over HTTP (diagnostics still on stderr; request bodies are never logged). `--host` defaults to `127.0.0.1`; binding a non-loopback address (e.g. `0.0.0.0`) exits with an error unless `--allow-remote` is passed. `--port 0` picks a free port. Every MCP method over HTTP requires an OAuth 2.1 access token (see **Authentication** below).

HTTP endpoints:

| Endpoint | Transport | Behaviour |
| --- | --- | --- |
| `POST /mcp` | Streamable HTTP (2025-03-26) | JSON-RPC request or batch. Replies `application/json`, or `text/event-stream` (SSE-framed) when `Accept` ranks it above JSON. `initialize` returns an `Mcp-Session-Id` header that every later request must echo; a missing/unknown id → `404`. Notifications only → `202`, empty body. |
| `GET /mcp` | Streamable HTTP | `Accept: text/event-stream` + session id → SSE stream for server→client messages, with `: ping` comments every 15s; closed when the session ends. |
| `DELETE /mcp` | Streamable HTTP | Terminates the session → `204`. |
| `GET /sse` | Legacy HTTP+SSE (2024-11-05) | Opens an SSE stream whose first event is `endpoint` with `/messages?sessionId=<id>`. The session lives as long as the stream. |
| `POST /messages?sessionId=<id>` | Legacy HTTP+SSE | JSON-RPC in → `202`; responses arrive on the `/sse` stream. |
| `GET /healthz` | — | `{"status": "ok", "transport": "http", "skills": N, "themes": N, "tools": N}`: counts only, no auth, never the catalog. |
| `GET /.well-known/oauth-protected-resource` | OAuth (RFC 9728) | `resource`, `authorization_servers`, `scopes_supported`, `bearer_methods_supported`. No auth. |
| `GET /.well-known/oauth-authorization-server` | OAuth (RFC 8414) | Issuer, endpoints, `S256`, grant types and client auth methods. No auth. |
| `POST /register` | OAuth (RFC 7591) | Dynamic client registration, rate-limited per IP (20/h) and globally (200/h). No auth. |
| `GET /authorize`, `POST /authorize` | OAuth | Authorization code + PKCE: validates the request, shows a consent page, then sends the user to log in. |
| `GET /oauth/callback` | OAuth | GitHub's redirect back; exchanges GitHub's code for the user's login. |
| `POST /oauth/dev-login` | OAuth | Only with `NUVEL_OAUTH_DEV_LOGIN=1`: a clearly-labelled username-only login for tests. |
| `POST /token` | OAuth | `authorization_code`, `refresh_token` and `client_credentials` grants. |

HTTP security defaults and settings:

- **Origin check (DNS-rebinding protection)** — requests carrying an `Origin` must come from a loopback origin (`http://localhost:*`, `http://127.0.0.1:*`, `[::1]`) or one listed in `NUVEL_MCP_ALLOWED_ORIGINS` (comma-separated, exact match); otherwise `403`. Requests without `Origin` (curl, native clients) are allowed. `OPTIONS` answers CORS preflights, echoing the allowed origin (never `*`) and exposing `Mcp-Session-Id`.
- `NUVEL_MCP_MAX_BODY_BYTES` (default 1 MiB) → `413` above it. `NUVEL_MCP_MAX_SESSIONS` (default 64) → `503` when full. `NUVEL_MCP_SESSION_TTL` (default 3600s) expires idle sessions; an open SSE stream keeps its session alive.

### Authentication (OAuth 2.1)

**Everything over HTTP is gated.** `initialize`, `resources/list`, `resources/read`, `tools/list`, `tools/call` (all six tools, read-only ones included), the `GET /mcp` and `/sse` streams, and `DELETE /mcp` all require `Authorization: Bearer <access token>`. The only unauthenticated surfaces are `/healthz`, the two `/.well-known/oauth-*` documents, the Server Card (`/mcp/server-card` and `/.well-known/mcp.json`), the setup page a browser gets when it opens `/mcp`, `/register`, `/authorize`, `/oauth/callback` (and `/oauth/dev-login`), `/token`, and CORS preflights. Without a valid token the server answers `401` with `WWW-Authenticate: Bearer resource_metadata="<origin>/.well-known/oauth-protected-resource", scope="skills:read skills:write"` (plus `error="invalid_token"` when a token was presented). That lets MCP clients run discovery → registration → authorization → retry on their own. Every token failure (unknown, expired, revoked, wrong client, wrong resource) gets the same `401`. `403` is reserved for a valid token that isn't allowed: a missing scope, or a user since removed from the allowlist.

The server is its own authorization server, in `nuvel_mcp/oauth.py` (in the `nuvel-mcp` repository), stdlib only:

- **Scopes**: `skills:read` covers every MCP method and the read-only tools (`find_skills`, `read_skill`, `browse_skills`, `skill_health`). `skills:write` covers `record`, `suggest_fix`, and any unknown tool, so it fails closed. Clients get both unless they ask for less.
- **Dynamic registration** (`POST /register`) accepts `redirect_uris`, `client_name` and `token_endpoint_auth_method` (`none`, `client_secret_basic` or `client_secret_post`; only confidential clients get a `client_secret`). Redirect URIs must be `http://localhost:*` or `http://127.0.0.1:*`, or listed exactly in `NUVEL_OAUTH_REDIRECT_ALLOWLIST` (comma-separated); anything else is `invalid_redirect_uri`. Registered clients can only use `authorization_code` + `refresh_token`. Because registration is open, `client_credentials` is reserved for operator-issued clients (`nuvel mcp client create`).
- **Authorization code + PKCE**: `S256` only, `state` required, `resource` (RFC 8707) checked if present. The consent page leads to a GitHub login (`NUVEL_OAUTH_GITHUB_CLIENT_ID` / `NUVEL_OAUTH_GITHUB_CLIENT_SECRET`, a GitHub OAuth app whose callback URL is `<origin>/oauth/callback`). The login is then checked against `NUVEL_OAUTH_ALLOWED_USERS` (comma-separated GitHub logins). If that is unset, any GitHub user may log in, and the server warns at startup. The pending login is bound to an HttpOnly `SameSite=Lax` cookie, so a login link opened in another browser can't complete it. Codes are single-use and live 60s. Replaying a code revokes the tokens the first redemption issued.
- **Token endpoint**: access tokens last 1h. Refresh tokens last 30 days and rotate on every use; presenting a rotated-out refresh token revokes its whole grant. `client_credentials` (confidential, operator-issued clients only) returns an access token without a refresh token; this is the path for services such as our own fleet. `resource`, if sent, must name this server (its origin, or `<origin>/mcp` or `<origin>/sse`), and tokens are only accepted for the resource they were issued for.
- **Origin / issuer**: `NUVEL_MCP_PUBLIC_URL` (e.g. `https://skills.example.com`) is the issuer and token audience. It is required for a non-loopback bind. On loopback it defaults to the request's `Host`. With `NUVEL_MCP_PUBLIC_URL` set, `NUVEL_MCP_STATE_KEY` is required too (the key that seals multi round-trip request state; set the same value on every replica).
- **Storage**: one JSON file at `$NUVEL_MCP_OAUTH_STORE` (default `~/.nuvel/oauth.json`) holding `clients`, `codes`, `access_tokens` and `refresh_tokens`. Tokens, codes and client secrets are kept only as SHA-256 hashes, with metadata (client, subject, scope, resource, issued/expiry, revoked). The file is mode `0600`, written atomically (temp file + `os.replace`), and its parent dirs are created `0700`. A running server picks up CLI changes on its next request. An unreadable store fails closed. Tokens, codes and verifiers are never logged.
- **Login setup**: with neither GitHub credentials nor `NUVEL_OAUTH_DEV_LOGIN=1` set, `--transport http` refuses to start. `NUVEL_OAUTH_DEV_LOGIN=1` swaps GitHub for a clearly-labelled page that accepts any username; it is for tests and is refused on a non-loopback bind.

Operator escape hatches:

- `--require-auth` (stdio) gates the stdio transport too: every message must be backed by the access token in `NUVEL_MCP_ACCESS_TOKEN`, re-validated against the store per message (expiry and revocation apply mid-session; `resource` is checked when `NUVEL_MCP_PUBLIC_URL` is set). **By default stdio stays ungated.** It is a local subprocess that the user's own MCP client launched, with the user's own privileges and filesystem access, so a token would protect nothing the process can't already reach.
- `--no-auth` (HTTP) disables OAuth for local development. It prints a loud one-line `WARNING` on stderr at startup and is refused unless `--host` is loopback.
- `nuvel mcp client create --name <n> [--redirect-uri <u>]` issues a confidential client (`client_credentials`, plus the code flow when a redirect URI is given) and prints its `client_secret` once; only the hash is stored. `nuvel mcp client list [--json]` shows clients without secrets, and `nuvel mcp client delete <id>` removes one and revokes its tokens.
- `nuvel mcp token revoke <token-or-client-id>` revokes one access or refresh token (a refresh token takes its whole grant with it), or every token issued to a client id.

A service fetches a token with `curl -u "$CLIENT_ID:$CLIENT_SECRET" -d grant_type=client_credentials <origin>/token`.

Point a client at it, e.g. Claude Code: `claude mcp add --transport http nuvel-skills http://127.0.0.1:8080/mcp` (the client runs the OAuth flow itself on the first `401`).

It exposes:

- **Resources**: each skill's `SKILL.md` at `skill://<theme>/<name>/SKILL.md` (the older `skill://<theme>/<name>` still reads it), plus every file of a skill through the MCP Skills extension.
- **Tools** (six, all on by default over stdio and HTTP; `--tools` narrows the set):
  - `find_skills`: search the hub with `query`; without one, the themes and a page of the catalogue.
  - `read_skill`: a skill's `SKILL.md`, or one `## ` section.
  - `browse_skills`: opens the skill browser (MCP Apps) for the user; hosts without Apps get the matches as data.
  - `record`: one content-free document, told apart by its `schema` (run trace, page visit, recipe signal or recipe).
  - `skill_health`: a skill's runs in the last 30 days (with `plugin`); over HTTP also a count of the suggestions the caller sent about it, on stdio its feedback.
  - `suggest_fix`: what went wrong with a skill and how to fix it. On stdio it writes the local feedback store and, with `suggested_fix`, proposes the fix (GitHub issue with `GITHUB_TOKEN`, else the `NUVEL_FEEDBACK_URL` relay, else a local queue). Over HTTP it is screened and kept for the operator only.

The old tool names from 0.6 still answer, unlisted, in nuvel-mcp 0.7.0 only. Arguments, results and limits are in the [nuvel-mcp README](https://github.com/Folken2/nuvel-mcp#tools).

`--theme <t>` scopes skill discovery to one theme; `resources/read` stays unscoped. `--require <cap>` (repeatable, comma-separated) further limits discovery to skills whose `requires` frontmatter declares every listed capability.

**The feedback store.** All local skill feedback lands in one directory: `--feedback-dir`, else `$NUVEL_FEEDBACK_DIR`, else `~/.nuvel/feedback` (kept out of the skills hub so a read-only clone works). It holds what `suggest_fix` records on stdio, plus `feedback-queue.jsonl` for queued proposals, and `skill_health` reads it. The former `NUVEL_FEEDBACK_QUEUE` variable is no longer read; the server logs a warning if it is set.

The code lives in `src/nuvel_mcp/` of the [Folken2/nuvel-mcp](https://github.com/Folken2/nuvel-mcp) repository (`server.py` = JSON-RPC protocol and tools, shared by both transports via `SkillsMCPServer.dispatch`; `tool_defs.py` = the tool definitions; `http_transport.py` = the HTTP transports, sessions and OAuth routes; `oauth.py` = the OAuth 2.1 store, authorization server and token validation; `skills_loader.py` = hub discovery/loading; `feedback.py` = the feedback store and health computation; `cli.py` = the `serve` / `client` / `token` commands shared by `nuvel-mcp` and `nuvel mcp`) with `nuvel/commands/mcp_serve.py` delegating to it. It is deliberately dependency-free so it runs without the ADK/agent stack installed; keep it that way.

## Role scoping

If you are deployed for a specific role, scope your skills by setting a theme.

### Via AGENTS.md

Add this at the top of this file:
```yaml
role: hr
```

When `role` is set, only load skills whose `theme` matches the value. The full list of themes is in `skills/index.json`.

### Via MCP server

```bash
nuvel mcp serve --theme hr
```

This filters `resources/list` and skill search tools to only the HR theme. A sales agent can run `--theme sales`, a software engineer `--theme software-development`.

## Generated Agent Shape

An ADK generated agent usually looks like:

```text
generated-agents/my-agent/
+-- my_agent/
|   +-- agent.py
|   +-- prompt/
|   +-- tools/
|   +-- skills/
|   +-- contexts/
|   +-- plugins/
|   +-- config/
+-- run_adk.py
+-- .env.example
```

Generated agents should remain runnable with:

```bash
pip install -r requirements.txt
DEV_MODE=true python run_adk.py
```

## Conventions

- Python 3.11+ is required.
- The PyPI package is `nuvel-cli`, but the import and CLI command remain `nuvel`.
- The console entry point is `nuvel = "nuvel.cli:main"` in `pyproject.toml`.
- File operations exposed to the meta-agent under `nuvel/tools/` are sandboxed to `AGENTS_OUTPUT_DIR`; preserve path traversal protections.
- Commit messages use conventional prefixes such as `feat:`, `fix:`, and `docs:`.
- Keep edits scoped. Avoid broad refactors when changing scaffolding, templates, or skills.

## Cost And Trace Data

`CostGuardPlugin` reads `nuvel/plugins/pricing.json` for the meta-agent, while generated agents read their copied `plugins/pricing.json`. Provider prefixes are stripped, so a model such as `openrouter/moonshotai/kimi-k2.5` can match a pricing key like `moonshotai/kimi-k2.5`.

Traces are written under `traces/` as per-event `.jsonl` files and consolidated per-conversation `.json` files used by `nuvel eval` and `nuvel dashboard`.

## Testing Guidance

Prefer targeted tests for narrow changes and broader scaffold tests for changes that affect generated project structure, CLI flags, backend behavior, or shared safety checks.

Path sandbox changes should include or update tests in `tests/test_path_guard.py`.
