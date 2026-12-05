---
scope: 나만무 아이디어 조사 Q2 — MCP, A2A, AG-UI가 에이전트 중심 배포 플랫폼에서 맡을 역할
role: 프로토콜별 현황 확인, 배포 상호작용 역할 지도, 5주 지원 범위 추천
updated: 2026-12-06
sources_checked: 2026-12-06
---

# Q2: Agent protocols for an agent-driven deployment platform

## Summary

- **가설 수정**: "MCP = 에이전트→플랫폼, A2A = 에이전트↔에이전트, AG-UI = 에이전트→사용자 화면"은 정의로는 맞지만 배포 시나리오에는 그대로 맞지 않는다. 사용자가 고른 코딩 에이전트(Claude Code, Cursor, VS Code Copilot 등)가 배포를 맡는 구조에서는 **MCP 하나가 다섯 상호작용 중 네 개를 덮는다**. 도구 호출, 진행 상황(progress 알림, Tasks extension), 사람 승인(elicitation), 호스트 안의 UI(MCP Apps)가 모두 MCP 안에 있다 [2][4][6][8][14].
- **AG-UI는 "사용자 화면으로 가는 통로"가 아니다.** AG-UI는 *플랫폼이 직접 운영하는 에이전트 백엔드*와 *플랫폼이 직접 만든 프론트엔드* 사이의 이벤트 프로토콜이다 [34][39]. Claude Code나 Cursor 사용자의 화면에는 닿지 않는다. 플랫폼이 자체 채팅형 배포 에이전트를 만들 때만 의미가 있다.
- **A2A는 "플랫폼에 자체 에이전트가 있다"는 전제가 있어야 쓸모가 생긴다.** 코딩 에이전트 쪽 네이티브 지원도 아직 얇다. Gemini CLI는 remote subagent로 지원하고 [30], Claude Code·Codex는 공식 `a2a-cli` 플러그인(셸 + skill) 방식이며 [31], Codex 네이티브 지원은 열린 feature request 상태다 [33].
- **현재 스펙**: MCP `2026-07-28`(stateless, 핸드셰이크와 세션 제거, Tasks는 extension으로 분리, MCP Apps는 Stable extension) [1][2][4]. A2A `v1.0.0`(2026-03-12, 버그픽스 `v1.0.1` 2026-05-26) [27]. AG-UI `1.0`(npm `@ag-ui/core@1.0.0` 2026-09-17, 최신 1.0.5) [35][42]. MCP와 A2A는 Linux Foundation 산하 Agentic AI Foundation(AAIF) 프로젝트이고 [19][21], AG-UI는 AAIF 밖이며 CopilotKit 주도로 보인다 [41] `[INFERENCE]`.
- **차별점 경고**: Dokploy는 이미 공식 MCP 서버(`Dokploy/mcp`, 450 stars)를 낸다. OpenAPI에서 자동 생성한 **508개 도구**가 REST 엔드포인트를 1:1로 감싼다 [44][45]. 따라서 "MCP 지원" 자체는 차별점이 아니다. 차별점은 **의도 수준 도구 설계**(목적 → 배포 설정), **서버 측에서 강제하는 승인**, **장기 실행 배포 UX**에서 나와야 한다.
- **5주 추천**: Must = MCP 서버(의도 수준 도구 5–10개, tool annotations, 배포 handle + 상태/로그 조회, elicitation 기반 승인 + URL mode 폴백). Nice = MCP Tasks extension, MCP Apps 배포 카드, `llms.txt`/Agent Skill. Skip = A2A, AG-UI, OAuth 2.1 전체 흐름. 단 팀이 "자체 배포 에이전트"를 제품 핵심으로 정하면 A2A나 AG-UI 중 하나를 Nice로 올린다.

## Protocol facts (verified 2026-12-06)

| 항목 | MCP | A2A | AG-UI |
|---|---|---|---|
| Owner / governance | AAIF(Linux Foundation directed fund)에 2025-12-09 기증 [19]. 프로젝트 내부는 Lead Maintainer(BDFL)·Core Maintainer 구조 [18] | Google이 2025-04 공개 → Linux Foundation 기증 → 2026-08-17 AAIF 합류 [21]. Technical Steering Committee 운영 [21] | `ag-ui-protocol` GitHub 조직, MIT. 상용 지원은 CopilotKit이 제공 [41]. AAIF 프로젝트 목록(10개)에 없음 [20] |
| Current spec | `2026-07-28`(Current). 이전 `2025-11-25`, `2025-06-18`, `2025-03-26`, `2024-11-05` [1][3] | `1.0.0`(2026-03-12). 사이트는 1.0.0을 latest로 표기하고 GitHub에는 `v1.0.1`(2026-05-26, 버그픽스) [26][27] | `1.0`(frozen spec + JSON Schema). Draft 별도 운영 [35][36] |
| Wire / transport | JSON-RPC 2.0. `stdio`, Streamable HTTP. HTTP+SSE는 Deprecated [2][13] | JSON-RPC 2.0, gRPC, HTTP+JSON/REST 세 binding. 스트리밍은 SSE, 비동기는 webhook push [26] | 이벤트 스트림. HTTP+SSE(기본), HTTP+Protobuf binding [35] |
| Core primitives | Server: tools, resources, prompts. Client: elicitation(Roots·Sampling·Logging은 Deprecated) [2][8] | Agent Card(`/.well-known/agent-card.json`), Task, Message, Part, Artifact, Extension [26] | Run 입력(`RunAgentInput`)과 8개 이벤트 family(Run/Step, Text, Tool call, Reasoning, State, Activity, Subagent, Raw/Custom) [38] |
| Long-running | 같은 요청 스트림의 `notifications/progress` + **Tasks extension**(Beta, "to Core") [2][6] | Task 상태 머신 + `SubscribeToTask` 스트림 + push notification [26] | Run 하나가 스트림 하나. `STEP_*`, `ACTIVITY_*`로 진행 표시 [35][38] |
| Human-in-the-loop | Elicitation form mode / URL mode, MRTR(`input_required` 결과 후 재시도) [8][9] | `TASK_STATE_INPUT_REQUIRED`, `TASK_STATE_AUTH_REQUIRED` [26] | Interrupt outcome(`RUN_FINISHED.outcome`) → 다음 run의 `resume` 목록 [37] |
| Auth | HTTP는 OAuth 2.1 리소스 서버 + RFC 9728. stdio는 환경변수 자격증명. 인증 자체는 OPTIONAL [12] | Agent Card의 security scheme, OAuth device code/PKCE, 서명된 Agent Card(JWS) [26][27] | 스펙 범위 밖. 구현이 정한다 `[INFERENCE]` |
| Official SDKs | Tier 1: TypeScript, Python, C#, Go, Rust, Ruby. Tier 2: Java. Tier 3: Swift, PHP, Kotlin [16] | Python, JS, Java, Go, .NET, Rust(`a2aproject` org) [29] | 스키마 생성 SDK: TypeScript, Python, .NET. Community: Kotlin, Go, Dart, Java, Rust, Ruby, C++ [34][40] |
| Repo stars (2026-12-06) | spec 9,845 / python-sdk 25,070 / typescript-sdk 13,872 | A2A 26,838 / a2a-python 2,273 | ag-ui 22,657 |
| npm 주간 다운로드 (2026-11-28~12-04) | `@modelcontextprotocol/sdk` 96.8M | `@a2a-js/sdk` 7.6M | `@ag-ui/core` 9.0M |

다운로드 수에는 CI와 전이 의존성 설치가 섞여 있으므로 사용자 수로 읽지 않는다 [43].

### MCP: what changed recently and matters here

| 변경 | Revision | 배포 플랫폼에 주는 의미 |
|---|---|---|
| Elicitation 도입 | 2025-06-18 [24] | 서버가 사용자에게 구조화된 입력이나 확인을 요청할 수 있다 |
| URL mode elicitation, 실험적 tasks | 2025-11-25 [25] | 민감 정보와 승인을 플랫폼 자체 페이지로 넘길 수 있다 |
| Stateless: `initialize` 핸드셰이크와 `Mcp-Session-Id` 제거. 상태는 서버가 발급한 handle을 도구 인자로 전달 | 2026-07-28 [2] | `deployment_id`를 handle로 돌려주는 설계가 스펙의 권장 방향과 일치한다 |
| 서버→클라이언트 요청 대신 MRTR(`InputRequiredResult` + `requestState`) | 2026-07-28 [2][9] | 승인 대기 중인 배포 계획을 `requestState`(서버만 해석하는 불투명 문자열)에 넣으면 서버가 상태를 들고 있지 않아도 된다 |
| Tasks가 core에서 빠져 `io.modelcontextprotocol/tasks` extension(Beta)으로 이동. `tasks/get` 폴링, `tasks/update`로 중간 입력 | 2026-07-28 [2][6] | 몇 분짜리 빌드·배포에 맞는 형태. 다만 클라이언트 지원이 아직 좁다(아래 표) |
| SSE 재개(`Last-Event-ID`) 제거. 끊긴 요청은 새 요청으로 다시 보낸다 | 2026-07-28 [2] | 진행 상황을 한 응답 스트림에만 의존하면 안 된다. 상태 조회 도구가 필요하다 |
| Dynamic Client Registration Deprecated, Client ID Metadata Documents 권장 | 2026-07-28 [2][12] | OAuth를 직접 구현하면 일이 커진다. 셀프호스팅 5주 범위에서는 bearer token 헤더로 충분하다 `[INFERENCE]` |

### MCP extension support in clients

MCP 공식 client matrix(커뮤니티 유지) 기준이다 [5].

| Client | MCP Apps | Tasks | 비고 |
|---|---|---|---|
| Claude (web) | ✓ | ✓ | |
| Claude Desktop | ✓ | | |
| Claude Code | | ✓ | Elicitation form·URL 모드를 모두 선언한다. Tasks는 v2.1.304 이상, 2026-07-28 연결에서만 동작한다 [22] |
| VS Code GitHub Copilot | ✓ | | 문서가 server input request(form)와 MCP Apps(Experimental)를 안내한다 [23] |
| ChatGPT | ✓ | | |
| Cursor | ✓ | | |
| Goose | ✓ | | |
| Glean, MCPJam, agentgateway | 일부 ✓ | ✓ | |

SDK 쪽 공백도 있다. Python SDK v2는 2026-07-28을 구현하지만 Tasks extension은 "아직 구현하지 않는다"고 명시한다 [17]. Tasks는 TypeScript 패키지 `@modelcontextprotocol/ext-tasks`만 있고 아직 pre-release(`v0.2.3`)다 [7].

## Mapping protocols onto deployment interactions

전제를 둘로 나눈다. 둘 중 무엇을 고르냐에 따라 프로토콜 역할이 달라지기 때문이다.

- **BYO agent 모델**: 사용자가 이미 쓰는 코딩 에이전트가 배포 주체다. 플랫폼은 도구와 상태를 제공한다.
- **Platform agent 모델**: 플랫폼이 자체 배포 에이전트를 운영한다. 사용자나 사용자의 에이전트는 그 에이전트에게 일을 맡긴다.

### Role map (interaction × protocol)

| Interaction | MCP core | MCP extensions | A2A | AG-UI | 5주 선택 |
|---|---|---|---|---|---|
| 1. 에이전트가 플랫폼 도구 호출(`deploy`, `logs`, `rollback`) | **주 통로.** tools + `inputSchema`/`outputSchema` + annotations [10][11] | | 가능하지만 과하다. A2A는 "도구"가 아니라 불투명한 에이전트에게 일을 맡기는 용도다 [28] | 해당 없음. AG-UI의 tool call은 에이전트가 *프론트엔드* 도구를 부르는 흐름이다 [38] | MCP tools |
| 2. 장기 실행 배포 진행 상황 | `notifications/progress`(같은 요청 스트림) + handle 반환 후 상태 조회 도구 [2] | **Tasks**: `working` → `input_required` → `completed`, 재연결 후 재개 가능 [6] | Task + SSE 스트림 + webhook push. 가장 네이티브하다 [26] | `STEP_*`, `ACTIVITY_*` 이벤트로 자체 UI에 표시 [35] | handle + 상태 도구(전 클라이언트 호환). Tasks는 Nice |
| 3. 파괴적·비용 발생 작업 전 사람 승인 | **Elicitation form mode**(호스트가 다이얼로그 표시). 비밀 값은 **URL mode** 의무 [8] | Tasks의 `input_required` → `tasks/update` [6] | `INPUT_REQUIRED`를 호출한 에이전트에게 돌려준다. 그 에이전트가 사용자에게 물을지는 보장되지 않는다 [26] | Interrupt → resume. 자체 UI에서 가장 풍부한 승인 UX [37] | Elicitation + URL mode 폴백 + **서버 측 강제** |
| 4. 플랫폼 배포 에이전트 ↔ 사용자 코딩 에이전트 협업 | 플랫폼 에이전트를 MCP 도구 하나(`ask_deploy_agent`)로 노출하는 방법도 있다. A2A 문서도 이 방식을 언급한다 [28] | | **주 통로.** Agent Card로 발견, Task로 위임 [26] | 해당 없음 | Skip. 자체 에이전트를 만들 때만 검토 |
| 5. 배포 상태 UI 표시 | 텍스트·structured output만 | **MCP Apps**: 대화 안에 샌드박스 iframe 대시보드 [14] | Part에 UI 참조를 담을 수 있다고만 언급한다 [26] | 자체 웹 앱 안의 에이전트 채팅 + 상태 동기화(`STATE_*`) [38] | 플랫폼 웹 대시보드는 일반 웹 + SSE. MCP Apps는 Nice |
| (추가) 비밀 값 입력(DB 비밀번호, 레지스트리 토큰) | Form mode로 받으면 **스펙 위반**. URL mode로 플랫폼 페이지에서 받는다 [8] | | `AUTH_REQUIRED` [26] | | URL mode |
| (추가) 에이전트가 플랫폼 사용법 발견 | `tools/list`, Server Cards(Beta) [4] | Skills over MCP(Beta) [4] | Agent Card | Capabilities [35] | `llms.txt`, Agent Skill |

### Hypothesis check

| 설계 문서 가설 | 판정 | 근거와 수정 |
|---|---|---|
| MCP는 에이전트가 플랫폼을 호출하는 통로 | **맞다. 그리고 더 넓다** | MCP는 호출만이 아니라 승인(elicitation), 진행(progress, Tasks), 호스트 UI(MCP Apps)까지 갖는다 [4][6][8][14]. BYO agent 모델에서는 사실상 유일한 통로다 |
| A2A는 배포 에이전트가 다른 에이전트와 협업하는 통로 | **정의는 맞다. 전제가 빠졌다** | "배포 에이전트"가 플랫폼 쪽에 있어야 성립한다. BYO agent 모델에서는 사용자의 코딩 에이전트가 배포 에이전트이고 플랫폼은 도구다. A2A 스스로도 자신을 "도구 사용"이 아니라 "불투명한 에이전트끼리의 협업"으로 정의한다 [28] |
| AG-UI는 진행 상황과 승인 요청을 사용자 화면에 보내는 통로 | **조건부로만 맞다** | AG-UI는 "your app ↔ your agent" 프로토콜이다 [34]. 사용자가 Claude Code 터미널이나 Cursor에 있으면 승인 요청은 MCP elicitation으로 그 호스트에 가야 한다. AG-UI는 플랫폼이 자체 에이전트 + 자체 채팅 UI를 만들 때만 그 화면에 닿는다 |

### Approval: what actually guarantees user control

설계 문서는 "최종 통제권은 사용자에게 있다"를 핵심 가설에 둔다. 프로토콜 기능만으로는 이 보장이 성립하지 않는다.

| 장치 | 보장 수준 | 근거 |
|---|---|---|
| Tool annotations(`destructiveHint`, `readOnlyHint`) | 약함. 힌트일 뿐이며 클라이언트는 신뢰하지 않는 서버의 annotations를 untrusted로 다뤄야 한다 | [10][11] |
| 호스트의 도구 실행 확인 프롬프트 | 호스트마다 다르다. 스펙은 SHOULD로만 요구한다 | [10] |
| Elicitation form mode | 중간. 호스트가 다이얼로그를 띄우지만 Claude Code는 `Elicitation` hook으로 자동 응답을 허용한다 | [22] |
| Elicitation URL mode → 플랫폼의 인증된 승인 페이지 | 강함. 승인 데이터가 에이전트를 거치지 않는다 | [8] |
| 서버 측 정책(승인 토큰 없이는 `destroy`/`scale_up` 거부) | 가장 강함. 프로토콜과 무관하게 플랫폼이 강제한다 | `[INFERENCE]` 설계 원칙 |

결론: 승인은 **플랫폼 서버가 강제**하고, elicitation은 그 승인을 사용자에게 *전달하는 수단*으로 쓴다. 클라이언트가 elicitation을 지원하지 않으면 도구가 `approval_required` 상태와 승인 URL을 돌려주는 폴백을 둔다 `[INFERENCE]`.

## Nearby specs

| Spec | 상태 (2026-12-06) | 배포 플랫폼과의 관계 |
|---|---|---|
| MCP Apps (구 MCP-UI) | MCP 공식 extension, **Stable**. SEP-1865로 2025-11-21 제안. MCP-UI와 OpenAI Apps SDK 패턴을 표준화했다 [4][15]. `ext-apps` 3,198 stars, 최신 `v2.1.0`(2026-11-10). MCP-UI(5,290 stars)는 클라이언트 렌더링 라이브러리로 남는다 [14][51] | MCP 공식 문서가 직접 "배포 설정처럼 선택지가 많은 경우"와 "실시간 모니터링"을 사용 사례로 든다 [14]. 단 Claude Code(터미널)는 렌더링하지 않는다 [5][22] |
| A2UI (Google) | 19,378 stars. 에이전트가 레이아웃 데이터를 보내고 앱이 네이티브 컴포넌트로 렌더링한다 [50] | AG-UI와 함께 쓰는 generative UI 형식이다 [39]. 5주 범위 밖 |
| OpenAPI 기반 도구 | Dokploy 공식 MCP가 `openapi.json`에서 도구를 생성하고 HTTP 메서드로 annotations를 추론한다. 도구가 너무 많아 `DOKPLOY_TOOL_PRESET`(`minimal`, `deploy` 등)으로 줄이는 옵션을 둔다 [44][45] | "엔드포인트 미러링" 방식의 한계를 보여주는 기준점이다. 차별점은 반대 방향(적은 수의 의도 수준 도구)에 있다 |
| ACP (Agent Communication Protocol, IBM) | 2025-08 A2A로 합류 [21]. `i-am-bee/acp` 저장소는 archived [47] | 별도로 지원할 이유가 없다 |
| ACP (Agent Client Protocol, Zed) | 이름만 같은 다른 프로토콜. 에디터 ↔ 코딩 에이전트 연결, protocol version 1 [46] | 배포 플랫폼과 직접 관계없다. `a2a-serve`가 ACP 코딩 에이전트를 A2A 에이전트로 감싸는 데 쓴다 [32] |
| AGENTS.md | AAIF 프로젝트. 저장소에 두는 에이전트용 작업 지침 [20][21]. 25,869 stars [49] | 플랫폼이 사용자 저장소에 생성해 주는 산출물 후보(배포 방법 기록) `[INFERENCE]` |
| `llms.txt` | 제안 v2.1, 개인 제안(Jeremy Howard)으로 표준 기구 없음. Mintlify·GitBook 등이 자동 생성한다 [48] | 플랫폼 문서를 에이전트가 읽게 하는 가장 싼 방법 |
| Agent Skills | Anthropic이 2026-10-22 AAIF에 기증 [20]. MCP에는 "Skills over MCP" extension(Beta) [4] | 배포 절차를 skill로 배포하면 MCP 연결 전에도 코딩 에이전트가 플랫폼 사용법을 안다. A2A도 같은 방식(`a2a-cli` skill)으로 코딩 에이전트에 들어간다 [31] |

## Variation / emphasis

각 프로토콜을 지원한다는 것이 제품에 어떤 강조점을 주는지 정리한다.

| 지원 대상 | 제품이 보내는 신호 | 팀이 깊게 다루게 되는 것 |
|---|---|---|
| MCP tools (의도 수준) | "에이전트가 쓰기 좋은 API를 설계한 플랫폼". 508개 엔드포인트가 아니라 `plan_deployment`, `deploy`, `rollback` 같은 소수 도구 | 도구 경계 설계, 출력 스키마, 에러 메시지를 에이전트가 고칠 수 있게 쓰는 법 |
| MCP elicitation + URL mode | "사용자가 최종 통제권을 갖는 플랫폼". 설계 문서 핵심 가설과 바로 연결된다 | MRTR, `requestState` 서명, 승인 토큰, 비밀 값 처리 |
| MCP Tasks | "몇 분짜리 배포도 끊기지 않는 플랫폼" | 내구성 있는 작업 상태, 폴링, 취소 |
| MCP Apps | "채팅 안의 배포 콘솔" | iframe 샌드박스, postMessage, CSP |
| A2A | "플랫폼 자체가 운영 에이전트(SRE 동료)" | Agent Card, Task 상태 머신, 에이전트 간 신뢰 |
| AG-UI | "자체 배포 코파일럿과 풍부한 승인 UX를 가진 웹 제품" | 이벤트 스트림, 상태 동기화, interrupt/resume |
| `llms.txt` / AGENTS.md / Skill | "통합 없이도 에이전트가 바로 쓰는 플랫폼" | 문서를 에이전트 입력으로 설계하는 법 |

## Recommendation for 5 weeks

| 대상 | 판정 | Cost | Depth | Differentiation |
|---|---|---|---|---|
| MCP server: 의도 수준 도구 5–10개 + annotations + Streamable HTTP(원격) + stdio(로컬) | **Must** | 낮음. Tier 1 SDK(TypeScript, Python, Go 등) [16] | 중간. 도구 설계를 설명할 수 있다 | 높음. 단 "MCP 지원"이 아니라 "의도 수준 설계"일 때만. Dokploy가 이미 엔드포인트 MCP를 낸다 [44] |
| 배포 handle(`deployment_id`) + `get_deployment_status`/`get_logs` 도구 | **Must** | 낮음 | 중간. 2026-07-28의 stateless 설계와 맞물린다 [2] | 중간. 모든 클라이언트에서 장기 실행이 동작한다 |
| 승인 게이트: 서버 측 강제 + elicitation(form) + URL mode 승인 페이지 폴백 | **Must** | 중간. MRTR 흐름과 승인 페이지 하나 | 높음. 보안·통제 설계를 발표할 수 있다 | 높음. "최종 통제권은 사용자" 가설을 직접 보여준다 |
| MCP Tasks extension | **Nice** | 중간. TS 패키지 pre-release, Python 미구현 [7][17] | 중간 | 중간. Claude Code·Claude web에서만 효과가 보인다 [5] |
| MCP Apps 배포 카드(상태·로그·승인 버튼) | **Nice** | 중간. HTML + `ext-apps` SDK | 낮음–중간 | 중간. 데모 효과는 크지만 Claude Code 터미널에서는 안 보인다 [5] |
| `llms.txt` + Agent Skill(배포 절차) | **Nice** | 매우 낮음 | 낮음 | 중간. Agent choice 자유를 싸게 넓힌다 |
| A2A 서버(자체 배포 에이전트) | **Skip** (조건부 Nice) | 높음. 자체 에이전트 자체를 먼저 만들어야 한다 | 높음 | 낮음–중간. 코딩 에이전트 네이티브 지원이 얇다 [30][31][33] |
| AG-UI(자체 채팅 UI) | **Skip** (조건부 Nice) | 높음. 자체 에이전트 + 프론트엔드 | 중간 | 낮음. 사용자의 에이전트 선택 자유를 넓히지 않는다 |
| OAuth 2.1 인증 서버 | **Skip** | 높음 | 높음 | 낮음. 셀프호스팅 단일 사용자는 bearer token으로 충분하다 [12] `[INFERENCE]` |

조건부 Nice의 조건: 팀이 "플랫폼 자체 에이전트가 빌드 실패를 진단하고 고친다"를 핵심 기능으로 정하면 A2A(다른 에이전트가 맡기는 통로)나 AG-UI(사람이 보는 웹 화면) 중 **하나만** 고른다. 둘 다는 5주에 맞지 않는다 `[INFERENCE]`.

## Interpretation

### Three axes

| Axis | 해석 |
|---|---|
| Cost | MCP 서버는 Tier 1 SDK가 여러 언어에 있고 클라이언트도 가장 많아 비용 대비 효과가 가장 크다 [16]. 비용이 커지는 지점은 스펙 변동이다. 2026-07-28이 핸드셰이크·세션을 없앴고, 클라이언트는 아직 두 세대(Claude Code v1/v2 runtime)를 함께 쓴다 [2][22]. Dokploy 공식 MCP도 SDK `^1.12.0`(이전 세대)에 머물러 있다 [44]. 팀은 SDK v2 하나만 쓰고 구세대 호환은 SDK에 맡기는 편이 싸다 `[INFERENCE]` |
| Depth | 가장 설명할 거리가 많은 부분은 승인 설계다. MRTR의 `requestState`, form/URL mode 구분, 서버 측 강제는 면접에서 "왜 이렇게 했나"를 말할 수 있는 결정들이다 [8][9]. A2A와 AG-UI는 깊이는 주지만 자체 에이전트를 먼저 만들어야 해서 5주 안에 얕게 끝날 위험이 있다 |
| Differentiation | "에이전트 중심 배포" 가설을 강화하는 것은 프로토콜 *개수*가 아니라 MCP 안의 설계다. 의도 수준 도구, 승인 강제, 장기 실행 UX 세 가지가 Dokploy의 엔드포인트 미러링 MCP와 구별된다 [44][45] |

### Two kinds of freedom

- **Agent choice**: MCP가 거의 전부를 맡는다. 주요 호스트(Claude, VS Code, Cursor, ChatGPT, Goose 등)가 모두 MCP 클라이언트다 [5]. A2A는 지원 에이전트가 적고, AG-UI는 사용자 쪽 에이전트 선택과 무관하다. 설계 문서의 Freedom 표에서 "MCP, A2A, AG-UI 같은 공개 프로토콜 지원"은 "MCP 지원 + 에이전트가 읽는 문서(`llms.txt`, Skill)"로 좁히는 편이 정확하다.
- **Exit**: 프로토콜은 Exit 자유에 기여하지 않는다. Exit은 도구가 만들어내는 산출물(Dockerfile, `docker-compose.yml`)이 결정한다. MCP 도구 출력에 이 산출물을 포함하도록 설계하면 두 자유가 한 흐름에서 만난다 `[INFERENCE]`.

### Kill criteria

- **기준 1(셀프호스팅 PaaS가 이미 용도 기반 에이전트 배포 제공)**: 부분 신호다. Dokploy는 공식 MCP로 에이전트 접근을 이미 제공한다 [44]. 다만 README와 생성 스크립트로 보면 OpenAPI 엔드포인트를 그대로 감싼 것이며, "용도 → 배포 설정" 변환이나 승인 흐름(elicitation 사용 흔적 없음)은 보이지 않는다 [44][45] `[INFERENCE]`. 아이디어를 접을 신호는 아니지만, 차별점을 "MCP 지원"에서 "의도 수준 + 통제"로 다시 정해야 한다. 상세 비교는 [01-self-hosted-paas.md](01-self-hosted-paas.md)에 맡긴다.
- **기준 2(기존 사례가 셀프호스팅 + 에이전트 중심 충족)**: 이 문서 범위 밖이다. [03-agent-deploy-cases.md](03-agent-deploy-cases.md)에 맡긴다.

## Unverified

- **Cursor, Codex, Gemini CLI의 elicitation 지원 여부**: Claude Code는 공식 문서로 확인했고 [22], VS Code는 "server input requests" 문구로 form 지원을 확인했다 [23]. 나머지는 공식 문서를 찾지 못했다. MCP 공식 client matrix는 extension만 다루고 core 기능(elicitation)은 다루지 않는다 [5].
- **AG-UI 거버넌스 구조**: 저장소 LICENSE는 저작권자 없이 "Copyright (c) 2025"만 적혀 있다. CopilotKit이 상용 지원을 제공하고 README 스캐폴드가 CopilotKit을 쓴다는 사실까지만 확인했다 [34][41]. 공식 거버넌스 문서나 재단 소속 발표는 찾지 못했다.
- **AG-UI 1.0 공식 발표일**: 공식 블로그나 "What's New" 페이지에 1.0 항목이 없다(2025-04-09 항목 하나뿐). npm `@ag-ui/core@1.0.0` 게시일(2026-09-17)로 대신했다 [42].
- **A2A 사이트의 latest 표기**: 스펙 페이지는 1.0.0을 latest로 표기하지만 GitHub 릴리스에는 v1.0.1이 있다 [26][27]. 1.0.1이 스펙 사이트에 반영되었는지 확인하지 못했다.
- **Gemini CLI 현재 위치**: geminicli.com 안내문은 무료·Google One 사용자에게 2026-06-18부터 Antigravity CLI가 Gemini CLI를 대체했다고 적는다 [52]. Antigravity CLI의 A2A remote subagent 지원은 확인하지 못했다(`a2a-serve`가 Antigravity CLI를 감쌀 수 있다는 사실만 확인 [32]).
- **npm 다운로드 수의 의미**: 전이 의존성과 CI 설치를 분리할 방법이 없어 채택도의 대략적 신호로만 썼다 [43].

## Sources

1. MCP Versioning — https://modelcontextprotocol.io/specification/versioning
2. MCP 2026-07-28 Key Changes — https://modelcontextprotocol.io/specification/2026-07-28/changelog
3. MCP spec repository releases — https://github.com/modelcontextprotocol/modelcontextprotocol/releases
4. MCP Extensions Overview — https://modelcontextprotocol.io/extensions/overview
5. MCP Extension Support Matrix — https://modelcontextprotocol.io/extensions/client-matrix (raw: https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/docs/extensions/client-matrix.mdx)
6. MCP Tasks extension — https://modelcontextprotocol.io/extensions/tasks/overview
7. `modelcontextprotocol/ext-tasks` — https://github.com/modelcontextprotocol/ext-tasks
8. MCP Elicitation (2026-07-28) — https://modelcontextprotocol.io/specification/2026-07-28/client/elicitation
9. MCP Multi Round-Trip Requests — https://modelcontextprotocol.io/specification/2026-07-28/basic/patterns/mrtr
10. MCP Tools (2026-07-28) — https://modelcontextprotocol.io/specification/2026-07-28/server/tools
11. MCP Schema Reference, `ToolAnnotations` — https://modelcontextprotocol.io/specification/2026-07-28/schema
12. MCP Authorization (2026-07-28) — https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization
13. MCP Transports (2026-07-28) — https://modelcontextprotocol.io/specification/2026-07-28/basic/transports
14. MCP Apps overview — https://modelcontextprotocol.io/extensions/apps/overview
15. MCP Apps announcement (2025-11-21) — https://blog.modelcontextprotocol.io/posts/2025-11-21-mcp-apps/
16. MCP SDKs — https://modelcontextprotocol.io/docs/sdk
17. MCP Python SDK, What's new in v2 — https://py.sdk.modelcontextprotocol.io/whats-new/
18. MCP Governance — https://modelcontextprotocol.io/community/governance
19. MCP joins the Agentic AI Foundation (2025-12-09) — https://blog.modelcontextprotocol.io/posts/2025-12-09-mcp-joins-agentic-ai-foundation/
20. Linux Foundation press: AAIF four new projects (2026-10-22) — https://www.linuxfoundation.org/press/agentic-ai-foundation-announces-four-new-projects-agent-skills-open-responses-openenv-and-opensandbox
21. AAIF blog: A2A joins AAIF (2026-08-17) — https://aaif.io/blog/a2a-joins-aaif
22. Claude Code MCP docs — https://code.claude.com/docs/en/mcp
23. VS Code MCP servers docs — https://code.visualstudio.com/docs/copilot/customization/mcp-servers
24. MCP 2025-06-18 Key Changes — https://modelcontextprotocol.io/specification/2025-06-18/changelog
25. MCP 2025-11-25 Key Changes — https://modelcontextprotocol.io/specification/2025-11-25/changelog
26. A2A Protocol Specification — https://a2a-protocol.org/latest/specification/
27. A2A releases (v1.0.0, v1.0.1) — https://github.com/a2aproject/A2A/releases
28. A2A and MCP — https://a2a-protocol.org/latest/topics/a2a-and-mcp/
29. `a2aproject` GitHub organization — https://github.com/a2aproject
30. Gemini CLI Remote Subagents — https://github.com/google-gemini/gemini-cli/blob/main/docs/core/remote-agents.md
31. A2A CLI, Coding Agents guide — https://github.com/a2aproject/a2a-cli/blob/main/docs/guide/coding-agents.md
32. A2A Serve — https://github.com/a2aproject/a2a-serve/blob/main/docs/index.md
33. openai/codex issue #58146, Native A2A v1.0 client support — https://github.com/openai/codex/issues/58146
34. AG-UI repository — https://github.com/ag-ui-protocol/ag-ui
35. AG-UI 1.0 Key Changes — https://docs.ag-ui.com/spec/1.0/changelog
36. AG-UI Migrating to 1.0 — https://docs.ag-ui.com/migrating-to-1-0
37. AG-UI Interrupts and Resume — https://docs.ag-ui.com/spec/1.0/basic/patterns/interrupt-resume
38. AG-UI Event Streams — https://docs.ag-ui.com/spec/1.0/events
39. AG-UI: MCP, A2A, and AG-UI — https://docs.ag-ui.com/agentic-protocols
40. AG-UI Integrations — https://docs.ag-ui.com/integrations
41. AG-UI Production support — https://docs.ag-ui.com/talk-to-us
42. npm registry, `@ag-ui/core` — https://registry.npmjs.org/@ag-ui/core
43. npm downloads API (last week) — https://api.npmjs.org/downloads/point/last-week/@modelcontextprotocol/sdk , https://api.npmjs.org/downloads/point/last-week/@ag-ui/core , https://api.npmjs.org/downloads/point/last-week/@a2a-js/sdk
44. Dokploy official MCP server — https://github.com/Dokploy/mcp
45. Dokploy MCP tool generator — https://github.com/Dokploy/mcp/blob/main/scripts/generate-tools.ts
46. Agent Client Protocol — https://github.com/agentclientprotocol/agent-client-protocol
47. IBM ACP repository (archived) — https://github.com/i-am-bee/acp
48. The /llms.txt file, v2.1 — https://llmstxt.org/
49. AGENTS.md repository — https://github.com/agentsmd/agents.md
50. A2UI repository — https://github.com/google/A2UI
51. MCP-UI repository — https://github.com/MCP-UI-Org/mcp-ui
52. Gemini CLI Remote Subagents (site notice) — https://geminicli.com/docs/core/remote-agents/
