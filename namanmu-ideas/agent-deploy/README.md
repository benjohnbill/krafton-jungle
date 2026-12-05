---
scope: 나만무 아이디어 조사 — 에이전트 중심 셀프호스팅 배포 플랫폼
role: 결론과 팀 회의용 결정 질문. 근거는 01–04 문서에 있다
updated: 2026-12-06
sources_checked: 2026-12-06
---

# agent-deploy: research summary

조사 설계는 [00-design.md](00-design.md)에 있다. 이 문서는 결론만 모은다. 모든 사실 주장은 01–04 문서의 출처를 따른다. `[INFERENCE]`는 조사자의 추론이다.

## Verdict

**아이디어는 접지 않는다. 핵심 문장은 바꿔야 한다.**

- 원래 문장 "에이전트가 프로토콜로 셀프호스팅 서버에 쉽게 배포한다"는 이미 있는 제품으로 실현된다. Coolify에 Claude Code를 MCP로 붙이면 같은 결과가 나온다. kill criteria 두 개 모두 이 수준에서 부분 충족이다.
- 비어 있는 자리는 그 위 계층이다. 수정한 핵심 문장은 아래와 같다.

> 사용자의 목적(용도, 예산, 트래픽)을 받아 **비용이 보이는 배포 계획**을 세우고, **플랫폼이 강제하는 사람 승인**을 거쳐 사용자 서버에 적용한다. 결과물은 **플랫폼 없이도 도는 표준 파일**로 남는다.

## Key findings

### 1. 셀프호스팅 + 에이전트 배포는 이미 있다

| Product | 에이전트 기능 | 시점 | 근거 |
|---|---|---|---|
| Coolify | 코어 내장 MCP 서버(`/mcp`), 도구 84개, 능력별 토큰, 파괴적 작업 `confirm=true` | v4.1.0 (2026-05-18)부터 확인 | [01](01-self-hosted-paas.md), [03](03-agent-deploy-cases.md) |
| Dokploy | 공식 `@dokploy/mcp`, OpenAPI에서 생성한 도구 508개. AI Assistant가 자연어 설명을 Compose 후보 최대 3개로 바꾼다 | v0.29.0 (2026-04-17) | [01](01-self-hosted-paas.md) |
| Easypanel (closed source) | 원격 MCP 내장 | — | [01](01-self-hosted-paas.md) |
| 호스팅 PaaS 8사 | Vercel, Netlify, Render, Railway, Fly.io, Cloudflare, Heroku, DigitalOcean 모두 공식 MCP | — | [03](03-agent-deploy-cases.md) |
| 중간 지대 | Zeabur, Defang, Hostinger, Encore가 사용자 소유 인프라 위에 에이전트 배포를 제공 | 2026년 급증 | [03](03-agent-deploy-cases.md) |
| 소형 시도 | agentic-hosting, Better-PaaS, Nerdit, vibe-deploy 등. 대부분 2026년 시작, stars 수십 이하 | — | [01](01-self-hosted-paas.md), [03](03-agent-deploy-cases.md) |

### 2. 비어 있는 자리

아래 네 가지를 결합한 제품은 찾지 못했다 [01](01-self-hosted-paas.md), [03](03-agent-deploy-cases.md).

| Angle | 현재 상태 |
|---|---|
| 목적 → 배포 계획 (앱 + DB + 도메인 + 리소스) | Dokploy AI Assistant는 공개 이미지만 다루고 사용자 코드 빌드(`build:`)를 금지한다. 사용자 앱 + 의존 서비스를 목적에서 설계하는 제품은 없다 |
| 계획 → 비용 추정 → 승인 → 적용 (plan/apply) | 셀프호스팅 PaaS는 모두 즉시 실행형이다. Render Blueprint, Railway staged changes, Terraform/Pulumi만 비슷하다 |
| 에이전트용 소수 의도 수준 도구 | Dokploy는 API 미러링 508개. 커뮤니티가 컨텍스트 비용을 줄이려 게이트웨이를 따로 만든다 |
| Exit 보장 (표준 산출물 + 엔진 중립) | 각 제품은 자기 엔진에 묶인다. "Exit을 계약으로 보장"하는 제품은 없다 |

Coolify MCP의 `deploy` 도구가 배포 큐를 우회해 롤링 업데이트끼리 컨테이너를 지운 버그가 있었다 [03](03-agent-deploy-cases.md). 사람 UI용 API를 그대로 에이전트에게 준 구조의 한계를 보여 주는 사례다 `[INFERENCE]`.

### 3. 프로토콜: A2A, AG-UI 지원은 차별점이 아니다

[02](02-agent-protocols.md)의 결론이다.

- 사용자가 이미 쓰는 코딩 에이전트가 배포하는 모델(BYO agent)에서는 **MCP 하나로** 도구 호출, 진행 상황, 승인(elicitation), 대화 안 UI(MCP Apps)를 모두 다룬다.
- A2A는 플랫폼이 **자체 배포 에이전트**를 운영할 때만 의미가 있다. 코딩 에이전트의 A2A 네이티브 지원도 아직 얇다.
- AG-UI는 "플랫폼의 에이전트 ↔ 플랫폼의 웹 화면" 프로토콜이다. Claude Code나 Cursor에 있는 사용자에게는 닿지 않는다.
- 차별점은 프로토콜 개수가 아니라 **MCP 안의 설계**에서 나온다: 의도 수준 도구, 서버 측 승인 강제, 장기 실행 배포 UX.
- 승인 보장 수준: tool annotations는 힌트일 뿐이다. elicitation form mode는 클라이언트 hook으로 자동 응답될 수 있다. **플랫폼 서버가 승인 없는 작업을 거부**하고, URL mode로 인증된 승인 페이지에 보내는 방식만 강하다. 비밀값은 스펙상 URL mode로만 받아야 한다.

| 5주 범위 | 대상 |
|---|---|
| Must | MCP 서버(의도 수준 도구 5–10개), `deployment_id` + 상태·로그 도구, 서버 측 승인 강제 + elicitation + URL mode 폴백 |
| Nice | MCP Tasks extension, MCP Apps 배포 카드, `llms.txt` + Agent Skill |
| Skip | A2A, AG-UI, OAuth 2.1 인증 서버. 단 "자체 에이전트가 빌드 실패를 고친다"를 핵심으로 삼으면 A2A와 AG-UI 중 하나만 Nice로 올린다 |

### 4. 직접 구현 범위

[04](04-build-scope.md)의 추정이다. 4명 × 5주, 구현 가용량 약 15 person-weeks(pw), AI 코딩 도구 적극 사용을 가정했다. 수치는 모두 `[INFERENCE]`다.

| Stage | Effort (pw) | 5주 적합 | Depth | Differentiation |
|---|---|---|---|---|
| 0: 에이전트 계층 + 엔진 adapter | 7–10 | 여유 | 프로토콜·도구 설계. 인프라 깊이는 얕다 | 중간 이하 (가설 "높음"에서 하향) |
| 1: + 컨테이너 생명주기, 라우팅, 상태, 로그, 롤백 (Docker Engine API + Traefik + Railpack) | 11.5–15.5 | 빠듯하지만 가능 | 컨테이너, 네트워크, 무중단 교체, 상태 기계, 롤백 | 중간–높음 (가설 "중간"에서 상향). 엔진 API를 처음부터 plan/apply 분리로 설계할 수 있다 |
| 2: + 자체 빌드 파이프라인 | 14–19 | 프레임워크 1–2개로 좁혀야 가능 | 이미지 레이어, BuildKit | 중간 |
| 3: + 자체 프록시와 ACME | 17–28 | 불가 | TLS, ACME | 낮음 |

참고 규모: Dokploy `packages/server` 158,820줄, Coolify `ApplicationDeploymentJob.php` 한 파일 7,536줄, CapRover backend `src/` 21,357줄. 숨은 비용은 보안이다. Dokploy는 security advisory 135건, Coolify는 79건이고 상당수가 command injection과 RCE다. Docker socket 접근은 호스트 root와 같다. 5주 MVP는 **단일 사용자, 단일 서버**로 범위를 고정하고 multi-tenancy는 비목표로 둔다.

빌드는 Railpack에 맡긴다. Nixpacks는 공식 유지보수 모드이고 Railpack을 권한다. `railpack prepare --plan-out`이 JSON 빌드 계획을 내놓아서, 에이전트가 읽고 고치는 흐름을 자체 빌더 없이 만들 수 있다.

### 5. 엔진 후보

| Engine | Stage 0 엔진으로서 | 이유 |
|---|---|---|
| Coolify | 1순위 `[INFERENCE]` | 전체 Apache-2.0. 앱마다 표준 `docker-compose.yaml`이 남고 엔진 제거 후에도 컨테이너가 돈다. 에이전트용 권한 모델이 가장 성숙했다. 내부가 PHP지만 adapter는 HTTP API만 쓰므로 문제가 작다 |
| Dokploy | 2순위 | TypeScript라 Stage 1 참고 구현으로 읽기 좋고 API가 가장 넓다. Swarm 의존, 공식 제거 절차의 볼륨 삭제, `/proprietary` 폴더(DSAL)가 감점이다 |
| CapRover | 부적합 | scoped API key 없음, 롤백 endpoint 없음, 비공식 API. 단 구조가 단순해 Stage 1 학습 교재로는 좋다 |

## Design revisions

조사 결과로 [00-design.md](00-design.md)의 가설을 아래처럼 고친다. 00-design.md는 승인 당시 기록으로 둔다.

| 항목 | 00-design 가설 | 수정 |
|---|---|---|
| 핵심 문장 | 에이전트가 프로토콜로 쉽게 배포 | 목적 → 비용이 보이는 계획 → 플랫폼이 강제하는 승인 → 적용 → 표준 산출물 |
| Agent choice 자유의 출처 | MCP, A2A, AG-UI 지원 | MCP + 에이전트가 읽는 문서(`llms.txt`, Agent Skill) |
| 세 번째 자유 | 없음 | **Engine choice**: 엔진 adapter로 Coolify, Dokploy, 자체 엔진을 바꿔 끼운다 [01](01-self-hosted-paas.md) `[INFERENCE]` |
| Stage 0 Differentiation | 높음 | 중간 이하 |
| Stage 1 Differentiation | 중간 | 중간–높음 |
| Q2 역할 가설 | MCP = 호출, A2A = 에이전트 협업, AG-UI = 사용자 화면 | 정의는 맞다. BYO agent 모델에서는 MCP가 거의 전부를 맡고, A2A와 AG-UI는 플랫폼 자체 에이전트가 있을 때만 성립한다 |

## Recommended path

**H1: Engine seam first** [04](04-build-scope.md) `[INFERENCE]`.

1. 1–2주차: 에이전트 계층(의도 수준 MCP 도구, 계획 생성, 승인 강제, Exit 산출물 export)을 "배포 엔진 interface" 뒤에 둔다. Coolify adapter로 end-to-end 데모를 먼저 완성한다.
2. 3–5주차: 같은 interface로 자체 Stage 1 엔진(Docker Engine API + Traefik + Railpack)을 구현해 교체한다. 실패하면 Coolify adapter로 데모를 지킨다.
3. interface의 중심은 특정 엔진의 내부 모델이 아니라 표준 산출물(Compose 파일 + 도메인 + 비밀값)이다. 그래야 엔진 중립과 Exit 보장이 같은 설계에서 나온다.

이 경로는 Stage 0의 안전성과 Stage 1의 Depth를 함께 얻는다. 팀이 인프라 깊이보다 에이전트 계층 완성도를 원하면 2단계를 건너뛰고 Stage 0에 머문다.

## Decisions for the team meeting

| # | Question | 고를 수 있는 답 | 근거 문서 |
|---|---|---|---|
| D1 | 수정한 핵심 문장을 받아들이는가 | 수용 / 다른 차별점 탐색 | 이 문서 Verdict |
| D2 | 배포 주체는 누구인가 | BYO agent(사용자의 코딩 에이전트) / Platform agent(자체 배포 에이전트) | [02](02-agent-protocols.md) |
| D3 | 직접 구현 범위는 어디까지인가 | Stage 0 / H1 / Stage 1. 팀원 인프라 경험과 원하는 Depth로 정한다 | [04](04-build-scope.md) |
| D4 | Stage 0 엔진은 무엇인가 | Coolify / Dokploy | [01](01-self-hosted-paas.md) |
| D5 | 데모 시나리오는 무엇인가 | 예: "Next.js 앱 + Postgres, 월 비용 최소" 한 경로를 끝까지 | [03](03-agent-deploy-cases.md), [04](04-build-scope.md) |
| D6 | 비목표를 어디까지 못 박는가 | multi-tenancy, multi-server, preview deployment, 백업, 알림 | [04](04-build-scope.md) |
| D7 | 승인 강도는 어디까지인가 | 서버 측 강제 + URL mode 승인 페이지 / 클라이언트 확인에 위임 | [02](02-agent-protocols.md) |

## Open risks

- **경쟁 속도**: Coolify와 Dokploy의 에이전트 기능은 2026년 4–5월에 시작해 빠르게 늘고 있다. 5주 뒤 "목적 → 계획" 기능을 이들이 먼저 낼 수 있다. 발표에서는 기능 목록보다 설계 결정(plan/apply, 승인 강제, Exit 계약)을 내세우는 편이 안전하다 `[INFERENCE]`.
- **MCP 스펙 변동**: 2026-07-28 revision이 핸드셰이크와 세션을 없앴다. 클라이언트는 아직 두 세대를 함께 쓴다. Tasks와 MCP Apps는 클라이언트 지원이 고르지 않아서, 모든 클라이언트에서 동작하는 기준선은 `deployment_id` + 상태 조회 도구다.
- **비용 추정의 근거**: "싸게"를 계획에 반영하려면 셀프호스팅 서버의 비용 모델(VPS 요금, 리소스 할당)이 필요하다. 이 부분은 조사하지 않았다.

## Unverified

각 문서의 `## Unverified` 섹션에 세부가 있다. README 결론에 영향을 주는 것만 모은다.

- Coolify MCP의 정확한 첫 출시 버전. v4.1.0 이전 릴리스는 조회하지 않았다 [03](03-agent-deploy-cases.md).
- Coolify MCP가 셀프호스팅에서 기본 비활성인지. middleware 구성으로 보아 명시적 활성화가 필요한 것으로 추정한다 [04](04-build-scope.md).
- Zeabur, Defang, Hostinger의 승인 단계 유무 [03](03-agent-deploy-cases.md).
- Cursor, Codex, Gemini CLI의 elicitation 지원 여부 [02](02-agent-protocols.md).
- 모든 effort 수치와 lock-in 등급. 추정이다.

## Documents

| File | Content |
|---|---|
| [00-design.md](00-design.md) | 조사 설계 (승인 당시 기록) |
| [01-self-hosted-paas.md](01-self-hosted-paas.md) | Q1. Dokploy, CapRover, Coolify 등 비교, 엔진 후보 평가 |
| [02-agent-protocols.md](02-agent-protocols.md) | Q2. MCP, A2A, AG-UI 역할 지도, 5주 지원 범위 |
| [03-agent-deploy-cases.md](03-agent-deploy-cases.md) | Q3. 에이전트 배포 기존 사례, 남은 차별 각도 |
| [04-build-scope.md](04-build-scope.md) | Q4. 컴포넌트별 구현 난이도, Stage 결정 매트릭스, hybrid 경로 |
