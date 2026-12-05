---
scope: 나만무 아이디어 조사 — 에이전트 중심 셀프호스팅 배포 플랫폼, Q4 직접 구현 범위 스펙트럼
role: Build scope stage 0–3을 컴포넌트별 근거로 채우고 Stage × 세 축 결정 매트릭스를 만든다
updated: 2026-12-06
sources_checked: 2026-12-06
---

# Q4: Build scope spectrum

## Summary

- **추천: Stage 1을 목표로, 첫 2주는 Stage 0 수준의 에이전트 계층과 함께 만든다.** 4명 × 5주(약 15 person-weeks 실작업 가정)에서 Stage 0은 7–10, Stage 1은 11.5–15.5, Stage 2는 14–19, Stage 3은 17–28 person-weeks로 추정한다 `[INFERENCE]`. Stage 2는 한두 프레임워크로 좁혀야 들어가고, Stage 3은 들어가지 않는다.
- **Stage 0의 Differentiation "높음" 가설은 내려야 한다.** Coolify v4.7.10에 이미 `/mcp` 엔드포인트와 MCP tool 84개(`Deploy`, `RollbackApplication`, `GetLogs` 등)가 있고 [2], Dokploy v0.31.8에는 사용자의 용도 설명을 Docker Compose 제안 최대 3개로 바꾸는 `suggestVariants` AI 기능이 있다 [1]. 기존 PaaS API 위에 MCP를 얇게 씌우는 것만으로는 차별점이 약하다 `[INFERENCE]`.
- **Stage 1이 Depth 대비 Cost가 가장 좋다.** Docker Engine API 몇 개(`ContainerCreate`, `NetworkCreate`, `VolumeCreate`, `ContainerLogs`, `SystemEvents`)와 Traefik Docker label로 컨테이너·네트워크·라우팅·상태·롤백을 모두 다룬다 [5][11]. 그리고 엔진 API를 처음부터 "에이전트가 쓰기 좋게"(plan/dry-run, 구조화된 오류, Compose 파일을 상태로 사용) 설계할 수 있다. 이 점이 Differentiation을 끌어올린다 `[INFERENCE]`.
- **실제 PaaS의 규모는 MVP의 수십 배다.** 배포 핵심 경로만 세어도 Dokploy `packages/server`는 158,820 TS 줄, Coolify `ApplicationDeploymentJob.php` 한 파일이 7,536줄, CapRover 백엔드 `src/`는 21,357줄이다 [1][2][3]. 5주 MVP는 이 중 단일 서버, 단일 사용자, 한두 프레임워크 경로만 가져간다.
- **가장 어려운 부분은 기능이 아니라 보안이다.** Dokploy는 공개 security advisory 135건(critical 64), Coolify는 79건(critical 23)이다 [32][33]. 키워드 기준 절반 정도가 command injection/RCE이고, 나머지는 cross-tenant 접근과 비밀값 유출이다. Docker socket 접근은 곧 host root 권한이다 [6][11][31]. 에이전트가 이 권한을 쥐는 구조이므로 정책·승인 계층이 필수이고, 5주 범위에서는 multi-tenancy를 명시적으로 제외해야 한다.
- **TLS를 직접 구현하는 것(Stage 3)은 Depth는 크고 Differentiation은 거의 없다.** Traefik과 Caddy는 ACME를 내장하고(Traefik은 내부적으로 lego 사용) [12][14], Let's Encrypt rate limit(같은 식별자 집합당 7일 5장, 인증 실패 시간당 5회)이 데모 일정에 위험을 더한다 [16].
- **빌드는 Railpack에 맡기는 편이 낫다.** Nixpacks는 공식적으로 maintenance mode이고 Railpack을 후속으로 권한다 [21]. Railpack의 `prepare --plan-out`이 만드는 JSON 빌드 계획은 에이전트가 읽고 고칠 수 있는 산출물이라, 빌드를 직접 만들지 않고도 "빌드 실패 해석" 흐름을 붙일 수 있다 [23] `[INFERENCE]`.

## Scope and method

- 대상 저장소는 2026-12-06에 shallow clone해 읽었다. Dokploy `148f11a`(2026-12-04, 최신 릴리스 v0.31.8), Coolify `9629c7f`(2026-12-05, v4.7.10), CapRover `61e6420`(2026-12-03, v1.16.2) [1][2][3].
- 줄 수는 `wc -l`로 센 값이다. 주석과 빈 줄을 포함하므로 "복잡도의 크기 감"으로만 쓴다.
- Effort 가정: 4명 × 5주 = 20 person-weeks. 기획, 통합, 데모 준비, 발표에 약 25%를 떼어 **구현 가용량을 약 15 person-weeks**로 둔다. AI 코딩 도구를 많이 쓴다고 가정한다. 보일러플레이트와 API 연결은 빨라지지만 네트워크, DNS, TLS, 권한 문제의 디버깅은 크게 빨라지지 않는다고 본다. 모든 effort 수치는 `[INFERENCE]`다.

### Repository facts

| Repo | Stars (2026-12-06) | License | Latest release | Role in this doc |
|---|---|---|---|---|
| Dokploy/dokploy | 38,911 | Apache-2.0 + `/proprietary` 디렉터리 별도 라이선스 (`LICENSE.MD`) | v0.31.8 (2026-12-04) | 비교 대상, Stage 0 위임 후보 |
| coollabsio/coolify | 67,873 | Apache-2.0 | v4.7.10 (2026-11-28) | 비교 대상 |
| caprover/caprover | 15,206 | Apache-2.0 (`LICENSE`, GitHub는 NOASSERTION 표시) | v1.16.2 (2026-12-04) | 비교 대상, Stage 0 위임 후보 |
| traefik/traefik | 65,986 | MIT | v3.8.0 (2026-11-23) | Proxy + ACME |
| caddyserver/caddy | 80,011 | Apache-2.0 | v2.11.9 (2026-11-05) | Proxy + ACME (admin API) |
| go-acme/lego | 10,074 | MIT | v5.9.0 (2026-12-04) | ACME library |
| caddyserver/certmagic | 5,625 | Apache-2.0 | — | ACME library (Go) |
| railwayapp/railpack | 1,294 | MIT | v0.45.0 (2026-12-02) | Build |
| railwayapp/nixpacks | 3,561 | MIT | v1.41.0 (2025-10-24) | Build (maintenance mode) |
| buildpacks/pack | 3,033 | Apache-2.0 | v0.40.11 (2026-11-13) | Build (CNB) |
| moby/buildkit | 10,465 | Apache-2.0 | v0.35.1 (2026-11-19) | Build engine |

### Overall size reference

| Platform | Language | Size measured | Docker 접근 방식 | Orchestration |
|---|---|---|---|---|
| Dokploy | TypeScript | 저장소 TS/TSX 496,935줄. `packages/server` 158,820줄 (생성 파일 `utils/digitalocean-api.ts` 93,104줄 포함) | `dockerode` 4.0.2로 Engine API 직접 호출, 패널 컨테이너에 `/var/run/docker.sock` mount | Docker Swarm service (`docker.createService`, `service.update`) |
| Coolify | PHP (Laravel) | `app/` + `bootstrap/` PHP 273,778줄 | SSH로 host에 접속해 `docker` CLI 실행. 빌드는 helper 컨테이너 안에서 | 기본은 단일 노드 `docker compose`, Swarm 선택 가능 |
| CapRover | TypeScript | 백엔드 `src/` 21,357줄 (프론트엔드는 별도 저장소) | `dockerode`로 Engine API 직접 호출, captain 컨테이너에 socket mount | Docker Swarm service |

## Component 1: Container lifecycle

### Primary API

- **Docker Engine API**: Docker daemon의 REST API다. 최신 버전은 v1.57(Docker 29.10)이고, 공식 SDK는 Go와 Python이다 [4][37]. 5주 MVP에 필요한 operation은 OpenAPI 정의에서 확인했다: `ContainerCreate`, `ContainerStart`, `ContainerStop`, `ContainerInspect`, `ContainerWait`, `ContainerLogs`, `NetworkCreate`, `NetworkConnect`, `VolumeCreate`, `ImageBuild`, `SystemEvents`, Swarm을 쓰면 `ServiceCreate`, `ServiceUpdate` [5].
- Node.js에서는 비공식이지만 널리 쓰는 `dockerode`가 있다(4,951 stars). Dokploy와 CapRover가 모두 쓴다 [36][1][3].
- **Health check**: Dockerfile `HEALTHCHECK` 또는 생성 시 `Healthcheck` 설정. 옵션은 `--interval`(기본 30s), `--timeout`, `--start-period`, `--retries`(기본 3)이고, 연속 실패가 쌓이면 `unhealthy`가 된다 [8].
- **Network**: user-defined bridge는 컨테이너 사이 자동 DNS 해석을 제공하고, 기본 bridge는 IP로만 접근한다 [7]. 프록시와 앱을 같은 user-defined network에 두는 것이 라우팅의 전제다.

### How the references implement it

| | Dokploy | Coolify | CapRover |
|---|---|---|---|
| 위치 | `packages/server/src/utils/docker/` (14 files, 3,714줄: `utils.ts` 1,163, `swarm-update.ts` 207, `health-check.ts` 104), `utils/builders/index.ts` 394줄(service spec 생성·`createService`/`update`), `services/docker.ts` 958줄 | `bootstrap/helpers/docker.php` 2,426줄, `app/Jobs/ApplicationDeploymentJob.php` 7,536줄(빌드부터 rolling update까지 한 job) | `src/docker/DockerApi.ts` 1,969줄, `src/user/ServiceManager.ts` 1,111줄 |
| 실행 단위 | Swarm service. `TaskTemplate`, `UpdateConfig`, `RollbackConfig`를 직접 채운다 | Compose 파일을 작업 디렉터리에 쓰고 `docker compose up`. Swarm이면 `docker stack deploy` | Swarm service |
| Network | 기본적으로 모든 앱을 공유 overlay `dokploy-network`에 붙인다. 앱별 `detachDokployNetwork` 옵션 (`services/network.ts` `resolveServiceNetworks`) | destination(= Docker network) 단위. 서버 설치 시 기본 destination network 이름은 `coolify` (`app/Actions/Server/InstallDocker.php`) | Swarm overlay `captain-overlay-network` (`src/utils/CaptainConstants.ts` `captainNetworkName`) |
| Health check | Swarm `Healthcheck`, 사용자 입력 검증 (`health-check.ts`) | 새 컨테이너 기동 → `docker inspect .State.Health.Status` 폴링 → 프록시 반영 대기(drain seconds) → 이전 컨테이너 중지 (`rolling_update`, `health_check`, `wait_for_proxy_to_route_new_container`) | Swarm 기본 동작 |

Coolify 코드 주석은 "프록시가 새 컨테이너를 healthy 이후 몇 초 뒤에 추가하므로, 그 전에 이전 컨테이너를 멈추면 502가 난다"고 적고 issue #8627("Rolling updates cause 502/503 errors during deployment")을 가리킨다 [2][41]. 무중단 교체의 실제 함정을 보여 주는 사례다.

### Minimal viable version (5 weeks)

- 단일 서버, plain Docker(Swarm 없음). 앱 하나 = 컨테이너 하나 + named volume + 앱 전용 network. 프록시만 모든 앱 network에 붙인다.
- 배포 = 새 이미지로 새 컨테이너 생성 → health 대기 → 라우팅 전환 → 이전 컨테이너 정지(blue-green 1단계).
- Postgres 같은 DB는 공식 이미지 + named volume + 생성된 비밀번호로 "템플릿 서비스" 하나로 만든다.
- Compose 파일을 배포의 진실 원천(source of truth)으로 두면, 사용자가 플랫폼을 떠날 때 그 파일을 그대로 가져갈 수 있다. 이는 Exit freedom과 바로 연결된다 `[INFERENCE]`. 단, Compose는 Engine API가 아니라 CLI(`docker compose`)이므로 Engine API 직접 호출과 CLI 실행 중 하나를 골라야 한다.

### What is hard

- **Docker socket = host root.** Docker 공식 문서는 daemon을 제어할 수 있으면 host `/`를 컨테이너에 mount해 host 파일시스템을 마음대로 바꿀 수 있다고 경고한다. "web server에서 API로 컨테이너를 만드는 경우 parameter 검사를 특히 조심하라"고 명시한다 [6]. 에이전트가 만드는 설정은 바로 이 "crafted parameters"에 해당한다.
- 실제 사고 사례: Coolify GHSA-8g8g-9pv7-8jmg(critical)는 Compose 검증이 service 이름과 volume만 보고 `privileged`, `/:/host`, `/var/run/docker.sock` mount 등을 통과시켜, 팀 member가 host root와 cross-tenant 접근을 얻은 건이다 [34]. Dokploy GHSA-pwg8-2x8c-wc2m(critical)는 WebSocket 핸들러가 `containerId`의 소유를 확인하지 않아 member가 socket을 mount한 패널 컨테이너의 root shell을 얻은 건이다. 수정 후 `apps/dokploy/server/wss/container-ownership.ts`가 생겼다 [35][1].
- 공유 network 기본값(Dokploy `dokploy-network`)은 같은 서버의 앱끼리 서로의 DB 포트에 닿게 한다 `[INFERENCE]`.
- 완화 수단: `docker-socket-proxy`(HAProxy로 위험한 API 호출에 403 반환) [31], rootless mode [6], 에이전트 입력에 대한 allowlist(privileged 금지, host bind mount 금지, socket mount 금지).

### Depth gained

컨테이너 namespace/cgroup 격리의 한계, Docker daemon 권한 모델, user-defined network와 DNS, volume 수명, health check 상태 기계, blue-green 교체와 drain, 선언형(Compose/Swarm spec)과 명령형(API 호출) 배포의 차이를 설명할 수 있게 된다.

## Component 2: Routing (reverse proxy)

### Primary API

| Option | 설정 방식 | 근거 |
|---|---|---|
| Traefik Docker provider | 컨테이너 label(`traefik.http.routers.<name>.rule=Host(...)`)을 읽어 동적 라우팅. `exposedByDefault=false`이면 `traefik.enable=true` label이 있는 컨테이너만 노출 | [11] |
| Traefik File provider | 디렉터리의 YAML을 watch해 동적 설정 반영 | [1] (Dokploy 설정), [11] |
| Caddy admin API | `localhost:2019` REST API. `POST /load`는 무중단 재로딩이고 실패 시 이전 설정으로 되돌린다. `/config/[path]`에 GET/POST/PUT/PATCH/DELETE. `ETag`/`If-Match`로 낙관적 동시성 제어 | [13] |
| caddy-docker-proxy | Docker label을 읽어 메모리 내 Caddyfile을 만들고 무중단 reload하는 Caddy plugin | [15] |

Traefik 공식 문서도 Docker provider가 socket에 접근해야 하며 "제한 없는 Docker API 접근은 보안 문제이고, Traefik이 공격받으면 host에 접근될 수 있다"고 경고한다 [11]. Caddy 문서는 신뢰할 수 없는 코드가 같은 서버에서 돈다면 admin endpoint를 권한이 설정된 unix socket으로 옮기라고 권한다 [13].

### How the references implement it

| | Dokploy | Coolify | CapRover |
|---|---|---|---|
| Proxy | Traefik. 정적 설정에서 swarm/docker/file provider를 함께 켠다 (`setup/traefik-setup.ts`, 17 KB) | Traefik 또는 Caddy(`lucaslorentz/caddy-docker-proxy:2.13-alpine`) 선택 (`app/Models/Server.php`) | nginx |
| 라우팅 생성 | 앱마다 `/etc/dokploy/traefik/dynamic/<appName>.yml` 파일을 쓴다 (`utils/traefik/application.ts`) | 컨테이너 label 생성: `fqdnLabelsForTraefik`, `fqdnLabelsForCaddy` (`bootstrap/helpers/docker.php` 937–1372행, 약 435줄) | EJS 템플릿(`template/server-block-conf.ejs`)으로 nginx 설정 생성 후 HUP 신호로 reload, reload 중복 방지 lock (`LoadBalancerManager.ts`) |
| 규모 | `utils/traefik/` 11 files 3,382줄 (그중 `file-types.ts` 1,281줄은 Traefik 설정 타입 정의) | `bootstrap/helpers/proxy.php` 1,007줄 + `app/Actions/Proxy/` 1,167줄 | `LoadBalancerManager.ts` 1,024줄 |

### Minimal viable version

- Traefik 하나, Docker provider, `exposedByDefault=false`. 앱 컨테이너 생성 시 label 3–4개(`enable`, `rule=Host(...)`, `entrypoints`, `tls.certresolver`)를 붙인다. 코드량은 label 생성 함수 하나 수준이다 `[INFERENCE]`.
- 대안: Caddy admin API에 앱별 route JSON을 `PUT/PATCH`한다. 에이전트가 쓰는 "route 추가/삭제" tool이 Caddy API에 거의 1:1로 대응하고 `POST /load` 실패 시 자동 롤백까지 얻는다 [13] `[INFERENCE]`.

### What is hard

- 프록시가 새 컨테이너를 실제로 라우팅하기 시작하는 시점과 health 판정 시점이 다르다(Coolify #8627) [41].
- label이 바뀌면 같은 route를 두 컨테이너가 다르게 정의하는 순간이 생긴다. Coolify는 이 경우 drain 대기를 건너뛴다(`proxyLabelsChanged`) [2].
- 프록시 컨테이너 재시작 순서 문제. Dokploy issue #5960은 재부팅 후 network 생성 타이밍 때문에 Traefik이 시작하지 않고 복구되지 않던 버그다 [42].
- Dokploy 기본 Traefik 설정은 `api.insecure: true`를 켠다(`getDefaultTraefikConfig`). 대시보드 포트 8080은 사용자가 추가 포트로 8080을 지정할 때만 host에 publish된다(`setup/traefik-setup.ts` `enableDashboard`) [1]. 기본값은 닫혀 있지만, 켜면 인증 없는 대시보드가 열린다 `[INFERENCE]`.

### Depth gained

L7 reverse proxy, Host 기반 라우팅, 동적 설정 provider 모델(label vs file vs API), 무중단 reload, 프록시와 health check 사이의 race를 설명할 수 있게 된다.

## Component 3: TLS via ACME

### Primary API

- **ACME(RFC 8555)**와 Let's Encrypt. Challenge 유형: HTTP-01은 포트 80에서만 가능하고 wildcard를 발급할 수 없다. DNS-01은 wildcard가 가능하고 DNS provider API가 필요하다. TLS-ALPN-01은 포트 443을 쓰고 wildcard가 불가능하다 [17][40].
- **Rate limits**(Let's Encrypt): registered domain당 7일 50장, 같은 식별자 집합당 7일 5장, 식별자별 인증 실패는 account당 시간당 5회, IP당 3시간에 account 10개 [16]. Caddy 문서는 테스트 중 staging endpoint를 쓰지 않으면 최대 일주일 동안 HTTPS가 막힐 수 있다고 경고한다 [14].

| Option | 성격 | 근거 |
|---|---|---|
| Traefik built-in | `certificatesResolvers.<name>.acme` + `httpChallenge`/`tlsChallenge`/`dnsChallenge`, `acme.json` 저장. 내부적으로 lego 사용 | [12] |
| Caddy built-in | 기본으로 모든 사이트를 HTTPS로 제공하고 갱신과 HTTP→HTTPS redirect 자동. On-Demand TLS는 첫 handshake 때 인증서 발급 | [14] |
| lego | Go ACME client/library, MIT | [18] |
| certmagic | "Automatic HTTPS for any Go program", Caddy의 TLS 엔진 | [19] |
| node-acme-client | Node.js ACME client. 마지막 push 2024-07-17, 295 stars | [20] |
| certbot | Python ACME client. CapRover가 사용 | [3] |

### How the references implement it

| | Dokploy | Coolify | CapRover |
|---|---|---|---|
| 방식 | Traefik resolver `letsencrypt` + `httpChallenge`, 저장소 `/etc/dokploy/traefik/dynamic/acme.json` | Traefik `--certificatesresolvers.letsencrypt.acme.httpchallenge=true` 또는 Caddy 자동 HTTPS | certbot `certonly --webroot` + nginx, `--staging` 옵션 지원 |
| 자체 코드 | `utils/traefik/acme.ts` 76줄(acme.json 읽기/쓰기/정리, chmod 600), `services/certificate.ts` 187줄(사용자 인증서), `services/certificate-conflicts.ts` | `app/Actions/Proxy/`의 acme.json 백업·복원·삭제 action들 | `src/user/system/CertbotManager.ts` 605줄 |

세 플랫폼 모두 ACME 프로토콜 자체는 구현하지 않는다. 직접 짠 코드는 "인증서 저장 파일 관리"와 "도메인 충돌 처리"다.

### Minimal viable version

- Stage 0–2: Traefik resolver 설정 한 블록. 실제 비용은 도메인과 DNS A record 준비, staging/production 전환 스위치 정도다 `[INFERENCE]`.
- Stage 3 (직접): Go로 작은 프록시를 만들고 certmagic이나 lego를 붙인다. ACME 프로토콜(JWS 서명, order/authorization/challenge/finalize 상태 기계)까지 직접 구현하는 것은 RFC 8555 범위이고, 5주 안에 다른 컴포넌트와 함께 하기 어렵다 `[INFERENCE]`.

### What is hard

- 데모 날짜와 rate limit의 충돌: 실패한 시도를 반복하면 시간당 5회 제한에 걸린다 [16].
- 학생 팀의 테스트 환경은 공인 IP, 포트 80/443, 도메인을 가져야 HTTP-01이 동작한다 [17].
- `acme.json`은 private key를 담는 비밀 파일이다(Dokploy는 600 권한 강제) [1].

### Depth gained

TLS handshake와 인증서 체인, ACME 상태 기계와 challenge 유형의 trade-off, 인증서 갱신 운영, CA rate limit 설계 이유를 설명할 수 있게 된다. 다만 이 깊이는 "에이전트 중심 배포"와 거의 무관하다.

## Component 4: Build (source → image)

### Primary tools

| Tool | 방식 | 상태 | 근거 |
|---|---|---|---|
| Dockerfile + BuildKit | BuildKit은 Docker Engine의 기본 builder. frontend가 Dockerfile 등을 LLB(Low-Level Build) 중간 형식으로 바꿔 실행 | 활발 | [27][28] |
| Nixpacks | 소스 + Nix 패키지 → OCI 이미지 | **maintenance mode**, Railpack 사용 권고 | [21] |
| Railpack | Nixpacks 후속. Node, Python, Go, PHP, Java, Ruby 등 zero-config, Next.js/Vite/Astro 1급 지원. BuildKit LLB를 생성하는 custom frontend. `railpack prepare --plan-out`이 JSON 빌드 계획을 만든다. 운영 환경에서는 frontend 방식을 강하게 권장 | v0.45.0 (2026-12-02) | [22][23][24] |
| Cloud Native Buildpacks (`pack`) | builder 이미지와 lifecycle(detect → build → export, `rebase`) | v0.40.11 | [25][26] |

### How the references implement it

| | Dokploy | Coolify | CapRover |
|---|---|---|---|
| 지원 build type | nixpacks, heroku_buildpacks, paketo_buildpacks, static, dockerfile, railpack (`utils/builders/index.ts` switch) | nixpacks, static, dockerfile, dockercompose, railpack (`app/Enums/BuildPackTypes.php`) | captain-definition의 `templateId` / `dockerfileLines` / `dockerfilePath` / `imageName` 중 정확히 하나. 언어 자동 감지 없음 (`ImageMaker.ts`) |
| 구현 형태 | 각 도구 CLI 명령을 문자열로 조립해 shell 실행. `railpack.ts` 122줄은 실행 때마다 `curl ... railpack.com/install.sh`로 설치하고, 빌드마다 고유 buildx builder를 만들어 동시 빌드 충돌을 피한다 | 빌드 도구를 모두 담은 helper 이미지(`coollabsio/coolify-helper`: Docker 29.9.2, buildx 0.38.1, pack 0.40.10, nixpacks 1.41.0, railpack 0.43.0) 안에서 실행 [29] | `dockerode.buildImage`에 tar 컨텍스트 전달 |
| 규모 | `utils/builders/` 11 files 1,353줄 (nixpacks 68, railpack 122, heroku/paketo 각 43, docker-file 112) | `ApplicationDeploymentJob.php` 안에 nixpacks 참조 115곳, railpack 참조 77곳 | `ImageMaker.ts` 618줄 |

세 플랫폼 모두 언어 감지와 이미지 생성 로직은 외부 도구에 맡긴다. 직접 짠 코드는 "도구 호출, 환경 변수와 비밀값 전달, 캐시 무효화, 로그 수집"이다.

### Minimal viable version

- Stage 0–1: Railpack에 위임(CLI 또는 BuildKit frontend). Dokploy `railpack.ts` 122줄 정도가 참고 규모다 [1].
- Stage 2 (직접): Next.js, Node, Python 중 1–2개 프레임워크만 감지(`package.json`의 `next` 의존성 등)해 Dockerfile을 생성하고 BuildKit(`docker buildx build`)으로 빌드한다. 생성된 Dockerfile은 Exit 산출물이 된다 `[INFERENCE]`.

### What is hard

- 빌드는 사용자 코드를 실행한다(`RUN npm install`의 postinstall 등). Railpack README의 로컬 예시도 BuildKit 컨테이너를 `--privileged`로 띄운다 [22]. 빌드 격리는 런타임 격리와 별개 문제다.
- 비밀값을 build arg로 넘기면 이미지 layer에 남을 수 있다. Dokploy는 비밀값 hash를 build arg로 넣어 layer 무효화만 하고 값은 secret으로 전달한다(`calculateSecretsHash`) [1].
- Dokploy GHSA-w452-9gw6-323p: 빌드·백업 실패 알림에 앱 비밀값이 평문으로 전송되었다 [32]. 로그와 알림이 비밀값 유출 경로가 된다.
- Nixpacks는 maintenance mode이므로 새로 의존하면 안 된다 [21].

### Depth gained

이미지 layer와 캐시 무효화, BuildKit LLB와 frontend 구조, 언어별 의존성 설치 관례, 빌드 비밀값 처리를 설명할 수 있게 된다. 에이전트가 빌드 로그를 읽고 Dockerfile이나 Railpack plan을 고치는 흐름과 연결되므로 Differentiation에도 일부 기여한다.

## Component 5: State store and logs

### Primary tools

- 상태 저장: SQLite(단일 서버 MVP) 또는 Postgres.
- 런타임 로그: Engine API `ContainerLogs`(stream) [5]. Docker 기본 logging driver `json-file`은 **로그 회전을 하지 않아** 디스크가 가득 찰 수 있다. Docker 문서는 회전을 기본으로 하는 `local` driver를 권장한다 [10].
- 이벤트: Engine API `SystemEvents`로 컨테이너 상태 변화를 구독할 수 있다 [5].

### How the references implement it

| | Dokploy | Coolify | CapRover |
|---|---|---|---|
| 상태 저장 | Postgres + drizzle-orm. `packages/server/src/db/` 60 files 8,623줄, SQL migration 214개 | Postgres 15 + Redis 7, migration 535개 | JSON 파일(`configstore`, `JsonFileStore.ts` 249줄, `AppsDataStore.ts` 1,010줄) |
| 배포 큐 | self-hosted는 in-memory per-group FIFO 큐(`apps/dokploy/server/queues/queueSetup.ts`) | Redis 기반 Laravel queue(Horizon) | 앱별 build queue |
| 배포 로그 | 파일에 쓰고 DB에 `logPath` 저장 (`services/deployment.ts`) | DB의 `logs` 컬럼에 append, row lock 사용 (`ApplicationDeploymentQueue::addLogEntry`) | 메모리 (`BuildLog.ts` 48줄) |
| 런타임 로그 | WebSocket으로 `docker logs` 스트리밍 (`apps/dokploy/server/wss/`, 1,864줄) | SSH 경유 CLI | `dockerode.getService().logs()` |

### Minimal viable version

SQLite 테이블 4–5개(apps, deployments, domains, env/secrets, events). 배포 로그는 파일 + 경로 저장. 런타임 로그는 `ContainerLogs`를 그대로 에이전트 tool(`get_logs(app, tail)`)로 노출한다. 비밀값은 저장 시 암호화하고 로그·응답에서 마스킹한다 `[INFERENCE]`.

### What is hard

- 로그와 API 응답의 비밀값 마스킹. Dokploy GHSA-v549-87g2-g95q("Credential-redaction fix leaves Docker-source passwords in application responses"), GHSA-m68g-xqqg-jmf5(S3 secret key가 실패 알림에 유출) [32].
- 로그 접근 권한. Dokploy GHSA-gw29-hh29-xhfr: member API key로 서버의 모든 컨테이너 로그를 읽을 수 있었다 [32].
- 에이전트에게 로그를 넘길 때의 크기와 prompt injection. 로그는 신뢰할 수 없는 사용자 앱 출력이다 `[INFERENCE]`.

### Depth gained

배포 상태 기계(queued → building → starting → healthy/failed), 선언 상태와 실제 상태의 reconcile, 로그 파이프라인과 회전, 비밀값 수명 관리를 설명할 수 있게 된다.

## Component 6: Rollback

### Primary mechanisms

- **Swarm 내장**: `docker service update --rollback`, `--update-failure-action=rollback`이면 실패 비율이 임계값을 넘을 때 자동 롤백 [9].
- **이미지 태그 보존**: 배포마다 이미지에 버전 태그를 붙여 남기고, 롤백 = 이전 태그와 당시 설정으로 재배포.

### How the references implement it

| | Dokploy | Coolify | CapRover |
|---|---|---|---|
| 방식 | 두 가지: Swarm 자동 롤백(health check 실패 시)과 registry 기반 수동 롤백 [30] | 서버에 남은 로컬 이미지 + registry에 push된 최근 성공 배포 10개 중 선택 (`GetRollbackImages.php` 181줄) | 앱 정의의 `versions` 배열(최대 50개, `maxVersionHistory`)과 `deployedVersion` |
| 상태 스냅샷 | 이미지 `${appName}:v${version}`와 함께 앱 설정 전체(`fullContext`, registry 자격증명 포함)를 DB에 저장 (`services/rollbacks.ts` 330줄) | 이미지 태그 = commit | 버전별 이미지 이름 |

Dokploy는 롤백 스냅샷에 registry 자격증명까지 넣는다(`fullContextWithCredentials`) [1]. 재현성은 높지만 비밀값 저장 위치가 하나 늘어난다.

### Minimal viable version

배포마다 `<app>:<deployId>` 태그 유지(최근 N개), 배포 row에 당시 Compose/설정 스냅샷 저장. `rollback(app, deployId)` = 그 스냅샷으로 Component 1의 blue-green 교체 실행. 자동 롤백 = health check 실패 시 이전 컨테이너를 정지하지 않고 새 컨테이너만 제거 `[INFERENCE]`.

### What is hard

- DB migration이 있는 앱은 이미지 롤백만으로 되돌아가지 않는다. 데이터 스키마가 이미 바뀌었을 수 있다 `[INFERENCE]`.
- 이미지 보존과 디스크 정리의 균형(CapRover `DiskCleanupManager.ts` 202줄, Coolify `DockerCleanupJob`) [2][3].

### Depth gained

불변 이미지와 버전 관리, 설정 스냅샷, 자동 롤백 조건, 상태 있는 서비스 롤백의 한계를 설명할 수 있게 된다. 에이전트 관점에서는 "실패를 감지하고 되돌릴지 사용자에게 승인받는" 흐름의 기반이 된다.

## Agent layer (all stages)

Stage 0부터 공통으로 만드는 계층이다. 세부 프로토콜 범위는 [02-agent-protocols.md](02-agent-protocols.md)를 따른다.

| Part | MVP 내용 | Effort `[INFERENCE]` |
|---|---|---|
| MCP server + tools | `plan_deploy`, `apply`, `status`, `get_logs`, `rollback`, `set_domain`, `set_env`, `export` 등 8–12개 | 1.5–2 pw |
| Intent → deploy plan | "Next.js + Postgres, 싸게" → 서비스 목록, 리소스, 도메인, 비밀값이 담긴 plan. 템플릿 + LLM 생성 + 정책 검증 | 2–2.5 pw |
| Policy and approval | privileged/host mount/socket mount 금지 allowlist, 파괴적 작업(삭제, 롤백, 도메인 변경) 승인 요청 | 1–1.5 pw |
| Exit artifacts | Dockerfile, `docker-compose.yml`, `.env.example` export | 0.5–1 pw |

합계 약 5–7 pw. Stage 0이면 여기에 위임 엔진 adapter 1–2 pw가 붙는다. Dokploy는 OpenAPI path가 554개, Coolify는 234개이고, CapRover는 router 정의가 약 72개다 [1][2][3]. 사람이 쓰는 UI를 위한 API라서, 에이전트용 tool로 다시 묶는 작업이 adapter 비용의 대부분이다 `[INFERENCE]`.

## Decision matrix

Effort는 4명 × 5주, 구현 가용량 약 15 person-weeks(pw), AI 코딩 도구 적극 사용을 가정한 추정이다. 모든 수치는 `[INFERENCE]`.

| Stage | Build ourselves | Delegate | Effort (pw) | Fits 15 pw? | Depth | Differentiation | Main risks |
|---|---|---|---|---|---|---|---|
| 0 | Agent layer + engine adapter | Dokploy 또는 CapRover가 빌드, 컨테이너, 프록시, TLS, 상태, 롤백 전부 | 7–10 | 여유 있음 (A2A/AG-UI, 평가 시나리오에 시간 투자 가능) | 프로토콜·tool 설계, 용도→설정 변환. 인프라 깊이는 얕다 | **중간 이하** (가설 "높음"에서 하향). Coolify가 MCP 84 tools를 이미 제공하고 Dokploy가 용도→Compose AI 제안을 이미 제공한다 [1][2] | "MCP wrapper"로 보일 위험. 위임 엔진 API 변경과 버그·보안 이슈(Dokploy advisory 135건)를 그대로 상속. Exit 산출물이 위임 엔진의 내부 모델에 묶인다 |
| 1 | + 컨테이너 생명주기, 라우팅 설정 생성, 상태 저장, 로그, 롤백 | Docker Engine, Traefik(라우팅 + ACME), Railpack(빌드) | 11.5–15.5 (agent 5–7, lifecycle 2–3, routing 0.5–1, TLS 설정 0.5, state/logs 1.5–2, rollback 1, Railpack 연결 1) | 빠듯하지만 가능 | 컨테이너, network, health, blue-green, 상태 기계, 로그, 롤백, Docker 권한 모델 | **중간~높음**. 엔진 API를 에이전트 중심으로 설계(plan/apply 분리, 구조화된 오류, Compose를 상태로 사용해 Exit 보장) | Docker socket 권한 관리. 프록시 전환 race(502). 5주 중 인프라 디버깅 시간 과소평가 |
| 2 | + 빌드 파이프라인(프레임워크 감지, Dockerfile 생성, BuildKit 빌드, 빌드 로그) | Docker Engine, Traefik | 14–19 (Stage 1에서 Railpack 1 빼고 자체 빌드 3–4 추가) | 1–2개 프레임워크로 좁혀야 가능 | + 이미지 layer, 캐시, BuildKit, 빌드 비밀값 | 중간. 에이전트가 빌드 실패를 읽고 Dockerfile을 고치는 루프와 연결되지만, Railpack plan으로도 비슷한 루프가 가능 [23] | 지원 프레임워크가 적어 데모 범위가 좁아진다. 빌드 중 사용자 코드 실행 격리 |
| 3 | + 자체 프록시 + ACME (certmagic/lego 사용 또는 직접 구현) | Docker Engine만 | 17–25 (library 사용), 19–28 (ACME 직접) | 들어가지 않는다 | + TLS, ACME 상태 기계, L7 프록시 | 낮음. 사용자와 에이전트 모두 체감 차이가 없다 | Let's Encrypt rate limit과 데모 일정. 무중단 reload와 인증서 갱신의 운영 버그. 에이전트 계층에 쓸 시간 잠식 |

### Hybrid paths

| Path | 내용 | 장점 | 주의 |
|---|---|---|---|
| H1: Engine seam first | 1–2주차에 agent layer를 "배포 엔진 interface" 뒤에 두고 Dokploy adapter로 end-to-end 데모 완성. 3–5주차에 자체 Stage 1 엔진을 같은 interface로 구현해 교체 | 초기에 데모 가능한 결과물 확보. Stage 1 실패 시 Stage 0으로 후퇴 가능 | interface를 Dokploy 모델에 맞추면 자체 엔진 설계가 끌려간다. interface의 중심을 표준 산출물(Compose 파일 + 도메인 + 비밀값)로 잡아야 한다 `[INFERENCE]`. Dokploy는 단일 monolith라 "컴포넌트 하나만 교체"는 불가능하고 엔진 전체 교체만 가능하다 |
| H2: Stage 1 + one build slice | Stage 1을 Railpack 위임으로 완성한 뒤, 시간이 남으면 Next.js 한 프레임워크만 자체 Dockerfile 생성으로 교체 | Stage 2의 Depth를 일부 얻고 위험은 한 경로로 한정 | Railpack 경로를 fallback으로 남겨 데모를 지킨다 |
| H3: Caddy admin API instead of labels | Stage 1에서 Traefik label 대신 Caddy admin API로 route를 관리 | route tool이 API에 1:1 대응. `POST /load` 실패 시 자동 롤백 [13]. 프록시를 만들지 않고도 동적 설정의 Depth 확보 | admin endpoint 보호 필요(unix socket 권장) [13] |
| H4: TLS stretch only | 마지막 주에 남는 인원 1명이 Go + certmagic 소형 프록시를 별도 데모로 구현 | 개인 Depth(면접 소재) | 메인 데모 경로에 넣지 않는다. Differentiation 기여 없음 |

## Interpretation

### Cost

- Stage 0, 1은 가용량 안에 들어가고 Stage 2는 범위 축소가 필요하며 Stage 3은 들어가지 않는다 `[INFERENCE]`.
- 참고 플랫폼의 규모(Dokploy `packages/server` 158,820줄, Coolify 배포 job 한 파일 7,536줄)는 5주 MVP가 무엇을 버려야 하는지 보여 준다: multi-server, Swarm, multi-tenancy, preview deployment, 백업, 알림, Git provider 연동 전부. 버릴 목록을 발표에서 명시하면 범위 설계 자체가 Depth의 근거가 된다 `[INFERENCE]`.
- 보안이 숨은 비용이다. 두 대형 플랫폼의 advisory 대부분이 2026년에 집중되었다(Dokploy 2026-11에 75건, Coolify 2026-07에 34건) [32][33]. 5주 MVP는 **단일 사용자, 단일 서버**로 범위를 못 박고, multi-tenancy는 명시적 비목표로 둔다.

### Depth

- Stage 1이 Cost 대비 Depth가 가장 크다. 컨테이너 격리, Docker 권한 모델, network, health, 무중단 교체, 상태 기계, 롤백은 면접에서 자주 다루는 주제이고, 실제 사고 사례(advisory, #8627)로 설명을 뒷받침할 수 있다.
- Stage 3의 TLS·ACME Depth는 크지만 design 문서의 지적대로 Differentiation과 따로 움직인다. 개인 학습 목표가 있는 팀원에게 H4로 배정하는 편이 맞다.

### Differentiation

- **가설 수정이 필요하다.** 00-design의 표는 Stage 0의 Differentiation을 "높음"으로 두었다. 그러나 Coolify가 이미 MCP server(84 tools, `ExplainFailedDeploy` prompt 포함)를 릴리스에 포함했고 [2], Dokploy가 용도 설명을 Compose 제안으로 바꾸는 기능을 갖고 있다 [1]. 위임 엔진 위에 tool을 얹는 것만으로는 차별점이 약하다. 상세 비교는 [01-self-hosted-paas.md](01-self-hosted-paas.md)를 따른다.
- 남은 차별점은 엔진 API 자체를 에이전트 중심으로 설계하는 데 있다: plan과 apply의 분리(dry-run 결과를 사용자 승인에 쓰기), 구조화된 오류(빌드·health 실패 원인을 기계가 읽을 수 있게), 정책 계층(에이전트가 만든 설정의 allowlist 검증), Compose 파일을 진실 원천으로 둔 Exit 보장. 이 중 앞의 세 개는 Stage 1 이상에서 자연스럽게 설계할 수 있다 `[INFERENCE]`.
- 따라서 Stage 1의 Differentiation은 가설의 "중간"에서 "중간~높음"으로 올리고, Stage 0은 "중간 이하"로 내린다 `[INFERENCE]`.

### Kill criteria

- "Dokploy, CapRover, 또는 비슷한 셀프호스팅 PaaS가 이미 용도 기반 에이전트 배포를 제공한다": **부분적으로 신호가 있다.** Coolify의 MCP server(에이전트 호출 통로)와 Dokploy의 용도→Compose AI 제안(용도 기반 설정 생성)이 각각 절반씩을 덮는다 [1][2]. 두 기능이 결합되어 "용도를 말하면 에이전트가 끝까지 배포"하는지는 이 문서 범위 밖이며, 01 문서의 판단을 따른다.
- Q4 관점의 결론: 아이디어를 접을 신호는 아니지만, Stage 0("에이전트 계층만") 단독안은 kill criteria에 가장 가깝다. Stage 1 이상으로 엔진 API 설계를 차별점으로 가져가는 쪽이 신호를 피한다 `[INFERENCE]`.

## Unverified

- Coolify MCP server가 기본 활성인지는 확인하지 않았다. `routes/ai.php`에 `mcp.enabled`, `mcp.team.enabled` middleware가 있어 명시적 활성화가 필요한 것으로 보인다 `[INFERENCE]`.
- Advisory 분류 수(Dokploy injection/RCE 66, tenant/access 43, secret 25; Coolify 44, 20, 17)는 summary 문자열 키워드 매칭이고 중복을 포함한다. 수동 분류는 하지 않았다.
- Effort 추정은 모두 추론이며 팀 구성원의 실제 숙련도를 반영하지 않았다.
- Coolify의 helper 이미지 버전(railpack 0.43.0 등)은 `coolify-helper` 저장소 기본 브랜치의 `src/Dockerfile` 기준이며, 실제 배포된 helper 1.0.19 태그와 같은지는 확인하지 않았다.
- Docker Compose를 Engine API만으로 재현할 때의 비용은 측정하지 않았다.

## Sources

1. Dokploy repository, commit `148f11a` (2026-12-04), release v0.31.8: https://github.com/Dokploy/dokploy
2. Coolify repository, commit `9629c7f` (2026-12-05), release v4.7.10 (`app/Mcp/Tools` 84 files, `routes/ai.php` at tag v4.7.10): https://github.com/coollabsio/coolify
3. CapRover repository, commit `61e6420` (2026-12-03), release v1.16.2: https://github.com/caprover/caprover
4. Docker Engine API overview and version matrix: https://docs.docker.com/reference/api/engine/
5. Docker Engine API v1.57 reference (OpenAPI): https://docs.docker.com/reference/api/engine/version/v1.57/
6. Docker Engine security, "Docker daemon attack surface": https://docs.docker.com/engine/security/
7. Docker bridge network driver: https://docs.docker.com/engine/network/drivers/bridge/
8. Dockerfile reference, HEALTHCHECK: https://docs.docker.com/reference/dockerfile/#healthcheck
9. `docker service update` reference: https://docs.docker.com/reference/cli/docker/service/update/
10. Docker logging configuration: https://docs.docker.com/engine/logging/configure/
11. Traefik Docker provider reference (incl. Docker API Access security note): https://doc.traefik.io/traefik/reference/install-configuration/providers/docker/
12. Traefik ACME certificate resolver reference: https://doc.traefik.io/traefik/reference/install-configuration/tls/certificate-resolvers/acme/
13. Caddy admin API: https://caddyserver.com/docs/api
14. Caddy Automatic HTTPS: https://caddyserver.com/docs/automatic-https
15. caddy-docker-proxy: https://github.com/lucaslorentz/caddy-docker-proxy
16. Let's Encrypt rate limits: https://letsencrypt.org/docs/rate-limits/
17. Let's Encrypt challenge types: https://letsencrypt.org/docs/challenge-types/
18. lego: https://github.com/go-acme/lego
19. certmagic: https://github.com/caddyserver/certmagic
20. node-acme-client: https://github.com/publishlab/node-acme-client
21. Nixpacks README (maintenance mode notice): https://github.com/railwayapp/nixpacks
22. Railpack repository and README: https://github.com/railwayapp/railpack
23. Railpack CLI reference (`prepare`, `--plan-out`): https://railpack.com/reference/cli
24. Railpack, running in production: https://railpack.com/platforms/running-railpack-in-production
25. Cloud Native Buildpacks concepts: https://buildpacks.io/docs/for-app-developers/concepts/
26. buildpacks/pack: https://github.com/buildpacks/pack
27. Docker BuildKit overview: https://docs.docker.com/build/buildkit/
28. moby/buildkit: https://github.com/moby/buildkit
29. coolify-helper `src/Dockerfile`: https://github.com/coollabsio/coolify-helper
30. Dokploy docs, Rollbacks: https://docs.dokploy.com/docs/core/applications/rollbacks
31. Tecnativa docker-socket-proxy: https://github.com/Tecnativa/docker-socket-proxy
32. Dokploy security advisories (135 published, checked via GitHub API): https://github.com/Dokploy/dokploy/security/advisories
33. Coolify security advisories (79 published, checked via GitHub API): https://github.com/coollabsio/coolify/security/advisories
34. Coolify GHSA-8g8g-9pv7-8jmg: https://github.com/coollabsio/coolify/security/advisories/GHSA-8g8g-9pv7-8jmg
35. Dokploy GHSA-pwg8-2x8c-wc2m: https://github.com/Dokploy/dokploy/security/advisories/GHSA-pwg8-2x8c-wc2m
36. dockerode: https://github.com/apocas/dockerode
37. Docker Engine SDKs: https://docs.docker.com/reference/api/engine/sdk/
38. Traefik repository: https://github.com/traefik/traefik
39. Caddy repository: https://github.com/caddyserver/caddy
40. RFC 8555, Automatic Certificate Management Environment (ACME): https://www.rfc-editor.org/rfc/rfc8555
41. Coolify issue #8627, "Rolling updates cause 502/503 errors during deployment": https://github.com/coollabsio/coolify/issues/8627
42. Dokploy issue #5960, "Traefik doesn't start after reboot on v0.31.0": https://github.com/Dokploy/dokploy/issues/5960
