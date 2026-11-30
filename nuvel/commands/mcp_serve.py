"""``nuvel mcp serve`` — start the Nuvel Skills MCP server.

Serves a skills hub (a directory with ``index.json`` and
``<theme>/<name>/SKILL.md`` files) to MCP clients over stdio (default) or HTTP
(``--transport http``: Streamable HTTP on ``/mcp`` plus legacy SSE on ``/sse``,
gated by OAuth 2.1). ``nuvel mcp client`` and ``nuvel mcp token`` manage the
OAuth store; ``nuvel mcp db`` manages the Postgres database; ``nuvel mcp clients``
labels OAuth clients. Every flag and command comes from :mod:`nuvel_mcp.cli`, so
``nuvel mcp …`` and ``nuvel-mcp …`` stay identical. Stdlib only, so it runs
without the framework's heavier agent dependencies.
"""

from __future__ import annotations

import argparse

from nuvel_mcp.cli import (
    add_db_commands,
    add_insight_commands,
    add_oauth_commands,
    add_serve_arguments,
    run_serve,
)


def register(subparsers: argparse._SubParsersAction) -> None:
    """Register the `mcp` subcommand tree."""
    p = subparsers.add_parser(
        "mcp",
        help="Serve Nuvel Skills to MCP clients.",
    )
    sub = p.add_subparsers(dest="mcp_command", required=True)

    p_serve = sub.add_parser(
        "serve",
        help="Start the Nuvel Skills MCP server (stdio or HTTP).",
        description=(
            "Start an MCP server (stdio by default, Streamable HTTP with "
            "--transport http, gated by OAuth 2.1) that exposes a skills hub as MCP "
            "resources (skill://{theme}/{name}/SKILL.md) and six tools: "
            "find_skills (search the hub, or list themes and the catalogue), "
            "read_skill (a SKILL.md or one section), browse_skills (the skill "
            "browser), record (content-free run traces, page visits and "
            "recipes), skill_health (a skill's runs and feedback) and "
            "suggest_fix (what went wrong with a skill and how to fix it). "
            "On stdio suggest_fix writes the local feedback store "
            "(<feedback-dir>) and proposes a fix as a GitHub issue when "
            "GITHUB_TOKEN is set, otherwise to NUVEL_FEEDBACK_URL, otherwise "
            "to <feedback-dir>/feedback-queue.jsonl. Over HTTP suggestions "
            "are kept for the operator only."
        ),
    )
    add_serve_arguments(p_serve)
    p_serve.set_defaults(func=_cmd_mcp_serve)
    add_oauth_commands(sub)
    add_db_commands(sub)
    add_insight_commands(sub)


def _cmd_mcp_serve(args: argparse.Namespace) -> int:
    return run_serve(args)
