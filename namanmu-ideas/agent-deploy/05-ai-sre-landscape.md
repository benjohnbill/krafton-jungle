---
scope: 나만무 아이디어 조사 Q5 — 상시 운영(AI SRE) 에이전트 지형도와 "셀프호스팅 소형 서버용 상시 운영 에이전트" 빈자리 판정
role: 관측 벤더, AI SRE 스타트업, 호스팅 PaaS, 셀프호스팅 PaaS, 오픈소스, 코딩 에이전트 백그라운드 모드를 같은 축으로 비교한다
updated: 2026-12-06
sources_checked: 2026-12-06
---

# Q5: AI SRE landscape

## Summary

- **판정: 빈자리는 "부분적으로 열려 있다". 다만 열린 곳은 "알림이 오면 에이전트가 돈다"가 아니라 "소형 서버에서 플랫폼이 경계를 강제하는 운영 하네스"다.** 오픈소스이고 셀프호스팅되며 Docker 단일 VPS를 대상으로 하고, 감지 → 진단 → 제한된 자율 조치(롤백, 재시작, 디스크 정리) → 사후 보고 → 코딩 에이전트 인계를 한 제품으로 묶은 사례는 찾지 못했다. 하지만 각 조각은 모두 이미 있다.
- **엔터프라이즈 쪽은 이미 같은 루프를 완성했다.** Datadog Bits Autonomous Ops는 2026-11-30 GA로 알림 분류 → 가설 검증 → guardrail 안의 조치(Kubernetes 롤백, EC2 재부팅) → 해결 확인까지 한다. 조치마다 Allow / Ask / Deny를 정한다 [9][10]. Resolve.ai도 "Blocked / Needs approval / Always allow"를 에이전트 밖 코드에서 강제한다 [22]. 모두 K8s나 클라우드, 큰 조직을 겨냥하고 가격은 월 수백~수천 달러대다 [11][13][25][29].
- **호스팅 PaaS 중 Railway는 후보 아이디어와 같은 구조를 이미 냈다.** Railway Automations는 플랫폼 monitor가 alert 상태가 되면 cloud agent를 띄우고, 권한을 None / Approve / Full로 고르게 하며, 파괴적 변경은 Full에서도 승인을 기다린다 [32]. 실패한 배포는 자동 진단하고 코드 문제면 PR을 연다 [31]. 단 Railway 위에서만 동작하고 Priority Boarding(실험 기능) 상태다.
- **소형 VPS 쪽에서 가장 가까운 것은 Hostinger Agent(구 Kodee)다.** VPS 터미널 안에서 명령을 실행하고, 6개월 914,000건 대화 중 결과가 기록된 건의 91%를 혼자 해결했다고 밝힌다 [37]. 판매 페이지는 "24/7 issue detection", "proactive maintenance"를 내세우지만 [36], 공개 자료에서 확인되는 동작은 사용자가 말을 거는 대화형이다. 상시 감지 메커니즘은 확인하지 못했다. 또 Hostinger VPS에 묶여 있다.
- **셀프호스팅 PaaS는 규칙 기반 자가 복구만 있고 AI 운영은 없다.** Coolify는 크래시 재시작, 재시작 한도, 서버 디스크·도달 불가 알림을 보내지만 배포 후 크래시 루프에 자동 롤백은 하지 않는다 [38][39][40][41]. Dokploy는 Swarm 헬스체크 기반 자동 롤백과 수동 AI 로그 분석이 있다 [45][48]. CapRover와 Dokku는 Docker 재시작 정책과 배포 시 헬스체크 수준이다 [49][50][51].
- **핵심 위협 (f): 사용자는 이미 알림을 클라우드 코딩 에이전트에 연결할 수 있다.** Claude Code 클라우드 scheduled task(구 routines)는 API trigger 문서에 "monitoring tool이 알림 본문을 보내 alert triage"하는 예를 직접 싣는다 [1]. Cursor(현재 문서 명칭 Grok Build) Automations는 Sentry, PagerDuty, webhook trigger를 기본 제공한다 [3]. Sentry Seer는 진단 결과를 Claude나 Cursor cloud agent에 넘겨 PR을 만든다 [14]. 따라서 "앱 버그를 재현 정보와 함께 사용자 코딩 에이전트에 인계"는 차별점이 아니다.
- **(f)가 남기는 틈은 네 가지다** `[INFERENCE]`. (1) 코딩 에이전트는 감지하지 않는다. 누군가 먼저 알림을 보내야 한다. (2) 서버에 손대려면 SSH나 Coolify 토큰 같은 넓은 자격증명을 클라우드 세션에 넘겨야 하고, 경계는 프롬프트와 범용 auto mode 분류기에 맡겨진다 [1][3]. (3) 실행마다 새 세션이라 서버의 정상 기준선과 사고 이력이 없다 [1]. (4) 승인을 요구하면 밤에는 사람이 없으니 결국 멈춘다 [1]. 차별점은 이 넷을 플랫폼 쪽에서 메우는 것, 즉 trust pyramid의 1층(플랫폼이 안전한 조치만 가능하게 만든다)과 5층(런타임 검증)에서 나와야 한다.

## Method

- 각 제품의 공식 문서, 공식 블로그, 가격 페이지를 2026-12-06에 직접 읽었다. 엔터프라이즈 제품 중 일부는 공개 문서가 얇아 제품 페이지를 근거로 썼고, 그런 경우 본문에 밝혔다.
- Coolify와 Dokploy는 문서 저장소(`coollabsio/coolify-docs`, `Dokploy/website`)를 shallow clone해 읽었다. CapRover와 Dokku는 GitHub의 문서 원문을 읽었다.
- 오픈소스는 `gh search repos`로 "ai sre", "sre agent", "self-healing docker", "docker autoheal", "devops agent mcp", "server monitoring ai agent", "coolify agent", "vps agent ai"를 검색했고, stars·마지막 push·license는 `gh api`로 2026-12-06에 수집했다.
- 영상은 보지 않았다. 필요한 사실은 문서에 있었다.
- "찾지 못했다"는 위 검색 범위에서 찾지 못했다는 뜻이다. 비공개 베타나 GitHub 밖 소형 제품은 빠졌을 수 있다.

## Axes used in the tables

| 축 | 의미 |
|---|---|
| Target | Enterprise K8s/cloud, hosted PaaS 고객, small server(VPS 1대, 1인~소규모 팀) |
| Always-on | 사람이 부르지 않아도 알림이나 이벤트에 스스로 반응하는가 |
| Autonomy | Diagnose(진단만) / Suggest(조치 제안, 사람이 실행) / Act-approve(승인 후 실행) / Act-auto(정책 안에서 승인 없이 실행) |
| Approval | 승인을 누가, 어디서 강제하는가 |
| Self-hosted | 사용자가 제품 자체를 자기 인프라에서 돌릴 수 있는가 |

## (a) Observability-vendor agents

| Product | Target | Always-on | Autonomy | Actions | Approval model | Price | Self-hosted |
|---|---|---|---|---|---|---|---|
| Datadog Bits AI (Investigation + Remediation + Autonomous Ops) | Enterprise, K8s·AWS | 예. scope(monitor 또는 Slack 채널)에 들어온 알림을 스스로 분류·조사 [10] | Act-auto 가능 | 코드 수정 PR(Bits Code), Slack·Jira·인시던트 생성, K8s deployment 수정·롤백, EC2 재부팅, Lambda 호출, 해결 확인 [9] | guardrail이 액션과 대상 리소스(태그)마다 Allow / Ask / Deny. guardrail이 없으면 실행 불가. Autonomous remediation과 AWS 액션은 Preview [9][10] | AI Credits, 500 credits당 월 $500부터 [11]. 조사 1건 평균 $2.50 (2026-12 기준, Datadog 발표) [10] | 아니오 |
| PagerDuty Paige (SRE Agent) | Enterprise incident 관리 | 예. escalation policy나 incident workflow에 virtual responder로 넣으면 incident 발생 즉시 조사 [12] | Suggest → Act-approve | 런북·로그·변경 이벤트·코드 검색, 노트 작성, 플레이북 생성. 가격 페이지는 "recommended remediation steps — and execute them, if approved"라고 쓴다 [12][13] | 사람 승인 [13] | PD Reliability Platform Starter $2,800/년부터 포함 [13] | 아니오 |
| Sentry Seer (Autofix + Seer Agent) | 앱 에러 중심, 규모 무관 | 예. 14일 안 10건 이상 이벤트 + fixability 임계값을 넘는 issue에 자동 실행 [14] | Act-approve (코드만) | 근본 원인 분석 → 계획 → draft PR. 또는 Claude·Cursor·Copilot cloud agent에 구조화된 프롬프트로 인계 [14] | PR 리뷰. 어디서 멈출지(원인 / 계획 / PR) 설정 [14] | 2026-12-08까지 active contributor당 월 $40, 이후 사용량 기반 credit [15] | Seer는 SaaS 기능 `[INFERENCE]` |
| Grafana Assistant Investigations | Grafana Cloud 사용자 | 예. Grafana Alerting·IRM alert group·incident webhook으로 자동 조사 [16] | Suggest → Act-approve | 가설·증거·보고서, Managed Sandboxes로 수정 PR 준비, 주기 재확인 automation. 롤백·재시작·삭제 같은 단계는 "Needs approval" 표시 [16] | 위험 단계는 승인 필요 [16] | 토큰 사용량 과금, 플랜별 포함량 [17] | Grafana 자체는 OSS지만 Assistant는 Cloud 기능 `[INFERENCE]` |
| New Relic Autopilot (구 SRE Agent) | Enterprise | 알림 triage 기능 있음 [18] | Suggest | 알림 검증, 변경 영향 분석, 롤백·리소스 조정 제안 | "recommends actions but does not take them" [18] | Pro/Enterprise + Advanced Compute [18] | 아니오 |
| incident.io Investigations | 인시던트 관리 고객 | 예. 조건에 맞는 incident에서 자동 실행 [19] | Suggest + 코드 PR | 증거 수집·가설, 요청 시 PR. 고신뢰 시 자동 draft PR은 opt-in [19] | "never merges or deploys anything" [19] | 비공개 | 아니오 |
| AWS Ops Agent (구 DevOps Agent) | AWS·멀티클라우드 엔터프라이즈 | 예 [20] | Act-approve | 조사, 배포 전 코드 변경 위험 분석, mitigation plan 단계별 실행 [20] | 사용자가 허용할 액션을 정하고 각 액션을 승인 [20] | agent-second당 $0.0083 (시간당 약 $30) [21] | 아니오 |

관측 벤더 에이전트의 공통 구조는 "자기 텔레메트리 위에서 조사 → 근거가 붙은 가설 → 정책으로 등급을 나눈 조치 → 해결 확인"이다. 소형 VPS 사용자가 이 루프를 얻으려면 그 벤더의 관측 제품 전체를 먼저 사야 한다.

## (b) AI SRE startups

| Product | 존재·현황 | Target | Always-on | Autonomy | Actions | Approval | Price | Self-hosted |
|---|---|---|---|---|---|---|---|---|
| Resolve.ai | 활동 중 | Enterprise | 예. on-call 1순위로 페이지를 받는다 | Act-auto 가능 | AWS, GitHub, Temporal, LaunchDarkly, 연결한 MCP 도구 [22] | 팀별로 도구마다 Blocked / Needs approval / Always allow. "Enforced in code, outside the agent". 모르는 MCP 도구는 쓰기로 간주해 승인 대기 [22] | 토큰 과금. 중간값 page 1건 $6.90, incident 1건 $193.64 [23] | 아니오 |
| Cleric | 활동 중 | 관측 스택이 있는 팀 | 예. 알림·Slack에서 시작 | Diagnose + 배포 검증 | 읽기 전용 통합으로 로그·메트릭·상태 조회, 원인과 권장 조치 보고 [24]. 배포마다 기대 동작을 기록하고 배포 후 확인한다고 제품 페이지에 쓴다 [24][25] | 기본 read-only [24] | Team 월 $700(1,400 credits). 변경 검증 $1, 알림 triage $5 [25] | 고객별 single-tenant 인스턴스 [24] |
| Traversal | 활동 중, 2026년 Series B $120M 발표 | 대형 엔터프라이즈 | 예. incident 채널 생성 시 자동 참여 [26] | Diagnose 중심, 제품 메뉴에 Self-healing 항목 있음 | DigitalOcean 사례는 읽기 전용 접근으로 9개 시스템 조사 [26] | — | 비공개 | 예. DigitalOcean은 on-prem 배포 [26] |
| Komodor Klaudia | 활동 중 | Kubernetes | 예 | Act-approve, Act-auto(beta) | one-click remediation(실행 전 명령 미리보기), Git PR 생성(beta), 플레이북 기반 완전 자동 self-healing(beta) [27] | RBAC 범위 안에서만, self-healing policy가 없으면 사람 승인 [27] | 비공개 | 클러스터에 agent 설치(SaaS 컨트롤) `[INFERENCE]` |
| Parity | 존재 확인 (YC S24). 최근 활동은 확인 못 함 | Kubernetes | 예 | Diagnose | 클러스터 안 `remediator` pod, 기본 read-only, egress-only [28] | — | 비공개 | 부분 (in-cluster agent + SaaS) |
| Causely | 활동 중 | 마이크로서비스(500 서비스 단위 과금) | 예 | Diagnose + 일부 자동 조치 | 인과 그래프로 근본 원인 추론, 리소스 경합 자동 조치, MCP·HolmesGPT에 인과 맥락 제공 [29] | — | Professional 월 $2,000(500 services) [29] | hybrid. 원시 데이터는 고객 환경에 남김 [29] |

공통점: 전부 K8s 또는 관측 스택이 이미 있는 조직이 대상이다. "자기 판단의 근거"를 텔레메트리와 변경 이력에서 얻고, 앱 코드는 GitHub 연결로 읽는다. 단일 VPS용 가격대나 설치 경로를 둔 곳은 없다.

## (c) Hosted PaaS: does the platform itself watch and fix?

| Platform | 플랫폼 측 상시 에이전트 | Autonomy | Actions | Approval | Price |
|---|---|---|---|---|---|
| Railway | **있음.** Railway Agent의 자동 배포 진단 [31] + Automations(schedule, monitor alert, PR trigger) [32] | Act-approve 기본, Act-auto 선택 | 서비스·변수·DB·네트워크·리소스 조정, 로그·메트릭 조회, 실패 원인 설명, 수정 PR [31]. 초기 Smart Diagnosis는 원클릭 config patch [33] | Automation의 Railway access: None / Approve(기본) / Full. 삭제 등 파괴적 변경은 Full에서도 승인 대기 [32] | LLM 토큰 원가 과금, alert trigger는 Pro 플랜, trigger당 시간당 1회 [31][32] |
| Vercel | **진단만.** Vercel Agent Investigation이 Medium·High anomaly alert를 자동 조사 [30] | Diagnose | 로그·메트릭 조회, 요약 | — | Observability Plus에 월 10건 포함, 이후 토큰 원가 + 백만 토큰당 $0.25 [30] |
| Render | **없음.** 헬스체크 실패 시 인스턴스 자동 재시작 수준. AI는 사용자의 코딩 에이전트가 MCP·skills·CLI로 운영하는 BYO 모델 [34] | — | (BYO agent) 재배포, 플랜 변경(승인 후), 로그·메트릭 분석 [34] | "granular, scoped access ... policy and guardrails"를 다음 작업으로 예고 [34] | — |
| Fly.io | **찾지 못함.** Machine restart policy(`no`, `always`, `on-failure`)와 헬스체크 [35] | 규칙 기반 | 재시작 | — | — |

Railway가 가장 중요한 선례다. 후보 아이디어의 데모 루프 중 "플랫폼 monitor가 알림 → 플랫폼 에이전트가 조사 → 승인 단계를 둔 조치 → 코드 문제면 PR"은 Railway에서 이미 돈다. 남는 차이는 대상(호스팅 vs 사용자 서버)과 자율 조치의 범위다. Railway 문서에는 "알림 시 자동 롤백"을 기본 플레이북으로 제공한다는 서술이 없다.

## (d) Self-hosted PaaS today

| Product | 감지·알림 | 자동 재시작 | 자동 롤백 | AI 진단 | 근거 |
|---|---|---|---|---|---|
| Coolify | 배포 성공·실패, 리소스 예기치 않은 정지(2분 후 재확인), 재시작 한도 도달, 백업 실패, 디스크 사용량 임계, 서버 도달 불가, OS 패치. 채널: email, Discord, Telegram, Slack, Pushover, webhook [38] | 예. 크래시 시 자동 재시작, `Max Restart Count` 도달 시 정지 + 알림 (기본 0 = 무제한) [39] | **배포 중에만.** rolling update에서 새 컨테이너가 unhealthy면 제거하고 기존 컨테이너 유지 [40]. 배포 후 크래시 루프 시 이전 이미지로 자동 롤백하는 기능은 문서에 없다. 롤백은 수동(UI 또는 API) [41] | 없음. 단 MCP prompt `troubleshoot_application`, `explain_failed_deploy`를 외부 에이전트가 쓸 수 있다 [43] | 공식 문서는 CPU·메모리 임계 알림, 외부 endpoint 체크, 로그 기반 알림을 "외부 시스템 필요"로 분류한다 [42] |
| Dokploy | 배포, 빌드 실패, 백업, Docker cleanup, 재시작, 서버 CPU·메모리 임계 [46]. 고급 모니터링 페이지는 "Cloud Version" 전용으로 표기 [47] | Swarm 기본 동작 `[INFERENCE]` | 예. Swarm 헬스체크 + `FailureAction: rollback`을 사용자가 설정하면 배포 실패 시 자동 롤백. 레지스트리 기반 수동 롤백 [45] | 있음, 수동. 로그 뷰어에서 AI 버튼을 눌러 최근 N줄 분석, 선택적으로 소스 읽기 [48] | — |
| CapRover | NetData 모니터링 + SMTP·Slack·Telegram·Pushbullet 알림 목적지 [49] | Swarm 서비스 재시작 `[INFERENCE]` | 없음 | 없음 | 문서가 "모니터링은 앱 건강을 보장하지 않는다, 별도 알림을 구성하라"고 쓴다 [49] |
| Dokku | 별도 알림 없음 (문서 범위) | 기본 `on-failure:10` 재시작 정책 [51] | 배포 시 checks 실패면 기존 컨테이너가 계속 서비스 [50] | 없음 | — |

정리하면 셀프호스팅 PaaS의 자가 복구는 "배포 순간의 헬스체크 게이트"와 "Docker 재시작"까지다. **배포가 성공한 뒤 밤에 크래시 루프에 빠지는 경우**(예: 새 버전이 특정 요청이나 시간대에만 죽는다)는 재시작 한도 알림을 보내고 끝난다. 이 구간이 후보 아이디어의 데모 루프와 정확히 겹친다.

## (e) Open-source ops agents

Stars와 마지막 push는 2026-12-06 `gh api` 값이다.

| Repo | Stars | Last push | License | Target | Always-on | Autonomy | 비고 |
|---|---|---|---|---|---|---|---|
| `k8sgpt-ai/k8sgpt` | 8,371 | 2026-12-05 | Apache-2.0 | K8s | operator로 상시 분석 | Diagnose | MCP 서버 제공 [52] |
| `k8sgpt-ai/k8sgpt-operator` | 493 | 2026-12-04 | Apache-2.0 | K8s | 예 | Act-auto (alpha) | auto remediation은 "experimental, must not be relied on for production" [53] |
| `HolmesGPT/holmesgpt` | 4,061 | 2026-12-03 | Apache-2.0 | K8s 중심, VM·DB·SaaS도 조회 | Operator mode(배포 시 health check, cron health check) [54][55] | Diagnose 기본, 별도 Remediation MCP로 Act | CNCF Sandbox. Docker toolset은 이미지·로그·이벤트 조회 [54]. operator는 K8s 안에서 돈다 [55]. 쓰기는 별도 "Kubernetes Remediation MCP" [56] |
| `robusta-dev/robusta` | 3,143 | 2026-12-02 | MIT | K8s + Prometheus | 예 | 규칙 기반 Act + AI 진단 | auto-remediation 규칙, HolmesGPT로 AI 조사 [57] |
| `kagent-dev/kagent` | 4,639 | 2026-12-05 | Apache-2.0 | K8s | 프레임워크 | — | K8s 위 에이전트 빌드 프레임워크 [66] |
| `keephq/keep` | 12,583 | 2026-12-05 | NOASSERTION | 알림 관리 | 예 | 알림 집계·AI enrichment | AIOps 알림 플랫폼 [65] |
| `VersusControl/versus-incident` | 977 | 2026-12-01 | MIT | K8s + 로그 | 예. 로그 정상 패턴 학습 후 이상 탐지 | Diagnose (명시적으로 변경하지 않음) | "self-hosted AI SRE agent". 메트릭·트레이스는 Enterprise [60] |
| `fuzzylabs/sre-agent` | 267 | 2026-11-19 | MIT | 로그 | 예 | Diagnose + 제안 | 학습용 공개 프로젝트 성격 [67] |
| `netdata/netdata` | 81,785 | 2026-12-05 | GPL-3.0 | 단일 서버~대규모 | 예. 모든 메트릭 이상 탐지 | Diagnose | AI 조사는 Netdata Cloud 기능. 알림 메일의 "Troubleshoot with AI" 링크로 시작, 월 10회 무료 [62][63]. Community 무료 5 nodes, Homelab $90/년 [64] |
| `willfarrell/docker-autoheal` | 2,037 | 2025-09-09 | MIT | Docker 단일 호스트 | 예 | 규칙 기반 Act | unhealthy 컨테이너 재시작만, AI 없음 [58] |
| `tmknight/docker-autoheal` | 68 | 2026-12-02 | GPL-3.0 | Docker | 예 | 규칙 기반 Act | 재시작 후 webhook·apprise, post-action 스크립트 [59] |
| `phamdaiminhquan/vibe-devops` | 17 | 2026-03-19 | MIT | VPS | 아니오 (터미널 CLI) | Suggest + 확인 후 실행 | `vibe diagnose`, 위험 명령 차단 [61] |

검색 결과의 형태가 뚜렷하다. AI가 붙은 오픈소스 운영 에이전트는 K8s에 몰려 있고, Docker 단일 호스트용은 AI 없는 autoheal이거나 사람이 부르는 CLI다. "Docker VPS + 상시 + AI 진단 + 제한된 자율 조치"를 표방하는 활성 저장소는 검색 범위에서 찾지 못했다.

## (f) Coding-agent background modes

질문: 사용자가 지금 당장 "서버 알림 → 클라우드 코딩 에이전트"를 연결할 수 있는가. **답은 예다.**

| Mode | Trigger | 실행 위치 | 서버에 닿는 방법 | 승인·경계 | 한도·비용 |
|---|---|---|---|---|---|
| Claude Code cloud scheduled tasks (구 routines, research preview) | Schedule, GitHub event, **API `/fire`** (본문 `text`에 알림 내용) [1] | Anthropic 클라우드. Team·Enterprise는 self-hosted environment(public beta)로 자기 인프라에서 실행 가능 [2] | 연결한 MCP connector(예: Coolify `/mcp`)와 환경의 네트워크 허용 목록. 기본 환경은 Limited 네트워크라 사용자 서버 도메인을 직접 추가해야 한다 [1] | 세션은 auto mode로 시작. 분류기가 허용·차단하고 ask rule이나 반복 차단 시에만 사람을 기다린다. 트리거로 들어온 `text`는 신뢰하지 않는 데이터로 감싸진다 [1] | 구독 사용량 차감. API fire 계정당 시간당 100회, task당 30회 [1] |
| Cursor Automations (현재 문서 명칭 Grok Build) | Schedule, GitHub·GitLab·Bitbucket, Slack, Linear, **Sentry**, **PagerDuty**, **webhook**(Bearer 키) [3] | 관리형 cloud VM 또는 Self-Hosted Machines(사용자 머신의 worker가 터미널 명령을 실행). pool worker는 Enterprise [3][4] | MCP 서버 연결 시 그 서버의 모든 도구 사용 가능. 저장소 없이 MCP·webhook만 쓰는 automation도 가능 [3] | 문서상 별도 실행 승인 단계 없음. MCP 연결이 곧 권한이다 [3] | cloud agent 사용량 과금 [3]. Memories로 실행 간 기억 유지 [3] |
| Grok Bot routines (1.4.0, 2026-11-30) | Schedule, Slack, GitHub, Teams, Linear, **Sentry**, **PagerDuty**, webhook, 앱 감시(기본 10분 간격) [5][6] | xAI 클라우드 | 연결한 앱 | — | routine 1개 시간당 200회, 전체 300회 [5] |
| Codex / ChatGPT scheduled tasks | Schedule(데스크톱 앱은 기기가 켜져 있어야 함), 웹은 일부 플랜에서 지원 앱 이벤트, Team Tasks [7] | 로컬 또는 클라우드 | 플러그인, skills | 조직 정책이 허용하면 `approval_policy = "never"` [7] | — |
| GitHub Actions + `anthropics/claude-code-action` (10,209 stars) | 모든 Actions 이벤트. 명시적 prompt를 주는 automation mode [8] | GitHub runner (self-hosted runner 가능 `[INFERENCE]`) | 워크플로 비밀값 | 워크플로 권한 | Actions 분 + API 비용 |
| Sentry Seer → coding agent 인계 | Sentry issue 자동 분석 [14] | 대상 에이전트의 클라우드 | — | PR 리뷰 | Seer 과금 [15] |

### What a user can wire today

예: Coolify 알림(webhook) → 중계 → Claude Code task `/fire` → task가 Coolify MCP로 로그 조회·롤백 → GitHub issue 작성. 걸리는 조각은 하나뿐이다. Coolify webhook은 서명이나 인증 헤더를 붙이지 않고 고정 JSON만 보내므로 [44], Bearer 토큰과 `text` 필드를 요구하는 `/fire` [1]나 Cursor webhook [3] 사이에 작은 중계(서버리스 함수, n8n 등)가 필요하다 `[INFERENCE]`. 숙련된 사용자에게 반나절 작업이다 `[INFERENCE]`. Grok Bot과 Cursor는 Sentry·PagerDuty trigger를 기본 제공하므로 앱 에러 경로는 중계도 필요 없다 [3][5].

### What the DIY wiring does not give

| 빠진 것 | 근거 | 결과 `[INFERENCE]` |
|---|---|---|
| 감지 | 코딩 에이전트는 trigger가 와야 돈다 [1][3]. Coolify 내장 감지는 크래시·재시작 한도·디스크·도달 불가까지이고 외부 endpoint 체크와 임계 알림은 "외부 시스템 필요" [42] | "HTTP 200은 나오는데 결제만 깨짐" 같은 장애는 아무도 깨우지 않는다 |
| 조치 경계 | 경계가 MCP 서버 권한 범위와 범용 auto mode 분류기에 달려 있다 [1]. Cursor는 MCP 연결이 곧 전 도구 권한이다 [3] | "롤백과 재시작은 되고 볼륨 삭제는 안 된다"를 서버가 보장하지 않는다. Coolify 토큰 능력 단위(`deploy`, `write`, `delete`)는 리소스 단위 정책보다 거칠다 |
| 야간 승인 | 승인이 필요한 행동은 사람이 답할 때까지 run이 멈춘다 [1] | 밤에 사람이 없다는 원래 문제가 그대로 남는다. 승인 없이 해도 되는 행동의 목록이 미리 정해져 있어야 한다 |
| 상태와 기억 | 실행마다 새 세션, GitHub 이벤트도 세션을 재사용하지 않는다 [1] | 서버의 정상 기준선, 직전 배포의 정상 지표, 과거 사고 이력이 없다 |
| 비용·속도 한도 | 시간당 호출 한도, 구독 사용량 차감 [1][32] | 크래시 루프가 알림을 쏟아내면 한도에 걸린다. 중복 제거와 묶기가 필요하다 |

## Interpretation

### Is the niche open?

| 조각 | 이미 있는 곳 | 소형 셀프호스팅 서버에서의 상태 |
|---|---|---|
| 상시 감지 | Datadog, PagerDuty, Grafana, Netdata, Versus | Coolify·Dokploy는 컨테이너 상태·디스크·도달성까지. 앱 수준 이상 탐지는 없음 [42][46] |
| AI 진단 | 거의 모든 벤더, HolmesGPT | Dokploy 수동 AI 로그 분석 [48], Netdata Cloud AI(진단만) [63] |
| 정책 안의 자율 조치 | Datadog guardrail [9], Resolve [22], Komodor(beta) [27], Railway Approve/Full [32] | **없음.** 규칙 기반 재시작과 배포 시 헬스체크 게이트만 [39][40][45] |
| 해결 확인 | Datadog verify resolution [9], Cleric 변경 검증 [25] | 없음 |
| 앱 버그 인계(재현 + 로그 → 코딩 에이전트) | Sentry Seer → Claude·Cursor [14], Datadog Bits Code, incident.io | Sentry를 쓰면 이미 가능 |
| 위 전부를 한 제품에서, 오픈소스로, 단일 VPS용 | — | **찾지 못함** |

결론: "AI SRE"라는 범주는 붐비고, "앱 버그 인계"는 상품화가 끝났다. 열린 곳은 **정책 안의 자율 조치 + 해결 확인을 셀프호스팅 배포 플랫폼 내부에서 제공하는 것**이다. 엔터프라이즈 제품이 이 계층을 K8s와 AWS에 대해 만든 방식(조치 카탈로그, 리소스 단위 guardrail, 에이전트 밖 강제, 액션 이력)을 Docker 단일 서버로 옮긴 사례가 없다 `[INFERENCE]`.

위협 두 가지가 이 판정을 약하게 만든다. (1) Coolify나 Dokploy가 기존 알림 이벤트에 "재시작 한도 도달 시 직전 이미지로 롤백" 같은 규칙 하나를 추가하면 데모 루프의 핵심 장면이 LLM 없이 재현된다. Dokploy는 Swarm `FailureAction: rollback`으로 배포 시점 버전은 이미 갖고 있다 [45]. (2) Railway가 셀프호스팅 대상이 아니어도, "플랫폼 에이전트 + Approve/Full + PR"이라는 설계 자체는 발표에서 선례로 지적받는다.

### What item (f) means for differentiation

판정 기준: "사용자의 Claude Code가 혼자서 이미 할 수 있으면 차별점이 아니다."

| 후보 기능 | Claude Code 혼자 가능한가 | 차별점인가 |
|---|---|---|
| 알림이 오면 로그를 읽고 원인을 설명 | 예. `/fire` + MCP [1] | 아니다 |
| 앱 버그를 재현·로그와 함께 GitHub issue나 PR로 인계 | 예. Seer → cloud agent, routine의 draft PR 예시 [1][14] | 아니다 |
| 롤백·재시작 실행 | 예, Coolify MCP 토큰을 주면 [43] | 아니다 (실행 능력 자체는) |
| 장애를 스스로 **감지** | 아니오. trigger가 필요하다 | 예. 단 규칙 기반 감지는 PaaS가 쉽게 따라온다 |
| **승인 없이** 해도 안전한 조치 집합을 서버가 강제 (예: "직전 정상 이미지로 롤백"은 허용, 볼륨·DB 조작은 불가) | 아니오. 경계가 프롬프트와 분류기에 있다 [1] | **예. 가장 강하다.** trust pyramid 1층이다 |
| 배포 전후 기준선 비교로 해결 확인 | 부분. 매 실행이 새 세션이라 기준선이 없다 [1] | 예. 플랫폼이 배포마다 기준선을 기록할 수 있다 (5층) |
| 사고 이력과 서버별 기억 | 부분 (Cursor Memories [3]) | 약함 |

따라서 (f)는 후보 아이디어의 **"에이전트" 부분을 차별점에서 지운다.** 남는 차별점은 LLM이 아니라 하네스다. Lauren Tan의 trust pyramid [68]로 다시 쓰면 아래와 같다 `[INFERENCE]`.

| Layer | 플랫폼이 맡는 것 | 코딩 에이전트 DIY로 대체되는가 |
|---|---|---|
| 1. 구조가 나쁜 행동을 불가능하게 | 조치 카탈로그를 플랫폼 API로 좁힌다: `rollback_to_last_healthy`, `restart`, `prune_images`, `scale_down`. 위험 행동은 API에 없다. 직전 정상 이미지 보존을 배포 불변식으로 둔다 | 아니오 |
| 2. 배포 전 검사 | 헬스체크 없으면 배포 거부, 재시작 정책·리소스 한도 필수 | 부분 (CI에서 가능) |
| 3. Rules / skills | 사용자 코딩 에이전트용 운영 skill, 인계 형식 | 예 |
| 5. 런타임 검증 | 배포마다 기준선 기록 → 조치 후 회복 확인 → 사후 보고 | 부분 |

설계 함의 `[INFERENCE]`:

- LLM은 "조치를 실행하는 주체"가 아니라 "카탈로그 안에서 고르고 설명하는 주체"로 둔다. 야간 자율 조치는 결정적 규칙(재시작 한도 도달 + 최근 배포 있음 → 직전 정상 이미지로 롤백)으로 먼저 실행하고, LLM은 원인 분석과 보고서, 인계 판단을 맡는다. 이렇게 하면 LLM이 틀려도 피해가 카탈로그 안에 갇힌다.
- 사용자의 "코드베이스나 설계 문서 없이 쓸모가 있나" 질문에는 이렇게 답할 수 있다. 인프라 사고(디스크, OOM, 배포 직후 크래시)는 설계 의도 없이도 배포 이력과 컨테이너 상태만으로 판단된다. 앱 버그 판정에는 "어느 커밋 배포 직후부터"라는 상관관계면 충분하고, 그 이상은 인계한다. 플랫폼은 빌드를 위해 git 저장소를 이미 갖고 있으므로 `AGENTS.md`·`CLAUDE.md`도 읽을 수 있다. Sentry Seer와 Railway Agent가 같은 방식으로 저장소 맥락을 쓴다 [14][31].
- A2A 인계는 필요 없다. 인계는 GitHub issue나 Sentry·Cursor·Claude trigger로 이미 상품화되어 있다 [1][3][14]. 인계 포맷(재현 명령, 로그 구간, 배포 diff)만 정하면 된다.

### Axes

| Axis | 평가 `[INFERENCE]` |
|---|---|
| Cost | 감당 가능. Docker Engine 이벤트 스트림 구독, 헬스체크, 재시작 횟수 추적, 직전 정상 이미지 보존, 조치 카탈로그 5개 안팎, LLM 진단 1회 + 보고서 + GitHub issue. 04 문서의 Stage 1 엔진(Docker Engine API + Traefik)과 컴포넌트가 겹친다. 검증 시나리오는 의도적으로 깨지는 앱 하나로 재현할 수 있다. 상시 감지 데몬, 알림 폭주 중복 제거, 정책 엔진이 Stage 1 위에 2–4 person-weeks를 더한다 |
| Depth | 높음. 이벤트 기반 제어 루프, 상태 기계(healthy → degraded → rolled back → verified), 정책을 에이전트 밖에서 강제하는 설계, LLM 도구 안전, 기준선 비교. 면접에서 "왜 LLM에게 롤백 권한을 직접 주지 않았는가"를 설명할 수 있다 |
| Differentiation | 중간. "상시 AI 에이전트"와 "인계"는 차별점이 아니다. "셀프호스팅 소형 서버에서 플랫폼이 강제하는 자율 조치 경계 + 해결 확인"은 현재 빈자리지만, Coolify·Dokploy가 규칙 기반으로 일부를 빠르게 따라올 수 있고 Railway가 설계 선례를 가진다 |

## Unverified

- Hostinger Agent의 "24/7 issue detection", "proactive maintenance"가 실제로 사용자 요청 없이 감지·조치하는 메커니즘인지 [36]. 공개 블로그는 대화형 사용 데이터만 보인다 [37].
- Grok Bot 1.4.0 changelog는 검색 결과 요약만 확인했다 [6]. trigger 목록은 문서 [5]로 확인했다.
- Codex 웹의 "supported app events"가 구체적으로 어떤 이벤트인지 [7].
- Railway Automations가 alert trigger에서 자동 롤백을 실행한 공개 사례. 문서상 Full 권한이면 가능해 보이지만 확인하지 못했다 [32].
- Dokploy 서버 임계 알림이 셀프호스팅 버전에서도 동작하는지. 모니터링 문서 말미에 "Cloud Version 전용" 표기가 있으나 어느 범위를 가리키는지 모호하다 [47].
- CapRover와 Dokploy Application의 Swarm 재시작 동작은 Swarm 기본값에서 추론했다.
- Parity의 2026년 활동 상태, Traversal·Komodor·incident.io의 가격.
- Cleric의 "배포마다 기대 동작을 기록하고 확인한다"는 제품 페이지 요약(검색 결과)과 가격 페이지 문구에 기댄다 [25].
- Sentry Seer가 셀프호스팅 Sentry에서 동작하는지 확인하지 않았다.
- Lauren Tan trust pyramid 요약 [68]은 과제에서 주어진 요약을 그대로 썼고 발표 영상은 보지 않았다.
- 모든 effort와 위협 판단은 추정이다.

## Sources

1. Claude Code Docs, "Automate work with scheduled tasks" (routines): https://code.claude.com/docs/en/routines
2. Claude Code Docs, "Self-hosted environments": https://code.claude.com/docs/en/self-hosted-environments
3. Grok Build (Cursor) Docs, "Automations": https://docs.grok.com/build/agents-window/cloud-agent/automations (구 https://cursor.com/docs/cloud-agent/automations)
4. Grok Build (Cursor) Docs, "Self-hosted machines": https://docs.grok.com/build/agents-window/cloud-agent/self-hosted
5. Grok Bot Docs, "Routine triggers": https://docs.grok.com/grok-bot/routine-triggers
6. Grok Bot changelog (1.4.0, 2026-11-30): https://grok.com/product/bot/changelog
7. ChatGPT Learn / Codex, "Scheduled tasks": https://developers.openai.com/codex/automations (→ https://learn.chatgpt.com/docs/automations)
8. `anthropics/claude-code-action` README: https://github.com/anthropics/claude-code-action
9. Datadog Docs, "Bits Remediation": https://docs.datadoghq.com/bits_ai/bits_remediation
10. Datadog Blog, "Find and fix production issues autonomously with Bits AI" (2026-11-30): https://www.datadoghq.com/blog/bits-ai-autonomous-ops/
11. Datadog Pricing, AI Credits: https://www.datadoghq.com/pricing/?product=bits-ai
12. PagerDuty Docs, "Paige (SRE Agent)": https://docs.pagerduty.com/ai-automation/advance/sre-agent
13. PagerDuty Pricing: https://www.pagerduty.com/pricing/
14. Sentry Blog, "Seer, the Sentry MCP and CLI, or your own coding agent" (2026-10-02): https://blog.sentry.io/seer-mcp-cli-or-coding-agent/
15. Sentry Docs, "Pricing & Billing": https://docs.sentry.io/pricing/
16. Grafana Cloud Docs, "Grafana Investigations": https://grafana.com/docs/grafana-cloud/platform/grafana-assistant/platform/investigation
17. Grafana Cloud Docs, "Manage Grafana Assistant pricing, usage, and limits": https://grafana.com/docs/grafana-cloud/platform/grafana-assistant/pricing
18. New Relic Docs, "New Relic Autopilot overview": https://docs.newrelic.com/docs/agentic-ai/autopilot/overview/
19. incident.io Docs, "Trust and safety": https://docs.incident.io/investigations/trust-and-safety
20. AWS Cloud Operations Blog, "AWS Ops Agent: The Next Evolution of AWS DevOps Agent": https://aws.amazon.com/blogs/mt/aws-ops-agent-evolution-of-aws-devops-agent/
21. AWS Ops Agent Pricing: https://aws.amazon.com/ops-agent/pricing/
22. Resolve.ai, "Actions": https://resolve.ai/product/actions
23. Resolve.ai, "Pricing": https://resolve.ai/pricing
24. Cleric Docs, "How Cleric Works": https://docs.cleric.ai/meet-cleric/how-cleric-works ; 제품 페이지 https://cleric.ai/product
25. Cleric, "Pricing": https://cleric.ai/pricing
26. Traversal, "DigitalOcean customer story": https://www.traversal.com/customer-stories/digitalocean ; 홈페이지 https://www.traversal.com/
27. Komodor Help Center, "Remediation & Self-Healing": https://help.komodor.com/hc/en-us/articles/36194621213714-Remediation-Self-Healing
28. Parity Docs, "Quickstart": https://docs.tryparity.com/
29. Causely, "Pricing": https://www.causely.ai/pricing ; Docs https://docs.causely.ai/
30. Vercel Docs, "Investigation": https://vercel.com/docs/agent/investigation
31. Railway Docs, "Railway Agent": https://docs.railway.com/ai/railway-agent
32. Railway Docs, "Automations": https://docs.railway.com/ai/automations
33. Railway Changelog #0279, "Smart Diagnosis" (2026-02-27): https://railway.com/changelog/2026-02-27-smart-diagnosis
34. Render Blog, "Build, deploy, and operate with coding agents on Render" (2026-08-12): https://render.com/blog/build-deploy-and-operate-with-coding-agents-on-render
35. Fly.io Docs, "Machine restart policy": https://fly.io/docs/machines/guides-examples/machine-restart-policy/
36. Hostinger, "AI-managed VPS hosting": https://www.hostinger.com/ai-managed-vps
37. Hostinger Blog, "The Kodee MCP shift: What 914,000 conversations reveal about AI-managed VPS" (2026-06-25): https://www.hostinger.com/blog/kodee-ai-managed-vps/
38. Coolify Docs, "Notification events": https://github.com/coollabsio/coolify-docs/blob/main/content/docs/core/notifications/events.mdx
39. Coolify Docs, "Advanced" (Max Restart Count): https://github.com/coollabsio/coolify-docs/blob/main/content/docs/applications/configuration/advanced.mdx
40. Coolify Docs, "Rolling updates": https://github.com/coollabsio/coolify-docs/blob/main/content/docs/applications/deployments/rolling-updates.mdx
41. Coolify Docs, "Rollbacks": https://github.com/coollabsio/coolify-docs/blob/main/content/docs/applications/deployments/rollbacks.mdx
42. Coolify Docs, "Monitoring overview": https://github.com/coollabsio/coolify-docs/blob/main/content/docs/core/observability/monitoring/overview.mdx
43. Coolify Docs, "MCP prompts and resources": https://github.com/coollabsio/coolify-docs/blob/main/content/docs/mcp/capabilities/prompts-and-resources.mdx
44. Coolify Docs, "Webhook setup": https://github.com/coollabsio/coolify-docs/blob/main/content/docs/core/notifications/channels/webhook/setup.mdx
45. Dokploy Docs, "Rollbacks": https://github.com/Dokploy/website/blob/main/apps/docs/content/docs/core/applications/rollbacks.mdx
46. Dokploy Docs, "Notifications overview": https://github.com/Dokploy/website/blob/main/apps/docs/content/docs/core/(Notifications)/overview.mdx
47. Dokploy Docs, "Monitoring": https://github.com/Dokploy/website/blob/main/apps/docs/content/docs/core/monitoring.mdx
48. Dokploy Docs, "AI Assistant": https://github.com/Dokploy/website/blob/main/apps/docs/content/docs/core/ai.mdx
49. CapRover Docs, "Monitoring with NetData": https://github.com/caprover/caprover-website/blob/master/content/en/docs/server/netdata.md
50. Dokku Docs, "Zero downtime deploys": https://github.com/dokku/dokku/blob/master/docs/deployment/zero-downtime-deploys.md
51. Dokku Docs, "Process management" (restart policies): https://github.com/dokku/dokku/blob/master/docs/processes/process-management.md
52. `k8sgpt-ai/k8sgpt`: https://github.com/k8sgpt-ai/k8sgpt
53. `k8sgpt-ai/k8sgpt-operator`, AUTO_REMEDIATION.md: https://github.com/k8sgpt-ai/k8sgpt-operator/blob/main/AUTO_REMEDIATION.md
54. `HolmesGPT/holmesgpt` README: https://github.com/HolmesGPT/holmesgpt
55. HolmesGPT Docs, "Operator overview": https://holmesgpt.dev/latest/operator/
56. HolmesGPT Docs, "Kubernetes Remediation (MCP)": https://holmesgpt.dev/latest/data-sources/builtin-toolsets/kubernetes-remediation-mcp/
57. `robusta-dev/robusta`: https://github.com/robusta-dev/robusta
58. `willfarrell/docker-autoheal`: https://github.com/willfarrell/docker-autoheal
59. `tmknight/docker-autoheal`: https://github.com/tmknight/docker-autoheal
60. `VersusControl/versus-incident`: https://github.com/VersusControl/versus-incident
61. `phamdaiminhquan/vibe-devops`: https://github.com/phamdaiminhquan/vibe-devops
62. `netdata/netdata`: https://github.com/netdata/netdata
63. Netdata Learn, "AI-Powered Alert Troubleshooting": https://learn.netdata.cloud/docs/netdata-ai/troubleshooting/alert-troubleshooting
64. Netdata Pricing: https://www.netdata.cloud/pricing/
65. `keephq/keep`: https://github.com/keephq/keep
66. `kagent-dev/kagent`: https://github.com/kagent-dev/kagent
67. `fuzzylabs/sre-agent`: https://github.com/fuzzylabs/sre-agent
68. Lauren Tan, "All Code Is Slop (Except Mine)", AI Engineer CODE 2026, 요약: https://redreamality.com/blog/lauren-tan-poteto-trust-before-parallel
