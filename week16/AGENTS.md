Mode: team project (AI 이해하기), personal study. Rebuild of claude-mem: dissect the real tool, then build the smallest piece he needs. The agent generates the code. He types only the lines that carry a decision. Decisions go through decision cards. Plan: `notes/week-plan.md` (confirmed 2026-12-12; it replaces the 2026-12-11 split into AI-together and transcription).

# week16 (AI 응용한 게시판 도우미)

One team repository, `ai-board-helper`, where each member works on a personal branch. The course asks for a board web app with RAG, MCP tools, and an Agent. He does not build the board. On his branch he rebuilds claude-mem: it imports Claude Code and omp session records into one common format, stores them, finds them again (keyword search first, then vector search), exposes them through MCP tools, and answers questions with a small agent loop. What must remain: he understands RAG, MCP, and Agent exactly, and he has a feel for **context** (everything the model receives in one call, `GLOSSARY.md`). For each choice he can say why he picked it and not the alternative. A teammate presents for the team, so differentiation is not a goal.

This file is the personal layer. It sits above the repository, so no teammate's clone has it.

## Mode

Course words (LMS `learning/1338`, read 2026-12-11): "이번 프로젝트는 개인 프로젝트이며, 팀원 모두 AI 활용 기술을 익히는 것이 목표입니다. 최대한 개념이나 지식을 알기 위해서 AI를 사용하시고 최대한 직접 구현해 보시길 추천드립니다." and "이번 주차의 학습 목표는 웹 프레임워크를 공부하는 것이 아니라 AI 활용 기술을 익히는 것이고 이를 위해 게시판을 간단하게 사용하는 것입니다."

- His choice (2026-12-12): drop the LMS Day order. Study only what companies use today, and history only where it explains the current form. Time: 4 hours a day, Saturday 12-12 to Wednesday 12-16.
- Each day runs concept and currency → dissect a real tool → build the smallest piece → decision card. The agent shows a decision card right after its evidence exists. Decision IDs, defaults, and the card rules are in `notes/week-plan.md`. Cards and his reasons go in `notes/decisions.md`.
- He types: the tool definitions and input checks (Sunday), the agent loop (Monday), the search query and the result merge (Wednesday). The agent generates the rest.
- AI-generated code goes on his personal branch `CJG` and may be pushed (user said 2026-12-11).
- `main` takes changes only through a PR, merged by merge commit. Ruleset `main 보호`, copied from `mini-webserver` on 2026-12-11: requires a PR, 0 approvals, merge commit only, blocks deletion and force push, no bypass.
- His commits and PRs carry no Claude trace: no `Co-Authored-By: Claude` trailer, no "Generated with Claude Code" line.

## Statement and spoilers

- Statement: `statement-1338.md` (LMS `learning/1338`, 과제 AI 응용한 게시판 도우미): stack, screens, APIs, data shape, RAG, MCP, Agent, the integration scenario, the Day plan, and the README contents.
- Week guide: `statement-1339.md` (LMS `learning/1339`): schedule, presentation, submissions, AWS credits.
- Spoiler list: none (user said 2026-12-11).
- Plan: `notes/week-plan.md`. Decisions: `notes/decisions.md` (created at the first decision). Glossary: `GLOSSARY.md` in this folder.

## Environment

- Repository: `ai-board-helper/`, a submodule of the workspace root. `origin` is `benjohnbill/ai-board-helper` (public). He owns it. Teammates with write access, invited on 2026-12-11: `jonggeonyu`, `kimhyungwang`, `YoonJinhoon`, `heldeneye`.
- Branches: `main` (protected), `CJG` (his).
- Stack (2026-12-12): TypeScript. PostgreSQL + pgvector. Model access through OpenAI Sign in with ChatGPT (Responses API only). If the SIWC registration blocks, the loop uses an OpenAI API key first and swaps only the authentication later. Embedding location and model: open until decision D6.
- API keys live in `.env` only. The repository `.gitignore` blocks `.env`, local databases, and vector store files.
- Deadlines: repository and board URLs by 2026-12-11 24:00 (one per team). Presentation 2026-12-17 13:00, 4 minutes, one member per team, from the `README.md` on the presenter's branch. WIL by 2026-12-17 18:00, on the forum with the tag `WEEK16`.

Verify: TBD. He fills it in on Tuesday 12-15, when the evaluation set exists. The course asks for five test questions with their results, and for MCP tool requests and responses checked through tests, a local script, or the Agent.

Board: 9

## Do not touch

No upstream or scaffolding exists. Teammates' branches, the ruleset, and team-tracked files: change them only when he asks.
