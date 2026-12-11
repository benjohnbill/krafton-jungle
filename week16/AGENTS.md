Mode: team project (AI 이해하기), half personal. Split by learning target (user said 2026-12-11): AI-together (`../docs/ai-together-mode.md`) for the board web app, transcription (`../docs/transcription-mode.md`) for RAG, MCP, and the Agent.

# week16 (AI 응용한 게시판 도우미)

One team repository, `ai-board-helper`, where each member builds their own AI board helper on a personal branch. A small board web app with posts and comments carries three AI features: RAG over the posts, at least three MCP tools, and an Agent that chooses tools. What must remain: he can explain, in his own words, how post data feeds each feature. RAG: question → retrieval of chunks → context → answer with sources, or "not enough evidence". MCP: tool → input check → error response → call log. Agent: request → request type → tool choice → loop limit → final answer with the tools it used. A polished board is not a goal.

This file is the personal layer. It sits above the repository, so no teammate's clone has it.

## Mode

Course words (LMS `learning/1338`, read 2026-12-11): "이번 프로젝트는 개인 프로젝트이며, 팀원 모두 AI 활용 기술을 익히는 것이 목표입니다. 최대한 개념이나 지식을 알기 위해서 AI를 사용하시고 최대한 직접 구현해 보시길 추천드립니다." and "이번 주차의 학습 목표는 웹 프레임워크를 공부하는 것이 아니라 AI 활용 기술을 익히는 것이고 이를 위해 게시판을 간단하게 사용하는 것입니다."

- His choice (2026-12-11): split the week by learning target. The board (Day 1: list, detail, write, and comment APIs and screens, and the seed data) is not the learning target, so the agent may generate it (AI-together). RAG, the MCP tools, and the Agent (Day 2 to Day 5) are the learning target: the agent generates, he types the code and questions it (transcription).
- AI-generated code goes on his personal branch `CJG` and may be pushed (user said 2026-12-11).
- `main` takes changes only through a PR, merged by merge commit. Ruleset `main 보호`, copied from `mini-webserver` on 2026-12-11: requires a PR, 0 approvals, merge commit only, blocks deletion and force push, no bypass.
- His commits and PRs carry no Claude trace: no `Co-Authored-By: Claude` trailer, no "Generated with Claude Code" line.

## Statement and spoilers

- Statement: `statement-1338.md` (LMS `learning/1338`, 과제 AI 응용한 게시판 도우미): stack, screens, APIs, data shape, RAG, MCP, Agent, the integration scenario, the Day plan, and the README contents.
- Week guide: `statement-1339.md` (LMS `learning/1339`): schedule, presentation, submissions, AWS credits.
- Spoiler list: none (user said 2026-12-11).
- Sheets (transcription stages RAG, MCP, Agent): `notes/sheets/<stage>/<stage-title>.md`. Glossary: `GLOSSARY.md` in this folder.

## Environment

- Repository: `ai-board-helper/`, a submodule of the workspace root. `origin` is `benjohnbill/ai-board-helper` (public). He owns it. Teammates with write access, invited on 2026-12-11: `jonggeonyu`, `kimhyungwang`, `YoonJinhoon`, `heldeneye`.
- Branches: `main` (protected), `CJG` (his).
- Stack: TBD. The course default is HTML, CSS, and JavaScript with `fetch`; Flask; one of MongoDB, PostgreSQL, MySQL, MariaDB, or SQLite; an LLM API; a vector store (Chroma, FAISS, Atlas Vector Search, pgvector, or a plain vector search). The course asks not to learn a new web framework this week.
- API keys live in `.env` only. The repository `.gitignore` blocks `.env`, local databases, and vector store files.
- Deadlines: repository and board URLs by 2026-12-11 24:00 (one per team). Presentation 2026-12-17 13:00, 4 minutes, one member per team, from the `README.md` on the presenter's branch. WIL by 2026-12-17 18:00, on the forum with the tag `WEEK16`.

Verify: TBD. He fills it in after he chooses the stack. The course asks for five test questions with their results, and for MCP tool requests and responses checked through tests, a local script, or the Agent.

Board: 9

## Do not touch

No upstream or scaffolding exists. Teammates' branches, the ruleset, and team-tracked files: change them only when he asks.
