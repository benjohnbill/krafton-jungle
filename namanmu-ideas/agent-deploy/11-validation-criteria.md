---
scope: 나만무 아이디어 검증 — ratchet(사고 → 서버 강제 규칙) 아이디어
role: 사전 등록한 판정 기준. 데이터를 보기 전에 커밋한다. 검증 중에 고치지 않는다
updated: 2026-12-06
status: 사전 등록 (2026-12-06)
---

# Validation criteria (pre-registered)

이 문서는 검증 데이터를 보기 전에 썼다. 기준 수치는 근거가 있는 측정값이 아니라 판단으로 정한 문턱이다. 결과가 나온 뒤 문턱을 바꾸지 않는다. 문턱이 부적절했다고 판단되면 결과 보고서(15)에 그 판단을 따로 적고, 원래 문턱에 따른 판정도 함께 남긴다.

## Hypotheses

| ID | Hypothesis | 이번 검증에서 시험하는가 |
|---|---|---|
| H-problem | 셀프호스팅 서버를 직접 운영하는 사람에게 같은 유형의 사고가 반복되고, 그 사람들은 재발을 막으려고 이미 시간을 쓴다 | 예. 공개 자료의 과거 행동 흔적으로만 |
| H-solution | 사고에서 나온 규칙을 서버가 강제하면 사람들이 받아들이고 재발이 줄어든다 | **아니다.** 실제 사용자가 일정 기간 써야 시험할 수 있다. MVP 단계로 넘긴다 |
| H-method-enforce | Docker authorization plugin으로 모든 배포 경로에 규칙을 강제할 수 있고, 운영 위험을 감당할 수 있다 | 예. 격리 환경 실험 |
| H-method-llm | LLM이 사고 기록에서 쓸 만한 규칙을 제안하고, 결정적 검증(재생, 오탐 검사)이 나쁜 제안을 걸러 낸다 | 예. 재구성한 사고 기록으로 |

## H-problem

측정 단위는 공개 글(GitHub issue, Discussions, Reddit, Hacker News, 블로그)이다.

| Metric | 정의 |
|---|---|
| R (recurrence share) | 작성자 이력을 확인할 수 있는 사고 글 작성자 중, 같은 유형의 사고를 2회 이상 보고한 작성자 비율 |
| W (workaround count) | ratchet이 겨냥하는 사고 유형(자원 고갈, 인증서, 프록시 설정, 배포 후 장애 등)을 막으려고 사람들이 직접 만든 우회책의 독립 사례 수. 스크립트, cron, 모니터링 설정, 체크리스트, 블로그 글 |
| T (tool adoption) | 같은 문제를 일부라도 푸는 기존 도구 중 GitHub stars 1,000 이상이면서 최근 12개월 안에 release나 commit이 있는 도구 수 |
| κ | 두 분류자가 서로 모르게 같은 표본을 분류했을 때 "재발 여부"와 "사고 유형"의 Cohen's kappa |

| Verdict | 조건 |
|---|---|
| Pass | R ≥ 15% **그리고** W ≥ 10 **그리고** T ≥ 2 |
| Kill | R < 5% **그리고** W < 3 |
| Hold | 그 밖의 경우 |

- κ < 0.6이면 R과 사고 유형 분포는 "신뢰 낮음"으로 표시하고, 판정을 한 단계 낮춘다(Pass → Hold, Hold → Hold).
- 작성자 이력을 확인할 수 있는 사고 글이 30개 미만이면 R은 판정에 쓰지 않고 W와 T만으로 Hold 또는 Kill을 판정한다.
- "이 기능을 원한다"는 의견(기능 요청, 👍 수)은 판정 지표가 아니다. 참고 자료로만 보고한다.

## H-method-enforce

실험은 DinD 컨테이너나 VM 안에서만 한다. 호스트 Docker daemon 설정은 바꾸지 않는다.

| Metric | 정의 |
|---|---|
| P (path coverage) | 메모리 상한이 없는 컨테이너 생성이 막힌 배포 경로 수 / 시험한 경로 수. 목표 경로: Coolify UI, Coolify API, Coolify MCP, `docker run`, Docker Engine HTTP API 직접 호출, `docker compose up` |
| L (latency) | plugin이 있을 때와 없을 때 `POST /containers/create` 지연 차이의 p95 |
| F (failure mode) | plugin 프로세스가 죽거나 응답하지 않을 때 daemon의 동작, 그리고 완화책 적용 후의 동작 |
| U (rule update) | 규칙을 바꿀 때 daemon 재시작이 필요한가 |

| Verdict | 조건 |
|---|---|
| Pass | Coolify를 포함해 시험한 모든 경로에서 P = 100% **그리고** L p95 ≤ 50 ms **그리고** plugin 장애 때 container create 외의 요청(조회, 로그, 정지)은 계속 동작하게 하는 완화책이 실험으로 확인됨 **그리고** 규칙 변경에 daemon 재시작이 필요 없음 |
| Kill | 우회 경로가 있고 사후 차단(Docker events를 보고 시작 직후 멈추기)으로도 막지 못함, **또는** plugin 장애가 모든 Docker 요청을 막고 완화책이 없음 |
| Hold | 그 밖의 경우. Coolify 경로를 시험하지 못한 경우도 Hold다 |

## H-method-llm

사고 기록은 06의 실제 사고 글을 바탕으로 재구성한 구조화 기록이다. 재구성이라는 한계를 결과에 밝힌다.

| Metric | 정의 |
|---|---|
| V (valid) | 제안된 규칙 중 형식과 타입 검사, 허용 행동 검사를 통과한 비율 |
| C (catch) | 규칙으로 막을 수 있는 유형의 사고 중, 제안된 규칙이 재생에서 피해보다 먼저 걸린 비율 |
| FP (false positive) | 제안된 규칙 중 정상 배포 기록에 한 번이라도 걸린 규칙의 비율 |

| Verdict | 조건 |
|---|---|
| Pass | V ≥ 90% **그리고** C ≥ 70% **그리고** FP ≤ 10% |
| Kill | C < 40% |
| Hold | 그 밖의 경우 |

- 규칙을 제안하는 LLM 호출과 채점은 분리한다. 제안하는 쪽은 재생 데이터와 채점 기준을 보지 않는다.
- 규칙 형식 후보(YAML + CEL, Rego)를 같은 사고 기록으로 비교하면, 형식별로 V, C, FP를 따로 보고한다.

## Overall reading

| 결과 조합 | 해석 |
|---|---|
| H-problem Kill | 아이디어를 접거나 대상 사용자층을 다시 정한다. 기술이 되더라도 만들 이유가 약하다 |
| H-method-enforce Kill | 핵심 차별점(누가 배포하든 서버가 강제)이 무너진다. 설계를 다시 한다 |
| 둘 다 Pass 또는 Hold | MVP 계획으로 넘어간다. H-solution은 MVP의 평가 설계로 시험한다 |
| H-method-llm Kill | 아이디어는 유지하고 LLM 부분을 줄인다. 사람이 template에서 규칙을 고르는 방식으로 후퇴한다 |
