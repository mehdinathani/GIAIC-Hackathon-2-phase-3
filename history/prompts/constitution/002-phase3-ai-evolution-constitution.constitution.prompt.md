---
id: 002
title: Phase III AI Evolution Constitution
stage: constitution
date: 2026-03-22
surface: agent
model: claude-sonnet-4-6
feature: 005-ai-evolution
branch: 004-web-evolution
user: human
command: /sp.constitution
labels: ["constitution", "phase3", "mcp", "gemini", "ai-evolution"]
links:
  spec: null
  ticket: null
  adr: null
  pr: null
files:
  - .specify/memory/constitution.md
  - CLAUDE.md
tests:
  - null
---

## Prompt

# Phase III Constitution: AI-Powered Evolution (Gemini Edition)

## Core Principles
1. **Model Context Protocol (MCP) First**: All backend task operations must be exposed as MCP Tools. This ensures the app is model-agnostic and ready for any LLM (Gemini or OpenAI).
2. **Agentic Tool-Use**: The AI must not just "chat"; it must actively manage the state by invoking MCP tools based on user intent.
3. **Stateless Backend / Stateful DB**: The FastAPI server must remain stateless. All conversation history (Messages/Context) must be persisted in Neon DB.
4. **Token Efficiency**: Since we are using Gemini's Free Quota, the system must optimize context windows by summarizing old conversations.

## Tech Stack
- **AI Model**: Google Gemini 1.5 Flash (Free Tier).
- **Protocol**: Official MCP SDK (Python).
- **Framework**: OpenAI Agents SDK (configured via OpenAI-compatible proxy) OR Gemini Python SDK structured as an Agent.
- **Frontend**: Next.js + OpenAI ChatKit (UI only).
- **Database**: Neon DB (SQLModel).

## Governance
- **Data Privacy**: Tools must strictly enforce `user_id` filtering. The AI can never see Task A if it belongs to User B.

## Response snapshot

Constitution updated from v1.0.0 to v2.0.0 (MAJOR bump). Four new/redefined principles: MCP-First Architecture, Agentic Tool-Use, Stateless Backend / Stateful DB, Token Efficiency & Context Management. Technology stack expanded with AI Model & Protocol section (Gemini 1.5 Flash, MCP SDK, OpenAI ChatKit). All templates verified compatible. CLAUDE.md updated with new tech stack entries.

## Outcome

- ✅ Impact: Constitution v2.0.0 ratified with Phase III AI principles
- 🧪 Tests: N/A (documentation change)
- 📁 Files: .specify/memory/constitution.md, CLAUDE.md
- 🔁 Next prompts: /sp.specify for Phase III feature spec, /sp.adr for MCP architecture decision
- 🧠 Reflection: MAJOR version bump justified by fundamental principle additions (MCP-First, Agentic Tool-Use)

## Evaluation notes (flywheel)

- Failure modes observed: None
- Graders run and results (PASS/FAIL): N/A
- Prompt variant (if applicable): N/A
- Next experiment (smallest change to try): N/A
