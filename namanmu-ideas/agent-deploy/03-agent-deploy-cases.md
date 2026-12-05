---
scope: 나만무 아이디어 조사 — 에이전트 중심 셀프호스팅 배포 플랫폼, Q3
role: 에이전트가 배포하는 기존 사례 목록과 "셀프호스팅 + 에이전트 중심" 빈자리 판정
updated: 2026-12-06
sources_checked: 2026-12-06
---

# Q3: Agent deploy cases

## Summary

- **판정: "셀프호스팅 서버에 에이전트가 MCP로 배포한다"는 조합 자체는 빈자리가 아니다.** Coolify는 코어에 MCP 서버를 내장했고(도구 파일 84개, 셀프호스팅은 기본 비활성) [32][33], Dokploy는 공식 MCP 패키지(`Dokploy/mcp`, 508 tools, 450 stars)를 낸다 [34]. 그 밖에 커뮤니티 MCP(Coolify 632 stars, CapRover, Dokku)와 VPS 직행 MCP(vibe-deploy, mcp-deploy, The Blob)가 이미 있다 [36]–[40]. 킬 기준 2는 "조합" 수준에서 이미 충족된다.
- **호스팅 PaaS는 전부 공식 MCP를 낸다.** Vercel, Netlify, Render, Railway, Fly.io, Cloudflare, Heroku, DigitalOcean이 모두 원격 MCP(OAuth) 또는 CLI 기반 MCP를 공식 제공한다 [1]–[17]. 다만 모두 자기 플랫폼에 배포하므로 Exit 자유가 없거나 약하다.
- **중간 지대가 빠르게 채워지고 있다.** Zeabur(호스팅 컨트롤 플레인 + 사용자 서버 등록 + MCP) [21][22], Defang(사용자 AWS/GCP/Azure 계정 + Compose + MCP) [24]–[26], Hostinger(사용자 VPS에 Docker Compose 프로젝트를 만드는 `vps_docker_*` MCP 도구) [20], Encore(에이전트 지향, 사용자 클라우드) [27]가 "사용자 소유 인프라 + 에이전트" 쪽으로 들어와 있다.
- **용도 기반 배포(목적 → 스택·인프라 선택)를 1급 기능으로 가진 셀프호스팅 제품은 찾지 못했다.** 모든 사례에서 "Next.js + Postgres, 싸게"를 배포 설정으로 바꾸는 일은 범용 에이전트(Claude Code 등)의 LLM 추론에 맡겨진다. 가장 가까운 것은 Coolify의 작업 레시피(`deploy_app_from_git`, `add_database_to_app`) [32], Defang의 배포 모드(`affordable`/`balanced`/`high_availability`)와 `estimate` 도구 [24][25], Railway Agent [9]다. 셋 다 "목적을 받아 계획을 세우고 비용과 함께 승인받는" 흐름은 아니다.
- **승인 단계는 대부분 MCP 클라이언트의 도구 호출 확인에 기대고, 서버 쪽 계획·승인(plan/apply)은 드물다.** 예외: Render Blueprint "plan and approve" (early access) [5], Railway의 staged changes + `accept-deploy` [7], DigitalOcean 롤백 validate/commit [17], Neon `prepare_*`/`complete_*` [19], Pulumi Neo의 PR 경유 [29], Terraform MCP의 `ENABLE_TF_OPERATIONS` 게이트 [30], better-caprover-mcp의 readonly 기본 모드 [37].
- **남은 차별 각도 (킬 기준 2 이후):** (1) 목적 → 배포 계획 컴파일러 + 비용 추정 + 사람 승인(plan/apply)을 셀프호스팅에서 제공, (2) 생성된 수백 개 도구 대신 에이전트용으로 설계한 소수의 고수준 도구, (3) 플랫폼 없이도 도는 표준 산출물(Compose + 프록시 설정)로 Exit 보장, (4) 프로토콜 중립(MCP 외 A2A/AG-UI 승인 UI). 이 넷은 아직 한 제품에 묶여 있지 않다.

## Method

- 호스팅 PaaS는 각 사의 공식 문서와 공식 GitHub 저장소에서 도구 목록, 인증 방식, 승인 장치를 확인했다.
- GitHub은 `gh search repos`로 "coolify mcp", "dokploy mcp", "caprover mcp", "mcp deploy", "agent native paas", "ai-native paas", "terraform mcp", "pulumi mcp", "docker mcp gateway", "dokku-mcp", "kamal mcp" 등을 검색했고, 저장소 사실(stars, 마지막 push, license)은 `gh repo view`로 2026-12-06에 수집했다.
- 웹 검색으로 GitHub 밖 제품(Defang, Zeabur, Hostinger, Encore, Railway Agent, Pulumi Neo)을 찾고 공식 문서로 되짚었다.
- 영상은 보지 않았다. 문서가 필요한 정보를 모두 담고 있었다.

## Hosted PaaS with official agent interfaces

| Product | Agent interface | What the agent can do (tools) | Auth | Approval step | Lock-in |
|---|---|---|---|---|---|
| Vercel | 원격 MCP `https://mcp.vercel.com` [1] | `deploy_to_vercel`(인라인 파일, 300 files/4 MiB 제한), `create_deployment`(Git 또는 파일), `get_deployment_build_logs`, `get_runtime_logs`, `cancel_deployment`, 도메인·환경 변수·방화벽·스토리지 등 29개 카테고리 [1][2] | OAuth, CIMD 또는 Vercel 심사 통과 클라이언트만 연결 [1] | 서버 측 승인 없음. OAuth 연결 승인과 `target: preview/production` 구분만 있음 [1][2] | 높음 [INFERENCE]: 실행 환경(Functions, Edge)과 부가 서비스가 Vercel 전용 |
| Netlify | 원격 MCP `https://mcp.netlify.com/mcp` + 로컬 `@netlify/mcp` [3][4] | 프로젝트 생성·배포, 접근 제어, extension 설치, 폼, 환경 변수·시크릿, 배포 카드(`netlify-open-deployments`) [4] | OAuth, 문제 시 PAT [4] | 서버 측 승인 없음. "draft 또는 production deploy"를 프롬프트로 고름 [3] | 중간~높음 [INFERENCE]: 정적·서버리스 중심 |
| Render | 원격 MCP `https://mcp.render.com/mcp`, 로컬 바이너리·Docker 가능(Apache-2.0, 207 stars) [5][6] | web service·static site·cron·Postgres·Key Value 생성, 배포 트리거, 로그·메트릭 조회, 읽기 전용 SQL, Blueprint 생성 [5] | OAuth 또는 API key [5] | Blueprint "Plan and approve Blueprint syncs" (early access) [5]. 삭제·스케일 변경은 MCP 범위 밖 [5] | 중간 [INFERENCE]: Git/Dockerfile 기반이나 `render.yaml`과 관리형 DB는 Render 전용 |
| Railway | `railway mcp`(CLI가 `mcp.railway.com`으로 중계) 또는 OAuth 직결, `railway mcp local` [7][8] | 원격: `create-project`, `redeploy`, `accept-deploy`, DB 기능 토글·백업·복원, `railway-agent`(자연어 위임), cloud agent task, automation. 로컬: `create_service`, `deploy`, `deploy_template`, `generate_domain`, 볼륨·TCP 프록시 등 [7] | CLI 로그인 재사용 또는 OAuth, project token 불가 [7] | 파괴적 도구에 프로토콜 수준 힌트, `accept-deploy`는 staged changes를 커밋해 배포, 로컬 서버는 `confirm: true` 전에 미리보기 반환 [7] | 중간~높음 [INFERENCE] |
| Fly.io | 호스팅 MCP `https://mcp.fly.io` + `fly mcp server`(flyctl을 MCP로) [10][11][12] | flyctl의 apps, certs, logs, machine, orgs, secrets, status, volumes [11]. 호스팅 MCP는 앱과 Sprites 관리 [12] | OAuth(조직·앱·제품 범위 선택) [10] | `fly setup agent`는 Claude Code 플러그인의 "파괴적·과금 작업 확인 훅"을 설치하지 않는다고 명시 → 확인 훅은 플러그인 쪽에 존재 [10] | 중간 [INFERENCE]: Dockerfile 기반, `fly.toml`은 전용 |
| Cloudflare Workers | API MCP `https://mcp.cloudflare.com/mcp`(Code Mode, 엔드포인트 약 2,500개를 도구 3개로) + 도메인별 서버(Workers Bindings·Builds는 deprecated로 이동) [13][14] | Cloudflare API 전체를 코드 실행으로 호출, 컨테이너 샌드박스, 문서 검색 [13][14] | OAuth 또는 API token [14] | 서버 측 승인 없음 [13][14] | 높음 [INFERENCE]: Workers 런타임과 바인딩은 Cloudflare 전용 |
| Heroku | `heroku mcp:start` 또는 `npx @heroku/mcp-server`(Apache-2.0, 83 stars, "early development") [15] | `create_app`, `deploy_to_heroku`(`app.json`), `deploy_one_off_dyno`, `ps_scale`, `create_addon`, pipeline promote, `pg_psql`·`pg_upgrade` 등 [15] | CLI 세션 또는 `HEROKU_API_KEY` [15] | 서버 측 승인 없음 [15] | 중간 [INFERENCE]: buildpack·Procfile은 이식 가능, add-on은 전용 |
| DigitalOcean App Platform | 원격 라우터 `https://mcp.digitalocean.com/mcp`(`digitalocean-labs/mcp-digitalocean`, 142 stars). 구 `digitalocean/digitalocean-mcp`는 archived [16][17] | 앱 생성·수정·삭제, 배포 생성·취소, 로그, 리전·인스턴스 크기, 롤백, `validate_app_spec`. 라우터는 Droplet·Kubernetes·DB·Spaces까지 [16][17] | OAuth 또는 PAT [16] | 롤백은 `validate_app_rollback` → `commit_app_rollback` 2단계 [17] | 중간 [INFERENCE]: app spec은 전용, Droplet은 일반 VM |
| Supabase (DB) | 원격 MCP `mcp.supabase.com/mcp`(`supabase/mcp`, 3,036 stars) [18] | DB·docs 등 feature group, 마이그레이션, edge function 등 [18] | OAuth/PAT, `project_ref`로 범위 고정 [18] | `read_only=true` 모드로 쓰기 도구 제외 [18] | 낮음: Supabase는 셀프호스팅 문서를 공식 제공 [50] |
| Neon (DB) | `neondatabase/mcp-server-neon`(MIT, 669 stars) [19] | `create_project`, `create_branch`, `run_sql`, `prepare_database_migration`/`complete_database_migration`, 쿼리 튜닝 [19] | API key/OAuth [19] | 마이그레이션과 튜닝이 prepare → complete 2단계, read-only 모드 [19] | 낮음 [INFERENCE]: 표준 Postgres |

공통점: 모두 2026년 기준 원격 MCP + OAuth로 수렴했고, Vercel·Railway·Fly·Netlify는 `add-mcp`나 `fly setup agent`처럼 에이전트 설정을 한 명령으로 끝내는 설치기를 낸다 [1][3][8][10]. Railway는 MCP 안에 자체 에이전트(`railway-agent`)를 두어 "에이전트가 에이전트에게 위임"하는 구조까지 갔다 [7][9].

## AI app builders that deploy

| Product | Where the app ends up | Exit |
|---|---|---|
| Replit Agent | Replit 퍼블리시(호스팅, DB, 도메인 구매 포함) [42] | 코드는 zip 다운로드 또는 GitHub 양방향 동기화로 가져갈 수 있다 [42]. DB와 통합 기능 이전은 문서상 별도 작업이다 [INFERENCE] |
| Lovable | Lovable 호스팅 + 내장 백엔드(Lovable Cloud) [43] | 공식 문서가 "never locked in"을 표방하고 Git sync, 코드 다운로드, 프론트엔드·백엔드 분리 이전, 완전 이탈 절차를 따로 문서화한다 [43] |
| Bolt.new | 기본은 Bolt hosting(`.bolt.host`), 선택적으로 Netlify. Netlify는 DB·백엔드를 호스팅하지 못하므로 백엔드가 있으면 Bolt hosting에 남으라고 안내 [44] | GitHub 연동으로 코드 반출 가능, 백엔드는 Bolt Cloud에 묶임 [44] |
| v0 | Vercel 프로젝트로 퍼블리시 [45] | GitHub 연동(가져오기, 자동 브랜치·PR) [45]. 런타임은 Vercel 전제 [INFERENCE] |

빌더들은 "목적 → 앱 + 인프라"를 가장 직접 수행하는 부류다. 그러나 결과물은 자사 호스팅에 떨어지고, 사용자 서버로 배포하는 경로는 공식 기능이 아니다.

## Self-hosted and own-infrastructure attempts

| Project | Type | Facts (2026-12-06) | What it actually does |
|---|---|---|---|
| Coolify 내장 MCP | 셀프호스팅 PaaS 코어 기능 | `coollabsio/coolify` 67,873 stars, Apache-2.0, v4.7.10 (2026-11-28). `app/Mcp/Tools`에 84개 파일. 관련 마이그레이션은 2026-04-22, MCP를 언급하는 가장 오래된 릴리스 노트(최근 60개 중)는 v4.1.0 (2026-05-18) [32] | Streamable HTTP `/mcp`, 팀 단위 API token, `read`/`deploy`/`write`/`delete` 능력별 도구 노출. 셀프호스팅은 기본 비활성, Coolify Cloud는 기본 활성 [33]. `coolify_help`가 `deploy_app_from_git`, `add_database_to_app`, `deploy_service_from_template`, `debug_failed_deploy` 등 작업 레시피를 준다. 프롬프트 `ExplainFailedDeploy`, `TroubleshootApplication` [32] |
| Dokploy 공식 MCP | 셀프호스팅 PaaS 공식 패키지 | `Dokploy/mcp` 450 stars, `@dokploy/mcp`. Dokploy 본체 38,911 stars, v0.31.8 (2026-12-04) [34] | Dokploy API 전체를 508 tools / 49 categories로 생성. API key로 로컬 연결. 원격 OAuth는 아직 issue 단계 [34][35] |
| StuMason/coolify-mcp | 커뮤니티 | 632 stars, MIT, push 2026-12-04 [36] | Coolify용 "42 optimized tools" |
| vcode-sh / sattva2020 dokploy-mcp | 커뮤니티 | 4 stars / 1 star [41] | 생성된 500+ 도구가 컨텍스트를 잡아먹는 문제를 "2 tools up front", "4 gateway tools (~1% context)"로 줄이는 시도 |
| better-caprover-mcp | 커뮤니티 | 1 star, MIT, push 2026-12-02 [37] | CapRover 전체 API, readonly 기본, 모드 상향은 사용자가 재시작으로만, 삭제 전 확인 단계 |
| dokku-mcp | 커뮤니티 | 9 stars, push 2026-10-30 [47] | Dokku용 MCP |
| vibe-deploy | VPS 직행 MCP | 2 stars, MIT, 2026-05 생성, push 2026-06-22 [38] | "Deploy this to myapp.mydomain.com" 한 마디로 Dockerfile 작성, SSH 전송, nginx, Let's Encrypt. 스택 자동 판별(static/Node/Python/Go) |
| mcp-deploy | VPS 직행 경량 PaaS | 4 stars, MIT, push 2026-02-28 [39] | 설치 스크립트 + Traefik + MCP(Streamable HTTP) + REST + 대시보드. 컨테이너 배포 |
| The Blob | "self-hosted, agent-native PaaS" | 0 stars, 2026-05 생성 [40] | `blob deploy` → 빌드 → Nomad → Traefik. 이름은 agent-native지만 인터페이스는 CLI |
| Zeabur | 호스팅 컨트롤 플레인 + 사용자 서버 | 공식 MCP(`@zeabur/mcp-server`, API token) [21]. 사용자 서버 등록(SSH, Kubernetes 설치, 6443 등 포트 개방) [22]. 별도로 Zeabur OSS(737 stars, Apache-2.0, 2026-10-24 생성)는 완전 셀프호스팅 [23] | 호스팅 쪽은 "Deploy this Node.js application to my Zeabur project" 수준 [21]. Zeabur OSS는 "Let an agent install for you" 설치 문서가 있으나 저장소에서 MCP 서버는 찾지 못했다 [23] |
| Defang | 사용자 클라우드 계정(BYOC) | `DefangLabs/defang` 170 stars, MIT [26] | MCP 15 tools: `deploy`(Compose), `destroy`, `logs`, `create_aws_stack`/`gcp`/`azure`, `set_config`, `estimate`(비용 추정, 현재 일시 중단) [24]. 배포 모드 `affordable`/`balanced`/`high_availability` [25] |
| Hostinger API MCP | 호스팅 VPS | `hostinger/api-mcp-server` 179 stars. 전체 424 operations, VPS 67개 [20] | `vps_docker_create`/`update`/`logs`/`start`/`stop`으로 사용자 VPS에 Docker Compose 프로젝트를 만들고 운영 [20] |
| Encore | 사용자 AWS/GCP | `encoredev/encore` 12,782 stars, MPL-2.0, 설명이 "lets AI agents ship to production safely… in your own cloud" [27] | 코드 선언에서 인프라를 도출해 사용자 계정에 프로비저닝. MCP는 앱 내부 조회용. `encore build docker`로 셀프호스팅 가능 [27] |
| Pulumi MCP + Neo | IaC 경로 | 원격 MCP `mcp.ai.pulumi.com/mcp`. 도구 `get-stacks`, `resource-search`, `neo-bridge` 등 [28] | Neo가 제안하는 모든 변경은 PR을 거친다(사람 리뷰) [29] |
| Terraform MCP | IaC 경로 | `hashicorp/terraform-mcp-server` 1,564 stars, MPL-2.0 [30] | Registry 조회, HCP Terraform 워크스페이스·run 관리. 승인이 필요한 도구는 `ENABLE_TF_OPERATIONS=false`가 기본 [30] |
| Docker MCP Toolkit / Gateway | MCP 서버 실행 인프라 | `docker/mcp-gateway` 1,663 stars, MIT [31] | MCP 서버를 컨테이너로 격리 실행하고 하나의 게이트웨이로 묶는다. 앱 배포 도구가 아니라 MCP 서버를 운영하는 도구 [31] |
| Kamal, Uncloud | 셀프호스팅 배포 도구 | Kamal 14,793 stars, Uncloud 5,656 stars [48][49] | 두 저장소 모두 코드 검색에서 MCP 서버를 찾지 못했다. `gh search repos "kamal mcp"`도 결과 없음 |

관찰된 신호:

- Coolify의 MCP 관련 이슈가 2026-09~11에 몰려 있다. 예: MCP `deploy` 도구가 애플리케이션별 배포 큐를 우회해 겹친 롤링 업데이트가 서로 컨테이너를 지운 버그 [46]. 에이전트가 실제 배포 경로로 쓰이고 있다는 증거이고, 동시에 "에이전트용 안전장치"가 아직 미성숙하다는 증거다.
- 소규모 프로젝트들(vibe-deploy, mcp-deploy, The Blob, noodara, ai-native-paas)은 대부분 2026년에 생겼고 stars가 한 자릿수 이하다. 아이디어는 흔하지만 자리 잡은 제품은 없다.

## Purpose-based deployment check

"I need X"를 받아 스택과 인프라를 고르는 제품이 있는지가 핵심 차별 확인 항목이다.

| Candidate | 목적 입력 | 스택·인프라 선택 | 비용 고려 | 셀프호스팅 | 판정 |
|---|---|---|---|---|---|
| Lovable / Bolt / Replit / v0 | 자연어 앱 설명 | 빌더가 프레임워크와 내장 백엔드를 고정적으로 선택 | 요금제 단위 | 아니오 | 목적 기반이나 자사 호스팅 고정 [42]–[45] |
| Railway Agent / MCP | "Create a Next.js app… deploy it… assign a domain", "Deploy a Postgres database" [7] | 템플릿과 서비스 생성 | 문서에서 확인 못함 | 아니오 | 목적에 가까운 프롬프트를 받지만 Railway 안에서만 [7][9] |
| Defang | Compose 프로젝트 + 배포 모드 | 모드가 클라우드 리소스 등급을 결정 | `affordable` 모드, `estimate` 도구 [24][25] | 사용자 클라우드 계정(VPS 아님) | 비용 목적을 1급 파라미터로 둔 유일한 사례. 단 AWS/GCP/Azure 대상 |
| Encore | 코드의 인프라 선언 | 코드에서 인프라 도출 | 문서에서 확인 못함 | 사용자 클라우드, Docker 빌드 가능 | 목적이 아니라 코드가 입력 [27] |
| Coolify MCP | 에이전트가 레시피를 따라 조합 | 범용 LLM이 결정 | 없음 | 예 | 레시피는 "어떻게"를 주고 "무엇을"은 정하지 않음 [32] |
| vibe-deploy | "Deploy this to myapp.mydomain.com" | 언어 판별 후 Dockerfile 생성 | 없음 | 예(VPS) | 배포 대상만 받음, DB 등 구성 판단 없음 [38] |

결론: 목적(용도, 예산, 트래픽 기대)을 구조화된 입력으로 받아 배포 계획을 만들고, 그 계획을 비용과 함께 사람에게 승인받은 뒤 사용자 서버에 적용하는 제품은 찾지 못했다. 현재는 이 번역을 범용 에이전트가 프롬프트와 레시피에 기대 즉석에서 한다.

## Case table

| Product | Hosted / Self-hosted | Agent interface | Capabilities | Approval step | Exit freedom |
|---|---|---|---|---|---|
| Vercel | Hosted | 원격 MCP, OAuth | 배포·로그·도메인·환경 변수 등 | 클라이언트 확인만, preview/production 구분 | 낮음 |
| Netlify | Hosted | 원격·로컬 MCP | 프로젝트 생성·배포·시크릿 | 클라이언트 확인만 | 낮음~중간 |
| Render | Hosted | 원격·로컬 MCP | 서비스·DB 생성, 배포, 로그, Blueprint | Blueprint plan/approve (early access) | 중간 |
| Railway | Hosted | CLI 중계 MCP, OAuth, 내장 Railway Agent | 프로젝트·서비스·DB·자동화, 에이전트 위임 | staged changes + `accept-deploy`, 파괴적 힌트 | 중간 |
| Fly.io | Hosted | 호스팅 MCP, flyctl MCP | apps, machines, secrets, volumes | 플러그인 확인 훅(별도 설치) | 중간 |
| Cloudflare Workers | Hosted | API MCP(Code Mode) | Cloudflare API 전체 | 없음 | 낮음 |
| Heroku | Hosted | CLI 기반 MCP | 앱·dyno·add-on·pipeline·Postgres | 없음 | 중간 |
| DigitalOcean | Hosted | 원격 라우터 MCP | App Platform, Droplet, K8s, DB | 롤백 2단계 | 중간 |
| Supabase / Neon | Hosted DB | 원격 MCP | DB 생성·마이그레이션·SQL | read-only 모드, Neon prepare/complete | 높음(표준 Postgres, Supabase 셀프호스팅 가능) |
| Replit / Lovable / Bolt / v0 | Hosted 빌더 | 자체 에이전트 UI | 목적 → 앱 + 호스팅 | 빌더 UI의 퍼블리시 버튼 | 코드는 반출 가능, 백엔드 이전은 수작업 |
| Zeabur | Hosted 컨트롤 플레인 + 사용자 서버 | MCP(API token) | 배포·로그 | 확인 못함 | 중간(Zeabur OSS로 이전 경로 있음) |
| Defang | 사용자 클라우드 계정 | MCP(CLI 내장) | Compose 배포, 스택 선택, 비용 추정 | 확인 못함 | 높음(Compose가 입력) |
| Hostinger VPS | 호스팅 VPS | MCP(OAuth/token) | VPS 위 Compose 프로젝트 CRUD | 확인 못함 | 높음(Compose, 일반 VPS) |
| Encore | 사용자 클라우드 | MCP(앱 조회용), CLI | 코드 → 인프라 프로비저닝 | push 기반 [INFERENCE] | 중간(Encore 프레임워크에 코드 종속) |
| Coolify 내장 MCP | Self-hosted (Cloud도 있음) | 원격 MCP, 팀 token | 84 tools, 레시피, 진단 프롬프트 | token 능력 분리, 태그 배포 `confirm=true`, 파괴적 annotation | 높음 [INFERENCE]: Docker/Compose 기반 |
| Dokploy MCP | Self-hosted | MCP 패키지(stdio/HTTP), API key | API 전체 508 tools | API key 권한 수준 | 높음 [INFERENCE] |
| better-caprover-mcp | Self-hosted | 커뮤니티 MCP | CapRover 전체 API | readonly 기본, 삭제 전 확인 | 높음 |
| vibe-deploy / mcp-deploy / The Blob | Self-hosted VPS | MCP 또는 CLI | 컨테이너화, 프록시, TLS | 없음 | 높음 |
| Pulumi / Terraform MCP | 사용자 클라우드(IaC) | 원격·로컬 MCP | 스택·워크스페이스·run | Neo PR, `ENABLE_TF_OPERATIONS` | 높음(IaC 코드가 산출물) |

## Interpretation

### Is the gap real?

00-design.md의 Q3 해석 기준은 "전부 벤더 종속이면 빈자리가 확인된다"이다. 결과는 그렇지 않다.

- **"셀프호스팅 + 에이전트가 배포한다"는 빈자리가 아니다.** Coolify는 코어에 MCP를 넣었고 Dokploy는 공식 MCP를 낸다 [32][34]. 킬 기준 1("셀프호스팅 PaaS가 이미 용도 기반 에이전트 배포를 제공한다")은 **에이전트 배포 부분은 충족, 용도 기반 부분은 미충족**이다. 킬 기준 2("기존 사례가 셀프호스팅 + 에이전트 중심 조합을 이미 충족한다")는 **조합 수준에서 충족**이다. 00-design.md의 규칙대로 아이디어를 수정해야 한다.
- **"에이전트 중심"을 "에이전트가 1차 사용자로 설계됨"으로 좁히면 빈자리는 남는다.** Coolify와 Dokploy의 MCP는 사람용 UI·REST API를 도구로 감싼 것이다. Dokploy는 API를 그대로 생성해 508개 도구가 되고 [34], 커뮤니티가 그 컨텍스트 비용을 줄이려 게이트웨이 도구를 따로 만든다 [41]. Coolify의 배포 큐 우회 버그 [46]는 사람 UI 경로와 에이전트 경로의 불일치를 보여준다. [INFERENCE] "에이전트가 쓰기 좋은 API를 처음부터 설계"하는 자리는 비어 있다.
- **경쟁 밀도:** 호스팅 PaaS 쪽은 포화(주요 8사 전부 공식 MCP). 셀프호스팅 쪽은 거대 PaaS 2개(Coolify, Dokploy)가 이미 들어왔고 소규모 시도가 다수다. 중간 지대(Zeabur, Defang, Hostinger, Encore)가 2026년에 빠르게 늘었다.

### Remaining differentiation angles (kill criterion 2)

| Angle | 현재 누가 하는가 | 비어 있는 정도 |
|---|---|---|
| 목적 → 배포 계획 컴파일 (용도·예산·트래픽 → 서비스 구성, DB, 리소스 크기) | 빌더(호스팅 고정), Defang(모드, 클라우드 계정) | 셀프호스팅에서는 비어 있음 |
| 계획 → 비용 추정 → 사람 승인 → 적용 (plan/apply) | Terraform/Pulumi(IaC), Render Blueprint(early access), Railway staged changes | 셀프호스팅 PaaS에서는 비어 있음. Coolify/Dokploy는 즉시 실행형 |
| 에이전트용 소수 고수준 도구, 의도 단위 도구 | Cloudflare Code Mode, 커뮤니티 게이트웨이 MCP | 셀프호스팅 PaaS 공식 제품에서는 비어 있음 |
| 플랫폼 없이 도는 표준 산출물(Compose + 프록시 설정)과 Exit 보장 | Defang·Hostinger는 Compose 입력, vibe-deploy는 Dockerfile 생성 | 부분적으로 존재. "Exit을 계약으로 보장"하는 제품은 없음 |
| 프로토콜 중립(MCP + A2A/AG-UI 승인 UI) | 모두 MCP만 | 비어 있음. 단 수요 근거는 Q2에서 확인 필요 |

### Three axes

| Axis | 평가 |
|---|---|
| Cost | Stage 0(Coolify 또는 Dokploy 위에 에이전트 계층)은 5주에 현실적이다. 두 엔진 모두 MCP·API가 이미 있어 배포 실행을 직접 만들 필요가 없다 [32][34]. |
| Depth | "목적 → 계획 → 승인 → 적용" 흐름은 도구 설계, 상태 머신(계획·승인·적용·롤백), 비용 모델, 권한 범위를 설명할 거리로 준다. 단순 MCP 래퍼는 깊이가 얕고 이미 수십 개가 있다. |
| Differentiation | "에이전트가 셀프호스팅에 배포한다"만으로는 차별이 없다. 차별은 목적 기반 계획과 승인, 에이전트 전용 API 설계, Exit 보장 산출물의 결합에서만 나온다. |

### Recommendation for the README

아이디어의 핵심 문장을 "에이전트가 셀프호스팅에 배포한다"에서 "**목적을 받아 비용이 보이는 배포 계획을 세우고, 사람의 승인을 받아 사용자 서버에 적용하며, 산출물은 플랫폼 없이도 돈다**"로 바꾸는 것을 권한다. 엔진은 Coolify 또는 Dokploy를 재사용하고, 차별 작업은 계획 컴파일러와 승인 흐름에 집중하는 Stage 0이 세 축에서 가장 균형이 맞다 [INFERENCE].

## Unverified

- **Coolify MCP 첫 출시 버전:** 최근 릴리스 60개 중 MCP 언급이 가장 오래된 것은 v4.1.0 (2026-05-18)이다. 그 이전 릴리스는 조회하지 않았다. 마이그레이션 날짜(2026-04-22)로 보아 2026년 4~5월로 추정한다.
- **Coolify MCP 도구 개수:** `app/Mcp/Tools` 디렉토리 항목이 84개다. 모두 MCP 도구 클래스인지는 파일을 일일이 열어 확인하지 않았다.
- **Zeabur, Defang, Hostinger의 서버 측 승인 단계:** 문서에서 찾지 못했다. 없다고 단정하지 않는다.
- **Vercel·Netlify·Cloudflare의 lock-in 수준:** 공식 문서가 lock-in을 스스로 평가하지 않으므로 표의 등급은 [INFERENCE]다.
- **Zeabur OSS의 MCP:** 코드 검색에서 `.zhtw-mcp.toml`(문서 도구 설정) 외에 MCP 서버를 찾지 못했다. 공개되지 않은 계획은 확인할 수 없다.
- **Kamal + agent:** 공식 저장소와 GitHub 검색에서 MCP를 찾지 못했다. GitHub 코드 검색은 기본 브랜치 색인만 보므로 부재 증명은 아니다.
- **Railway Agent가 비용을 고려해 구성을 고르는지:** 문서에 언급이 없다.
- **Defang `estimate`:** 문서상 "temporarily unavailable"이다 [24]. 실제 정확도는 확인하지 않았다.

## Sources

1. https://vercel.com/docs/agent-resources/vercel-mcp
2. https://vercel.com/docs/agent-resources/vercel-mcp/tools/deployments
3. https://docs.netlify.com/build/build-with-ai/netlify-mcp-server/
4. https://github.com/netlify/netlify-mcp
5. https://render.com/docs/mcp-server
6. https://github.com/render-oss/render-mcp-server
7. https://docs.railway.com/ai/mcp-server
8. https://docs.railway.com/cli/mcp
9. https://docs.railway.com/ai/railway-agent
10. https://docs.fly.io/model-context-protocol/setup-agent.md
11. https://docs.fly.io/model-context-protocol/flyctl-server.md
12. https://mcp.fly.io/guide.md
13. https://github.com/cloudflare/mcp-server-cloudflare
14. https://github.com/cloudflare/mcp
15. https://github.com/heroku/heroku-mcp-server
16. https://github.com/digitalocean-labs/mcp-digitalocean
17. https://github.com/digitalocean/digitalocean-mcp
18. https://github.com/supabase/mcp
19. https://github.com/neondatabase/mcp-server-neon
20. https://github.com/hostinger/api-mcp-server
21. https://zeabur.com/docs/en-US/mcp
22. https://zeabur.com/docs/en-US/server/register
23. https://github.com/zeabur-oss/zeabur
24. https://docs.defang.io/docs/concepts/mcp
25. https://docs.defang.io/docs/concepts/deployment-modes
26. https://github.com/DefangLabs/defang
27. https://github.com/encoredev/encore
28. https://www.pulumi.com/docs/ai/reference/mcp-server-tools/
29. https://www.pulumi.com/docs/ai/concepts/neo/pull-requests/
30. https://github.com/hashicorp/terraform-mcp-server
31. https://github.com/docker/mcp-gateway
32. https://github.com/coollabsio/coolify/tree/main/app/Mcp
33. https://github.com/coollabsio/coolify-docs/tree/main/content/docs/mcp
34. https://github.com/Dokploy/mcp
35. https://github.com/Dokploy/dokploy/issues/5708
36. https://github.com/StuMason/coolify-mcp
37. https://github.com/guilhermebkel/better-caprover-mcp
38. https://github.com/luongs3/vibe-deploy
39. https://github.com/ddalcu/mcp-deploy
40. https://github.com/darvell/blob
41. https://github.com/vcode-sh/dokploy-mcp , https://github.com/sattva2020/dokploy-mcp
42. https://docs.replit.com/help/projects-and-files
43. https://docs.lovable.dev/tips-tricks/deployment-hosting-ownership
44. https://support.bolt.new/integrations/netlify
45. https://v0.app/docs/deployments , https://v0.app/docs/github
46. https://github.com/coollabsio/coolify/issues/12442
47. https://github.com/dokku-MCP/dokku-mcp
48. https://github.com/basecamp/kamal
49. https://github.com/psviderski/uncloud
50. https://supabase.com/docs/guides/self-hosting
