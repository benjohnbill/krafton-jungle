---
scope: 나만무 아이디어 조사 Q7 — 셀프호스팅 서버의 상시 운영 에이전트를 위한 operations harness 설계
role: trust pyramid를 서버·배포 도메인의 플랫폼 기능으로 옮기고, 5주 안에 만들 범위와 데모 루프를 정한다
updated: 2026-12-06
sources_checked: 2026-12-06
---

# Q7: Operations harness design

## Summary

- **판정: 만들 수 있고, 차별점은 LLM이 아니라 하네스에서 나온다.** "밤에도 깨어 있는 LLM 에이전트" 자체는 차별점이 아니다. Claude Code scheduled tasks(구 routines)는 API trigger로 알림 시스템에 연결되고, 문서 예시에 "Alert triage"와 "Deploy verification"이 있다 [34]. Cursor(Grok Build) Automations도 webhook, Sentry, PagerDuty trigger를 지원한다 [35]. 차별점은 **어떤 에이전트가 배포하든 서버 쪽에서 강제되는 Codebase·Static analysis 계층과, 플랫폼만 가진 runtime vantage에서 돌리는 Verification**이다.
- **Lauren Tan의 pyramid 순서는 버전마다 다르다.** AI Engineer CODE 2026 슬라이드("the poteto pyramid")는 위에서부터 codebase → static analysis → verification(runtime, formal) → prose(rules, skills, agents.md) → human review 순이다 [1][2]. 과제 설명의 순서(verification이 5번째)는 그보다 앞선 livestream을 요약한 2차 자료의 순서다 [5]. 이 문서는 1차 자료인 AIE 슬라이드 순서를 쓴다. 두 버전 모두 "결정적(deterministic) 계층이 맨 위, 산문과 사람 검토는 아래"라는 점은 같다.
- **LLM은 결정 경로 밖에 둔다.** 감지, 롤백, 재시작, 디스크 정리는 규칙이 수행한다. LLM은 진단, 사고 보고서, 인계 문서, "다음엔 어느 계층에서 막을지" 제안만 맡는다. LLM이 제안한 행동은 action catalog와 policy check를 통과해야 실행된다. 앱 로그는 공격자가 쓸 수 있는 입력이라서 LLM에게 shell이나 파괴적 도구를 주지 않는다 `[INFERENCE]`.
- **"설계 의도 없이 쓸모가 있나"에 대한 답: 운영 사고는 의도 없이 처리된다.** 롤백의 정답지는 "직전에 잘 돌던 버전(last-known-good)"이라서 설계 문서가 필요 없다. 앱 버그는 의도가 필요하므로 인계한다. 의도는 배포 시점에 사용자의 코딩 에이전트가 **verification contract**(스모크 경로와 기대 응답)로 실행 가능한 형태로 넘긴다. Tan의 원칙("규칙 한 줄 대신 결정적 검사로")을 운영 쪽에 적용한 것이다 [1].
- **인계 수단은 GitHub issue + MCP resource를 Must로 둔다.** 사용자 노트북은 밤에 꺼져 있으므로 인계 대상은 비동기로 쌓여야 한다. GitHub issue는 claude-code-action, Claude Code의 Issue trigger, Cursor의 Issue label trigger, Copilot 할당 API가 모두 읽는다 [32][34][35][33]. A2A는 사용자 에이전트가 상시 A2A 엔드포인트를 열어 두어야 하고(`a2a-serve`는 pre-1.0) 5주 범위에서 Skip이다 [30].
- **비용: LLM 폴링은 피하고 event-driven으로 부른다.** 1분 간격 폴링에 Sonnet 5.5를 쓰면 월 약 1,860달러, 사고당 호출이면 사고 1건당 약 0.6달러다 [36] `[INFERENCE]`. 감지는 Docker events 스트림(`die`, `oom`, `health_status`)으로 한다 [10].
- **5주 범위**: Must 9개 부품. Coolify 엔진 위 sidecar로 만들면 약 9–13.5 pw, H1(Coolify로 시작해 자체 Stage 1 배포 경로로 교체)이면 약 14.5–19.5 pw라 범위를 잘라야 15 pw에 들어간다 `[INFERENCE]`. 하네스의 핵심(감지, 정책, 진단, 인계)은 Docker events를 직접 읽고 엔진 adapter로 행동하므로 엔진 중립이다. 그래서 [04](04-build-scope.md)의 H1처럼 "Coolify로 먼저 끝까지, 자체 엔진은 판정 후"로 진행할 수 있다.

## 1. Trust pyramid, verified

### Source check

| Item | 확인 결과 | 근거 |
|---|---|---|
| 발표 | "All Code Is Slop (Except Mine)", Lauren Tan(SpaceXSI Principal Engineer), AI Engineer CODE 2026, 2026-11-11 Main stage | [1] |
| 영상 | Day 1 livestream `ZZ19zhYnDKY` 1:01:02–1:18:38. 단독 업로드 `O_zcc6Xl12g`는 같은 발표다(YouTube oEmbed 제목 "All Code Is Slop (Except Mine) — Lauren Tan, SpaceXSI") | [1][3][4] |
| 자막 | 행사 페이지가 441개 timestamp 문단의 기계 생성 transcript를 싣는다. 인식 오류가 남아 있다고 페이지가 밝힌다 | [1] |
| 슬라이드 | 01:03:55 슬라이드 제목 "how do i trust my agents more? / the poteto pyramid", 역삼각형 왼쪽에 아래로 향한 "cost" 화살표 | [2] |
| 이전 버전 | 2026-09 X 게시물과 livestream을 요약한 redreamality 글은 다섯 계층을 다른 순서로 적는다 | [5] |

transcript와 슬라이드로 내용을 확인할 수 있어서 영상 전체를 따로 보지 않았다.

### Layers as presented

| AIE 슬라이드 순서 [2] | 슬라이드 부제 | 발표 속 설명 (transcript 인용 [1]) | 이전 livestream 요약 순서 [5] |
|---|---|---|---|
| 1. codebase | good api design, architecture, refactoring | "The first two layers are deterministic. So using your code itself. So things like good API design, architecture, refactoring" | 1. codebase / architecture |
| 2. static analysis | lints, types, compilers, tests, ci | "or using lint rules, type systems, compilers or you know different kinds of testing" | 2. lint, compiler, CI |
| 3. verification | runtime, formal | "Verification, both runtime and formal, are great tools to layer on to find bugs and check properties and the invariance in your system" | 5. verification skills |
| 4. prose | rules, skills, agents.md | "And then finally, you want to layer with a little bit of prose. So things like rules, skills, agents.md, things that require judgment." | 3. rules, Bugbot, skills |
| 5. human review | — | 발표에서 따로 설명하지 않는다. 슬라이드 맨 아래 칸이다 | 4. style guide, human review |

발표의 핵심 문장 세 개를 설계 원칙으로 삼는다.

| 원칙 | 인용 [1] | 운영 하네스에서의 뜻 |
|---|---|---|
| 교정은 결정적 검사로 | "whenever you're correcting your agent, think about how you can make that a deterministic check instead of adding another line to your rules or your agents.md" | 사고가 반복되면 runbook 문장을 늘리지 않고 gate나 정책으로 올린다 |
| 런타임 검증 | "giving your agent a way to run the code for itself and use debugging tools" + feature map은 "kind of like a site map of all of the features that are available in your application from the user's point of view" | 플랫폼은 앱을 실제로 돌리고 있으므로 검증 실행 환경을 이미 가진다 |
| 내부 루프 먼저 | "if your inner coding loop produces slop, then automating that loop just produces more slop" | 상시 에이전트(outer loop)는 gate와 검증(inner loop) 위에만 얹는다. LLM부터 만들지 않는다 |

Tan의 outer loop 예시는 Grok Bot routine이 Slack이나 Sentry 알림을 구독해 작업을 시작하는 구조다 [1][5]. 운영 에이전트도 같은 구조이고, 이 구조 자체는 이미 상용 코딩 에이전트에 있다 [34][35]. 그래서 이 문서는 outer loop보다 그 아래 계층에 무게를 둔다.

## 2. Mapping layers to the server and deploy domain

플랫폼은 사용자 앱 코드를 바꿀 수 없다. 하지만 서버와 배포 도메인에서는 플랫폼이 "codebase"다. 배포 API, 엔진, 프록시 설정이 곧 에이전트가 따라야 하는 구조다.

### Layer 1: Codebase → platform API that makes bad ops impossible

경고문 대신 **API에 그 행동이 존재하지 않게** 만든다.

| Feature | 막는 사고 | Mechanism | 근거 |
|---|---|---|---|
| 배포는 앱별 직렬 queue로만 | 겹친 배포가 서로 컨테이너를 지움 | MCP `deploy`와 UI가 같은 queue를 탄다. 우회 경로를 만들지 않는다 | Coolify MCP `deploy`가 배포 queue를 우회한 버그 [26] |
| Immutable deploy record | "무엇이 바뀌었나"를 모름, 롤백 대상 불명 | 배포마다 commit, image digest, Compose 스냅샷, env 이름 목록, Railpack plan hash, gate 결과를 append-only로 저장. `latest` 태그 금지, digest 고정 | Coolify 롤백은 남은 이미지에 의존하고 retention 설정에 따라 대상이 사라진다 [23] |
| Last-known-good(LKG) 포인터 | 롤백할 곳이 없음 | verification을 통과한 배포만 LKG가 된다. LKG 이미지는 정리 대상에서 뺀다 | [23] `[INFERENCE]` |
| privileged, Docker socket, host `/` mount 금지 | 컨테이너 탈출, 호스트 장악 | Compose 스키마 단계에서 거부한다. action catalog에도 없다 | Docker daemon 제어 = root 수준. host `/`를 마운트하면 호스트 파일시스템을 제한 없이 바꾼다 [12] |
| volume 삭제는 snapshot 후에만 | 데이터 손실 | `delete_volume` 도구가 없다. `retire_volume`이 snapshot을 만든 뒤 보존 기간을 두고 지운다 | Coolify 롤백은 persistent storage를 복원하지 않는다고 명시한다 [23] |
| 로그 크기, 리소스 한도 기본값 | 로그가 디스크를 채움, 한 앱이 호스트 메모리를 다 씀 | 모든 컨테이너에 `max-size`/`max-file`, `deploy.resources.limits`를 플랫폼이 넣는다 | `json-file` 드라이버 `max-size` 기본값은 unlimited다 [43]. Compose `resources.limits` [11] |
| 비밀값은 URL mode로만 | 비밀값이 LLM context와 로그에 남음 | MCP elicitation URL mode로 플랫폼 페이지에서 받는다. form mode로 비밀값을 받는 것은 스펙 위반이다 | [27] |
| 에이전트용 socket 접근은 proxy로 제한 | 하네스 자체가 공격 경로가 됨 | 감시 프로세스는 `docker-socket-proxy`로 `EVENTS`, `CONTAINERS` GET만 연다. 쓰기는 엔진 adapter를 거친다 | [13] |

### Layer 2: Static analysis → pre-deploy gates

배포 전에 기계적으로 거부한다. gate 실패는 구조화된 오류(어느 gate, 왜, 고치는 방법)로 돌려준다. Tan이 말한 "helpful lint error"의 운영판이다 [1].

| Gate | 검사 | Tool / API | 실패 시 |
|---|---|---|---|
| G1 Config lint | Compose 정규화, Layer 1 정책(금지 mount, 한도 누락) | `docker compose config`(canonical form 렌더링) [41] + 자체 정책 검사 | 배포 거부 |
| G2 Build plan check | 시작 명령, 포트, 런타임 버전, 필요한 secret 이름 | `railpack prepare --plan-out`, `--info-out`(JSON) [21]. plan에 steps, secrets, deploy(start command, variables)가 들어 있다 [20] | 거부 또는 경고 |
| G3 Dockerfile lint | 사용자 Dockerfile이 있을 때만 | hadolint [40] | 경고 |
| G4 Image scan | 알려진 취약점 | Trivy `--exit-code 1 --severity CRITICAL` [39] | 정책에 따라 거부 (Nice) |
| G5 Health gate | 새 컨테이너가 `healthy`가 될 때까지 트래픽 전환 안 함 | Docker `HEALTHCHECK`(`starting` → `healthy`/`unhealthy`, `--start-period`, `--retries`) [6]. Traefik Docker provider는 기본값(`allowEmptyServices=false`)에서 unhealthy 컨테이너를 load balancer에 넣지 않는다 [14] | 새 컨테이너 제거, 이전 컨테이너 유지 |
| G6 Smoke test | verification contract의 경로를 새 컨테이너에 직접 요청 | 플랫폼 내부 HTTP 호출 | 전환 취소 |

참고: Coolify도 rolling update에서 G5와 같은 일을 한다. 새 컨테이너가 unhealthy면 제거하고 기존 컨테이너를 유지한다 [22]. 그러니 G5 자체는 차별점이 아니다. 차별점은 G1·G2·G6을 **모든 배포 경로에 강제**하고 결과를 deploy record에 남기는 데 있다 `[INFERENCE]`.

### Layer 3: Verification → runtime verification owned by the platform

플랫폼은 앱을 실제로 돌리는 주체라서 Tan이 말한 "agent가 직접 돌려 보는" 환경을 이미 가진다.

| Feature | 시점 | Mechanism | 근거 |
|---|---|---|---|
| Container health | 상시 | Docker `HEALTHCHECK` 결과가 바뀌면 `health_status` 이벤트가 난다 [6][10] | standalone Docker restart policy는 컨테이너가 **종료될 때만** 동작한다 [7]. unhealthy로 재시작하는 기능은 2016년부터 열린 요청이다 [8]. `docker-autoheal`이 그 빈자리를 메우는 별도 컨테이너다 [9] |
| Proxy health | 상시 | Traefik service `healthcheck`(path, interval, timeout)와 `passiveHealthCheck`가 실패한 서버를 rotation에서 뺀다 [15] | |
| Post-deploy verification | 배포 직후 + probation 기간(예: 30분) | verification contract를 일정 간격으로 실행. 통과하면 LKG 승격 | Kubernetes의 startup/readiness/liveness 구분을 개념 참고로 쓴다 [37] |
| Synthetic checks | 상시 (외부 관점) | 내장 checker 또는 Uptime Kuma(HTTP keyword, JSON query, Docker container monitor, 90개 이상 알림 채널, MIT, stars 95k) [19] | Uptime Kuma는 관리용 REST API 대신 WebSocket을 쓴다고 README가 밝힌다 [19]. 연동은 webhook 알림 수신 쪽으로 한다 `[INFERENCE]` |
| Canary / blue-green | 배포 시 (Nice) | Traefik weighted round robin. 예제는 File provider 설정이다 [15] | Argo Rollouts의 AnalysisRun(성공/실패/불확정 → 진행/중단/정지)이 지표 기반 자동 롤백의 참고 모델이다 [38] |
| Resource signals | 상시 | cAdvisor(컨테이너 사용량) [17], node_exporter(호스트 디스크·메모리) [18]. MVP는 statfs 폴링으로 대체 가능 `[INFERENCE]` | |

**Feature map의 운영판: service map + verification contract.**

| Tan의 feature map [1][5] | 운영 하네스의 대응물 | 누가 채우나 |
|---|---|---|
| 사용자 관점 기능 목록, 도달 경로, 클릭할 요소 | **Service map**: 공개 route, health endpoint, 의존 서비스(DB, Redis), volume, env 이름, 실제 트래픽이 닿는 경로 | 플랫폼이 자동으로. Compose, Railpack plan [20], Traefik access log [16]에서 뽑는다 |
| 재현 가능한 CLI/driver | **Verification contract**: `GET /healthz` 200, `GET /api/items` 200 + JSON 모양, 로그인 흐름 1개 같은 실행 가능한 스모크 목록 | 사용자의 코딩 에이전트가 배포할 때 MCP 도구로 제출한다. 설계 의도가 실행 가능한 형태로 플랫폼에 넘어오는 지점이다 |
| "the thingy in the left sidebar"를 정확히 가리키는 공용 어휘 | 사고 보고서와 인계 문서가 service map의 이름을 쓴다 | 플랫폼 |

### Layer 4: Prose → rules, skills, runbooks the platform supplies

| 대상 | 내용 | 형식 |
|---|---|---|
| 사용자의 코딩 에이전트 | 배포 방법, verification contract 작성법, gate 오류 읽는 법, 인계 issue 처리법 | Agent Skill, `llms.txt`, AGENTS.md 조각 ([02](02-agent-protocols.md)의 Nice 항목) |
| 플랫폼 자체 LLM | 사고 유형별 진단 runbook(볼 로그, 비교할 diff, 분류 기준) | 내부 prompt + MCP prompts/resources |
| 사람 | 사고 보고서 템플릿 | Markdown |

Tan의 순서를 따르면 prose는 결정적 검사로 못 바꾸는 판단에만 쓴다. 예를 들어 "이 crash가 인프라 탓인가 앱 탓인가"의 애매한 경우가 그렇다.

### Layer 5: Human review → approval and incident review

| 의미 | 설계 |
|---|---|
| 파괴적·비가역 행동 승인 | 서버 측 강제 + MCP elicitation URL mode 승인 페이지 [27]. [02](02-agent-protocols.md)의 결론을 그대로 쓴다 |
| 사고 보고서 검토 | 아침에 사람이 읽는다. Tan의 말대로 사람 검토는 "빈틈 발견용"이다 [5] |
| 계층 승격(promotion) | 같은 유형의 사고가 반복되면 LLM이 "이 사고를 어느 위 계층에서 막을지"를 제안한다(새 gate, 새 contract 항목, 새 기본값). 사람이 승인하면 Layer 1–3에 들어간다 |

promotion 루프가 Tan의 "every time we correct our agents, it turns into one of these deterministic checks" [1]를 운영 도메인에서 제품 기능으로 만든 부분이다. 이 루프는 플랫폼 쪽에 gate와 contract가 있어야만 성립한다 `[INFERENCE]`.

## 3. Can the platform agent do useful work without design docs?

플랫폼은 빌드를 하므로 저장소를 이미 가진다. 가진 것과 없는 것을 나눈다.

| 플랫폼이 가진 정보 | 플랫폼에 없는 정보 |
|---|---|
| 배포된 commit의 소스, LKG와 실패 버전 사이 diff | 기능의 기대 동작, 비즈니스 불변식 |
| Railpack plan, Compose, env 이름 diff | 어떤 오류가 허용 가능한지 |
| 컨테이너 로그, Docker events, exit code, OOM 여부 | 고칠 때의 설계 선택지와 우선순위 |
| health, smoke, synthetic 결과, 트래픽 | 데이터 마이그레이션의 의도 |

결론:

- **의도 없이 처리 가능**: 롤백(LKG가 정답지), unhealthy 재시작, 디스크 정리(volume 제외), 리소스 한도 경고. 정답이 "이전 상태"나 "운영 정책"으로 정해진다.
- **의도 없이 할 수 있는 진단**: 실패 버전 diff에서 stack trace가 가리키는 파일 찾기, "배포 후 N분 안에 crash" 같은 상관관계, env 누락 찾기. 사고 보고서와 재현 묶음까지는 만든다.
- **의도가 필요**: 앱 코드 수정. 그래서 인계한다.
- **의도를 넘겨받는 통로**: verification contract. 사용자 에이전트가 배포할 때 실행 가능한 검사로 넘기면 플랫폼은 그 의도를 상시 검증할 수 있다 `[INFERENCE]`.

| 사고 유형 (예시) | 1차 소유자 | 결정적 행동 | LLM 역할 | 인계 |
|---|---|---|---|---|
| 배포 직후 crash loop | 앱 | probation 중이면 LKG로 자동 롤백 | diff·로그로 원인 후보, 보고서 | issue + 재현 묶음 |
| unhealthy 지속(프로세스는 살아 있음) | 불명 | 재시작(횟수 예산 안에서) | 패턴 분석 | 반복 시 |
| OOM kill (`oom` 이벤트) | 앱 또는 한도 설정 | 한도 내 재시작, 반복 시 freeze | 메모리 추세와 배포 상관 | 한도 상향 승인 요청 또는 issue |
| 디스크 임계 초과 | 인프라 | build cache, dangling image, 오래된 로그 정리(volume 제외) | 무엇이 채웠는지 요약 | 없음 |
| 의존 서비스(DB) 다운 | 인프라 | DB 컨테이너 재시작 | 영향 범위 | 데이터 문제면 사람 승인 |
| 필수 env 누락 | 배포 설정 | 배포 거부(gate) | 없음 | gate 오류로 즉시 반환 |

사고 분류 전체는 이 문서 범위 밖이다. 위 표는 하네스 설계에 필요한 최소 구분이다.

## 4. Always-on agent architecture

### Pipeline

```text
Event sources                Deterministic core                         LLM (event-driven)          Outputs
-------------                ------------------                         ------------------          -------
Docker events stream  ──┐
 (die, oom, health_status,   ┌─> Signal normalizer
  restart, start)        ├──>│   (app, deploy_id, kind, ts)
Deploy lifecycle events ─┤   │
Probe results           ─┤   └─> Incident correlator ──> Rule engine ──> Policy check ──> Engine adapter
 (contract, Traefik,     │        (open/merge/close,        (crash loop,     (action catalog,  (rollback, restart,
  Uptime Kuma webhook)   │         dedupe window)            unhealthy,       tier, budget,     prune)
Host metrics (disk/mem) ─┘                                   disk)            circuit breaker)        │
                                        │                                         ▲                  ▼
                                        └──── incident opened/escalated ──> Diagnose (read-only ──── proposals
                                                                             tools: logs, diff,       (catalog only)
                                                                             plan, events)
                                                                                  │
                                                                                  ▼
                                                                Incident record (append-only) ──> Handoff
                                                                 + report.md                      (GitHub issue,
                                                                                                   MCP resource)
```

### Where the LLM sits

| 단계 | 담당 | 이유 |
|---|---|---|
| 감지 (crash loop, unhealthy, OOM, 디스크) | **규칙** | 이벤트 기반이고 판정이 수치로 정해진다. Docker events가 `die`(exitCode 포함), `oom`, `health_status`를 준다 [10] |
| 상관·중복 제거 | **규칙** | 같은 앱, 같은 deploy, 시간 창 |
| 배포 직후 실패 롤백 | **규칙** | 1초라도 빨라야 하고, LLM API 장애나 사용량 한도와 무관해야 한다. Swarm도 `update_config.failure_action: rollback`을 규칙으로 둔다 [11] |
| unhealthy 재시작 | **규칙** | autoheal과 같은 단순 규칙 [9]. 재시작 예산(예: 30분에 3회)을 넘으면 freeze |
| 디스크 정리 | **규칙** | 대상이 정책으로 정해진다(volume 제외) |
| 규칙에 안 맞는 사고의 원인 추정 | **LLM** | 로그, diff, plan을 함께 읽고 가설을 세우는 일 |
| 사고 보고서, 인계 issue 작성 | **LLM** | 사람과 다른 에이전트가 읽을 글 |
| 다음 행동 제안 | **LLM → 정책** | catalog 안의 행동만 제안할 수 있다. 실행 여부는 policy check가 정한다 |
| 계층 승격 제안 | **LLM → 사람** | 새 gate나 contract 항목은 사람 승인 |

### Action catalog and policy

| Tier | 행동 예 | 실행 조건 |
|---|---|---|
| T0 read-only | 로그 조회, inspect, diff, 지표 조회 | 항상 허용 |
| T1 reversible | LKG 롤백, 재시작, 이미 정해진 범위의 정리 | 규칙 또는 정책 허용 시 자동. 앱별 예산(예: 롤백은 deploy당 1회) |
| T2 lossy / external | 한도 변경, 도메인 변경, 비밀값 교체, volume 보존기간 만료 | 사람 승인 (URL mode 페이지) [27] |
| T3 forbidden | privileged, socket mount, host `/` mount, volume 즉시 삭제 | catalog에 없다 (Layer 1) |

Circuit breaker: 롤백 대상(LKG)도 실패하면 앱을 freeze하고 사람에게 알린다. 자동 행동이 연쇄하지 않게 한다 `[INFERENCE]`.

### Prompt injection boundary

앱 로그와 HTTP 응답 본문은 앱 사용자가 조작할 수 있는 데이터다. Claude Code scheduled tasks도 API로 받은 `text`를 `<routine-fire-payload>` 블록으로 감싸 "신뢰하지 않는 데이터"로 표시한다 [34]. 하네스는 같은 원칙을 쓴다. 로그는 LLM에 데이터로만 넣고, LLM 도구는 T0와 "제안"뿐이며, 실행은 정책 엔진만 한다 `[INFERENCE]`.

### Cost: polling vs event-driven

Claude API 가격(2026-12-06 확인): Sonnet 5.5 입력 2달러/MTok, 출력 10달러/MTok. Haiku 5.5(프롬프트 10만 토큰 이하) 입력 0.10달러/MTok, 출력 0.50달러/MTok [36]. 아래 토큰 수는 가정이고 계산은 `[INFERENCE]`다.

| 방식 | 가정 | Sonnet 5.5 월 비용 | Haiku 5.5 월 비용 |
|---|---|---|---|
| LLM 폴링 | 60초마다 1회, 입력 20k + 출력 300 토큰, 30일(43,200회) | 약 1,858달러 | 약 93달러 |
| Event-driven 진단 | 사고 1건 = 호출 8회, 총 입력 240k + 출력 12k | 사고당 약 0.60달러. 월 30건이면 약 18달러 | 사고당 약 0.03달러 |
| 일일 요약 | 하루 1회 | 무시할 수준 | 무시할 수준 |

결론: 감지는 규칙과 Docker events 스트림이 맡고, LLM은 사고가 열리거나 커질 때만 부른다. 이렇게 하면 LLM 비용이 사고 수에 비례하고, 조용한 서버의 비용은 거의 0이다. 폴링형 LLM 감시는 소형 셀프호스팅 서버의 요금보다 비쌀 수 있다 `[INFERENCE]`.

비교: 사용자의 Claude Code를 알림으로 깨우는 방식은 구독 사용량을 쓰고, 작업당 API fire가 시간당 30회, 계정당 100회로 제한된다 [34]. 연구 미리보기(research preview) 단계라 동작과 API가 바뀔 수 있다 [34].

### Data model (minimum)

| Entity | Fields |
|---|---|
| `Deploy` (immutable) | id, app, commit, image digest, compose snapshot, env 이름 hash, Railpack plan hash, gate 결과, verification 결과, status(`gating`/`probation`/`verified`/`rolled_back`/`quarantined`), LKG 여부 |
| `Signal` | app, deploy_id, kind(`die`/`oom`/`unhealthy`/`probe_fail`/`disk`), payload, ts |
| `Incident` | id, app, signals[], suspect deploy, 상태, actions[], report, handoff refs |
| `Action` (append-only) | incident, catalog 항목, tier, 행위자(`rule`/`llm-proposal`/`human`), 정책 판정, 결과 |
| `VerificationContract` | app, checks[](method, path, 기대 status, 응답 모양), 제출자, 제출 deploy |

## 5. Handoff to the user's coding agent

### Options

| Option | 동작 | 사용자 노트북이 꺼져 있을 때 | 받는 쪽 지원 | 설치 비용 | 위험 |
|---|---|---|---|---|---|
| **GitHub issue + repro bundle** | `POST /repos/{owner}/{repo}/issues` [31]로 issue 생성, 라벨 부착 | 그대로 쌓인다. 클라우드 에이전트가 issue 이벤트로 바로 시작할 수도 있다 | claude-code-action(멘션, issue 할당, 자동화 프롬프트) [32], Claude Code scheduled task의 Issue 이벤트 trigger [34], Cursor Automations의 Issue label 변경 trigger [35], Copilot에 issue 할당(REST·GraphQL) [33] | GitHub App 또는 토큰 1개 | public 저장소면 로그가 공개된다. redaction 필수 |
| **MCP resource** (`incident://...`) | 사용자 에이전트가 이미 붙여 둔 플랫폼 MCP 서버에서 읽는다 | 다음 세션까지 아무 일도 일어나지 않는다. resource 구독 알림은 클라이언트가 연결돼 있을 때만 받는다 [28] | 모든 MCP 클라이언트 | 추가 설치 없음 | 없음. 데이터가 플랫폼 밖으로 안 나간다 |
| **Webhook → vendor automation** | Claude Code scheduled task `/fire` [34] 또는 Cursor webhook trigger [35]에 POST | 클라우드에서 즉시 시작 | vendor별 adapter 필요 | 사용자가 vendor 쪽 작업과 토큰을 만든다 | vendor API가 실험 단계다(`experimental-cc-routine-2026-04-01` 헤더) [34] |
| **A2A task** | 플랫폼 에이전트가 A2A client로 사용자 에이전트에 Task 전송. 상태 `SUBMITTED`/`WORKING`/`INPUT_REQUIRED`/`COMPLETED`/`FAILED` 등 [29] | 사용자 에이전트가 상시 A2A 서버로 떠 있어야 한다 | `a2a-serve`로 Claude Code 등을 A2A 에이전트로 감쌀 수 있으나 pre-1.0이다 [30]. 코딩 에이전트 네이티브 지원은 얇다 ([02](02-agent-protocols.md)) | 사용자가 서버와 네트워크 노출을 설정 | 노출된 에이전트 엔드포인트가 새 공격면 |

**추천** `[INFERENCE]`:

- Must: GitHub issue(비동기 + 에이전트 trigger 생태계가 가장 넓다) + MCP resource와 도구(`list_incidents`, `get_incident`, `get_repro_bundle`).
- Nice: Claude Code `/fire`와 Cursor webhook adapter 하나.
- Skip: A2A. 단 발표에서 "같은 Incident 모델을 A2A Task로 매핑할 수 있다"는 설계 그림만 보인다.

### Repro bundle (issue 본문과 MCP resource가 공유하는 내용)

| Field | 예 |
|---|---|
| Summary | "v2(`abc123`) 배포 47분 뒤 crash loop. 플랫폼이 v1(`9f1e0d`)로 롤백함" |
| Evidence | exit code, `die` 횟수와 시각, 마지막 로그 200줄(redacted), 실패한 contract 항목 |
| Change set | LKG..실패 버전 commit 범위, 바뀐 파일, env 이름 diff, Railpack plan diff |
| Reproduce | 격리 보관한 실패 이미지 digest, `docker run` 명령(env 이름만, 값 제외) |
| Acceptance | 수정 배포가 통과해야 할 verification contract 항목. 이번 사고에서 추가 제안된 regression check 포함 |
| Boundary | "플랫폼은 앱 코드를 고치지 않았다. 원인 후보는 가설이다" |

Acceptance 칸 덕분에 인계가 산문 요청이 아니라 실행 가능한 검사로 끝난다. Tan의 순서(산문보다 검증)를 인계 형식에도 적용한 것이다 [1] `[INFERENCE]`.

## 6. Can the user's coding agent already do this alone?

| Capability | Claude Code 혼자 (+ Coolify MCP, scheduled tasks) | 플랫폼 하네스 | Differentiator? |
|---|---|---|---|
| 밤에 알림으로 깨어나 진단 | 가능. API trigger를 알림 시스템에 연결하는 용도가 문서에 있다 [34] | 가능 | **아니다** |
| 진단 보고서, issue 작성 | 가능 | 가능 | **아니다** |
| 배포 큐, 금지 mount, snapshot 없는 삭제 차단 (Layer 1) | 불가. 클라이언트 쪽 규칙(prose)일 뿐 서버를 강제하지 못한다. 다른 에이전트나 사람이 우회한다 | 서버가 거부 | **그렇다** |
| 모든 배포 경로에 gate 강제 (Layer 2) | 자기 세션에서만. 다른 경로의 배포는 못 막는다 | 엔진 앞에서 강제 | **그렇다** |
| 초 단위 자동 롤백 | LLM 세션 시작, 사용량 한도, 시간당 fire 한도에 걸린다 [34]. Coolify 알림은 상태 변화 후 2분 기다렸다 보낸다 [24] | Docker events → 규칙 → 롤백 | **그렇다** (속도와 독립성) |
| 서버 자격증명 노출 범위 | 클라우드 세션이 사용자 서버의 배포 토큰과 네트워크 접근을 가져야 한다. 행동은 사용자 계정으로 기록된다 [34] | 서버 안에서 최소 권한(socket proxy) [13] | **그렇다** |
| verification contract 상시 실행과 LKG 관리 | 직접 cron을 짜면 비슷하게 가능하나 상태(LKG, deploy record)를 둘 곳이 없다 | 내장 | 부분적 |
| 반복 사고를 gate로 승격 | 제안은 가능, 서버에 강제는 불가 | 승인 후 강제 | **그렇다** |

요약: LLM 부분(진단, 글쓰기)은 사용자의 에이전트가 이미 한다. 하네스 부분(강제, 결정적 행동, 상태, 최소 권한 vantage)은 서버 쪽에만 있을 수 있다. 제품 문장은 "상시 운영 에이전트"보다 **"어떤 에이전트가 배포하든 서버가 지키는 운영 하네스, 그 위의 작은 진단 에이전트"**가 정확하다 `[INFERENCE]`.

기존 엔진과의 차이도 정리한다.

| 기능 | Coolify 현재 | 하네스 추가분 |
|---|---|---|
| 배포 시 health gate | 있다. unhealthy면 새 컨테이너 제거 [22] | 같은 것 + G1·G2·G6과 기록 |
| 런타임 상태 알림 | 있다. 예기치 않은 정지, 재시작 한도 도달, 디스크, 이미지 취약점 [24] | 알림이 아니라 사고 단위 처리와 행동 |
| 롤백 | 수동 또는 API(`POST /applications/{uuid}/rollback`) [23] | 배포 후 실패 시 자동, LKG 기준 |
| 외부 endpoint 검사, 앱 흐름 검사 | 범위 밖이라고 문서가 밝힌다 [25] | verification contract |

## 7. Five-week scope

### Components

Effort는 4명 × 5주, 구현 가용량 약 15 pw, AI 코딩 도구 적극 사용을 가정한 추정이다. 모두 `[INFERENCE]`.

| ID | Component | 계층 | Priority | Effort (pw) | 엔진 의존 |
|---|---|---|---|---|---|
| M1 | Deploy record, 앱별 queue, LKG | L1 | Must | 0.5–1 (Coolify 위, 롤백은 Coolify API) / 2–2.5 (자체 엔진, 04의 state·logs·rollback) | adapter |
| M2 | Pre-deploy gates G1, G2, G5, G6 | L2 | Must | 1–1.5 | G5는 엔진 |
| M3 | Event watcher(Docker events via socket proxy) + signal + incident correlator | L3 | Must | 1–1.5 | 없음 |
| M4 | 결정적 remediation(자동 롤백, 재시작 예산, 디스크 정리, circuit breaker) | L3 | Must | 1–1.5 | adapter |
| M5 | Action catalog, policy check, 승인 페이지(URL mode) | L1·L5 | Must | 1–1.5 | 없음 |
| M6 | LLM 진단 + 사고 보고서 (event-driven, T0 도구만) | L4 | Must | 1–1.5 | 없음 |
| M7 | 인계: GitHub issue + MCP resource·도구 + 사용자용 MCP 배포 도구 | L4 | Must | 1–1.5 | 없음 |
| M8 | Verification contract 제출 도구 + 실행기(배포 직후 + probation) | L3 | Must | 1 | 없음 |
| M9 | 장애 주입 앱, 데모 시나리오, 측정(MTTD, MTTR) | — | Must | 0.5 | 없음 |
| N1 | Promotion 제안(사고 → 새 gate/contract 항목) | L5 | Nice | 0.5–1 | 없음 |
| N2 | Uptime Kuma webhook 수신 또는 내장 외부 synthetic | L3 | Nice | 0.5 | 없음 |
| N3 | Trivy gate G4 | L2 | Nice | 0.5 | 없음 |
| N4 | Claude Code `/fire` 또는 Cursor webhook adapter | L4 | Nice | 0.5 | 없음 |
| N5 | Traefik 가중치 canary | L3 | Nice | 1–1.5 | 자체 엔진 |
| N6 | cAdvisor·node_exporter 지표와 임계 규칙 | L3 | Nice | 0.5–1 | 없음 |
| S | A2A, multi-server, ML 이상 탐지, 앱 코드 자동 수정, DB 마이그레이션 롤백, 로그 저장소(Loki 등), formal verification | — | Skip | — | — |

### Bundles and relation to build stages

| Bundle | 구성 | Effort (pw) | Fits 15 pw | 관계 |
|---|---|---|---|---|
| Ops-on-Coolify | Coolify를 엔진으로, 하네스를 같은 호스트의 sidecar로. 롤백은 Coolify API [23], 감지는 Docker events 직접 | M1 0.5–1 + M2–M9 7.5–10.5 + adapter 1–2 = 약 9–13.5 | 들어간다. 여유는 작다 | Stage 0 + 하네스. Depth는 하네스 쪽에만 생긴다 |
| **H1-ops (추천, 판정 gate 포함)** | 1–2주차: Ops-on-Coolify로 데모 루프를 끝까지 완성. 3주차 초 판정: 데모가 돌면 3–5주차에 자체 Stage 1 배포 경로(컨테이너 교체, Traefik label, Railpack)를 만들어 M1·M2·M4를 옮긴다. 안 돌면 Ops-on-Coolify에 머문다 | 엔진 중립 부품 5.5–7.5 + Coolify adapter 1 + Stage 1 배포 경로 4–5.5(04: lifecycle 2–3, routing 0.5–1, TLS 설정 0.5, Railpack 1) + 자체 M1 2–2.5 + M2 1–1.5 + M4 1–1.5 = 약 14.5–19.5 | 그대로는 상한 초과. 단일 컨테이너 앱만 지원, Nice 전부 포기, G6을 M8 실행기로 합치면 약 13–15로 추정 | [04](04-build-scope.md)의 H1과 같은 구조. 엔진 interface에 `deploy`, `rollback(deploy_id)`, `restart`, `prune` 네 개 행동을 둔다 |
| Stage1-full | 처음부터 자체 엔진 + 하네스 | H1-ops에서 Coolify adapter 1을 뺀 약 13.5–18.5 | 초과 위험. 후퇴 경로가 없다 | [04](04-build-scope.md) Stage 1(11.5–15.5 pw)의 agent layer 자리에 하네스가 들어간다. 04의 "intent → plan"(2–2.5 pw)은 이 후보에서 빠진다 |

H1-ops에서 하네스가 엔진 중립인 이유: 감지는 엔진이 아니라 Docker daemon의 이벤트를 직접 읽고(`docker-socket-proxy`로 `EVENTS`, `CONTAINERS`만 연다 [13]), 행동은 adapter로 보낸다. 그래서 Coolify에서 자체 엔진으로 바꿔도 M3, M5–M9는 그대로다 `[INFERENCE]`.

README의 수정 핵심 문장("비용이 보이는 계획 → 승인 → 적용 → 표준 산출물")과의 관계: 이 후보에서는 "비용이 보이는 계획"을 빼고 그 자리에 하네스를 넣는다. 승인 강제(M5)와 표준 산출물(Compose 스냅샷이 deploy record에 남는다)은 그대로 이어진다.

### Demo loop

| Step | 무슨 일이 일어나나 | 필요한 부품 | 측정 |
|---|---|---|---|
| 0. Baseline | 사용자의 Claude Code가 MCP로 v1 배포, verification contract 제출. gate 통과, probation 통과, LKG = v1 | M1, M2, M7, M8 | gate 결과가 deploy record에 남는다 |
| 1. Bad deploy | v2 배포. 시작은 정상이라 G5·G6 통과. v2는 일정 시간 뒤(예: 특정 요청이나 타이머) crash하도록 심어 둔다 | M9 | — |
| 2. Night crash loop | v2 컨테이너가 반복 종료. `die`(exitCode≠0) 이벤트 연속 [10] | M3 | MTTD: 첫 `die`부터 사고 열림까지 |
| 3. Deterministic rollback | 규칙 "LKG 이후 유일한 변경이 v2이고 5분에 `die` 3회 이상" → T1 롤백. v1로 교체 후 contract 재실행. v2 이미지는 quarantine | M4, M5, M1, M8 | MTTR: 사고 열림부터 contract 통과까지. 비교 기준: Coolify 알림 2분 대기 + 수동 롤백 [24][23] |
| 4. Diagnosis | 사고가 열리면 LLM 1회 체인 호출. 로그(redacted), v1..v2 diff, plan diff로 "앱 버그, 원인 후보 파일" 판정 | M6 | 토큰 수, 비용 |
| 5. Incident report | 보고서 Markdown, action log(누가 무엇을 왜) | M6, M1 | — |
| 6. Handoff | 라벨 붙은 GitHub issue 생성 + `incident://` resource. 아침에 사용자 에이전트가 읽고 v3 수정 → 같은 gate와 contract(Acceptance 항목 포함)로 배포 | M7 | issue에서 v3 verified까지 |
| 7. (Nice) Promotion | 같은 유형 재발 방지 contract 항목을 제안, 사람이 승인 | N1 | — |

데모의 메시지는 "LLM이 밤에 고쳤다"가 아니라 **"규칙이 1분 안에 되돌렸고, LLM은 아침에 읽을 글을 썼고, 고치는 일은 의도를 가진 에이전트에게 실행 가능한 검사와 함께 넘어갔다"**이다 `[INFERENCE]`.

## Interpretation

### Cost

- Ops-on-Coolify는 약 9–13.5 pw로 가용량 안에 들어간다. H1-ops는 약 14.5–19.5 pw라 단일 컨테이너 앱 한정, Nice 포기 같은 자르기가 있어야 15 pw에 맞는다. 3주차 초 판정 gate가 일정 위험을 막는다 `[INFERENCE]`.
- 운영 비용 쪽에서는 event-driven 설계가 필수다. 폴링형 LLM 감시는 Sonnet 5.5 기준 월 약 1,860달러로 셀프호스팅의 비용 동기와 맞지 않는다 [36] `[INFERENCE]`.
- 숨은 비용은 [04](04-build-scope.md)와 같다. Docker socket 권한, 그리고 하네스가 새 공격면이 되는 문제다. socket proxy와 action catalog가 그 비용을 줄인다 [13] `[INFERENCE]`.

### Depth

- 팀이 설명할 수 있게 되는 것: Docker health 상태 기계와 restart policy의 한계(unhealthy는 재시작 안 됨 [7][8]), 이벤트 스트림 기반 감지, 상관·중복 제거, 자동 롤백 조건과 circuit breaker, LKG와 immutable 기록, 정책 엔진의 tier 설계, LLM과 결정적 경로의 경계, prompt injection 경계.
- 면접 소재: "왜 롤백은 LLM이 안 하나", "왜 폴링 대신 이벤트인가", "왜 GitHub issue가 A2A보다 나은 인계 수단인가"처럼 근거를 대고 답할 설계 결정이 많다 `[INFERENCE]`.

### Differentiation

- **하네스는 강하고 LLM은 약하다.** 6절 표대로, 진단과 글쓰기는 Claude Code scheduled tasks와 Cursor Automations가 이미 한다 [34][35]. 서버 쪽 강제(Layer 1·2), 초 단위 결정적 롤백, 최소 권한 vantage, LKG 관리는 사용자의 코딩 에이전트가 혼자 할 수 없다.
- Coolify와 비교하면 health gate와 알림은 이미 있고 [22][24], 없는 것은 자동 롤백, 사고 단위 처리, verification contract, 인계 형식이다 [23][25]. Coolify가 자동 롤백을 추가하는 것은 어렵지 않아 보이므로, 발표의 중심은 개별 기능보다 **pyramid를 서버 도메인에 옮긴 설계 전체**에 둔다 `[INFERENCE]`.
- Claude Code 단독 테스트: "Claude Code가 혼자 할 수 있으면 차별점이 아니다"를 적용하면 M6과 issue 작성은 탈락하고 M1–M5, M8은 남는다. 그래서 LLM 부품은 Must 중 가장 작게 유지한다.

## Unverified

- 슬라이드의 "cost" 화살표 의미. 발표에서 설명하지 않았다. "아래 계층일수록 교정 비용이 반복된다"는 해석은 추정이다 [2].
- 이전 livestream의 계층 순서는 2차 자료 [5]에서만 확인했다. 원본 X 영상은 보지 않았다.
- 비용 계산의 토큰 수(폴링 20k, 사고당 240k)와 사고 빈도(월 30건). 실측하지 않았다.
- 소형 VPS 월 요금. 이 문서와 README 모두 조사하지 않았다.
- Coolify webhook 알림 payload를 Claude Code `/fire`의 `text` 필드에 바로 넣을 수 있는지. 형식이 달라 중계기가 필요할 것으로 보지만 확인하지 않았다 [24][34].
- Coolify가 자동 롤백을 로드맵에 두었는지. 조회하지 않았다.
- Uptime Kuma 2.x에 공식 관리 API가 생겼는지. README 문구만 확인했다 [19].
- 모든 effort 수치와 bundle 합계.

## Sources

1. AI Engineer CODE 2026, "All Code Is Slop (Except Mine)" talk page and transcript — https://ai.engineer/code/2026/talks/lauren-tan
2. Talk slide at 01:03:55, "the poteto pyramid" — https://ai.engineer/reading/code-2026/images/lauren-tan-3835.jpg
3. YouTube, "All Code Is Slop (Except Mine) — Lauren Tan, SpaceXSI" (oEmbed title checked) — https://www.youtube.com/watch?v=O_zcc6Xl12g
4. YouTube, AIE CODE Day 1 livestream, 1:01:02 — https://www.youtube.com/watch?v=ZZ19zhYnDKY&t=3662s
5. Remy, "Trust First, Then Parallel: What Lauren Tan's Talk Actually Argues" (2026-10-05, secondary) — https://redreamality.com/blog/lauren-tan-poteto-trust-before-parallel/
6. Dockerfile reference, `HEALTHCHECK` — https://docs.docker.com/reference/dockerfile/#healthcheck
7. Docker, Start containers automatically (restart policies) — https://docs.docker.com/engine/containers/start-containers-automatically/
8. moby/moby #28400, "trigger restart from unhealthy status" (open since 2016-11-14) — https://github.com/moby/moby/issues/28400
9. willfarrell/docker-autoheal — https://github.com/willfarrell/docker-autoheal
10. `docker system events` reference — https://docs.docker.com/reference/cli/docker/system/events/
11. Compose Deploy Specification (`restart_policy`, `update_config`, `rollback_config`, `resources`) — https://docs.docker.com/reference/compose-file/deploy/
12. Docker Engine security, Docker daemon attack surface — https://docs.docker.com/engine/security/
13. Tecnativa/docker-socket-proxy — https://github.com/Tecnativa/docker-socket-proxy
14. Traefik Docker provider (`allowEmptyServices`) — https://doc.traefik.io/traefik/reference/install-configuration/providers/docker/
15. Traefik HTTP services, load balancer, health checks, WRR — https://doc.traefik.io/traefik/reference/routing-configuration/http/load-balancing/service/
16. Traefik logs and access logs — https://doc.traefik.io/traefik/observe/logs-and-access-logs/
17. google/cadvisor — https://github.com/google/cadvisor
18. prometheus/node_exporter — https://github.com/prometheus/node_exporter
19. louislam/uptime-kuma README — https://github.com/louislam/uptime-kuma
20. Railpack architecture overview (build plan) — https://railpack.com/architecture/overview
21. Railpack CLI reference (`prepare --plan-out`, `--info-out`) — https://railpack.com/reference/cli
22. Coolify docs, Rolling Updates — https://coolify.io/docs/applications/deployments/rolling-updates
23. Coolify docs, Rollbacks — https://coolify.io/docs/applications/deployments/rollbacks
24. Coolify docs, Notification Events — https://coolify.io/docs/core/notifications/events
25. Coolify docs, Monitoring Overview — https://coolify.io/docs/core/observability/monitoring/overview
26. coollabsio/coolify #12442 (MCP deploy bypassing the deployment queue) — https://github.com/coollabsio/coolify/issues/12442
27. MCP Elicitation (2026-07-28), URL mode — https://modelcontextprotocol.io/specification/2026-07-28/client/elicitation
28. MCP Resources (2026-07-28), subscriptions — https://modelcontextprotocol.io/specification/2026-07-28/server/resources
29. A2A Protocol Specification (task states) — https://a2a-protocol.org/latest/specification/
30. a2aproject/a2a-serve docs — https://github.com/a2aproject/a2a-serve/blob/main/docs/index.md
31. GitHub REST API, Create an issue — https://docs.github.com/en/rest/issues/issues#create-an-issue
32. anthropics/claude-code-action README — https://github.com/anthropics/claude-code-action
33. GitHub Changelog, Assign issues to Copilot using the API (2025-12-03) — https://github.blog/changelog/2025-12-03-assign-issues-to-copilot-using-the-api/
34. Claude Code docs, Automate work with scheduled tasks (formerly routines) — https://code.claude.com/docs/en/routines
35. Cursor / Grok Build docs, Automations — https://cursor.com/docs/cloud-agent/automations
36. Claude API pricing — https://platform.claude.com/docs/en/about-claude/pricing
37. Kubernetes, Liveness, Readiness, and Startup Probes — https://kubernetes.io/docs/concepts/workloads/pods/probes/
38. Argo Rollouts, Analysis & Progressive Delivery — https://github.com/argoproj/argo-rollouts/blob/master/docs/features/analysis.md
39. Trivy docs, exit code — https://github.com/aquasecurity/trivy/blob/main/docs/guide/configuration/others.md
40. hadolint/hadolint — https://github.com/hadolint/hadolint
41. `docker compose config` reference — https://docs.docker.com/reference/cli/docker/compose/config/
42. Round 1 documents: [02-agent-protocols.md](02-agent-protocols.md), [03-agent-deploy-cases.md](03-agent-deploy-cases.md), [04-build-scope.md](04-build-scope.md)
43. Docker JSON File logging driver (`max-size` default unlimited) — https://docs.docker.com/engine/logging/drivers/json-file/
