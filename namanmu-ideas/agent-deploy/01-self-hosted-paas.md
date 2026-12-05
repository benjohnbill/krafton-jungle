---
scope: Q1 — 셀프호스팅 PaaS(Dokploy, CapRover, Coolify 외)의 구조, API, 에이전트 지원 현황
role: 배포 엔진 후보 평가 + 경쟁 제품 조사. 00-design.md의 세 축과 중단 기준 1번을 판정한다
updated: 2026-12-06
sources_checked: 2026-12-06
---

# Q1: Self-hosted PaaS survey

## Summary

- **Kill criterion 1은 "부분 충족"이다.** 세 필수 제품 중 둘이 이미 에이전트가 프로토콜로 배포하는 통로를 공식 제공한다. Coolify는 코어에 내장된 MCP 서버(`/mcp`, Streamable HTTP, 권한 범위가 있는 토큰, 파괴적 작업에 `confirm=true`)를 v4.1.0(2026-05-18)부터 제공한다 [57][53][54]. Dokploy는 공식 `@dokploy/mcp`(API 전체를 508개 도구로 노출)와 CLI, SDK를 v0.29.0(2026-04-17)에 출시했다 [21][14][15]. 클로즈드 소스인 Easypanel도 원격 MCP를 내장한다 [72]. "에이전트가 프로토콜로 배포한다"는 자리 자체는 이미 차 있다.
- **"용도 기반" 배포를 끝까지 하는 제품은 없다.** 가장 가까운 것은 Dokploy AI Assistant다. 자연어 요구를 받아 compose 후보 3개를 만들고 `ai.deploy`로 생성까지 한다 [17][18][19]. 그러나 프롬프트가 `build:`를 금지하고 공개 이미지만 쓰게 한다 [18]. 그래서 사용자 자신의 코드("내 Next.js 앱 + Postgres, 싸게")는 다루지 못한다. 비용 판단, 검증 루프, 승인 흐름도 없다.
- **Stage-0 엔진으로는 Coolify를 1순위, Dokploy를 2순위로 본다** [INFERENCE]. Coolify는 전체 Apache-2.0이고, 앱마다 표준 `docker-compose.yaml`을 만들어 `docker compose up`으로 띄운다 [47][48]. 제거 후에도 앱 컨테이너가 계속 돈다 [62]. 토큰 권한 모델도 에이전트용으로 가장 성숙했다 [56]. Dokploy는 TypeScript라 팀이 읽기 쉽고 API 범위가 가장 넓다. 다만 앱을 Swarm 서비스로 돌려서 Exit 산출물이 덜 표준적이고, `/proprietary` 폴더는 소스 공개 상용 라이선스(DSAL)다 [2][3][4].
- **CapRover는 엔진으로 부적합하다.** API 공식 문서가 "라우트 코드가 정본"이라고 할 만큼 비공식이다 [34]. 인증은 관리자 비밀번호 로그인 토큰뿐이고 범위 지정 API 키가 없다 [34][32]. MCP와 AI 기능도 공식으로는 없다(커뮤니티 MCP 최대 10 stars) [44]. 빌드 방식은 `captain-definition`(Dockerfile 래퍼)뿐이다 [35].
- **라이선스는 세 제품 모두 Apache-2.0 코어라 감싸는 오픈소스 제품을 만들 수 있다.** 주의점이 두 가지 있다. Dokploy는 SSO, 감사 로그, 커스텀 역할 등 `/proprietary` 폴더를 프로덕션에 쓰려면 상용 계약이 필요하다 [3]. CapRover는 유료 기능 수정과 재배포를 막던 부록을 master에서 2026-11-20에 삭제했다 [30]. 그러나 최신 릴리스 태그 v1.16.2에는 부록이 아직 남아 있다.
- **"에이전트 우선 셀프호스팅 PaaS"를 표방하는 소형 신생 프로젝트가 이미 있다.** agentic-hosting(34 stars), Better-PaaS(58), Nerdit(57)이다 [78][79][80]. 셋 다 2026년에 생겼고 채택은 미미하다. 빈자리는 "에이전트가 조작 가능한 PaaS"가 아니라 "용도를 배포 설계로 번역하는 엔진 중립 계층"으로 좁혀야 한다 [INFERENCE].

## Comparison table

Stars와 릴리스는 2026-12-06에 `gh repo view`로 확인한 값이다.

### Required products

| Item | Dokploy | Coolify | CapRover |
|---|---|---|---|
| Stack | TypeScript, Next.js + tRPC, PostgreSQL [9][1] | PHP 8.4, Laravel, Livewire, PostgreSQL 15, Redis 7 [46] | TypeScript, Express, Node.js 24 [31][29] |
| Container runtime | Docker Swarm 필수. 설치 시 `docker swarm init` [27]. Application = Swarm 서비스(`docker.createService`) [4]. Compose = `docker compose up -d` 또는 `docker stack deploy` [5] | 단일 서버 Docker + 앱마다 생성한 `docker compose` [47]. Swarm은 deprecated이고 v5에서 제거 예정 [60] | Docker Swarm 필수. 단일 노드도 Swarm으로 초기화 [33]. 앱 = Swarm 서비스 [33] |
| Reverse proxy / SSL | Traefik, Let's Encrypt `certResolver` [7][9] | Traefik(기본) 또는 Caddy, Let's Encrypt 자동 [49] | nginx + certbot 컨테이너(`captain-nginx`, `captain-certbot`) [32] |
| Build | Nixpacks(기본), Railpack, Dockerfile, Heroku/Paketo Buildpacks, Static [10][8] | Nixpacks, Railpack(beta), Static, Dockerfile, Docker Compose [50] | `captain-definition`만: `imageName`, `dockerfilePath`, `dockerfileLines`, `templateId` 중 하나 [35] |
| Public API | tRPC를 OpenAPI로 노출. `/api/<router>.<proc>`, 554 paths [12][11] | REST `/api/v1`, OpenAPI 234 paths. 자체 호스팅은 관리자가 API를 켜야 한다 [51][52] | `/api/v2` HTTP. 공식 스펙 없음. "라우트 코드가 정본" [34] |
| Auth | 사용자별 API 키, `x-api-key` 헤더. 권한은 키 생성자 역할을 따른다 [11][14] | 팀 단위 Bearer 토큰. 능력은 `read`, `read:sensitive`, `deploy`, `write`, `delete`, `root`. 프로젝트, 환경, 리소스, 서버 단위로 범위 지정 [56][59] | 비밀번호 로그인 후 `x-captain-auth` 토큰(전권). 앱 단위 배포 토큰 `x-captain-app-token`만 범위가 있다 [34][32] |
| Full deploy via API only | 가능(아래 표) | 가능(아래 표) | 부분 가능. 롤백 엔드포인트 없음 |
| Official MCP | 있음. 별도 패키지 `@dokploy/mcp`(Apache-2.0, 450 stars), stdio + Streamable HTTP, 508 tools, 프리셋 [14][15] | 있음. 코어 내장 `/mcp`(Streamable HTTP), 권한별 도구 노출, prompts/resources 포함 [53][54] | 없음 |
| Official CLI | `Dokploy/cli`(MIT, 177 stars, 449 commands) [16][21] | `coollabsio/coolify-cli`(Go, MIT, 514 stars, `mcp enable/disable` 포함) [63] | `caprover` CLI(78 stars): 배포 중심, `caprover api`로 임의 호출 [39] |
| AI features in core | AI Assistant(자연어 → compose 후보 → 배포), AI 로그 분석(소스 읽기 옵션), Sandboxes(에이전트 코드 실행용 임시 컨테이너) [17][20] | LLM 기능 없음. Smart scan은 규칙 기반 빌드팩 감지 [81]. MCP prompts `troubleshoot_application`, `explain_failed_deploy` [54] | 없음 |
| One-click templates | `Dokploy/templates` blueprints 701개 [25] | `templates/compose` 404개 [65] | `one-click-apps` v5 368개 [43] |
| Multi-server | Remote servers(SSH, 서버마다 Traefik), 빌드 서버, Swarm 클러스터 [24] | 모든 서버를 SSH로 관리, 빌드 서버, 앱 1개를 여러 서버에 배포(레지스트리 필요) [61] | Swarm 워커 노드 추가(SSH + 공유 레지스트리) [37] |
| License | Apache-2.0 + `/proprietary` 폴더만 DSAL(프로덕션 사용 시 상용 계약 필요) [2][3] | Apache-2.0 전체 [45] | Apache-2.0. master는 부록 삭제(2026-11-20), v1.16.2 태그에는 부록 잔존 [30] |
| Stars / latest release | 38,911 / v0.31.8 (2026-12-04) | 67,873 / v4.7.10 (2026-11-28), v4.8.0-rc.1 (2026-11-29) | 15,206 / v1.16.2 (2026-12-04) |
| Activity | 2026-11에만 릴리스 7회 [21] | 2026-11에만 릴리스 10회 이상 [59] | 월 1회 안팎, 보안 패치 중심 [29] |

### Full deploy through the API alone

| Step | Dokploy [12] | Coolify [52] | CapRover [40][41] |
|---|---|---|---|
| Create app | `application.create`, `compose.create`, `postgres.create` | `POST /applications/public` 등(`build_pack`: nixpacks, railpack, static, dockerfile, dockercompose), `POST /databases/postgresql` | `POST /user/apps/appDefinitions/register/` |
| Set env | `application.saveEnvironment` | `PATCH /applications/{uuid}/envs` | `POST /user/apps/appDefinitions/update/`(envVars 포함) [INFERENCE: 필드명 미확인] |
| Attach domain | `domain.create` | 앱 생성/수정의 `domains` 필드 [58] | `customdomain/`, `enablecustomdomainssl/` |
| Deploy | `application.deploy`, `compose.deploy` | `/deploy`(`cancel_previous` 지원) [55] | `POST /user/apps/appData/:appName/`(tar 업로드 또는 `captainDefinitionContent`) |
| Read logs | `application.readLogs`, `deployment.readLogs` | `GET /applications/{uuid}/logs` | `GET /user/apps/appData/:appName/logs`, 빌드 상태 `GET /appData/:appName/` |
| Roll back | `rollback.rollback`(레지스트리 기반), Swarm 헬스체크 자동 롤백 [13] | `POST /applications/{uuid}/rollback`, `rollback-images` | 전용 API 없음. UI는 `FROM <이전 이미지>` 한 줄짜리 captain-definition을 다시 올려서 되돌린다 [42] |

### Secondary products

| Product | Stack / runtime | Proxy / build | API / agent | License | Stars, last release | Note |
|---|---|---|---|---|---|---|
| Dokku [66] | Go + Bash 플러그인. 스케줄러 docker-local, k3s 등 [68] | nginx(기본), Caddy, Traefik, HAProxy, OpenResty / Herokuish, CNB(pack), Dockerfile, Nixpacks, Railpack [68] | OSS는 SSH CLI만. JSON API는 유료 Dokku Pro($849 lifetime) [67]. 커뮤니티 MCP 9 stars [69] | MIT | 32,254 / v0.38.34 (2026-10-30) | 엔진 후보로는 HTTP API 부재가 결정적 약점 |
| Kamal [70] | Ruby CLI, SSHKit으로 원격 Docker 실행 | kamal-proxy(`--tls`로 자동 TLS) [71] / Dockerfile | 서버 측 API, 대시보드 없음. MCP 미발견 | MIT | 14,793 / v2.12.0 (2026-06-18) | `config/deploy.yml` 하나라 Exit은 가장 깨끗함. 상태 저장소가 없어 Stage-1 참고 모델로 적합 [INFERENCE] |
| Easypanel [72][73] | 클로즈드 소스, Docker Swarm 초기화 | Traefik / Nixpacks 등 | 원격 MCP 내장: `/api/mcp`, 도구 4개(`search_procedures`, `execute_query`, `execute_mutation`, `execute_destructive`) | 상용(무료 3 projects, $10.9–29.9/server/month) | 공개 저장소 없음 | 오픈소스 래핑 불가. "도구 4개 + 절차 검색" MCP 설계는 참고 가치가 크다 |
| Kubero [74] | TypeScript, Kubernetes 위에서 동작 | — | — | GPL-3.0 | 4,486 / v3.1.1 (2025-09-17) | 2026 커밋은 템플릿 갱신 위주. GPL이라 래핑 시 전염성 주의 |
| Canine [76] | Ruby(Rails), Kubernetes | — | — | Apache-2.0(gh 표시) | 2,955 / 릴리스 없음, 2026-11-25 커밋 | K8s 전제라 5주 범위 밖 |
| Cosmos Server [75] | Go, 홈서버 지향 | — | — | Apache-2.0 + Commons Clause + Anti Tampering | 6,203 / v0.24.1 (2026-11-29) | Commons Clause라 상업적 재배포 제약 |
| ZaneOps [77] | — | — | — | `ee/` 폴더만 상용, 나머지 별도 | 1,394 / v1.15.2 | 미세 조사 생략 |
| agentic-hosting [78] | Go, Docker + gVisor, SQLite | Traefik / Nixpacks | 에이전트용 REST가 1차 인터페이스. `llms.txt`, Claude Code skill 제공 | MIT | 34 / v0.6.0 | "agentic-first"를 명시한 직접 경쟁자. 2026-03 생성 |
| Better-PaaS [79] | — | — | 범위 지정 에이전트 토큰, `paas connect` 브라우저 인가, MCP | AGPL-3.0 | 58 / v2.1.0 | "Agent-first, self-hosted PaaS" 표방 |
| Nerdit [80] | 데몬 `nerditd` + Docker | Caddy | CLI와 동일한 기능을 MCP로, 범위 지정 토큰 + 감사 로그 | Apache-2.0 | 57 / v0.10.0 | 단일 머신 + 로컬 LLM 서빙 결합 |

## Product notes

### Dokploy

**Architecture.** 설치 시 Next.js 앱, PostgreSQL, Traefik을 띄운다 [9]. 설치 스크립트가 `docker swarm init`을 실행한다 [27]. Application 타입은 Swarm 서비스로 만든다(`mechanizeDockerContainer` → `docker.createService`/`service.update`) [4]. Compose 타입은 `docker compose -p <app> ... up -d` 또는 `docker stack deploy`로 띄운다 [5]. 빌더는 `nixpacks.ts`, `railpack.ts`, `docker-file.ts`, `heroku.ts`, `paketo.ts`, `static.ts`로 나뉜다 [8]. 기본값은 Nixpacks다 [10]. 도메인은 Traefik 라우터로 만들고, `certificateType === "letsencrypt"`면 `certResolver: "letsencrypt"`를 붙인다 [7]. Redis는 v0.29.9부터 셀프호스팅 구성에서 빠졌다 [22].

**API.** tRPC 라우터를 OpenAPI로 노출하고, `openapi.json`이 저장소에 있다(554 paths) [12]. `x-api-key` 헤더로 인증한다 [11]. 앱 생성, 환경 변수, 도메인, 배포, 로그, 롤백이 모두 엔드포인트로 존재한다 [12]. 공식 TypeScript SDK `@dokploy/sdk`는 OpenAPI에서 생성된다 [11].

**Agent support now.**
- MCP: `Dokploy/mcp`는 API 전체를 도구로 노출한다(508 tools, 49 categories) [15]. 도구가 많아서 `DOKPLOY_TOOL_PRESET`(`minimal`, `core`, `deploy` 등)과 태그 필터를 둔다. 응답 속 비밀값은 기본으로 가린다(`DOKPLOY_REDACT_ENV=true`). 도구마다 `readOnlyHint`/`destructiveHint` 주석이 붙는다 [14][15]. OpenAPI가 바뀌면 CI가 MCP와 CLI 저장소에 PR을 연다 [21]. 원격 MCP용 OAuth 2.1 인가는 아직 요청 단계다(issue #5708, open) [26].
- AI Assistant: 사용자가 연결한 LLM 공급자를 쓴다. "Strategy B — 일반적 필요(예: personal blog)면 그 필요를 충족하는 서로 다른 오픈소스 프로젝트를 제안"하는 프롬프트로 compose 후보를 최대 3개 만든다 [18]. 프롬프트는 `build:`를 금지하고 공개 레지스트리 이미지만 쓰게 한다 [18]. `ai.deploy`는 선택한 후보로 compose 서비스, 도메인, 설정 파일 마운트를 생성한다 [19]. 2025-01-10 커밋으로 처음 들어왔다 [19].
- AI 로그 분석: 배포/런타임 로그를 LLM에 보내 진단한다. 옵션으로 체크아웃된 소스를 읽기 전용으로 살핀다(최대 8 tool rounds, 20 file reads) [17].
- Sandboxes(v0.31.4, 2026-11-17): "AI 에이전트가 쓴 코드를 실행"하는 용도의 임시 컨테이너다. API와 MCP(`sandbox-create`, `sandbox-exec` 등)로 조작하고 gVisor 런타임을 고를 수 있다 [20][21]. 호스팅 용도가 아니다(도메인, 포트 공개, 영속 볼륨 없음).

**Exit freedom.** Compose 타입은 `/etc/dokploy/compose/<app>/code`에 compose 파일이 남는다 [5]. 도메인용 Traefik 라벨은 그 파일에 직접 써 넣는다(`writeDomainsToCompose`, `addDomainToCompose`) [6]. 그래서 Traefik과 함께라면 그대로 재사용할 수 있다. Application 타입은 Swarm 서비스 스펙과 Dokploy DB에 설정이 있다. Nixpacks/Railpack 빌드는 Dockerfile을 남기지 않는다 [10]. 프로젝트 export는 Dokploy 전용 암호화 `.dokploy` 파일이고 데이터는 포함하지 않는다 [23]. 공식 제거 절차는 마지막에 `docker system prune --all --volumes --force`를 실행해 앱 볼륨까지 지운다 [22]. 떠나려는 사용자에게 위험하다.

**License.** 2026-01-21에 라이선스를 나눴다 [2]. `/proprietary` 폴더 밖은 Apache-2.0이다. 안쪽(SSO, 감사 로그, 커스텀 역할, 화이트라벨, 라이선스 키, SCIM, forward auth, cloud server)은 DSAL이다. DSAL은 상용 계약 없이 프로덕션에 쓸 수 없고, 수정본 권리도 Dokploy에 귀속된다 [3]. Stage 0에서 이 기능을 부르지 않으면 영향이 없다 [INFERENCE].

**Multi-server.** Remote servers는 SSH로 연결하고 서버마다 Traefik을 둔다. 빌드 서버는 Application에만 쓸 수 있다 [24]. Enterprise 옵션 "Remote Servers Only"로 컨트롤 플레인과 워크로드를 분리할 수 있다 [24].

### Coolify

**Architecture.** Laravel 11, PostgreSQL 15, Redis 7, Laravel Reverb로 만든다 [46]. 배포 작업(`ApplicationDeploymentJob.php`)은 앱마다 `/data/coolify/applications/<uuid>/docker-compose.yaml`을 만든다. 그 다음 `docker compose --project-name ... -f ... up -d`로 띄운다 [47][48]. 프록시는 Traefik(기본) 또는 Caddy이고 Let's Encrypt 인증서를 자동 발급, 갱신한다 [49]. 빌드는 Nixpacks, Railpack(beta), Static, Dockerfile, Docker Compose를 지원한다 [50]. Swarm은 실험 기능이었고 deprecated이며 v5에서 제거된다 [60]. v4.8.0-rc.1은 단일 서버 Compose replicas(최대 20)와 버전 관리되는 `coolify.json`(config-as-code)을 추가한다 [59].

**API.** `/api/v1`, Bearer 토큰, OpenAPI 234 paths다 [51][52]. 셀프호스팅에서는 관리자가 API를 켜고 IP allowlist를 둘 수 있다 [51]. 생성(`/applications/public`, `/dockerfile`, `/dockerimage`, `/private-*`), 환경 변수, 배포(`/deploy`), 로그, 롤백(`/rollback`, `/rollback-images`)을 API만으로 할 수 있다 [52]. v4.8.0-rc.1은 서버나 컨테이너에서 한 번짜리 명령을 실행하는 `exec` 엔드포인트를 추가한다. 별도 `terminal` 권한이 필요하고 기본값은 꺼짐이다 [59].

**Agent support now.**
- 내장 MCP: 연혁은 v4.1.0(2026-05-18) 읽기 전용 → v4.2.0 팀별 토글 → v4.3.0 진단과 배포 제어 → v4.5.0 리소스 관리 도구다 [57][58]. 셀프호스팅에서는 기본 꺼짐이고, Settings > Advanced에서 켠다 [53].
- 토큰 능력에 따라 도구를 숨긴다. 파괴적 작업은 `confirm=true`가 필요하다. `get_logs`는 `read:sensitive`가 필요하다 [54][56].
- `coolify_help`는 의도별 도구 탐색과 레시피를 준다(예: `topic=deploy_app_from_git`). 진입점은 `get_infrastructure_overview`, `search_resources`다 [54].
- Prompts는 `troubleshoot_application`, `explain_failed_deploy`, resources는 `coolify://overview`다 [54].
- MCP로 시작한 배포는 `is_mcp`로 표시되고 감사 로그에 MCP 이벤트로 남는다 [58].
- 코어에 LLM 호출 기능은 찾지 못했다. Smart scan(v4.5.0)은 Dockerfile, compose, env를 규칙으로 감지한다 [81].
- 커뮤니티 `StuMason/coolify-mcp`(MIT, 632 stars, v3.10.1)가 가장 인기 있는 서드파티 MCP다 [64].

**Exit freedom.** 공식 제거 문서는 "애플리케이션, 데이터베이스, 서비스 컨테이너는 계속 돈다"고 명시한다 [62]. 제거 대상은 Coolify 자체 컨테이너와 볼륨, `coolify` 네트워크, `/data/coolify`다. 단, 프록시를 지우면 도메인과 TLS가 끊긴다. 남는 compose 파일은 표준 형식이지만 Coolify 라벨과 프록시 라벨을 포함한다 [47]. `/data/coolify`를 지우기 전에 복사해야 한다 [62]. v4.8의 `coolify.json`은 Coolify 전용 형식이다 [59].

**License.** 저장소 전체가 Apache-2.0이고 별도 상용 폴더는 확인되지 않았다 [45].

**Multi-server.** 모든 서버를 SSH로 관리하고 빌드 서버를 분리할 수 있다. 앱 하나를 여러 독립 서버에 배포할 수 있다. 단, Compose 앱과 영속 스토리지가 있는 앱은 불가이고, 트래픽 분산은 외부 LB가 맡는다 [61].

### CapRover

**Architecture.** "Docker Swarm, nginx, Let's Encrypt 위의 의도적으로 작은 제어 계층"이다 [31]. 단일 노드도 Swarm으로 초기화하고 앱 하나가 Swarm 서비스 하나다 [33]. 핵심 서비스는 `captain-captain`, `captain-nginx`, `captain-certbot`, 선택적 `captain-registry`다. 상태는 `/captain` 아래에 둔다 [32][38]. 빌드는 `captain-definition` 하나만 받는다 [35]. Nixpacks나 Buildpacks 같은 자동 감지는 없고, `templateId`는 node/php/python-django/ruby-rack 템플릿 Dockerfile이다 [35]. Compose 가져오기는 "Experimental"이다. `image`, `environment`, `ports`, `volumes`, `depends_on` 등 일부 키만 받고 `build`, `networks`, `secrets`, `deploy`는 무시한다 [36].

**API.** 공식 문서가 직접 말한다. 요청과 응답이 엔드포인트마다 다르고, 배포된 버전의 정본 목록은 서버 라우트 코드다 [34]. 인증은 `POST /api/v2/login`에 비밀번호를 보내 받은 토큰(`x-captain-auth`)이고 권한 구분이 없다 [34]. 범위가 있는 것은 앱 단위 배포 토큰뿐이다 [34][39]. 롤백 전용 엔드포인트가 없어서, 프런트엔드는 `dockerfileLines: ["FROM <이전 이미지>"]`를 다시 업로드하는 방식으로 되돌린다 [42].

**Agent support now.** 공식 MCP, AI 기능, LLM 연동은 CHANGELOG에서 0건이다 [29]. 저장소의 `AGENTS.md`는 코딩 에이전트용 기여 가이드다. "API 필드나 설정을 구체적 사용처 없이 추가하지 말라"는 보수적 방침을 담고 있다 [31]. 커뮤니티 MCP는 `ivan-saorin/caprover-mcp`(10 stars, Python, 2025-06 이후 갱신 없음) 등 3개뿐이다 [44].

**Exit freedom.** 앱은 Swarm 서비스이고 설정은 `/captain/data`에 있다. compose 내보내기는 없다. `captain-definition`이 Dockerfile을 가리키는 방식이면 Dockerfile은 사용자 저장소에 남는다 [35]. 공식 제거 문서는 한 줄 제거 명령을 제공하지 않고 서비스별 수동 정리를 권한다 [38].

**License.** 2026-11-20 커밋이 부록을 삭제했다. 부록은 "유료 기능 수정 금지, 다른 유료 버전 재배포 금지, 무료 기능 수정본은 오픈소스로 배포"를 요구했다. 커밋 메시지는 "in the future we'll split the code"다 [30]. 이 변경은 아직 릴리스되지 않았다(v1.16.2 태그 LICENSE에 부록 존재, 2026-12-06 확인). 향후 Dokploy처럼 상용 분리를 예고한 것으로 읽힌다 [INFERENCE].

**Multi-server.** Swarm 워커 노드를 SSH로 추가한다. 모든 노드가 접근할 수 있는 기본 push 레지스트리가 필요하다. 영속 볼륨이 있는 앱은 한 노드에 고정된다 [37].

## Interpretation

### Axis evaluation of the three engines

| Axis | Dokploy as Stage-0 engine | Coolify as Stage-0 engine | CapRover as Stage-0 engine |
|---|---|---|---|
| Cost (5주) | 낮음. API와 SDK가 완비되어 있다. TS라 팀이 내부 코드까지 읽을 수 있다 | 낮음. API와 MCP가 완비되어 있다. PHP라 내부 수정 비용이 높다 | 높음. 비공식 API를 역공학해야 하고 롤백을 직접 조합해야 한다 |
| Depth | 의도 → compose/서비스 설정 번역, Swarm 서비스 스펙 | 의도 → compose 번역, 토큰 권한 모델 설계 | Swarm, nginx 구조는 단순해서 Stage-1 학습 교재로는 좋다 |
| Differentiation | 낮아질 위험. 공식 MCP와 AI Assistant가 이미 "자연어 → 배포" 일부를 차지한다 | 낮아질 위험. 내장 MCP가 이미 범위 토큰과 확인 절차를 갖췄다 | 엔진 자체에 에이전트 기능이 없어 우리 계층이 돋보인다. 하지만 엔진 품질이 발목을 잡는다 |
| Agent choice freedom | MCP(stdio/HTTP), 원격 OAuth는 아직 없음 [26] | MCP(Streamable HTTP), 팀/리소스 범위 토큰 | 없음 |
| Exit freedom | 중간. Compose 타입만 표준 파일이 남고, 제거 절차가 볼륨까지 지운다 | 높음. 앱마다 compose 파일이 남고, 제거해도 컨테이너가 유지된다 | 낮음. Swarm 서비스와 전용 `captain-definition` |
| Licensing for an OSS wrapper | 가능(Apache 코어). `/proprietary` 기능 의존 금지 | 가능(전체 Apache) | 가능(master 기준). 릴리스 태그는 부록 조건 |

### Best Stage-0 engine

**Coolify를 1순위로 권한다** [INFERENCE]. 이유는 세 가지다.

1. **Exit 자유와 가장 잘 맞는다.** 이 아이디어의 "Exit" 정의(표준 산출물, 사용자 소유 서버)에 가장 가까운 것은 Coolify다. 앱마다 표준 `docker-compose.yaml`이 생기고 엔진을 제거해도 컨테이너가 돈다 [47][62].
2. **에이전트용 권한 모델이 가장 성숙했다.** 능력별 토큰, 리소스 범위 지정, `confirm=true`, 감사 로그의 MCP 출처 표시가 이미 있다 [56][58]. 우리 계층이 권한 경계를 새로 만들 필요가 적다.
3. **라이선스 함정이 없다** [45].

**Dokploy는 2순위다.** TypeScript라서 팀이 Stage 1(컨테이너 생명주기 직접 구현)로 넘어갈 때 참고 구현으로 읽기 좋다. API 범위도 가장 넓다(`ai.suggest`, sandbox 포함). 다만 Exit에서 Swarm 의존과 제거 절차의 볼륨 삭제가 감점이다 [4][22].

**엔진 하나에 묶이지 않도록 "엔진 어댑터" 인터페이스를 두는 설계를 제안한다** [INFERENCE]. 공통 동작은 create, env, domain, deploy, logs, rollback 여섯 가지이고, 위 API 대응표가 그 최소 공통 집합이다. 엔진 중립성 자체가 Agent choice와 Exit에 이은 세 번째 자유(엔진 선택)가 되고, 차별점이 된다.

### Kill criterion 1

판정은 **부분 충족, 아이디어 수정 필요**다.

| 하위 요소 | 기존 제품이 이미 제공하는가 | 근거 |
|---|---|---|
| 에이전트가 공개 프로토콜로 PaaS를 조작 | 예. Coolify 내장 MCP, Dokploy 공식 MCP, Easypanel 원격 MCP | [53][14][72] |
| 에이전트 권한 경계(범위 토큰, 파괴적 작업 확인) | 예. Coolify가 가장 완성도 높음 | [56] |
| 자연어 요구 → 배포 설정 생성 | 부분. Dokploy AI Assistant는 공개 이미지 기반 OSS 앱만 다루고 사용자 코드 빌드는 제외 | [18] |
| 사용자 자신의 앱 + 의존 서비스(DB)를 용도에서 설계 | 아니오. 확인한 제품 중 없음 | — |
| 비용 조건("싸게")을 배치 결정에 반영 | 아니오 | — |
| 배포 후 검증과 실패 수정 루프 | 부분. Dokploy 로그 분석은 진단만, 수정과 재배포는 안 함. Coolify는 진단용 prompt만 | [17][54] |
| 사용자 승인 UI 흐름(AG-UI 류) | 아니오. MCP 클라이언트의 확인 대화에 위임 | [54] |
| 엔진 중립 + Exit 산출물 보장 | 아니오. 각 제품은 자기 엔진에 종속 | — |

따라서 "에이전트가 프로토콜로 쉽게 배포한다"를 차별점으로 내세우면 기각된다. Coolify나 Dokploy에 Claude Code를 MCP로 붙이면 같은 결과가 나오기 때문이다. 차별점은 아래로 좁혀야 한다 [INFERENCE].

1. 용도와 제약(비용, 트래픽, 데이터 지속성)을 배포 설계(앱 + DB + 도메인 + 백업)로 번역하는 계층.
2. 엔진을 바꿔 끼울 수 있는 중립성.
3. 언제든 떠날 수 있는 표준 산출물(Dockerfile, compose, `.env`)을 사용자 저장소에 남기는 보장.
4. 승인과 진행 상황을 사람에게 보여 주는 흐름.

agentic-hosting, Better-PaaS, Nerdit 같은 소형 "agent-first PaaS"도 엔진과 에이전트 API를 한 제품에 묶는 방향이다 [78][79][80]. 위 1–3을 하는 제품은 확인하지 못했다.

## Unverified

- CapRover `appDefinitions/update/`의 환경 변수 필드명(`envVars`)은 라우트 목록만 보고 추정했다. 핸들러 본문은 읽지 않았다.
- CapRover `GET /appData/:appName/`이 빌드 로그 본문을 돌려주는지는 `serviceManager.getBuildStatus` 호출만 확인했고, 반환 형식은 확인하지 않았다.
- Coolify REST `GET /deployments/{uuid}`가 전체 빌드 로그를 포함하는지 확인하지 않았다. MCP `get_deployment`는 빌드 로그를 돌려주지 않는다는 문서만 확인했다 [55].
- 각 제품의 최소 서버 사양(RAM, CPU)은 공식 문서에서 찾아보지 않았다. 5주 비용 산정에 필요하면 Q4에서 확인해야 한다.
- Easypanel이 Docker Swarm, Traefik, Nixpacks를 쓴다는 점은 문서 목차와 설치 안내 문구에서만 확인했다. 소스가 비공개라 구현은 검증할 수 없다.
- Kubero, Canine, ZaneOps의 프록시, 빌드, API 세부는 조사하지 않았다(행이 비어 있음).
- Dokploy MCP 저장소의 GitHub 라이선스 표시는 `NOASSERTION`이지만 LICENSE 파일 본문은 Apache-2.0이다. 공식 저장소 내 다른 라이선스 조건 여부는 확인하지 않았다.
- 공식 데모 영상은 보지 않았다. 문서와 소스로 충분했다.

## Sources

1. https://github.com/Dokploy/dokploy
2. https://github.com/Dokploy/dokploy/blob/canary/LICENSE.MD
3. https://github.com/Dokploy/dokploy/blob/canary/LICENSE_PROPRIETARY.md
4. https://github.com/Dokploy/dokploy/blob/canary/packages/server/src/utils/builders/index.ts
5. https://github.com/Dokploy/dokploy/blob/canary/packages/server/src/utils/builders/compose.ts
6. https://github.com/Dokploy/dokploy/blob/canary/packages/server/src/utils/docker/domain.ts
7. https://github.com/Dokploy/dokploy/blob/canary/packages/server/src/utils/traefik/domain.ts
8. https://github.com/Dokploy/dokploy/tree/canary/packages/server/src/utils/builders
9. https://github.com/Dokploy/website/blob/main/apps/docs/content/docs/core/architecture.mdx
10. https://github.com/Dokploy/website/blob/main/apps/docs/content/docs/core/applications/build-type.mdx
11. https://github.com/Dokploy/website/blob/main/apps/docs/content/docs/api/index.mdx , https://github.com/Dokploy/website/blob/main/apps/docs/content/docs/core/sdk.mdx
12. https://github.com/Dokploy/dokploy/blob/canary/openapi.json
13. https://github.com/Dokploy/website/blob/main/apps/docs/content/docs/core/applications/rollbacks.mdx
14. https://github.com/Dokploy/website/blob/main/apps/docs/content/docs/core/mcp.mdx
15. https://github.com/Dokploy/mcp
16. https://github.com/Dokploy/cli
17. https://github.com/Dokploy/website/blob/main/apps/docs/content/docs/core/ai.mdx
18. https://github.com/Dokploy/dokploy/blob/canary/packages/server/src/services/ai.ts
19. https://github.com/Dokploy/dokploy/blob/canary/apps/dokploy/server/api/routers/ai.ts
20. https://github.com/Dokploy/website/blob/main/apps/docs/content/docs/core/sandboxes.mdx
21. https://github.com/Dokploy/dokploy/releases (v0.29.0, v0.31.0–v0.31.8)
22. https://github.com/Dokploy/website/blob/main/apps/docs/content/docs/core/uninstall.mdx
23. https://github.com/Dokploy/website/blob/main/apps/docs/content/docs/core/project-export-import.mdx
24. https://github.com/Dokploy/website/blob/main/apps/docs/content/docs/core/remote-servers/index.mdx , https://github.com/Dokploy/website/blob/main/apps/docs/content/docs/core/enterprise/self-hosted-restrictions.mdx
25. https://github.com/Dokploy/templates/tree/canary/blueprints
26. https://github.com/Dokploy/dokploy/issues/5708
27. https://github.com/Dokploy/website/blob/main/apps/website/public/install.sh
28. https://github.com/caprover/caprover
29. https://github.com/caprover/caprover/blob/master/CHANGELOG.md
30. https://github.com/caprover/caprover/commit/309b588425128f1d0d105373c3f90979a26bae5e
31. https://github.com/caprover/caprover/blob/master/AGENTS.md
32. https://github.com/caprover/caprover/blob/master/src/utils/CaptainConstants.ts
33. https://github.com/caprover/caprover-website/blob/master/content/en/docs/fundamentals/how-caprover-works.md
34. https://github.com/caprover/caprover-website/blob/master/content/en/docs/reference/api.md
35. https://github.com/caprover/caprover-website/blob/master/content/en/docs/reference/captain-definition.md
36. https://github.com/caprover/caprover-website/blob/master/content/en/docs/deployments/other/docker-compose.md
37. https://github.com/caprover/caprover-website/blob/master/content/en/docs/scaling/multi-node.md
38. https://github.com/caprover/caprover-website/blob/master/content/en/docs/server/uninstall.md
39. https://github.com/caprover/caprover-website/blob/master/content/en/docs/reference/cli.md , https://github.com/caprover/caprover-cli
40. https://github.com/caprover/caprover/blob/master/src/routes/user/apps/appdefinition/AppDefinitionRouter.ts
41. https://github.com/caprover/caprover/blob/master/src/routes/user/apps/appdata/AppDataRouter.ts
42. https://github.com/caprover/caprover-frontend/blob/master/src/containers/apps/appDetails/deploy/Deployment.tsx
43. https://github.com/caprover/one-click-apps/tree/master/public/v5/apps
44. https://github.com/ivan-saorin/caprover-mcp , https://github.com/guilhermebkel/better-caprover-mcp , https://github.com/minhvip08/caprover-mcp
45. https://github.com/coollabsio/coolify/blob/main/LICENSE
46. https://github.com/coollabsio/coolify/blob/main/TECH_STACK.md
47. https://github.com/coollabsio/coolify/blob/main/app/Jobs/ApplicationDeploymentJob.php
48. https://github.com/coollabsio/coolify/blob/main/bootstrap/helpers/shared.php , https://github.com/coollabsio/coolify/blob/main/app/Models/Application.php
49. https://github.com/coollabsio/coolify-docs/blob/main/content/docs/concepts.mdx
50. https://github.com/coollabsio/coolify-docs/blob/main/content/docs/applications/builds/overview.mdx
51. https://github.com/coollabsio/coolify-docs/blob/main/content/docs/api/overview.mdx
52. https://github.com/coollabsio/coolify/blob/main/openapi.json
53. https://github.com/coollabsio/coolify-docs/blob/main/content/docs/mcp/overview.mdx , https://github.com/coollabsio/coolify-docs/blob/main/content/docs/mcp/how-mcp-works.mdx
54. https://github.com/coollabsio/coolify-docs/blob/main/content/docs/mcp/capabilities/overview.mdx , https://github.com/coollabsio/coolify-docs/blob/main/content/docs/mcp/capabilities/prompts-and-resources.mdx
55. https://github.com/coollabsio/coolify-docs/blob/main/content/docs/mcp/capabilities/deployments.mdx , https://github.com/coollabsio/coolify-docs/blob/main/content/docs/mcp/capabilities/logs.mdx
56. https://github.com/coollabsio/coolify-docs/blob/main/content/docs/mcp/security.mdx
57. https://github.com/coollabsio/coolify/releases/tag/v4.1.0 , https://github.com/coollabsio/coolify/pull/9862
58. https://github.com/coollabsio/coolify/releases (v4.2.0, v4.3.0, v4.5.0, v4.6.0, v4.7.x)
59. https://github.com/coollabsio/coolify/releases/tag/v4.8.0-rc.1
60. https://github.com/coollabsio/coolify-docs/blob/main/content/docs/core/infrastructure/scaling/docker-swarm.mdx
61. https://github.com/coollabsio/coolify-docs/blob/main/content/docs/core/infrastructure/scaling/multi-server-deployments.mdx
62. https://github.com/coollabsio/coolify-docs/blob/main/content/docs/core/instance-management/uninstallation.mdx
63. https://github.com/coollabsio/coolify-cli
64. https://github.com/StuMason/coolify-mcp
65. https://github.com/coollabsio/coolify/tree/main/templates/compose
66. https://github.com/dokku/dokku
67. https://pro.dokku.com/
68. https://github.com/dokku/dokku/tree/master/plugins , https://github.com/dokku/dokku/tree/master/docs/deployment/builders
69. https://github.com/dokku-MCP/dokku-mcp
70. https://github.com/basecamp/kamal
71. https://github.com/basecamp/kamal-proxy
72. https://easypanel.io/docs/mcp
73. https://easypanel.io/pricing
74. https://github.com/kubero-dev/kubero
75. https://github.com/azukaar/cosmos-server/blob/master/LICENCE
76. https://github.com/CanineHQ/canine
77. https://github.com/zane-ops/zane-ops/blob/main/LICENSE
78. https://github.com/dennisonbertram/agentic-hosting
79. https://github.com/sumon-ohid/better-paas
80. https://github.com/nerdit-ai/nerdit
81. https://github.com/coollabsio/coolify/pull/8502
