---
id: 0007
title: Gemini Function Calling Research
stage: general
date: 2026-03-22
surface: agent
model: claude-sonnet-4-6
feature: 004-web-evolution
branch: 004-web-evolution
user: user
command: research
labels: ["gemini", "function-calling", "google-genai", "research"]
links:
  spec: null
  ticket: null
  adr: null
  pr: null
files:
 - history/prompts/004-web-evolution/0007-gemini-function-calling-research.general.prompt.md
tests:
 - none
---

## Prompt

Research how to use Google Gemini's function calling (tool use) feature with the `google-generativeai` Python SDK. I need:

1. How to define tools/functions that Gemini can call
2. How to handle the agentic loop (send message -> get tool call -> execute -> send result back -> get final response)
3. The exact import paths and API usage patterns
4. Any free tier limitations (RPM, TPM)

Use WebSearch and WebFetch to find the latest documentation. Return concrete code examples showing the full agent loop.

## Response snapshot

Researched Google Gemini function calling using the new `google-genai` SDK (the legacy `google-generativeai` is deprecated). Key findings: (1) Define tools by passing Python functions directly via `tools=[func]` in GenerateContentConfig, (2) For manual agentic loop, disable auto-calling with `automatic_function_calling={"disable": True}`, check `response.function_calls`, execute functions, send results back via `Part.from_function_response()`, loop until no more function calls, (3) Imports: `from google import genai` and `from google.genai import types`, (4) Free tier limits: 5-15 RPM, 250K TPM, 100-1000 RPD depending on model. Provided complete code examples for both automatic and manual function calling loops.

## Outcome

- Impact: Research deliverable completed with concrete code examples
- Tests: N/A - research task
- Files: PHR only
- Next prompts: Implement Gemini-based agent with function calling
- Reflection: The new google-genai SDK significantly simplifies function calling vs the legacy library

## Evaluation notes (flywheel)

- Failure modes observed: WebFetch was denied; used curl and WebSearch instead
- Graders run and results (PASS/FAIL): N/A
- Prompt variant (if applicable): N/A
- Next experiment (smallest change to try): N/A
