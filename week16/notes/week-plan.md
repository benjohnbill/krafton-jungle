---
role: week16 공부 계획. 2026-12-11–12 grilling의 결과
status: 확정 (2026-12-12). week16 AGENTS.md의 Mode와 Stack이 이 문서를 따른다
---

# Week16 study plan

## Goal

RAG, MCP, Agent를 정확히 이해하고, **context**(모델 호출 한 번에 들어가는 것 전부, GLOSSARY.md)를 다룰 직관을 얻는다. 발표는 팀원이 하므로 차별점은 목표가 아니다. 공부 대상은 claude-mem을 직접 다시 만드는 일이다. 회사들이 실제로 쓰는 방식만 다루고, 역사는 지금 모양을 설명하는 한 단계만 본다.

시간은 토(12-12)부터 수(12-16)까지 하루 4시간, 총 20시간이다. 화요일은 AWS 특강 8시간과 겹친다. 목요일은 공부 시간이 없고, WIL 마감(18:00)만 있다.

## Settled

| Decision | 선택 | 근거 |
|---|---|---|
| Lens | context 중심 | 세 기술 모두 모델이 보는 context를 만드는 방법이다 |
| Method | 실제 도구 해부 → 필요한 가장 작은 조각만 구현 | 회사에서 안 쓰는 연습에 시간을 쓰지 않는다 |
| Product | claude-mem 재구현. 기록 쪽 공통 형식 + 읽기 쪽 MCP | 오라버니가 매일 쓰는 도구라 결과가 맞는지 직접 판단할 수 있다 |
| Order | MCP → Agent → RAG. 검색은 키워드 → 벡터 | 앞 기술이 막히는 지점에서 다음 기술이 필요해진다 |
| Model access | OpenAI Sign in with ChatGPT (SIWC) | 구독제 연동의 유일한 공식 경로. Responses API만 열린다 |
| Framework | LangChain, LangGraph는 제품 필요로 판단한다 | 필요 목록 → 문서 대조 → 결정 기록. 판단이 안 서는 필요만 작게 시험한다 |
| Language | TypeScript | 해부할 참고 코드(claude-mem, pi, omp)가 모두 TypeScript다 |
| Store | PostgreSQL + pgvector | 키워드와 벡터를 SQL DB 하나에서 한다. claude-mem server 방식과 같은 구조다 |
| Capture v1 | Claude Code + omp 기존 기록 일괄 가져오기 | 형식이 다른 두 에이전트로 공통 형식을 시험한다 |
| LMS (CJG) | 재구현을 올리고 README 첫머리에 과제와의 대응을 적는다 | 공부 결과가 곧 제출물이다 |
| Typing | agent가 생성하고, 오라버니는 판단이 들어간 핵심만 친다. 일: tool 정의와 입력 검증. 월: 루프. 수: 검색 질의와 결과 합치기 | 20시간 안에서 판단이 들어간 줄에 손을 쓴다 |
| SIWC fallback | 토요일에 등록이 막히면 월요일 루프는 OpenAI API key로 먼저 돌리고, 등록이 풀리면 인증만 SIWC로 바꾼다 | 둘 다 같은 Responses API라 인증 한 군데만 바뀐다 |

## Daily blocks

각 날은 같은 순서로 간다: 개념과 업계 현황 → 실제 도구 해부 → 가장 작은 구현 → 결정 기록. 결정 기록의 이유 칸은 오라버니가 쓴다. 코치가 "왜 이걸 골랐어요?"라고 물을 때 그대로 답할 수 있는 문장이 기준이다.

| Day | Concept and currency | Dissect | Build | Decision point |
|---|---|---|---|---|
| 토 12-12 | context 한 번의 구성 (1h) | claude-mem 관측 하나와 그 원본 tool 사용 비교 | PostgreSQL(Docker), 공통 이벤트 형식, Claude Code·omp 기록 가져오기 (2h) | D1 공통 이벤트 형식 (0.5h). SIWC 등록 확인 (0.5h) |
| 일 12-13 | function calling과 MCP의 차이, MCP의 한 단계 역사 (1h) | claude-mem 3단 tool, understand-anything 서버 안내문, tool 정의가 차지하는 토큰 (1h) | TS MCP 서버: search(키워드), timeline, get. 입력 검증, 오류 응답, 호출 로그. Claude Code와 omp에 연결 (1.5h) | D2 tool을 몇 단계로 나눌까 (0.5h) |
| 월 12-14 | workflow와 agent의 차이, 루프 멈춤 조건 (1h) | pi-agent-core 루프(while 두 겹), 87줄 최소 하네스 (1h) | SIWC Responses API + MCP client로 100줄 안팎 루프 (1.5h) | D3 내 루프를 어디에 둘까 (0.5h) |
| 화 12-15 | 제품 필요 목록 → LangChain·LangGraph 대조 (1.5h) | — | 평가 질문 캐기: 내 실제 프롬프트에서 40개 후보, 정답 표시. LongMemEval_S 50개 준비 (2.5h) | D4 프레임워크 사용 여부, D5 평가 규모 |
| 수 12-16 | 키워드, 벡터, 혼합, grep 검색. embedding 위치의 세 갈래. 한국어 검색 문제 (1h) | — | 로컬 다국어 embedding + pgvector + 혼합 검색, 평가 실행 (2h) | D6 embedding 위치, D7 검색 단위, D8 기본 검색 방식. CJG README (1h) |

## Decision protocol

2026-12-12에 정했다.

- **꺼내는 때.** agent가 근거가 생긴 직후에 결정 카드를 먼저 꺼낸다. 개념으로 정하는 결정(D2, D4)은 개념 설명 직후에 꺼낸다. 측정으로 정하는 결정(D6, D7, D8)은 구현이나 평가 직후에 꺼낸다.
- **카드 내용.** 선택지마다 무엇이 바뀌는지, 오라버니 데이터에서 나온 실제 예, 코치에게 할 답안 초안이 들어간다. 오라버니는 고르고, 이유를 자기 말로 한두 문장 쓴다. 카드 하나에 15–20분을 쓴다.
- **판단이 안 설 때.** 설명은 한 번만 더 한다. 그래도 판단이 안 서면 임시 기본값으로 가고 "보류: 근거 부족"으로 적는다. 보류한 결정은 수요일 마지막 시간에 한 번 다시 본다.
- **작은 결정.** Docker 설정, 폴더 구조, 패키지 버전처럼 공부와 관계없는 결정은 agent가 정하고 기록에 한 줄 남긴다. 오라버니가 나중에 뒤집을 수 있다.
- **기록 위치.** `notes/decisions.md`에 카드와 오라버니의 이유를 남긴다. 파일은 첫 결정 때 만든다. CJG README의 "설계 결정" 절에 요약해 올리고, 그 요약이 과제 README의 "구현하며 배운 점"이 된다.

## Decision points

판단할 근거가 생기는 날에 정한다. 그 전에는 임시 기본값으로 진행한다.

| ID | 질문 | 근거가 생기는 때 | 임시 기본값 |
|---|---|---|---|
| D0 | 왜 PostgreSQL + pgvector인가 (초반에 이유 없이 정함) | 수: 검색 개념을 익힌 뒤 | PostgreSQL + pgvector |
| D1 | 두 에이전트 기록을 어떤 공통 형식으로 받는가 | 토: 두 형식을 나란히 본 뒤 | 턴 단위(프롬프트, 답변, tool 이름과 경로) |
| D2 | MCP tool을 몇 단계로 나누는가 | 일: claude-mem 3단 구조 해부 뒤 | search → timeline → get |
| D3 | 내 Agent 루프를 어디에 두는가 | 월: 루프를 한 번 돌린 뒤 | CLI. 웹이면 화면은 agent가 생성한다 |
| D4 | LangChain·LangGraph를 쓰는가 | 화: 필요 목록 대조 뒤 | 쓰지 않음 |
| D5 | 평가 규모 | 화: 질문을 캐 본 뒤 | 내 질문 40 + LongMemEval_S 50, 검색만 평가 |
| D6 | embedding을 어디서 만드는가 | 수: 개념과 측정 뒤 | 로컬 다국어 모델 + 바깥 worker |
| D7 | 검색 단위 | 수: 평가 뒤 | 지난 기록은 턴 글, 새 기록은 관측 |
| D8 | 기본 검색 방식 | 수: 평가 뒤 | 키워드 |

## Risks

- 20시간에 가져오기, MCP 서버, 루프, 평가, embedding이 모두 들어 있어 빠듯하다. 밀리면 수요일의 혼합 검색과 LongMemEval을 먼저 뺀다.
- 결정 카드 9개(D0–D8)에 2.5–3시간이 든다. 계획에 잡힌 하루 0.5시간보다 1시간쯤 많다. 그 1시간은 구현 시간에서 빠진다.
- 기록 3GB 중 tool 결과가 대부분이다(Claude Code 기준 323M자 중). 원문 전체 embedding은 하지 않는다.
- 한국어 키워드 검색: PostgreSQL 기본 전문 검색에는 한국어 형태소 분석기가 없다.
- SIWC OAuth client 등록 조건은 아직 확인하지 않았다. 토요일 첫 0.5시간에 확인한다.
