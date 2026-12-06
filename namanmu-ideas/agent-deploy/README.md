---
scope: 나만무 아이디어 조사 — 에이전트 중심 셀프호스팅 배포 플랫폼
role: 결론과 팀 회의용 결정 질문. 근거는 01–15 문서에 있다
updated: 2026-12-06
sources_checked: 2026-12-06
---

# agent-deploy: research summary

조사 설계는 [00-design.md](00-design.md)에 있다. 이 문서는 결론만 모은다. 모든 사실 주장은 01–15 문서의 출처를 따른다. `[INFERENCE]`는 조사자의 추론이다.

조사는 세 차례, 검증은 한 차례 했다.

- 1차(01–04): "에이전트가 배포하는 셀프호스팅 플랫폼"의 빈자리를 확인했다.
- 2차(05–07): 1차 결론의 약점을 보고 방향을 운영 쪽으로 옮겼다.
- 3차(08–10): 2차에서 "있으면 좋은 것"이던 Promotion(사고 → 규칙)을 중심에 두고 다시 확인했다.
- 검증(11–15): 판정 기준을 먼저 커밋한 뒤 공개 자료와 실험으로 가설을 시험했다.
- 포지셔닝(16): 슬로건 프레이밍을 원문 고통 언어와 경쟁 문구로 비교하고, 얇은 시제품으로 전체 흐름을 한 번 돌렸다.

## Positioning and demo

[16-positioning.md](16-positioning.md)의 요약이다.

- **추천 프레이밍: Fix-to-rule.** "Fix it once. The server enforces it on every deploy." 부제는 기억 프레이밍("한 번 고친 것은 서버의 규칙이 된다. 누가, 어느 경로로 배포하든.")이다.
- **근거:** 사람들의 실제 대안은 cron, 스크립트, watchdog이다(우회책 18건). 고통 문장 159개 중 사용자 자신을 탓하는 문장은 19%, 사고 글만 보면 5/112다. 경쟁 9곳 중 "사고 뒤"를 약속하는 곳이 없다. "학습한다"와 "에이전트를 안전하게"는 이미 쓰인다.
- **지는 프레이밍:** "우리 제품은 실수를 반복하지 않는다"는 증명할 수 없다. "반복되는 실수로 힘들었죠"는 사용자를 탓하고 데이터와 어긋난다. "에이전트 배포가 안전하다"는 가장 붐비고, 유명한 에이전트 사고 대부분은 이 제품이 막지 못한다.
- **데모 이야기:** 실수한 사람은 없고, 아무도 안 본 기본값(Coolify 메모리 상한 `'0'`)이 원인이다. 마지막 장면은 다른 경로의 같은 설정이 막히는 장면이다.
- **시제품:** [prototypes/ratchet-demo/](prototypes/ratchet-demo/README.md)에서 사고 → 규칙 제안 → 재생 → 오탐 조정 → 승인 → 다른 경로 차단을 한 번 돌렸다. 강제까지 104 ms(VM 안), `docker run` 거부 68 ms, Coolify 경로는 빌드 뒤 7–9 s에 실패한다. 한계: MCP 호출은 curl이 보냈고, 강제한 규칙은 검증한 규칙의 일부("상한 > 0")다.
- **팀원 이해도 시험지**는 16의 6절에 있다. 시험은 오라버니가 진행한다.

## Validation result

[15-validation-report.md](15-validation-report.md)의 요약이다.

| Hypothesis | 판정 (11 기준) | 핵심 |
|---|---|---|
| H-problem | Hold | 우회책 18건, 관련 도구 7개로 "이미 시간을 쓴다"는 근거는 강하다. 같은 사고의 재발률은 공개 자료로 3.9%(엄격) – 21.1%(넓게)이고, 분모를 볼 수 없다 |
| H-method-enforce | Pass | Docker authorization plugin이 Coolify UI, API, MCP를 포함한 6개 경로를 모두 막았다. 지연은 잡음 안이고 규칙 변경에 재시작이 필요 없다. Coolify helper 예외가 retag로 우회되는 문제가 남았다 |
| H-method-llm | Hold | 형식 통과 100%, 재생 92–100%. 제안 규칙의 오탐률이 14–33%다. 오탐은 오탐 검사 단계에서 모두 드러났다 |
| H-solution | 시험하지 않음 | 실제 사용자가 써야 한다. MVP 평가로 넘긴다 |

11의 종합 규칙에 따르면 MVP 계획으로 넘어간다. 실험으로 정할 수 없는 선택(위협 모델, 대상 사용자, 인터뷰 여부, 시험 사용자)과 MVP 진입 체크리스트는 15에 있다.

## Verdict

**아이디어의 중심은 "사고가 날 때마다 서버가 단단해지는 구조"(ratchet)다.**

- 1차 핵심 문장(비용이 보이는 계획, 표준 파일)은 사용자의 코딩 에이전트나 Coolify가 이미 한다.
- 2차 핵심 문장(항상 켜진 에이전트, 감시와 롤백)도 그것만으로는 약하다. 알림으로 에이전트를 깨우는 기능은 흔하고, 기본 자가 치유는 Coolify에 있다.
- 3차에서 확인한 빈자리: **사고 → 새 규칙 제안 → 사람 승인 → 누가 배포하든 서버가 그 규칙을 강제 → 규칙의 출처 기록**까지 이어지는 루프를 제품으로 제공하는 사례는 찾지 못했다 [08](08-incident-to-rule-landscape.md).

3차 핵심 문장은 아래와 같다 `[INFERENCE]`.

> 사고 하나가 서버 규칙 하나가 된다. 플랫폼은 사고를 수습한 뒤 재발을 막는 규칙을 제안하고, 그 규칙이 이번 사고를 잡았을지 기록으로 검증한다. 사람이 승인하면 어떤 에이전트나 사람이 배포하든 서버가 그 규칙을 강제한다. 규칙은 다른 사용자와 나눌 수 있다.

2차의 운영 하네스(감지, 결정적 롤백, 승인 강제)는 이 루프의 바닥으로 남는다.

## Round 3 findings

### 9. 경쟁 지도: ratchet 루프 전체를 하는 제품은 없다

[08](08-incident-to-rule-landscape.md)의 결론이다.

| Segment | 대표 사례 | 사고에서 나오는 것 | 강제하는가 |
|---|---|---|---|
| 사고 관리 | PagerDuty, incident.io, Rootly, FireHydrant | AI가 쓴 follow-up ticket | 아니다. ticket을 닫았는지만 본다 |
| AI SRE | Datadog Bits, Cleric, PagerDuty | 다음 조사를 위한 memory와 playbook(글) | 아니다. Datadog의 새 monitor는 감지일 뿐 차단이 아니다 |
| K8s 상용 | Komodor, Nirmata `nctl ai` | Komodor: 반복 장애에서 새 automation agent 제안, 승인 후 동작. Nirmata: 재발 방지 Kyverno policy 추천 | **가장 가깝다.** Kubernetes 전용, 상용 계정 필요 |
| 코드 쪽 ratchet | Cursor Bugbot learned rules, Copilot, Devin, Claude Code memory | 교정을 규칙으로 바꾼다 | 글 계층이고 그 에이전트만 묶는다. 서버 강제가 아니다 |
| 사내 체계 | Cloudflare 내부 | 사고 → RFC → 규칙 → 모든 merge request에서 강제 | 강제한다. 제품이 아니라 사람 조직과 수 분기의 투자로 돌린다 |
| 셀프호스팅 PaaS | Dokku, CapRover, Coolify | 배포를 막을 수 있는 hook만 있다 | 사고와 연결되지 않고 출처 기록도 없다 |

사고 후 조치가 잘 이행되지 않는다는 근거도 있다. Google은 postmortem의 가장 흔한 결함을 "follow-up 부족"으로 꼽는다. Wikimedia 10년 데이터에서 사고 후 변경 task는 다른 task보다 중앙값 기준 2.3배 오래 열려 있다 [08](08-incident-to-rule-landscape.md).

주의: "첫날의 기본 규칙 세트"는 차별점이 아니다. 로그 크기 상한, 디스크 정리, 교체 전 health check는 Coolify에 이미 기본값으로 있다.

### 10. 공유 규칙 세트: 검증된 방식이 있지만 5주 핵심은 아니다

[09](09-shared-rule-sets.md)의 결론이다.

- **통하는 방식은 관리자가 검토하는 git 저장소다.** Sigma(약 3,800개), Nuclei(약 14,600개), Semgrep(약 2,000개), Kyverno(211개), Falco(96개), CrowdSec Hub(796개)가 모두 같은 길을 쓴다: PR → CI 테스트 → 관리자 검토 → 버전이 붙은 묶음.
- **CrowdSec식 통계 합의는 작은 규모에서 안 된다.** 30만 개 이상의 설치와 규칙당 50개 이상의 참여를 전제로 하기 때문이다 `[INFERENCE]`.
- **나쁜 규칙을 막는 장치 세 가지가 반복된다.**
  - 성숙도 단계: Falco는 stable 규칙만 기본 포함하고, 새 규칙은 stable로 시작할 수 없다.
  - 실행 모드: Kyverno의 Audit/Warn/Deny처럼 새 규칙은 기록만 하는 모드로 먼저 돈다.
  - 버전 고정.
- **배포 통로는 공급망 공격 경로다.** 2026-03-19 유출된 자격증명으로 `trivy-action` 태그 77개 중 76개가 악성 commit으로 바뀌었다. 서버가 강제하는 규칙을 자동 갱신하려면 서명, digest 고정, audit 모드 시작이 필요하다.
- **AI 시대에는 기여 통로 자체가 공격받는다.** Coolify는 저품질 PR 때문에 외부 template 기여를 무기한 멈췄다. 사고에서 나온 규칙 PR에는 "실패해야 하는 재현 fixture"와 "통과해야 하는 정상 사례"를 요구하는 편이 안전하다 `[INFERENCE]`.
- **규칙 자체로는 돈이 되지 않는다.** 오래가는 생태계는 대부분 회사가 받친다. 후원만으로는 ESLint가 연 약 13.7만 달러, hadolint가 연 약 2,500달러다.
- **작은 규모에서도 통할 네트워크 효과**: 특정 Coolify, Dokploy 버전의 결함을 막는 규칙 묶음이다. 2차(06)에서 사고의 큰 원인이 플랫폼 자체 결함이었기 때문이다 `[INFERENCE]`.
- 5주 안에서는 Nice다. 장기 오픈소스와 후원의 축으로는 유효하다.

### 11. Ratchet 설계

[10](10-ratchet-design.md)의 결론이다. 실행 중인 서버에서 시험하지 않은 설계다.

- **강제 지점은 Docker Engine authorization plugin이다.** Docker daemon은 모든 API 요청마다 plugin에 허락을 묻는다. 그래서 `POST /containers/create`에 건 규칙은 Coolify UI, API, webhook, MCP, 사람이 직접 친 `docker run` 모두에 적용된다 `[INFERENCE]`. OPA가 비슷한 plugin(`opa-docker-authz`)을 이미 관리한다.
  - 위험: plugin이 오류를 내면 daemon이 요청을 거부한다(fail-closed). 그래서 plugin은 create와 update 요청만 평가하고 나머지는 그대로 통과시킨다.
  - 대안: 2주차 점검에서 plugin이 실패하면 Docker events를 보고 규칙을 어긴 컨테이너를 시작 직후 멈춘다.
- **규칙 형식**: 작은 YAML + CEL 표현식 + 정해진 행동 목록. CEL은 부작용이 없어서 남의 규칙 묶음을 들여와도 외부 코드가 실행되지 않는다. Rego는 사람이 읽기 어렵고 LLM 생성 정확도도 낮아서 제외했다.
- **LLM은 한 단계에만 있다.** 규칙 template과 parameter와 근거를 제안한다. 그 뒤는 모두 결정적이다.
  1. 형식, 타입, 허용 행동 검사
  2. **재생**: 이번 사고 기록에 넣었을 때 피해보다 먼저 규칙이 걸려야 한다
  3. **오탐 검사**: 지난 30일의 정상 배포와 현재 정상 버전에 넣어 본다
  4. 충돌 검사 → 기록만 하는 모드 → URL mode 승인 페이지에서 사람 승인 → 강제
- **규칙을 더하거나 풀거나 끄는 일은 모두 사람 승인을 거친다.** 에이전트는 규칙을 제안할 수 있지만 강제하거나 느슨하게 할 수 없다.
- **사용자가 보는 개선**: 막은 배포 수, 같은 유형 사고의 재발 수(목표 0), 사람이 규칙을 무시한 횟수(오탐 신호). "막은 사고 수"는 쓰지 않는다. 막은 배포가 실제로 사고를 냈을지 알 수 없기 때문이다.
- **추천 데모: 메모리 상한이 없는 앱이 옆 앱을 굶긴다.**
  1. Coolify의 앱 메모리 상한 기본값은 `'0'`(무제한)이다. 현재 Coolify 스키마에서 확인했다.
  2. 같은 장애를 두 번 일으킨다. 첫 번째는 옆 앱이 느려지거나 죽는다.
  3. 플랫폼이 "앱 컨테이너는 메모리 상한이 있어야 한다" 규칙을 제안한다. 상한값은 사고 기록의 최대 사용량 × 1.5다.
  4. 승인 후 두 번째는 문제 앱만 자기 상한 안에서 재시작한다. 상한 없는 새 배포는 Claude Code 경로와 Coolify UI 경로 모두에서 1초 안에 거부된다 `[INFERENCE]`.
  - 대안 데모: 가장 흔한 사고인 인증서 문제를 막는 "새 도메인 추가 전 DNS와 80번 포트 검사".
- **5주 범위** `[INFERENCE]`: Ops-on-Coolify에 ratchet을 더하면 약 12.5–18.5 pw로, 중간값이 15 pw를 넘는다. 07의 M2와 M4를 규칙 엔진에 합치고, verification contract(M8)와 GitHub issue 인계를 Nice로 내리고, 자체 Stage 1 엔진(H1-ops)을 포기해야 맞는다. 2주차 말에 손으로 쓴 규칙 하나로 차단이 되는지 먼저 확인하고, 그 뒤에 LLM 작업을 시작한다.

### 3차 조사 사이의 긴장

- 08은 코드 쪽 ratchet(Bugbot learned rules 등)이 이미 흔하다고 했다. 이 아이디어의 차이는 "서버에서, 모든 배포 경로에 강제"라는 점 하나다. 이 차이를 데모에서 보여 주지 못하면 Bugbot의 서버판처럼 보일 위험이 있다 `[INFERENCE]`.
- 10은 로그로 디스크가 차는 데모를 버렸다. 최신 Coolify 설치는 log rotation을 이미 설정해서 재현이 안 될 수 있기 때문이다.

## Round 2 findings

2차 조사 결과다. 사실 자료는 유효하다. 차별점 판단은 위 Verdict가 대체한다.

2차 핵심 문장은 "어떤 에이전트가 배포하든 서버가 지키는 운영 하네스. 서버가 위험한 작업을 거부하고 배포 전 검사를 강제하며, 장애가 나면 규칙이 즉시 되돌린다. 그 위의 작은 진단 에이전트가 사고 보고서를 쓰고, 앱 버그는 재현 정보와 함께 사용자의 코딩 에이전트에게 넘긴다"였다.

### 6. 경쟁 지도: 조각은 모두 있고, 조합은 없다

[05](05-ai-sre-landscape.md)의 결론이다.

| Segment | 대표 사례 | 하는 일 | 이 아이디어와의 거리 |
|---|---|---|---|
| Enterprise AI SRE | Datadog Bits Autonomous Ops (GA 2026-11-30), Resolve.ai | 알림 분류, 가설 검증, 가드레일 안 행동(rollback, reboot), 행동별 Allow/Ask/Deny | 루프 전체를 이미 돌린다. Kubernetes와 클라우드 대상, 월 수백–수천 달러 |
| Hosted PaaS | Railway Automations (Priority Boarding) | 모니터 알림 → 클라우드 에이전트 실행. 권한 None/Approve/Full, 삭제 같은 파괴적 변경은 Full에서도 승인 대기. 실패 배포 자동 진단, 코드 원인이면 PR | **설계가 가장 가깝다.** Railway 안에서만 동작한다 |
| Small VPS | Hostinger Agent (구 Kodee) | VPS 터미널에서 명령 실행. 대화 기반 | Hostinger VPS 전용. 상시 감지는 확인 못 함 |
| Self-hosted PaaS | Coolify, Dokploy | Coolify: 재시작, 재시작 한도와 디스크 알림. 배포 후 crash loop 자동 롤백은 없다. Dokploy: 배포 health check 실패 때만 자동 롤백, AI 로그 분석은 수동 | 규칙 기반 자가 치유만 있고 AI 운영은 없다 |
| Coding agent background | Claude Code scheduled tasks (API trigger), Cursor Automations (Sentry, PagerDuty, webhook), Sentry Seer → 에이전트 PR | 알림으로 깨어나 진단하고 PR을 연다 | **가장 큰 위협.** 앱 버그 인계는 이미 된다 |

오픈소스, 셀프호스팅, VPS 한 대를 대상으로 감지, 진단, 제한된 자율 행동, 사고 보고서, 사용자 에이전트 인계를 결합한 제품은 찾지 못했다. Railway가 같은 설계를 상용으로 내놓은 것은 방향이 맞다는 신호이면서, 차별이 "셀프호스팅"과 "서버 측 강제"에 달려 있다는 뜻이다 `[INFERENCE]`.

코딩 에이전트 background 방식에 남는 빈칸은 네 가지다 [05](05-ai-sre-landscape.md) `[INFERENCE]`.

1. 스스로 감지하지 않는다. 다른 무언가가 알림을 보내야 한다.
2. 서버를 건드리려면 넓은 자격증명이 필요하고, 행동 제한은 프롬프트와 범용 분류기에 있다.
3. 매 실행이 새 세션이라 정상 상태 기준선과 사고 이력이 없다.
4. 승인이 필요한 행동이면 밤새 사람을 기다리며 멈춘다.

### 7. 장애 유형: 설계 문서 부족은 걸림돌이 아니다

[06](06-incident-taxonomy.md)의 결론이다. 표본이 작아서 수치는 대략의 신호로만 읽는다.

- 이미 돌고 있는 앱의 사고 23건을 손으로 분류했다. 에이전트 혼자 해결 8건(A, 35%), 롤백이나 재시작 후 인계 6건(B, 26%), 보고만 가능 9건(C, 39%). **C가 된 이유 중 앱 설계 의도 부족은 0건이다.** C의 원인은 외부 시스템(DNS, 도메인, CDN) 접근 불가, 데이터 파괴 위험, 원인 불명이다.
- 실패 보고 129건 중 배포나 첫 시작 실패가 90건, 돌던 앱의 사고가 28건이다(약 3:1). 배포 실패의 약 56%는 사용자 설정(env, 포트, Dockerfile, 도메인)이 원인이다.
- 돌던 앱에서 흔한 사고는 프록시 502와 라우팅 오류, 인증서(ACME) 실패, 디스크 가득 참이다.
- **플랫폼 자체가 큰 원인이다.** 최근 Coolify와 Dokploy issue 300건 중 돌던 앱에 영향을 준 50건은 거의 모두 플랫폼 결함이다. 예: Traefik 설정의 빈 `routers: {}`가 모든 앱의 라우팅을 멈춘다.
- A 유형 해결은 대부분 LLM이 아니라 단순 규칙으로 된다. LLM이 돋보이는 곳은 B(배포 기록과 commit diff로 롤백 판단, 재현 정보 인계)와 C(원인 범주를 빨리 좁히기)다.
- 자동 행동의 가장 큰 위험은 데이터다. 롤백은 DB schema 변경을 되돌리지 못한다. `docker system prune --volumes`는 볼륨을 지운다.
- "코드베이스나 설계 문서 없이 되나"에 대한 답: 운영 사고에서는 된다. 롤백 대상은 마지막 정상 버전이라 의도가 필요 없다. 의도는 배포 시점에 사용자 에이전트가 제출하는 **verification contract**(실행 가능한 smoke check 목록)로 들어온다 [07](07-ops-harness-design.md).

### 8. 운영 하네스 설계

[07](07-ops-harness-design.md)의 결론이다.

- **Pyramid 순서**: AI Engineer CODE 2026 발표 슬라이드 순서는 codebase → static analysis → verification → prose(rules, skills, `AGENTS.md`) → human review다. verification을 5층에 둔 순서는 이전 livestream의 2차 요약에서 나왔다. 07은 슬라이드 순서를 쓴다. 두 순서 모두 결정적 층을 위에, 글과 사람 리뷰를 아래에 둔다.
- **LLM은 행동 경로 밖에 둔다.** 감지, 롤백, 재시작, 디스크 정리는 고정 규칙이 한다. LLM은 진단, 사고 보고서, 인계 글을 쓰고, 다음에는 어느 층에서 막을지 제안한다. LLM은 정해진 행동 목록에서 제안만 하고 정책 검사가 실행 여부를 정한다. 앱 로그는 신뢰하지 않는 입력이라 LLM에게 shell과 파괴적 도구를 주지 않는다.
- **인계**: GitHub issue + MCP resource가 Must다. 사용자 노트북은 밤에 꺼져 있어서 인계는 어딘가에서 기다려야 한다. GitHub issue는 claude-code-action, Cursor issue 트리거, Copilot 할당에 모두 닿는다. **A2A는 Skip이다.** 사용자 에이전트가 A2A endpoint를 항상 열어 두어야 하기 때문이다.
- **비용**: LLM은 사고 단위로 부른다. 1분 폴링은 Sonnet 5.5 기준 월 약 1,860달러, 사고당 호출은 약 0.60달러다. 감지는 Docker events 스트림(`die`, `oom`, `health_status`)이 한다 `[INFERENCE]`.
- **5주 범위** `[INFERENCE]`:
  - Ops-on-Coolify(Coolify를 엔진으로, 하네스를 sidecar로): 약 9–13.5 pw. 들어간다.
  - H1-ops(1–2주차 Ops-on-Coolify로 데모 완성, 3주차 초 판정, 자체 Stage 1 배포 경로로 이전): 약 14.5–19.5 pw. 단일 컨테이너 앱만 지원하고 Nice를 모두 포기해야 약 13–15 pw로 맞는다.
  - 하네스 핵심(감지, 정책, 진단, 인계)은 Docker daemon 이벤트를 직접 읽고 행동만 엔진 adapter로 보낸다. 그래서 엔진을 바꿔도 그대로다.
- **데모 메시지**: "LLM이 밤에 고쳤다"가 아니라 "규칙이 1분 안에 되돌렸고, LLM은 아침에 읽을 글을 썼고, 고치는 일은 의도를 가진 에이전트에게 실행 가능한 검사와 함께 넘어갔다".

### 2차 조사 사이의 긴장

- **데모 시나리오**: 07은 "배포는 통과했지만 몇 시간 뒤 crash loop" 시나리오를 제안한다. 06의 표본에서 crash loop는 드물고(돌던 앱 사고 23건 중 0건, 배포 실패 90건 중 2건), Coolify는 health check가 있으면 배포 중 crash를 이미 막는다. 06은 더 흔한 대안으로 조용히 실패하는 인증서 갱신의 만료 전 감지와 서서히 차는 디스크를 든다. 지연 crash는 데모로 이해하기 쉽고, 인증서와 디스크는 실제 빈도가 높다.
- **A2A**: 1차와 2차 모두 A2A를 Skip으로 판정했다. 처음 기대한 프로토콜 차별점은 조사로 뒷받침되지 않았다.

## Round 1 findings

아래는 1차 조사 결과다. 사실 자료는 유효하다. 차별점 판단은 위 Verdict가 대체한다.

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

**Ops-on-Coolify + ratchet** [10](10-ratchet-design.md) `[INFERENCE]`. 2차 추천이던 H1-ops는 자체 Stage 1 엔진에 시간을 써서 ratchet과 함께 15 pw에 들어가지 않는다. 엔진은 Coolify에 맡기고, Docker authorization plugin으로 모든 배포 경로에 규칙을 강제한다.

2차 추천은 H1-ops였다 [07](07-ops-harness-design.md). 1차 추천(H1: Engine seam first [04](04-build-scope.md))은 아래에 기록으로 남긴다.

1. 1–2주차: 에이전트 계층(의도 수준 MCP 도구, 계획 생성, 승인 강제, Exit 산출물 export)을 "배포 엔진 interface" 뒤에 둔다. Coolify adapter로 end-to-end 데모를 먼저 완성한다.
2. 3–5주차: 같은 interface로 자체 Stage 1 엔진(Docker Engine API + Traefik + Railpack)을 구현해 교체한다. 실패하면 Coolify adapter로 데모를 지킨다.
3. interface의 중심은 특정 엔진의 내부 모델이 아니라 표준 산출물(Compose 파일 + 도메인 + 비밀값)이다. 그래야 엔진 중립과 Exit 보장이 같은 설계에서 나온다.

이 경로는 Stage 0의 안전성과 Stage 1의 Depth를 함께 얻는다. 팀이 인프라 깊이보다 에이전트 계층 완성도를 원하면 2단계를 건너뛰고 Stage 0에 머문다.

## Decisions for the team meeting

| # | Question | 고를 수 있는 답 | 근거 문서 |
|---|---|---|---|
| D1 | 3차 핵심 문장(ratchet)을 받아들이는가 | 수용 / 2차 운영 하네스로 돌아감 / 다른 방향 탐색 | 이 문서 Verdict |
| D2 | 배포 주체는 누구인가 | BYO agent(사용자의 코딩 에이전트) / Platform agent(자체 배포 에이전트) | [02](02-agent-protocols.md) |
| D3 | 직접 구현 범위는 어디까지인가 | Ops-on-Coolify + ratchet / H1-ops(ratchet은 Nice로). 팀원 인프라 경험과 원하는 Depth로 정한다 | [04](04-build-scope.md), [07](07-ops-harness-design.md), [10](10-ratchet-design.md) |
| D4 | Stage 0 엔진은 무엇인가 | Coolify / Dokploy | [01](01-self-hosted-paas.md) |
| D5 | 데모 시나리오는 무엇인가 | 메모리 상한 규칙 학습 / 도메인 추가 전 DNS 검사 규칙 / 지연 crash loop 자동 롤백 | [06](06-incident-taxonomy.md), [10](10-ratchet-design.md) |
| D6 | 비목표를 어디까지 못 박는가 | multi-tenancy, multi-server, preview deployment, 백업, 알림 | [04](04-build-scope.md) |
| D7 | 승인 강도는 어디까지인가 | 서버 측 강제 + URL mode 승인 페이지 / 클라이언트 확인에 위임 | [02](02-agent-protocols.md) |
| D8 | 데이터에 닿는 행동(DB, 볼륨)의 승인 선은 어디인가 | 항상 승인 / snapshot이 있으면 자동 | [06](06-incident-taxonomy.md), [07](07-ops-harness-design.md) |
| D9 | verification contract를 누가 쓰는가 | 사용자의 코딩 에이전트가 배포 때 제출 / 플랫폼이 기본값 생성 | [07](07-ops-harness-design.md) |
| D10 | 규칙 형식은 무엇인가 | YAML + CEL / Rego / 자체 DSL | [10](10-ratchet-design.md) |
| D11 | 공유 규칙 세트를 5주 안에 어디까지 하는가 | 내보내기만 / 들여오기(audit 모드)까지 / 하지 않음 | [09](09-shared-rule-sets.md) |

## Open risks

- **경쟁 속도**: Coolify와 Dokploy의 에이전트 기능은 2026년 4–5월에 시작해 빠르게 늘고 있다. Komodor와 Nirmata는 Kubernetes에서 ratchet의 앞부분(사고 → 규칙 제안)을 이미 한다. 발표에서는 기능 목록보다 설계 결정(서버 측 강제, 재생 검증, 승인 없이는 규칙이 바뀌지 않는 구조)을 내세우는 편이 안전하다 `[INFERENCE]`.
- **강제 지점의 운영 위험**: Docker authorization plugin이 오류를 내면 그 서버의 Docker 요청이 거부된다. 하네스가 새로운 장애 원인이 되지 않도록 평가 범위를 좁히고 2주차에 먼저 검증한다 [10](10-ratchet-design.md).
- **MCP 스펙 변동**: 2026-07-28 revision이 핸드셰이크와 세션을 없앴다. 클라이언트는 아직 두 세대를 함께 쓴다. Tasks와 MCP Apps는 클라이언트 지원이 고르지 않아서, 모든 클라이언트에서 동작하는 기준선은 `deployment_id` + 상태 조회 도구다.
- **비용 추정의 근거**: "싸게"를 계획에 반영하려면 셀프호스팅 서버의 비용 모델(VPS 요금, 리소스 할당)이 필요하다. 이 부분은 조사하지 않았다.

## Unverified

각 문서의 `## Unverified` 섹션에 세부가 있다. README 결론에 영향을 주는 것만 모은다.

- Coolify MCP의 정확한 첫 출시 버전. v4.1.0 이전 릴리스는 조회하지 않았다 [03](03-agent-deploy-cases.md).
- Coolify MCP가 셀프호스팅에서 기본 비활성인지. middleware 구성으로 보아 명시적 활성화가 필요한 것으로 추정한다 [04](04-build-scope.md).
- Zeabur, Defang, Hostinger의 승인 단계 유무 [03](03-agent-deploy-cases.md).
- Cursor, Codex, Gemini CLI의 elicitation 지원 여부 [02](02-agent-protocols.md).
- Coolify의 모든 배포 경로가 Docker HTTP API를 거쳐 authorization plugin에 걸리는지. plugin 추가에 daemon 재시작이 필요한지 [10](10-ratchet-design.md).
- 모든 effort 수치와 lock-in 등급. 추정이다.

## Documents

| File | Content |
|---|---|
| [00-design.md](00-design.md) | 조사 설계 (승인 당시 기록) |
| [01-self-hosted-paas.md](01-self-hosted-paas.md) | Q1. Dokploy, CapRover, Coolify 등 비교, 엔진 후보 평가 |
| [02-agent-protocols.md](02-agent-protocols.md) | Q2. MCP, A2A, AG-UI 역할 지도, 5주 지원 범위 |
| [03-agent-deploy-cases.md](03-agent-deploy-cases.md) | Q3. 에이전트 배포 기존 사례, 남은 차별 각도 |
| [04-build-scope.md](04-build-scope.md) | Q4. 컴포넌트별 구현 난이도, Stage 결정 매트릭스, hybrid 경로 |
| [05-ai-sre-landscape.md](05-ai-sre-landscape.md) | Q5. AI SRE와 운영 에이전트 경쟁 지도 |
| [06-incident-taxonomy.md](06-incident-taxonomy.md) | Q6. 소규모 셀프호스팅 서버의 장애 유형과 자동 처리 가능 비율 |
| [07-ops-harness-design.md](07-ops-harness-design.md) | Q7. 신뢰 피라미드를 옮긴 운영 하네스 설계, 5주 범위, 데모 루프 |
| [08-incident-to-rule-landscape.md](08-incident-to-rule-landscape.md) | Q8. 사고를 강제 규칙으로 바꾸는 제품이 있는지 경쟁 확인 |
| [09-shared-rule-sets.md](09-shared-rule-sets.md) | Q9. 공유 규칙 세트 선례, 신뢰와 보안, 지속 가능성 |
| [10-ratchet-design.md](10-ratchet-design.md) | Q10. 규칙 형식, 승격 파이프라인, 5주 범위, 데모 루프 |
| [11-validation-criteria.md](11-validation-criteria.md) | 검증 판정 기준. 데이터 수집 전에 커밋 |
| [12-problem-evidence.md](12-problem-evidence.md) | H-problem. 공개 글 81건, 재발, 우회책, 도구, 분류 일치도 |
| [13-enforcement-spike.md](13-enforcement-spike.md) | H-method-enforce. Docker authorization plugin 실험, Coolify 경로 차단 |
| [14-rule-proposal-test.md](14-rule-proposal-test.md) | H-method-llm. LLM 규칙 제안과 결정적 검증, YAML + CEL 대 Rego |
| [15-validation-report.md](15-validation-report.md) | 검증 종합. 문턱 해석, 답하지 못하는 것, MVP 진입 체크리스트 |
| [16-positioning.md](16-positioning.md) | 슬로건 프레이밍 비교, 고객 언어와 경쟁 문구, 데모 결과, 팀원 이해도 시험지 |
| [prototypes/ratchet-demo/README.md](prototypes/ratchet-demo/README.md) | 버릴 코드 시제품. 전체 흐름 한 번 실행, 녹화, 재현 방법 |
