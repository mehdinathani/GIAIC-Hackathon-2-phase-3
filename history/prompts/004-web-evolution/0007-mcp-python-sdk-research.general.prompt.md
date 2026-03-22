---
id: 0007
title: MCP Python SDK Research
stage: general
date: 2026-03-22
surface: agent
model: claude-sonnet-4-6
feature: 004-web-evolution
branch: 004-web-evolution
user: user
command: research
labels: ["mcp", "python-sdk", "fastapi", "tools"]
links:
  spec: null
  ticket: null
  adr: null
  pr: null
files:
tests:
---

## Prompt

Research the official MCP (Model Context Protocol) Python SDK. I need:

1. How to define MCP tools in Python (decorators, schemas)
2. How to create an MCP server that can be used in-process (not as a separate server process)
3. How to integrate MCP tool definitions with a FastAPI application
4. The package name on PyPI and import paths

Use WebSearch and WebFetch to find the latest documentation. Focus on how to define tools and call them programmatically (not via stdio transport). Return concrete code examples.

## Response snapshot

Researched MCP Python SDK ecosystem. Key findings:
- **Official SDK**: `pip install "mcp[cli]"` -- imports from `mcp.server.fastmcp` (FastMCP 1.0 built-in)
- **Standalone FastMCP 2+/3+**: `pip install fastmcp` -- imports from `fastmcp`
- **FastAPI bridge**: `pip install fastapi-mcp` -- auto-exposes endpoints as MCP tools via ASGI
- Tools defined with `@mcp.tool()` decorator; type hints generate JSON schema automatically
- In-process calling: `Client(server_instance)` from fastmcp -- no stdio/network needed
- FastAPI integration: three approaches (fastapi-mcp ASGI mount, FastMCP.from_fastapi(), or manual shared service layer)

## Outcome

- Impact: Research complete, actionable code examples provided for all four questions
- Tests: N/A (research only)
- Files: N/A (no code changes)
- Next prompts: Implement MCP tool definitions for todo app, integrate with FastAPI backend
- Reflection: FastMCP ecosystem is split between official SDK (v1) and standalone FastMCP (v2/3). For new projects, fastmcp standalone or fastapi-mcp provide the best DX.

## Evaluation notes (flywheel)

- Failure modes observed: WebFetch was denied on first attempt; succeeded on retry
- Graders run and results (PASS/FAIL): N/A
- Prompt variant (if applicable): N/A
- Next experiment (smallest change to try): N/A
