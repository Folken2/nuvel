# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- `nuvel --version`. CI now builds the `nuvel-cli` wheel and installs it into a fresh venv (`wheel-install`), and installs the published `nuvel-cli` from PyPI (`published-install`), so packaging breakage fails CI.
- `nuvel doctor --json`, and new doctor checks: install integrity, `.env` and Hermes `config.yaml` validity, writable state dirs, provider reachability, stale caches. Every `[WARN]` and `[FAIL]` now prints one next step.
- `platform_sync`: with `NUVEL_PLATFORM_SYNC=1` and `NUVEL_PLATFORM_DATABASE_URL`, the meta-agent writes each completed run to Postgres (`runs`, `trace_events`), `nuvel evalv2 run` writes `eval_results` and `nuvel pricing sync|add` writes `model_prices`. Re-syncing never duplicates rows; with the database unconfigured or unreachable the run completes normally and logs one warning. Schema and row shapes: `docs/reference/platform-sync.md`.
- `nuvel-mcp` package: the Skills MCP server as its own dependency-free distribution (`uvx nuvel-mcp serve`).
- `nuvel-mcp client create --person <name> --company <name>` saves who is behind the new client in the same step (as `clients label` does; needs the database). A bad value or a missing database stops before any client is created.
- Feedback-only mode: `serve` without `--skills-dir` exposes just the feedback tools.
- `--tools A,B` allow-list of tool names to expose.
- `nuvel-mcp` usage insights (Postgres only): usage events record the session's client app (`initialize` `clientInfo` name/version and protocol version, sanitized) and, with `NUVEL_MCP_GEOIP_CSV` (DB-IP country CSV, off with `NUVEL_MCP_RECORD_COUNTRY=0`), the caller's country; never an IP address or tool arguments. New `client_profiles` table with `nuvel-mcp clients label|list`, and `nuvel-mcp report [--days 7] [--json]`.
- `record_recipe_signal` and `share_recipe` tools: store content-free `nuvel.recipe_signal/2` weekly snapshots and `nuvel.recipe/3` recipes whose optional free text is masked on the server (see Changed; tenant from the OAuth `client_id`); both are in the HTTP default tool set.
- `nuvel traces recipes` and a **Recipe candidates** page in `nuvel dashboard` (`/recipes`): recipe snapshots and shared recipes grouped by category (recipes, tenants, uses, success rate, corrections, status, latest shared version; a recipe without text shows its steps only). Tenant values are never shown.
- `record_run_trace` tool: stores content-free `nuvel.skill_run/1` run traces (see `docs/reference/skill-run-traces.md`).
- `--trace-store local|MODULE:FACTORY` to choose where run traces are kept.
- `check_skill_health(plugin=...)` adds a `runs` block (30-day outcome counts and errors by step) built from run traces.
- `nuvel traces` and `nuvel dashboard` read `nuvel.skill_run/1` run traces: skill runs appear alongside agent runs (outcome as status), and the dashboard adds a per-step "Skill steps" error table. `nuvel eval` ignores skill runs.
- Skills MCP server HTTP transport (`nuvel mcp serve --transport http`): Streamable HTTP on `/mcp`, legacy HTTP+SSE on `/sse` + `/messages`, and `GET /healthz`, with Origin/CORS checks, body and session limits, and `--host`/`--port`/`--allow-remote`.
- OAuth 2.1 on the Skills MCP HTTP transport. Every MCP method and tool requires a bearer access token, reads included. The server is its own authorization server: RFC 9728 and RFC 8414 metadata, rate-limited dynamic client registration (RFC 7591), authorization code + PKCE (S256) with GitHub login and a user allowlist, refresh-token rotation, `client_credentials` for operator-issued clients, and RFC 8707 resource binding. Tokens are stored hashed in `~/.nuvel/oauth.json` (`NUVEL_MCP_OAUTH_STORE`). New `nuvel mcp client create|list|delete` and `nuvel mcp token revoke`; `--no-auth` (loopback dev only) and, for stdio, `--require-auth`.
- Protections on the Skills MCP HTTP transport (see `docs/how-to/deploy-skills-mcp.md`): over HTTP no tool returns feedback-store data (`check_skill_health` returns only the caller's tenant-scoped `runs` block and requires `plugin`; `get_skill` omits `health`), and the default tool set is the hub read tools plus `record_run_trace`, `check_skill_health`, `record_recipe_signal` and `share_recipe` (`record_feedback`, `propose_improvement` and `install_skill` are exposed only when named in `--tools`). The tenant stamped on each trace and used to scope `check_skill_health` is the OAuth `client_id` (never the login `subject`); with `--no-auth` there is no principal, so `check_skill_health` aggregates all tenants, as over stdio.
- HTTP transport limits: a total deadline for receiving one request (`NUVEL_MCP_REQUEST_DEADLINE`, default 30 s), a read timeout for stalled sockets and idle keep-alive connections (`NUVEL_MCP_READ_TIMEOUT`, default 30 s), and a cap on concurrent connections (`NUVEL_MCP_MAX_CONNECTIONS`, default 128; excess connections get `503`). Invalid values stop the server at startup. Duplicate `Authorization` headers are refused with `401`.
- One `GET /mcp` stream per Streamable HTTP session: a second concurrent stream on the same session gets `409` (the open one keeps working), so one session cannot hold every connection slot. Over HTTP, an unexpected tool error (for example an unreadable trace store) returns a generic `Internal error`; the detail goes to the server log only.

### Changed

- `nuvel-mcp` is pinned to v0.7.1 (was v0.7.0). With `NUVEL_OAUTH_LOGIN=none` the server publishes no OAuth discovery, so a host adding a URL-key connector no longer starts a sign-in it can't finish.
- **Breaking:** `nuvel-mcp` is pinned to v0.7.0 (was v0.6.0). The Skills MCP server now has six tools instead of fifteen: `find_skills`, `read_skill`, `browse_skills`, `record`, `skill_health` and `suggest_fix`, all on by default over stdio and HTTP. The old tool names still answer, unlisted, in 0.7.0 only. `install_skill` is gone, and so is `nuvel.mcp.installer` from the deprecated `nuvel.mcp` shim. Over HTTP with `NUVEL_MCP_PUBLIC_URL` set, the server now also needs `NUVEL_MCP_STATE_KEY`. See the [nuvel-mcp changelog](https://github.com/Folken2/nuvel-mcp/blob/main/CHANGELOG.md).
- `nuvel-mcp` is pinned to v0.6.0 (was v0.5.0), which adds the `record_ui_event` tool and a `ui` block in `check_skill_health` for plugin dashboards.
- **Breaking:** `nuvel doctor` now exits non-zero in more cases: with no API key for the configured provider (including a provider it doesn't recognise, which is expected to use `<PROVIDER>_API_KEY`), offline, or with a placeholder still in a required key. An API key that isn't shaped like one now fails too (spaces or non-ASCII characters, too short, too repetitive, or the wrong prefix for its provider). Scripts relying on its old exit code should expect this.
- `claude-agent-sdk` is a supported `--framework` choice again, alongside `adk` and `hermes`, and `nuvel agent create`, `nuvel skills list` and `nuvel skills search` offer exactly those three.
- **Breaking:** `record_recipe_signal` takes `nuvel.recipe_signal/2`, a weekly content-free snapshot (`status` of `draft`, `active` or `retired`, plus `uses`, `successes`, `corrections`, `days_used`), and `nuvel.recipe_signal/1` (per-event signals with an `event` field) is removed. `nuvel traces recipes` and the dashboard `/recipes` page read the latest `/2` snapshot per recipe and `nuvel.recipe/3` recipes; a recipe without text shows its steps only.
- **Breaking:** `share_recipe` takes `nuvel.recipe/3` and `nuvel.recipe/2` is removed. Structure (`steps` without notes, and `stats`) is required; free text is optional and lives under `text` (`language`, `title`, `when_to_use`, `step_notes`, `pitfalls`, `narrative`). The server masks `text` as before, and a recipe without it skips masking and is stored with `masking.lexicon` null. Dropped pointers are under `/text/`.
- **Breaking:** `share_recipe` takes `nuvel.recipe/2` and `nuvel.recipe/1` is removed (it was never released). A recipe is now structure (26 closed `action` values, `tool_kind`, up to four placeholder `slots`, optional `note`) plus free text (`title`, `when_to_use`, notes, `pitfalls` and a new `narrative` of up to 2000 characters). The v1 `steps[].text` field and the PII-screen rejection of free text are gone: the server masks every free-text field with a per-language allowlist before anything is stored, relayed or logged (unknown words become `{?}`; emails, numbers, amounts, dates and similar become `{type}`), and drops a field more than 40 % masked. Spanish, English and Catalan ship lexicons built only from permissive sources (no CC-BY-SA, GPL, LGPL or MPL; see `nuvel_mcp/lexicon/SOURCES.md`); other languages are shared as structure only, with their free text dropped. Catalan (`ca-2026.10.2`) had 0 leaks on all three corpora. Masking keeps every word in its everyday vocabulary, so a name spelled exactly like one of those words (e.g. March, or Sala in Catalan) can pass through; do not put personal names in free text. The response is `{status: "recorded", recipe_id, version, masked, words, dropped}`, `duplicate`, or `rejected` with paths only (client-chosen keys appear as `*`). The schema is `recipe.v2.schema.json`; `tenant` and `masking` are server-only fields. `nuvel traces recipes` and `/recipes` show the action sequence, slots and masked narrative, and skip any `/1` file with a note.
- `nuvel mcp serve` without `--skills-dir` used to serve the current directory; it now starts in feedback-only mode. Migrate with `--skills-dir .`.
- The MCP `initialize` response's `serverInfo.version` is now the installed `nuvel-mcp` version instead of a fixed `1.0.0`.
- Relay failures (`propose_improvement`, `record_run_trace`) are logged as the exception class plus HTTP status only, never the message or URL, so credentials in `NUVEL_FEEDBACK_URL` cannot reach the logs.
- `propose_improvement` results no longer include `queue_path` or `feedback_dir`, and `relay_error` (in the result and the queue file) is the exception class plus HTTP status rather than the message. Its GitHub and queue-write errors likewise carry only the class (and status); the detail goes to the server log. A cut-off response (`IncompleteRead`) or an unparseable GitHub success body is reported by class name too, and a relay that fails that way falls back to the queue. A call to an unknown or disabled tool now gets the fixed message `Unknown tool`, without echoing the name. Likewise an unknown JSON-RPC method gets the fixed message `Method not found` (it used to be `Method not found: <method>`), and over HTTP a skills-hub error returns a fixed `Skills error` (detail in the server log only). The GitHub request now uses the same 10 s timeout as the relay, a GitHub error whose body cannot be read is still reported as class plus status, and a GitHub success reply that is not a JSON object is treated as filed without an issue link.
- `serve --tools` warns about names that are not tools, and exits with status 2 when none of them is. With `--transport stdio`, `--host`, `--port` and `--allow-remote` print a warning that they are ignored when given a non-default value. The HTTP server warns at startup when `NUVEL_MCP_MAX_SESSIONS` is not below `NUVEL_MCP_MAX_CONNECTIONS`.
- HTTP transport: request framing is checked once, before Origin, auth and routing, and every framing refusal closes the connection. Any `Transfer-Encoding` header is refused with `411`; an invalid header line (whitespace before the colon, or an obs-fold continuation line, including one after an empty value), a NUL in any header value, more than one `Content-Length`, a `Content-Length` that is not plain ASCII digits with at most spaces or tabs around them (empty, `+1`, `-0`, `1_0`, non-ASCII digits, VT/FF/NBSP padding), and a body that ends before its `Content-Length` are refused with `400`; a `Content-Length` with more digits than the body cap is refused with `413` without being parsed. Keep-alive continues only after the declared body has been read in full. A connection refused with `503` at the connection cap is drained of its pending request bytes first, so the client reliably reads the `503`. `Expect: 100-continue` no longer gets an interim `100 Continue` before the framing checks, Origin and authentication: the `100` is sent only when an accepted request's body is about to be read, so a refused request gets a single final status.
- Generated ADK agents and the meta-agent require `google-adk>=2.13.0,<3.0.0` (was `>=2.0.0`), and `uv.lock` resolves google-adk 2.13.0. The `LazySkillToolset` rationale in the agent template and its pinning tests were re-verified against 2.13.0.
- ADK knowledge skills updated for google-adk 2.11–2.13: `adk-workflow-graphs` gains a `classifier-routing` reference (`ClassifierNode`, `LlmClassifier`, `TypesafeClassifier`) and covers `@node(require_confirmation=...)` and `abort_signal`; `adk-tool-creation` covers `ModelConsultTool` (with the advisor passed explicitly, since its default is a Gemini model name) and `tool_context.is_aborted`; `adk-org-memory-retrieval` points at ADK's `SqliteMemoryService` and `MongoDbMemoryService`. `adk-agent-patterns`, `adk-workflow-graphs` and `adk-task-delegation` now treat `SequentialAgent` / `LoopAgent` / `ParallelAgent` as deprecated.

### Deprecated

- The `nuvel.mcp` import path; import `nuvel_mcp` instead. Removal not before 0.7.

### Removed

- The capabilities frozen on 2026-11-03: ACP (`nuvel agent create --with-acp`, `nuvel acp serve`, `nuvel/acp/`, the ADK `acp` overlay and `nuvel doctor`'s ACP handshake check), the `buzz` backend and the `anthropic_managed_agents` backend. `--with-acp` and `nuvel acp` are now unknown to the parser, and `nuvel doctor` no longer reports an agent whose requirements name only `anthropic` as `anthropic-managed-agents`. See `docs/experimental.md`.

### Fixed

- `nuvel agent create --framework hermes` and `--framework claude-agent-sdk` crashed with `TypeError: unexpected keyword 'with_litellm'`, because the CLI passed every flag to every backend. Each backend now gets only the flags it declares, and a flag it does not support exits with an error naming the flag and the backend.
- The meta-agent's `run_cli` tool ran any command whose first word was `nuvel`, `git`, `python`, `python3`, `uv`, `pip`, `npm` or `npx`, so the model, or prompt-injected content it read, could run arbitrary code (`python -c …`, `npx <any package>`, `pip install <url>`, `git -c core.pager=…`). It now accepts only fixed command shapes with each argument checked: `nuvel agent create` (no `--output-dir`), `nuvel skills list|search`, `nuvel doctor`, `--help` on those, and read-only `git status|log|diff|show` with no global options and no `--output`, `--ext-diff` or `--no-index`. An optional `cwd` for nuvel commands must resolve inside `AGENTS_OUTPUT_DIR`, and stdout/stderr are capped at 20,000 characters each. git never runs in the model-writable output directory (no `cwd`, and it refuses to run if the server's working directory is inside it), takes no absolute or `~` paths (they made `git diff` fall back to `--no-index` and read any file), runs with `core.fsmonitor=false`, `core.hooksPath=/dev/null` and `safe.bareRepository=explicit`, and ignores system, global and environment-injected git config. `write_file` refuses paths inside `.git` (any case), so the model can't plant git config that runs commands.
- The generated `tests/test_agent.py` never recorded or replayed, so its "replay" tests called the real model, costing money and giving non-deterministic results. It wrote the record/replay config into the session returned by `create_session`, which is a copy, so the Runner never saw it; it omitted the `streaming_mode` ADK 2.10's plugins require; and it imported `App` from `google.adk.app`, which does not exist, so `_run_agent` crashed before running. The config now goes in through `create_session(state=...)` with `"streaming_mode": "none"`, and `App` comes from `google.adk.apps`. `tests/test_record_replay_template.py` scaffolds an agent and runs record and replay with no real model calls.
- Every generated ADK agent failed on its first turn: `MemoryPlugin.before_agent_callback` declared an `invocation_context` parameter that ADK never passes (it passes `agent` and `callback_context`), so the plugin manager aborted the run with a `RuntimeError`. The signature now matches ADK's.
- The recordings and replay plugins in both chains took their directory from the `_adk_recordings_config` / `_adk_replay_config` session-state keys, which any API caller can set when creating or patching a session. A caller could make the server create a directory anywhere it can write and save the full LLM requests (system prompt, injected memory, tool definitions) there. Both plugins are now off unless `NUVEL_RECORD_REPLAY=1`, and drop those keys from the session at the start of each run otherwise. `make dev-ui` and the generated `tests/test_agent.py` turn the flag on for themselves.
- `TracePlugin` kept the current run's trace id, session id, counters and conversation on the plugin instance. With two sessions in flight, one user's model output and tool results were written into the other's JSONL, database rows and `traces/conversations/*.json`. Each run's state is now keyed by invocation. Per-run `total_cost_usd` and peak context in `run_end` were also cumulative since process start; they are now per run. The meta-agent copy is now identical to the template's.
- `SkillCuratorPlugin` (opt-in) mixed concurrent runs into one transcript, so a proposal could quote another user's conversation, and it called the model synchronously inside the event loop, stalling every session for the length of the call. Runs are now kept apart and the call runs in a worker thread.
- `ToolEventsPlugin` kept every tool event and captured base64 image for the life of the process, across all sessions. Events and images now live for the run that produced them, and the SSE queue is registered per session (`set_event_queue(session_id, queue)`, `get_tool_events(invocation_id)`).
- `ResiliencePlugin` rate-limited tool calls with one bucket for the whole server, so one runaway session throttled every user. `TOOL_RATE_LIMIT` / `TOOL_RATE_BURST` now apply per session (at most 10,000 buckets held), and a server-wide bucket every call must also pass (`TOOL_RATE_LIMIT_TOTAL` / `TOOL_RATE_BURST_TOTAL`, default 50/s, burst 200) stops a caller from dodging the limit by opening many sessions.
- `ConsoleLoggerPlugin` mixed concurrent runs' counters, and it and `TracePlugin` / `ToolEventsPlugin` stored tool start times in session state, where they were persisted with the session and collided between parallel calls of the same tool. Timings are now kept in memory per tool call.
- `adk-agent-patterns` showed a `Workflow` in a coordinator's `sub_agents`, which ADK rejects at validation. The skill now passes it as `tools=[workflow]` (ADK wraps it as a `NodeTool`).
- `SkillCuratorPlugin` (both chains) counted a cancelled tool call as a tool failure. google-adk 2.13 calls `on_tool_error_callback` with `asyncio.CancelledError` on cancellation, which `/run_sse` triggers when a client disconnects, so disconnects could push a run over `NUVEL_SKILL_CURATOR_MIN_ERRORS`. Cancellations are now ignored.

### Security

- litellm is capped below 1.106.3 in the root, template and sample-agent requirements (was `<2.0.0`). litellm 1.107.0 was a compromised release; google-adk 2.13 applies the same cap to its own extras. Raise it only after checking the new release is clean.
- The `--with-litellm` proxy image is pinned to `ghcr.io/berriai/litellm:v1.106.2` by tag and digest (was the floating `main-latest`, which would have pulled the compromised 1.107.0 build).

## [0.4.0] - 2026-10-18

### Added

- `nuvel.bots` module — typed Python SDK for Hermes bot lifecycle management (BotClient, SkillManager, FleetDeployer)
- `nuvel bots` CLI — create, list, chat, info, logs, delete, and send messages between bots
- `nuvel bots skills` CLI — list and search skills from the Nuvel Skills Hub
- `nuvel fleet` CLI — deploy, list, status, destroy, and update-vision for multi-bot fleet deployment
- Fleet governance: VISION.md shared constitution, Manager bot with fleet-governance skills, per-bot cron routines
- `acknowledge_halt` tool — agents can recover from halted sessions instead of bricking
- `command_guard` callback — `command_safety.classify()` now wired as a before_tool_callback in generated agents
- 7 enterprise skills in the Nuvel Skills Hub: hr/payroll-processor, customer/triage-agent, ops/inventory-checker, ops/order-processor, audit/log-inspector, fleet/manage, fleet/troubleshoot
- `validate_agent` now compiles every Python file in the agent (syntax only, nothing runs) and reports syntax errors with file and line.
- Public names for embedding nuvel's builder tools in another ADK app: `nuvel.tools.validate_tool.validate_agent_dir` and `nuvel.tools.file_tools.resolve_safe_path`. The old private names stay as aliases.
- Skills MCP server (`nuvel mcp serve`): `record_feedback` and `check_skill_health` tools over a local feedback store, with the same health report embedded in `get_skill`; `get_skill(section=...)` reads one `## ` section; `get_skill` lists `{{ var }}` template placeholders (resolved against `OrgMemoryService` with `--with-org-memory`); a `fence_value` tool for provenance-fencing values; and `--require` gating on a skill's `requires` frontmatter.

### Changed

- Skills MCP server: `propose_improvement`'s local fallback now queues into the feedback store (`--feedback-dir`, else `$NUVEL_FEEDBACK_DIR`, else `~/.nuvel/feedback`) at `feedback-queue.jsonl`, so `check_skill_health` sees queued proposals. `NUVEL_FEEDBACK_QUEUE` is no longer read.

### Fixed

- Migration header in 0002_entity_links.sql now accurately describes the 3 columns it adds (#61)
- THIRD_PARTY.md now ships in the installed wheel (PEP 639 license-files) (#62)
- PLUGIN_INSTANCES parser replaced with AST-based walker — handles .append() and += (#63)
- Added subsystem coverage guard — new packages can't ship without skill references (#64)
- `CostGuardPlugin` kept the running cost on the plugin instance, which a server shares across every session: `session_cost_usd` summed all users, and `COST_GUARD_BUDGET` blocked everyone once the server-wide total passed it. The total now lives in each session's state. Fixed in the meta-agent chain and in the generated-agent template.
- `CostGuardPlugin` and `ContextWindowPlugin` kept the model of the call in flight on the instance, so concurrent sessions could price or size a call against another session's model. The model is now keyed by invocation and agent.
- The meta-agent `CachePlugin` served `read_file`, `list_files` and `validate_agent` results from before a `write_file`, `scaffold_agent` or `install_skill` call for up to five minutes; those tools now clear the session's cache.
- A latched guardrail halt never cleared: the model is short-circuited while latched, so it could never call `acknowledge_halt`, and every later turn in the session came back `[halted: …]`. The halt now stops the turn it fired in, and the user's next message clears it and resets the guard counters. Fixed in `nuvel/guardrails/` and the generated-agent template.
- Scaffolds made from an installed nuvel (PyPI or git) had no `.env.example`, `.dockerignore`, `.gitignore` or `.gitkeep` files, because the `package-data` globs never match a leading dot. Added dotfile patterns and `tests/test_packaging.py`, which checks every template and skill file is covered.
- `plugins/context_windows.json` was missing from the wheel, so an installed `ContextWindowPlugin` had no window sizes.
- `google/gemini-3-flash-preview` had no entry in `pricing.json` or `context_windows.json`, so CostGuard never counted its cost (and a budget never triggered) and ContextWindow reported no percentages for it. Added to the meta-agent and template copies, priced from OpenRouter.

## [0.3.0] - 2026-08-06

### Added

- `--with-acp` — ACP-compatible, CLI-runnable ADK agents ([#48](https://github.com/Folken2/nuvel/pull/48)), extended to honor the editor's `mcpServers` and add an fs bridge ([#49](https://github.com/Folken2/nuvel/pull/49)).
- Long-horizon guardrails, resumability, event compaction, and memory self-improvement for generated agents ([#50](https://github.com/Folken2/nuvel/pull/50)).
- Cron isolation — scoped secrets, a headless tool-approval policy, HITL-gated job creation ([#51](https://github.com/Folken2/nuvel/pull/51)).
- `OrgMemoryService` runner wiring — auto-wired into `run_adk` via `NUVEL_ORG_MEMORY_URI` ([#54](https://github.com/Folken2/nuvel/pull/54)).
- Hybrid RRF retrieval, a zero-LLM knowledge graph, and relational recall for `OrgMemoryService` ([#55](https://github.com/Folken2/nuvel/pull/55)).
- Five new ADK knowledge skills: `adk-long-horizon-guardrails`, `adk-long-horizon-sessions`, `adk-cron-isolation`, `adk-org-memory-retrieval`, and `adk-memory-self-improvement` (marked experimental) — ADK skills 10 → 15; 26 across all three frameworks ([#56](https://github.com/Folken2/nuvel/pull/56)).
- `THIRD_PARTY.md`, crediting [`garrytan/gbrain`](https://github.com/garrytan/gbrain) (MIT, © 2026 Garry Tan) for the org-memory retrieval algorithm designs behind `nuvel/memory/hybrid.py`, `relational.py`, `extraction.py`, and `synthesis.py` — independent Python reimplementations, no source vendored.
- `tests/test_skills_integrity.py` — asserts every skill's referenced reference files exist, skill frontmatter is valid, per-framework skill counts are 15/6/5, every env var the ADK template reads is documented in `.env.example`, and every plugin in `PLUGIN_INSTANCES` is documented in the README's Plugin Chain table.

### Changed

- Documented a 3-tier cache-stable prompt contract in `adk-prompt-engineering` — prompt-prefix stability is a cost decision, previously undocumented.
- Added 18 previously-undocumented environment variables to the generated-agent `.env.example` (compaction/resumability knobs, the skill-curator family, older cache/LLM-retry/color vars).
- Corrected stale counts across `README.md`, `CLAUDE.md`, and `.claude/skills/nuvel/SKILL.md`: skill counts (previously stated as 8/6/5, actually 10 at the time, now 15/6/5), and the generated-agent plugin chain (previously stated as 11, actually 17). The meta-agent's own plugin chain (12, via `PLUGIN_FLAGS`) is now distinguished from the generated-agent chain rather than conflated with it.

### Fixed

- Two reference files promised by skills but never written: `adk-composio-tool-router/references/composio-patterns.md` and `claude-sdk-hooks/references/hook-patterns.md`.
- `adk-composio-tool-router` incorrectly stated that per-tool filtering was impossible and advised provisioning extra Composio identities as a workaround; both `McpToolset(tool_filter=...)` and `ToolRouter.create(tools=/toolkits=/tags=)` support it.

## [0.2.0] - 2026-07-23

76 commits since `v0.1.1`. Highlights, grouped by theme (not exhaustive):

### Added

- ADK 2.0 graph-based agents, plus the references-table convention for skills documenting them ([#36](https://github.com/Folken2/nuvel/pull/36), [#37](https://github.com/Folken2/nuvel/pull/37)).
- `OrgMemoryService` v1 — hierarchical, scope-aware memory ([#39](https://github.com/Folken2/nuvel/pull/39)).
- `ContextWindowPlugin` for live context-window usage tracking ([#42](https://github.com/Folken2/nuvel/pull/42)).
- `nuvel eval` — an online trace scorer ([#35](https://github.com/Folken2/nuvel/pull/35)), later extended with replay A/B (`nuvel eval replay/compare/variants`) ([#41](https://github.com/Folken2/nuvel/pull/41)).
- `nuvel dashboard` — a local Editorial-style command center ([#33](https://github.com/Folken2/nuvel/pull/33)); `nuvel traces` for cross-agent trace inspection, later extended with error-rate surfacing ([#22](https://github.com/Folken2/nuvel/pull/22), [#29](https://github.com/Folken2/nuvel/pull/29)); `nuvel pricing` to sync pricing data from OpenRouter ([#27](https://github.com/Folken2/nuvel/pull/27)); `nuvel doctor` diagnostics ([#10](https://github.com/Folken2/nuvel/pull/10)).
- Scheduled prompts (`nuvel cron`) — service, scheduler, HTTP API, `/cron` slash command ([#17](https://github.com/Folken2/nuvel/pull/17)).
- Unified `AgentHarness` with persistent versioned artifacts ([#45](https://github.com/Folken2/nuvel/pull/45)); ADK Workflows + Task API support, including a workflow-safe scaffolding path and template ([#46](https://github.com/Folken2/nuvel/pull/46)).
- Unified slash-command registry across CLI and channels ([#11](https://github.com/Folken2/nuvel/pull/11)); voice-memo transcription and `/personality` runtime overlay for gateways.
- Gateway multimodal support: inbound/outbound attachments across Slack, Telegram, and Teams, with artifact upload via Composio ([#8](https://github.com/Folken2/nuvel/pull/8)).

### Changed

- Single source of truth for default model IDs ([#32](https://github.com/Folken2/nuvel/pull/32)).

### Fixed

- Wired `artifact_service` and the plugin chain into the gateway `Runner` ([#44](https://github.com/Folken2/nuvel/pull/44)).
- Dropped duplicate `list_skills`/`read_skill` `FunctionTool`s in favor of the built-in `SkillToolset` ([#20](https://github.com/Folken2/nuvel/pull/20)).

This range also includes example-agent work on `outlook-king`/`word-king`/`ppt-king` (Office.js add-ins built on the ADK pattern) and documentation passes covering CLAUDE.md/AGENTS.md, doctor, traces, pricing, and env vars — omitted above as internal/example-scoped rather than user-facing `nuvel-cli` changes.

## [0.1.1] - 2026-05-09

### Changed

- Broadened the PyPI package description to cover all three backends (ADK, Claude Agent SDK, Managed Agents), not just the default.

## [0.1.0] - 2026-05-09

Initial release, published to PyPI as `nuvel-cli`.

[0.3.0]: https://github.com/Folken2/nuvel/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/Folken2/nuvel/compare/v0.1.1...v0.2.0
[0.1.1]: https://github.com/Folken2/nuvel/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/Folken2/nuvel/releases/tag/v0.1.0
