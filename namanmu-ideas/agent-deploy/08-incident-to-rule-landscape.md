---
scope: 나만무 아이디어 조사 Q8 — 사고를 새 강제 규칙으로 바꾸는(ratchet) 제품이 이미 있는지, 각 제품이 얼마나 가까운지
role: AI SRE, 사고 관리 도구, 호스팅·셀프호스팅 PaaS, 정책 엔진, 코딩 에이전트 메모리, 실무 사례를 같은 축으로 비교하고 셀프호스팅 단일 서버 OSS에 남은 빈자리를 판정한다
updated: 2026-12-06
sources_checked: 2026-12-06
---

# Q8: Incident-to-rule landscape

## Summary

- **판정: ratchet 전체 루프를 제품으로 제공하는 사례는 찾지 못했다.** 여기서 ratchet은 (1) 사고에서 (2) 새 규칙을 제안하고 (3) 사람이 승인하면 (4) 누가 배포하든 모든 배포와 런타임에서 서버가 그 규칙을 강제하는 루프다. 조사한 제품은 모두 이 중 일부만 한다. 셀프호스팅 단일 서버 OSS 쪽에는 (1)–(3)을 하는 제품도 없다.
- **가장 가까운 것은 K8s 상용 제품 두 개다.** Komodor의 "Recurring failure → fix propose" workflow는 반복 장애를 보고 새 maintenance agent(trigger, 허용 행동, dry run 포함)를 제안하고, 사람이 승인해야 켜진다 [12]. Nirmata `nctl ai`의 troubleshooting skill은 workload 장애를 진단한 뒤 "재발 방지용 Kyverno policy"를 추천한다. Kyverno policy는 admission 단계에서 강제된다 [37][36]. 둘 다 Kubernetes 전용이고 상용 계정이 필요하다.
- **사고 관리 도구(PagerDuty, incident.io, Rootly, FireHydrant)의 출력은 ticket이다.** AI가 follow-up을 쓰고, 정책은 "ticket을 기한 안에 닫았는가"만 강제한다 [14][16][18][20]. 규칙 자체를 강제하지 않는다. Google은 postmortem action item의 가장 흔한 결함이 "follow-up 부족"이라고 밝힌다 [47]. Wikimedia 10년 데이터에서 사고 후 변경 task는 다른 task보다 중앙값 기준 2.3배 오래 열려 있다 [52].
- **AI SRE는 "배운다"고 말하지만 배운 것은 prose다.** Datadog Bits, Cleric, PagerDuty Paige는 사고마다 memory와 playbook을 쌓아 다음 **조사**를 빠르게 한다 [4][10][15]. 서버 쪽 강제 규칙은 만들지 않는다. Datadog의 Autonomous monitoring(Preview)은 새 monitor를 만들지만 이는 감지이지 차단이 아니다 [1]. guardrail은 사람이 쓰고, 에이전트 자신의 행동만 제한한다 [3].
- **코드 쪽 ratchet은 이미 흔하다.** Cursor Bugbot learned rules는 PR 피드백에서 규칙 후보를 만들고, 신호가 쌓이면 활성화하고, 나쁘면 끈다. 2026-04 기준 110,000개 저장소에서 44,000개 규칙이 생겼다 [42]. Copilot Dreaming, Devin Knowledge suggestions, Claude Code auto memory도 교정을 규칙으로 바꾼다 [43][44][45]. 하지만 모두 prose 계층이고 그 에이전트 자신만 묶는다. Claude Code 문서는 memory가 "enforced configuration이 아니다"라고 쓰고, 차단은 hook으로 하라고 한다 [45].
- **실무의 최선 사례는 Cloudflare 내부 Codex다.** 사고가 RFC를 만들고, RFC가 규칙을 만들고, 규칙이 모든 merge request의 AI code review에서 강제된다. 설정 변경은 Snapstone으로 health-mediated rollout을 기본으로 탄다 [50]. 사람 조직과 수 분기의 공학 투자로 돌리는 내부 체계이고, 제품이 아니다.
- **셀프호스팅 PaaS에는 규칙을 꽂을 자리만 있다.** Dokku plugin trigger(`check-deploy`, `pre-deploy`), CapRover Pre-Deploy Function, Coolify pre-deployment command가 배포를 막을 수 있다 [34][35][31]. 사고와 연결되지 않고, 출처 기록이 없고, audit/enforce 단계도 없다. 또 제안서의 예시 규칙(로그 크기 상한, 디스크 80% 정리, 교체 전 health check)은 Coolify에 이미 기본값으로 있다 [30][32]. 따라서 "첫날의 기본 규칙 세트"는 차별점이 아니고, 차별점은 **사고 → 규칙 → 서버 강제 → 출처 기록** 루프에 있다 `[INFERENCE]`.

## Method

- 각 제품의 공식 문서, 공식 블로그, 소스 코드를 2026-12-06에 직접 읽었다. Coolify, Dokploy, CapRover 문서 저장소는 shallow clone해서 검색했다(커밋은 Sources에 적었다). Coolify 소스는 `gh api`로 읽었다.
- 정책 엔진 저장소 상태(stars, archived, 마지막 push, license)는 `gh api`로 수집했다.
- GitHub에서 "incident to policy", "postmortem guardrail", "incident ratchet" 등 9개 질의로 OSS를 찾았다. 의미 있는 규모의 프로젝트는 없었고, 0-star 데모 두 개만 나왔다 [53].
- 실무 자료는 Google SRE, Atlassian, Cloudflare, Slack의 공식 글과 Wikimedia 데이터를 쓴 논문을 읽었다. Netflix와 Stripe에서는 해당 주제의 1차 자료를 찾지 못했다.
- 영상은 보지 않았다. 필요한 사실은 문서에 있었다.
- "찾지 못했다"는 위 검색 범위에서 찾지 못했다는 뜻이다.

## What counts as a ratchet

평가 기준을 먼저 고정한다. 제안된 ratchet은 네 단계다.

| Step | 내용 | 필요한 것 |
|---|---|---|
| R1 Learn | 사고 하나에서 재발 조건을 뽑는다 | 사고 기록, 진단 |
| R2 Propose | 그 조건을 막는 **새 규칙**을 제안한다 | 규칙 형식(무엇을 표현할 수 있는가) |
| R3 Approve | 사람이 승인한다 | 승인 흐름, 시험 모드 |
| R4 Enforce | 이후 모든 배포와 런타임에서 강제한다. 배포 주체와 경로를 가리지 않는다 | 서버 쪽 강제 지점, 규칙 저장소, 출처 기록 |

출력 형식은 trust pyramid의 층과 겹친다 [07](07-ops-harness-design.md). 아래로 갈수록 강하다.

| Output form | 예 | Pyramid 층 | 다음 사고를 막는가 |
|---|---|---|---|
| Memory / prose | Bits memory, Bugbot learned rule, CLAUDE.md | prose | 에이전트가 읽고 따를 때만 |
| Ticket | Jira follow-up | human review | 누군가 구현할 때만 |
| Doc / playbook | Paige playbook, runbook | prose | 사람이나 에이전트가 따를 때만 |
| Alert / monitor | 새 monitor | verification(감지) | 감지만 한다. 막지 않는다 |
| Automation | Komodor maintenance agent, cron 정리 | verification + 행동 | 런타임에서 줄인다 |
| Enforced policy / gate | Kyverno Enforce, deploy gate | static analysis, codebase | 배포를 거부한다 |

## 1. AI SRE and incident tools

| Product | 사고에서 배우나 | 출력 | 강제되는가 | 근거 |
|---|---|---|---|---|
| Datadog Bits Autonomous Ops (GA 2026-11-30) | 예. 조사마다 root cause와 learnings를 automatic memory로 저장하고, 같은 monitor가 다시 울리면 꺼내 쓴다. 사용자 정정은 feedback memory가 된다 | memory, next steps(incident 선언, K8s 변경, Jira, 코드 수정 PR), `bits.md` | memory는 다음 조사에만 쓰인다. Guardrail(Allow/Ask/Deny)은 admin이 쓰고 **Bits의 행동**만 제한한다. guardrail이 없는 행동은 실행하지 못한다 | [1][2][3][4] |
| Datadog Autonomous monitoring (Preview) | 예. monitoring 빈틈을 찾아 새 monitor를 만든다 | monitor(알림) | 감지만 한다 | [1][5] |
| Datadog Deployment Gates | 아니오. 사고와 연결되는 흐름이 문서에 없다 | monitor rule, Faulty Deployment Detection rule. dry run과 active 모드 | pipeline이 평가를 요청하고 결과에 따라 멈출지 정한다. 강제 주체는 pipeline이다 | [6] |
| Resolve.ai | 예. 반복 alert, incident, ticket을 한 issue로 묶고 재발을 막는 fix PR을 연다. fix 배포를 지켜보고 나빠지면 롤백한다 | PR, fix 이후 workflow(코딩 에이전트 인계, backlog 갱신) | PR이 merge되어야 효과가 있다. 행동 정책(Blocked / Needs approval / Always allow)은 에이전트 밖 코드에서 강제되며, 새 행동은 Needs approval에서 시작해 기록이 쌓이면 Always allow로 옮긴다 | [7][8] |
| Cleric | 예. memory, 환경 추출, Topics(근거 링크가 달린 환경 요약) | memory, 문서 | 조사에만 쓰인다. 기본 read-only | [9][10] |
| Komodor (KAOP) | 예. "Recurring failure → fix propose"가 반복 장애를 보고 개선안을 낸다. 사고가 닫히면 incident에 "Reliability optimization" 제안이 붙는다 | 새 maintenance agent(trigger, 허용 행동, dry run) 또는 config PR | 승인 후 agent가 런타임에서 돈다. 모든 production 변경은 사람 승인을 기다린다. "Nothing here changes production on its own" | [11][12][13] |
| PagerDuty (Post-Incident Reviews, Paige) | 예. AI가 review와 follow-up action을 쓴다. Paige는 사고마다 memory를 쌓고 반복 issue용 playbook을 만든다 | follow-up action → Jira ticket, playbook | ticket 상태만 동기화한다 | [14][15] |
| incident.io | 예. 사고가 끝나면 채널 대화에서 빠진 follow-up을 AI가 제안한다 | follow-up → issue tracker | follow-up policy가 "우선순위별 N일 안에 완료"를 강제한다. 규칙이 아니라 ticket 기한이다 | [16][17][18] |
| Rootly | AI retrospective | action item → Jira, Linear, Asana. SLA policy | ticket 기한. 가이드의 "좋은 action item" 예시는 모두 기계 장치(alert, CI check, 정책)지만 구현은 사람이 한다 | [20] |
| FireHydrant | AI-drafted retrospective | follow-up → Jira 등 | ticket 동기화 | [19] |
| Sentry Seer | 프로덕션 오류 데이터로 PR의 오류를 예측했다 | PR 코멘트, GitHub status check | Code Review는 2026-12-08에 제거된다. status check는 코드 문제로 실패하지 않으며, Sentry는 필수 check로 두지 말라고 권한다 | [21] |

정리:

- **R1(배우기)은 흔하다.** 거의 모든 제품이 사고 기록에서 무언가를 저장한다.
- **R2의 출력이 강제 규칙인 경우는 둘뿐이다.** Komodor(새 automation agent)와 Nirmata(Kyverno policy, 4절)다. Datadog의 새 monitor는 감지 층이다.
- **R4가 "누가 배포하든"인 경우는 없다.** Datadog guardrail과 Resolve policy는 그 회사 에이전트의 행동을 묶는다. 사람이나 다른 에이전트의 배포는 묶지 않는다.

## 2. Hosted PaaS

| Platform | 사고 → 규칙 | 배포 시 강제 수단 | 근거 |
|---|---|---|---|
| Railway | 없음. 실패 배포를 자동 진단하고 코드 문제면 PR을 연다. Automation은 monitor 알림이나 cron으로 cloud agent를 띄운다. 지시문은 사람이 쓴다 | 권한 None / Approve / Full. 삭제 같은 파괴적 변경은 Full에서도 승인 대기 | [22][23] |
| Vercel | 없음. Agent Investigation은 anomaly alert의 원인을 요약한다 | Deployment Checks(lint, typecheck, GitHub check, Marketplace check)가 통과해야 production 도메인으로 승격한다. Force Promote로 우회할 수 있다. Rolling Releases는 단계별 트래픽 전환이고 진행과 중단은 사람이나 API가 한다 | [24][25][26] |
| Render | 없음. 공식 글은 복구 후 "dependency-aware health check를 추가하라"고 **사람에게** 권한다 | health check 실패 시 이전 배포 유지. rollback은 수동 | [27] |
| Heroku | 없음 | release phase 명령이 0이 아닌 값으로 끝나면 새 release를 배포하지 않는다 | [28] |
| Fly.io | 없음 | `release_command`가 Machine 갱신 전에 돈다 | [29] |

호스팅 PaaS는 배포 gate를 갖췄다. gate에 무엇을 넣을지는 사용자가 정한다. 사고에서 gate 항목을 만들어 주는 기능은 찾지 못했다. Render 글처럼 "사고 뒤에 검사를 추가하라"는 조언은 prose로 남는다 [27].

## 3. Self-hosted PaaS

| Platform | 기본 규칙 (첫날부터) | 사용자가 넣을 수 있는 규칙 | 사고 연결 | 근거 |
|---|---|---|---|---|
| Coolify | Docker 설치 시 daemon 설정에 `json-file` `max-size: 10m`, `max-file: 3`을 넣는다. 서버별 Docker cleanup이 기본 매일 자정에 돌고, "Only above disk threshold"를 고르면 사용률 80%(기본값)부터 정리한다. volume과 network 삭제는 기본 꺼짐. rolling update는 health check가 unhealthy면 새 컨테이너를 버린다 | 앱별 pre-deployment command: 현재 컨테이너 안에서 `sh -c`로 돌고, 실패하면 배포가 멈춘다. 첫 배포에는 건너뛴다. post-deployment 실패는 배포 성공을 바꾸지 않는다 | 없음 | [30][31][32], [05](05-ai-sre-landscape.md) |
| Dokploy | Swarm health check와 rollback config(`FailureAction: rollback`)를 앱에서 설정할 수 있다 | production hardening 문서는 `daemon.json` 로그 회전을 **체크리스트 항목**으로 둔다 | 없음 | [33] |
| Dokku | restart policy, 배포 시 checks | plugin trigger. 예: `check-deploy`는 컨테이너가 요청을 받기 전에 검사를 돌리고 실패하면 배포를 막는다. `pre-deploy`, `pre-receive-app` 등도 있다. plugin은 서버 전체에 적용된다 | 없음 | [34] |
| CapRover | 배포 시 health check 설정 | 앱별 Pre-Deploy Function: CapRover 프로세스 안에서 Docker service update 직전에 도는 JavaScript | 없음 | [35] |

관찰:

- **제안서의 예시 규칙 셋 중 둘은 Coolify에 이미 기본값으로 있다.** 로그 크기 상한과 디스크 80% 정리다 [30][32]. 교체 전 health check도 rolling update에 있다 [05](05-ai-sre-landscape.md). 다만 [06](06-incident-taxonomy.md)이 모은 사례에는 이 기본값 밖의 디스크 사고(buildx 상태 볼륨 55GB, containerd snapshot 40GB, MySQL binlog 60개)가 남아 있다. 기본 규칙이 덮지 못한 사고가 ratchet의 재료다 `[INFERENCE]`.
- **강제 지점은 있지만 규칙 저장소가 없다.** Dokku plugin trigger는 배포 경로 전체에 걸리는 유일한 사용자 확장 지점이다 [34]. Coolify와 CapRover의 hook은 앱마다 따로 넣는 스크립트다 [31][35]. 어느 쪽에도 "이 규칙은 어느 사고에서 왔다"는 기록, audit 모드, 규칙 목록 조회 API가 없다.
- **"learned" 규칙은 없다.** 네 제품 모두 규칙은 사람이 문서를 읽고 넣는다.

## 4. Policy and guardrail engines at deploy time

| Engine | 상태 (2026-12-06) | 강제 방식 | 사고 → 정책 흐름 | 근거 |
|---|---|---|---|---|
| OPA | 12.6k stars, 활발 | 범용 정책 엔진(Rego) | 없음 | [41] |
| Gatekeeper | 4.3k stars, 활발 | K8s admission | 없음 | [41] |
| Kyverno | 8.4k stars, 활발 | K8s admission. `failureAction`이 `Audit`(허용 + 보고서)와 `Enforce`(차단)를 고른다 | 엔진 자체에는 없음 | [36][41] |
| Conftest | 3.3k stars, 활발 | 구조화된 설정 파일을 Rego로 검사(CI) | 없음 | [41] |
| Checkov | 9.2k stars, 활발 | IaC 정적 검사, custom policy(YAML, Python) | 없음 | [41] |
| Kubescape | 12.0k stars, 활발 | framework와 control 기반 검사 | 없음 | [41] |
| Polaris | 3.4k stars, 활발 | K8s best practice 검사 | 없음 | [41] |
| Datree | archived. 상용 회사가 2023-07 문을 닫았고 중앙 policy registry가 사라졌다 | — | — | [39] |
| Monokle | 유지보수 중단 공지 | — | — | [40] |
| Nirmata `nctl ai` (Kyverno 상용) | Control Hub 인증 필요 | 자연어로 Kyverno policy와 테스트를 생성한다. `troubleshooting-workloads` skill은 CrashLoopBackOff, OOMKilled 등을 진단하고 "Recommends Kyverno policies to prevent recurrence". 변경 전 사용자 확인을 받는다 | **부분적으로 있다.** 대화형이고 K8s 전용이다 | [37] |
| Nirmata Remediator Agent | 클러스터 안에 설치. 기본은 Nirmata 인증 | Kyverno policy report의 위반을 고치는 PR을 연다. 정책 → 수정 방향이지 사고 → 정책이 아니다 | 없음 | [38] |

관찰:

- **강제 엔진은 성숙했다. 엔진에 들어갈 정책을 사고에서 만드는 흐름만 없다.** Nirmata만 부분적으로 그 흐름을 상품화했다 [37].
- **모두 K8s나 IaC를 대상으로 한다.** Docker Compose 단일 서버용으로는 Conftest로 Compose YAML을 검사하는 방법이 있지만 플랫폼 기능은 아니다 `[INFERENCE]`.
- **Datree의 종료는 공유 규칙 세트의 지속성 위험을 보여 준다.** 회사가 닫히자 중앙 registry가 사라졌다 [39]. 공유 규칙 세트를 OSS 후원 모델의 축으로 삼는다면 registry를 특정 회사 서버에 두지 않는 설계가 필요하다 `[INFERENCE]`.

## 5. Coding-agent memory patterns

| Product | 무엇에서 배우나 | 규칙 형식 | 승격 방식 | 강제 범위 | 근거 |
|---|---|---|---|---|---|
| Cursor Bugbot learned rules (Cursor는 현재 Grok Build로 이름을 바꿨다) | PR 코멘트 반응, 답글, 사람 리뷰어가 짚은 놓친 버그 | 리뷰어용 추가 지시(prose) | 후보 규칙 → 신호가 쌓이면 활성 → 부정 신호가 이어지면 비활성. 사용자가 편집하고 삭제할 수 있다 | PR 리뷰 | [42] |
| GitHub Copilot Memory + Dreaming (preview) | 세션, PR 리뷰 피드백 | memory, 지침 파일, skill, 코드 리뷰 지침 | memory는 승인 없이 자동 갱신. checked-in 지침과 skill은 PR로 제안하고 merge 전까지 바뀌지 않는다 | Copilot 에이전트와 리뷰 | [43] |
| Devin Knowledge (Skills로 이전 중) | 채팅 피드백 | knowledge 항목 → skill | AI가 제안하고 사용자가 편집해 저장 | Devin 세션 | [44] |
| Claude Code auto memory + hooks | 사용자 교정 | memory(prose). 차단은 사람이 쓰는 `PreToolUse` hook | memory는 자동 | 그 클라이언트의 세션. 문서가 "aren't enforced configuration. To block an action regardless of what Claude decides, use a PreToolUse hook"이라고 쓴다 | [45][46] |

관찰:

- **"교정 → 규칙" 루프 자체는 이미 범용 기능이다.** Bugbot의 후보 → 활성 → 비활성 승격은 ratchet의 R2–R3와 같은 모양이다 [42].
- **production이나 runtime 강제로 확장한 사례는 찾지 못했다.** 이 도구들의 규칙은 에이전트 자신의 context나 리뷰에 들어간다. hook은 결정적이지만 그 에이전트 클라이언트 안에서만 돈다 [46]. 사람이 Coolify UI에서 누르는 배포, git push webhook 자동 배포, 다른 에이전트의 MCP 호출은 지나간다 `[INFERENCE]`.

## 6. Practice: postmortem action item → automated guardrail

| Source | 무엇을 말하나 | 근거 |
|---|---|---|
| Google, ;login: 2017 | action item을 Investigate, Mitigate, Repair, Detect, Prevent로 나누고, 사용자에게 보인 사고에는 P0나 P1을 최소 하나 요구한다. "We recommend implementing automated fixes when possible". 좋은 예로 "Add automated presubmit check for schema changes"를 든다. 수천 건 postmortem을 본 결과 "The most common shortcoming is lack of follow-up". 열린 action item의 나이는 우선순위와 크게 상관없다(열린 P1이 열린 P3만큼 오래 열려 있다). 비율 수치는 공개하지 않는다 | [47][48] |
| Atlassian Incident Handbook | 근본 원인 수정은 "Priority Action"으로 표시하고 서비스에 따라 4주나 8주 SLO를 둔다. Jira REST API로 "근본 원인이 아직 안 고쳐진 사고 수"를 보고서로 만든다 | [49] |
| Cloudflare Code Orange (2026-05 완료) | 2025-11-18, 2025-12-05 글로벌 장애 뒤 2분기 넘게 작업했다. 설정 변경은 Snapstone으로 health-mediated rollout과 자동 롤백을 기본으로 탄다. 위험한 설정 패턴이 확인되면 "bring it into Snapstone"으로 끝난다. 내부 Codex는 RFC에서 나온 규칙("Do not use `.unwrap()` outside of tests")을 AI code review로 모든 코드에 강제한다. "Incidents surface gaps that become new RFCs. Every approved RFC generates Codex rules" | [50] |
| Slack Deploy Safety (2025-10) | 고객 영향 사고의 73%가 Slack의 변경, 특히 코드 배포에서 시작됐다. 자동 metric 감시에 한 분기, 알림과 수동 롤백 정렬에 또 한 분기, 그 뒤 자동 배포와 롤백을 만들었다 | [51] |
| Wikimedia 10년 데이터 (Pope & Sillito, arXiv 2026-10) | 사고 후 변경(PIC) task 1,302건과 code review 2,203건을 분석했다. 닫힌 task 중 해결 비율은 PIC 72.6%, 다른 변경 61.6%다(차이는 주로 다른 task의 중복·무효 종료에서 온다). PIC task는 중앙값 기준 2.3배, PIC code review는 10배 오래 열려 있다. PIC commit의 절반 넘게가 서버 설정 저장소(`operations/puppet`)를 고쳤고, 주로 monitoring, alerting, log management, DB 설정이다 | [52] |
| Rootly 가이드 | 약한 action item("Don't let certs expire again")을 강한 것(만료 21일 전 알림, 테스트 인증서로 검증)으로 바꾸라고 한다. 강한 예시는 모두 alert, check, policy 같은 장치다 | [20] |
| `Mhiah/postmortem-guardrail` (0 stars, 2026-09 해커톤) | postmortem을 읽고 회귀 테스트, 수정, CI에서 강제되는 정적 분석 규칙을 만드는 IBM Bob 데모. 코드 수준의 ratchet을 코딩 에이전트로 만든 예 | [53] |

관찰:

- **업계 표준 답은 "사고 → 자동화된 검사"이지만 실행은 사람 조직이 한다.** Google, Atlassian, Rootly는 모두 기계적 장치를 권하고, 실제 구현은 ticket과 SLO와 임원 검토로 밀어붙인다 [47][49][20].
- **사고 후 변경은 느리고 설정에 몰린다.** Wikimedia 자료는 사고 후 변경이 서버 설정에 집중되고 완료가 느리다는 것을 보여 준다 [52]. ratchet의 대상(서버 쪽 설정 규칙)이 바로 그 영역이다 `[INFERENCE]`.
- **완료율 수치는 1차 자료가 드물다.** Google은 비율을 공개하지 않았다 [47]. "action item의 67%가 완료되지 않는다" 같은 수치는 블로그 2차 자료에만 있어 채택하지 않았다(Unverified 참조).
- **큰 조직의 ratchet은 분기 단위 공학 투자다.** Cloudflare와 Slack 모두 장치 하나에 분기 단위 작업을 썼다 [50][51]. 소규모 셀프호스팅 사용자는 이 투자를 할 수 없다. 플랫폼이 이 루프를 제품으로 주는 것이 기회라는 근거가 된다 `[INFERENCE]`.

## 7. Consolidated table

| Product | Learns from incidents? | Output form | Enforcement scope | Human approval | Self-hosted? | Target |
|---|---|---|---|---|---|---|
| Datadog Bits Autonomous Ops | 예 (memory) | memory, next steps, PR | Bits의 행동만 (guardrail) | Allow / Ask / Deny | 아니오 | Enterprise K8s, AWS |
| Datadog Autonomous monitoring | 예 | alert (새 monitor) | 감지만 | 문서상 불명 | 아니오 | Enterprise |
| Datadog Deployment Gates | 아니오 | enforced gate | pipeline이 호출할 때 | 사람이 gate 설정 | 아니오 | CI/CD |
| Resolve.ai | 예 (반복 issue) | PR, workflow | merge 후 코드 | PR 리뷰, 행동 정책 | 아니오 | Enterprise |
| Cleric | 예 (memory, topics) | memory, doc | 조사만 | memory 저장 제안 | 아니오 (single-tenant SaaS) | Enterprise |
| Komodor | 예 (반복 장애) | automation agent, PR | 승인된 agent의 K8s 런타임 | 모든 production 변경 | 아니오 | K8s |
| PagerDuty | 예 (AI review, Paige memory) | ticket, playbook | 없음 | — | 아니오 | Enterprise |
| incident.io | 예 (suggested follow-ups) | ticket | ticket 기한 | 사람이 생성 | 아니오 | Enterprise |
| Rootly | 예 (AI retro) | ticket | ticket 기한 | 사람이 생성 | 아니오 | Enterprise |
| FireHydrant | 예 (AI retro) | ticket | 없음 | 사람이 생성 | 아니오 | Enterprise |
| Sentry Seer Code Review | 프로덕션 오류 데이터 사용 | PR 코멘트 | 없음 (2026-12-08 제거) | — | 아니오 | 코드 |
| Railway | 아니오 | PR, 사람이 쓴 automation | Railway 프로젝트 | None / Approve / Full | 아니오 | Hosted |
| Vercel | 아니오 | 사람이 설정한 check | Vercel 승격 (Force Promote로 우회) | — | 아니오 | Hosted |
| Render, Heroku, Fly.io | 아니오 | 사람이 설정한 gate | 해당 플랫폼 배포 | — | 아니오 | Hosted |
| Coolify | 아니오 | 고정 기본값, 앱별 hook | 해당 서버, 해당 앱 | — | 예 | 단일·소수 서버 |
| Dokploy | 아니오 | Swarm 설정, 체크리스트 | 해당 앱 | — | 예 | 단일·소수 서버 |
| Dokku | 아니오 | plugin trigger | 모든 `dokku deploy` | — | 예 | 단일 서버 |
| CapRover | 아니오 | 앱별 JS 함수 | 해당 앱 | — | 예 | 단일·소수 서버 |
| Kyverno, Gatekeeper, OPA, Conftest, Checkov, Kubescape, Polaris | 아니오 | enforced policy | admission 또는 CI | 사람이 작성 | 예 | K8s, IaC |
| Nirmata `nctl ai` | 부분 (진단 → 재발 방지 정책 추천) | enforced policy (Kyverno) | K8s admission | 대화형 확인 | 아니오 (Control Hub 인증) | K8s |
| Cursor Bugbot learned rules | 예 (PR 피드백, 사고 아님) | prose rule | PR 리뷰 | 자동 승격, 사용자 편집 | 아니오 | 코드 |
| Copilot Memory / Dreaming | 예 (세션, 리뷰) | memory, 지침 PR | 에이전트 context | 지침 파일은 PR merge | 아니오 | 코드 |
| Devin Knowledge | 예 (채팅) | knowledge → skill | 에이전트 context | 사용자 저장 | 아니오 | 코드 |
| Claude Code memory + hooks | 예 (교정) | memory. hook은 사람이 씀 | 그 클라이언트 세션 | — | 로컬 | 코드 |
| Cloudflare Codex + Snapstone (내부) | 예 (사고 → RFC) | rule + AI review, config rollout gate | Cloudflare 전 코드와 설정 | RFC 승인 | 내부 시스템 | 자사 |
| `Mhiah/postmortem-guardrail` | 예 | CI 정적 규칙 | 데모 저장소 | — | — | 데모 |

## 8. Patterns to borrow

조사한 제품들이 "규칙을 언제 강하게 만들지"를 다루는 방식이 비슷하다. ratchet 설계에 그대로 쓸 수 있다.

| Pattern | 사례 | ratchet에서의 뜻 |
|---|---|---|
| 관찰 모드 → 강제 모드 | Kyverno `Audit` → `Enforce` [36], Datadog Deployment Gates dry run → active [6] | 새 규칙은 먼저 audit으로 돌려 "이 규칙이 지난 N번 배포에서 몇 번 걸렸을지"를 보여 준 뒤 승인받아 enforce로 올린다 |
| 후보 → 활성 → 비활성 | Bugbot learned rules [42] | 규칙에도 수명이 있다. 오탐이 쌓이면 끄거나 다시 승인받는다 |
| 행동별 신뢰 승급 | Resolve: Needs approval에서 시작해 기록이 쌓이면 Always allow [7] | 자동 행동 규칙(예: 디스크 정리)도 처음엔 승인형으로 시작한다 |
| 제안에 근거 첨부 | Komodor: 재발 횟수, 비용, 바꿀 내용, dry run [12] | 제안서에 원인 사고, 재발 횟수, 영향받을 앱 목록을 붙인다 |
| 규칙에 출처 링크 | Cloudflare Codex: "If you need X, use Y" + RFC 링크 [50] | 규칙마다 어느 사고에서 왔는지 링크한다. "막은 사고 이력"이 그대로 쌓인다 |
| 자리 하나에 붙이면 상속 | Snapstone: 위험 패턴을 등록하면 안전 배포를 상속 [50] | 규칙은 앱별 스크립트가 아니라 서버 전체 강제 지점에 등록한다 |

## Interpretation

### Is the ratchet already done?

- **엔터프라이즈 K8s에서는 조각이 거의 다 있다.** Komodor는 R1–R3를 하고 출력이 런타임 automation이다 [12]. Nirmata는 R1–R2를 대화형으로 하고 출력이 강제 정책이다 [37]. Kyverno 같은 엔진이 R4를 맡는다 [36]. 하나의 제품으로 R1–R4를 묶고 "배포 경로와 무관하게"를 보장하는 사례는 찾지 못했다.
- **셀프호스팅 단일 서버 OSS에서는 비어 있다.** 강제 지점(Dokku plugin trigger, CapRover와 Coolify hook)은 있지만 R1–R3도, 규칙 저장소도, 출처 기록도 없다 [31][34][35]. 사고 관리 도구도 셀프호스팅 소형 서버를 겨냥하지 않는다.
- **코드 영역의 ratchet은 붐비는 곳이다.** Bugbot, Copilot, Devin, Claude Code가 이미 하고, 해커톤 데모도 같은 개념을 만든다 [42][43][44][45][53]. 이 프로젝트는 코드 규칙이 아니라 서버와 배포 규칙에 집중해야 겹치지 않는다 `[INFERENCE]`.

### Can the user's coding agent (Claude Code) already do this alone?

| Ratchet 부품 | Claude Code 혼자 되나 | 이유 |
|---|---|---|
| 사고 진단, 규칙 문장 제안 (R1–R2) | **된다** | LLM의 기본 능력이다. Nirmata와 해커톤 데모가 같은 일을 한다 [37][53]. 차별점이 아니다 |
| 규칙을 한 번 설치 | 대부분 된다 | SSH로 `daemon.json`을 고치거나, cron을 넣거나, Coolify pre-deployment command를 쓰면 된다 `[INFERENCE]` |
| 모든 배포 경로에 강제 (R4) | **안 된다** | Claude Code의 hook과 memory는 그 클라이언트 안에서만 효력이 있다 [45][46]. Coolify UI 배포, webhook 자동 배포, 다른 에이전트의 MCP 배포는 서버 쪽 강제 지점이 있어야 막힌다 |
| 런타임 규칙의 상시 평가 | 안 된다 | 상시 프로세스가 필요하다. 코딩 에이전트는 실행마다 새 세션이다 [05](05-ai-sre-landscape.md) |
| 규칙 목록, audit/enforce 상태, 출처 기록, 막은 사고 이력 | 안 된다 | 서버에 남는 상태다. 노트북이 꺼지면 사라지는 곳에 둘 수 없다 |
| 규칙이 조용히 사라졌는지 감시 (drift) | 안 된다 | 사람이 `daemon.json`을 덮어써도 알 방법이 없다 `[INFERENCE]` |

결론: **LLM 제안 부분은 차별점이 아니고, 서버 쪽 규칙 저장소 + 강제 지점 + 출처 기록이 차별점이다.** [07](07-ops-harness-design.md)의 "하네스는 강하고 LLM은 약하다"와 같은 결론이다.

### Does an existing product already do this?

| 질문 | 답 |
|---|---|
| 셀프호스팅 PaaS가 이미 하나 | 아니다. 규칙은 사람이 넣는 고정 기본값과 hook뿐이다 [30][31][34][35] |
| 기본 규칙 세트가 이미 있나 | **부분적으로 있다.** Coolify에 로그 상한, 디스크 80% 정리, health check 교체가 있다 [30][32]. "안정된 구조"만으로는 Coolify와 차이가 작다 |
| 사고 → 강제 규칙을 하는 제품이 있나 | K8s 상용에서 부분적으로 있다(Komodor, Nirmata) [12][37]. 셀프호스팅 Docker 단일 서버용은 찾지 못했다 |
| Coolify나 Dokploy가 빨리 따라올 수 있나 | 기본값 하나를 더하는 일은 쉽다. 규칙 저장소, audit/enforce, 출처 기록, 모든 배포 경로의 강제 지점은 구조 변경이라 더 어렵다 `[INFERENCE]`. 다만 Coolify의 확장 속도는 빠르다([01](01-self-hosted-paas.md)) |

### Axes

| Axis | 판정 |
|---|---|
| Cost | [07](07-ops-harness-design.md)의 N1(promotion 제안)은 0.5–1 pw로 잡혀 있고 제안만 다룬다. 강제까지 넣으면 규칙 저장소, 규칙 템플릿 5–8개(로그 상한, 디스크 임계 정리, health check 필수, 인증서 만료 gate, 금지 mount, contract 항목 필수 등), audit/enforce 모드, 승인 흐름, 출처 링크가 더해진다. 대략 2–4 pw로 추정한다 `[INFERENCE]`. 규칙을 임의 코드가 아니라 **매개변수가 있는 고정 템플릿**으로 제한하면 LLM은 템플릿과 값만 고르므로 검증과 테스트가 쉬워진다 `[INFERENCE]` |
| Depth | 정책 엔진의 admission 개념, audit → enforce 단계 설계, 오탐 관리, 규칙 수명(후보 → 활성 → 비활성), 출처 추적, 배포 경로 우회 분석을 설명할 수 있게 된다. "왜 규칙을 LLM이 아니라 서버가 강제하나"는 면접에서 근거를 대고 답할 수 있는 질문이다 `[INFERENCE]` |
| Differentiation | 셀프호스팅 단일 서버 OSS 범위에서는 **높음**이다. 조사 범위 안에 같은 제품이 없다. 다만 차별의 근거는 R4와 출처 기록에 있고, R1–R2(LLM 제안)에는 없다. 데모는 "LLM이 규칙을 제안했다"보다 "어제 사고에서 생긴 규칙이 오늘 다른 에이전트의 배포를 거부했다"를 보여 줘야 한다 `[INFERENCE]` |

## Unverified

- Datadog Autonomous monitoring이 새 monitor를 만들 때 사람 승인을 받는지. Preview 공지에 적혀 있지 않다 [5].
- Komodor "Recurring failure → fix propose"가 제안한 agent의 실제 행동 범위와 가격. 문서만 읽었고 제품은 써 보지 않았다 [12].
- Nirmata `nctl ai`가 재발 방지 정책을 추천한 뒤 바로 Enforce로 적용하는지, Audit으로 두는지. skill 설명 한 줄만 확인했다 [37].
- Coolify의 로그 상한(`max-size: 10m`)이 사용자가 Docker를 직접 설치한 서버에도 적용되는지. 소스상 Coolify의 자동 Docker 설치 경로에서 넣는다 [32]. 기존 `daemon.json`과의 병합 결과와, 설정 전에 만든 컨테이너에 적용되는지는 확인하지 않았다.
- "postmortem action item의 67%가 완료되지 않는다" 같은 완료율 수치. 2차 블로그에서만 봤고 1차 데이터를 찾지 못했다. 이 문서는 채택하지 않았다.
- Netflix와 Stripe의 "사고 → 자동 guardrail" 1차 자료. 찾지 못했다.
- Pope & Sillito의 MO2RE 2024 논문(VOID 데이터의 action item 분류) 본문. 접근이 막혀 이 문서에 쓰지 않았다.
- Sentry self-hosted에서 Seer를 쓸 수 있는지. 확인하지 않았다.
- 2–4 pw 추정. 추정이다.

## Sources

1. Datadog Blog, "Find and fix production issues autonomously with Bits AI" (2026-11-30): https://www.datadoghq.com/blog/bits-ai-autonomous-ops/
2. Datadog Docs, "Bits Remediation": https://docs.datadoghq.com/bits_ai/bits_remediation
3. Datadog Docs, "Bits Guardrails": https://docs.datadoghq.com/bits_ai/bits_remediation/guardrails
4. Datadog Docs, "Knowledge Sources" (automatic and feedback memories): https://docs.datadoghq.com/bits_ai/bits_investigation/knowledge_sources
5. Datadog, "Bits Autonomous Operations Preview Capabilities": https://www.datadoghq.com/product-preview/bits-autonomous-operations-preview-capabilities/
6. Datadog Docs, "Deployment Gates": https://docs.datadoghq.com/deployment_gates
7. Resolve.ai, "Actions": https://resolve.ai/product/actions
8. Resolve.ai, "Issue remediation": https://resolve.ai/product/issues
9. Cleric Docs, "How Cleric Works": https://docs.cleric.ai/meet-cleric/how-cleric-works
10. Cleric Docs, "How Cleric Learns": https://docs.cleric.ai/learning/how-cleric-learns
11. Komodor Help Center, "Remediation & Self-Healing": https://help.komodor.com/hc/en-us/articles/36194621213714-Remediation-Self-Healing
12. Komodor Docs, "Proactive reliability optimization": https://docs.komodor.com/modules-and-workflows/sre/reliability-optimization
13. Komodor Docs, "Incident management & troubleshooting": https://docs.komodor.com/modules-and-workflows/sre/incidents
14. PagerDuty Docs, "Post-Incident Reviews": https://docs.pagerduty.com/incident-management/after-incident/post-incident-reviews
15. PagerDuty Docs, "Paige (SRE Agent)": https://docs.pagerduty.com/ai-automation/advance/sre-agent
16. incident.io Docs, "Follow-ups": https://docs.incident.io/post-incident/follow-ups
17. incident.io Docs, "AI feature: Suggested follow-ups": https://docs.incident.io/ai/follow-ups
18. incident.io Docs, "Enforcing follow-ups are completed based on priority (policies)": https://docs.incident.io/post-incident/follow-up-policies
19. FireHydrant Docs, "Managing Follow-Ups": https://docs.firehydrant.com/docs/managing-follow-ups
20. Rootly, "Post-incident action items: how to make them stick": https://rootly.com/incident-postmortems/action-items
21. Sentry Docs, "Code Review" (deprecated 2026-12-08): https://docs.sentry.io/product/ai-in-sentry/seer/code-review/
22. Railway Docs, "Automations": https://docs.railway.com/ai/automations
23. Railway Docs, "Railway Agent": https://docs.railway.com/ai/railway-agent
24. Vercel Docs, "Deployment Checks": https://vercel.com/docs/deployment-checks
25. Vercel Docs, "Rolling Releases": https://vercel.com/docs/rolling-releases
26. Vercel Docs, "Investigation": https://vercel.com/docs/agent/investigation
27. Render, "How to rollback a broken deployment quickly" (2026-11-20): https://render.com/articles/how-to-rollback-a-broken-deployment-quickly
28. Heroku Dev Center, "Release Phase": https://devcenter.heroku.com/articles/release-phase
29. Fly.io Docs, "App configuration (fly.toml)", `release_command`: https://fly.io/docs/reference/configuration/
30. Coolify Docs, "Automated Docker cleanup" (coolify-docs `eea04c3`, 2026-12-04): https://github.com/coollabsio/coolify-docs/blob/eea04c3ed6e5cc0b3c477bf2c0b83cc385197eac/content/docs/core/infrastructure/servers/automated-docker-cleanup.mdx
31. Coolify Docs, "General configuration" (pre-deployment and post-deployment command): https://github.com/coollabsio/coolify-docs/blob/eea04c3ed6e5cc0b3c477bf2c0b83cc385197eac/content/docs/applications/configuration/general.mdx
32. Coolify source, `app/Actions/Server/InstallDocker.php` (last commit `62383ae`): https://github.com/coollabsio/coolify/blob/62383aebc845894cbc95921b893be27d48063497/app/Actions/Server/InstallDocker.php
33. Dokploy Docs, "Advanced" (Rollback Config) and "Production hardening" (Dokploy/website `e0a59d2`, 2026-12-04): https://github.com/Dokploy/website/blob/e0a59d29aee4ba310e18642c57deb2a4ad9b50e3/apps/docs/content/docs/core/applications/advanced.mdx , https://github.com/Dokploy/website/blob/e0a59d29aee4ba310e18642c57deb2a4ad9b50e3/apps/docs/content/docs/core/guides/production-hardening.mdx
34. Dokku Docs, "Plugin triggers" (`check-deploy`, `pre-deploy`): https://github.com/dokku/dokku/blob/master/docs/development/plugin-triggers.md
35. CapRover Docs, "Advanced" (Pre-Deploy Function) (caprover-website `a2cbf08`, 2026-11-30): https://github.com/caprover/caprover-website/blob/a2cbf08a98acef930c8256b22ed55b19e918bec9/content/en/docs/applications/advanced/index.md
36. Kyverno Docs, "Validate Rules" (`failureAction`: Audit / Enforce): https://kyverno.io/docs/policy-types/cluster-policy/validate/
37. Nirmata Docs, "Nirmata Assistant" (`nctl ai`, skills incl. `troubleshooting-workloads`): https://docs.nirmata.io/docs/ai/nctl-ai/
38. Nirmata Docs, "Service Agents" (Remediator Agent): https://docs.nirmata.io/docs/control-hub/agent-hub/service-agents/
39. `datreeio/datree` README (DEPRECATED): https://github.com/datreeio/datree
40. `kubeshop/monokle` README: https://github.com/kubeshop/monokle
41. GitHub repository metadata via `gh api` (2026-12-06): https://github.com/open-policy-agent/opa , https://github.com/open-policy-agent/gatekeeper , https://github.com/kyverno/kyverno , https://github.com/open-policy-agent/conftest , https://github.com/bridgecrewio/checkov , https://github.com/kubescape/kubescape , https://github.com/FairwindsOps/polaris
42. Cursor Blog, "Bugbot now self-improves with learned rules" (2026-04-08): https://cursor.com/blog/bugbot-learning
43. GitHub Docs, "About GitHub Copilot Dreaming": https://docs.github.com/en/copilot/concepts/prompting-and-context/copilot-dreaming
44. Devin Docs, "Knowledge": https://docs.devin.ai/product-guides/knowledge
45. Claude Code Docs, "Memory" (CLAUDE.md and auto memory): https://code.claude.com/docs/en/memory
46. Claude Code Docs, "Hooks": https://code.claude.com/docs/en/hooks
47. J. Lunney, S. Lueder, B. Beyer, "Postmortem Action Items: Plan the Work and Work the Plan", ;login: Spring 2017: https://www.usenix.org/system/files/login/articles/login_spring17_09_lunney.pdf
48. Google, Site Reliability Engineering, "Postmortem Culture: Learning from Failure": https://sre.google/sre-book/postmortem-culture/
49. Atlassian Incident Management Handbook, "Postmortems": https://www.atlassian.com/incident-management/handbook/postmortems
50. Cloudflare Blog, "Code Orange: Fail Small is complete. The result is a stronger Cloudflare network" (2026-05-01): https://blog.cloudflare.com/code-orange-fail-small-complete
51. Slack Engineering, "Deploy Safety: Reducing customer impact from change" (2025-10-07): https://slack.engineering/deploy-safety/
52. M. Pope, J. Sillito, "Characterizing Post-Incident Software Evolution", arXiv:2610.27380 (2026-10-19): https://arxiv.org/abs/2610.27380
53. `Mhiah/postmortem-guardrail` README (2026-09-27): https://github.com/Mhiah/postmortem-guardrail
