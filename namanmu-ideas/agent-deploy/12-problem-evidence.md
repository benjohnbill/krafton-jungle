---
scope: 나만무 아이디어 검증 — ratchet(사고 → 서버 강제 규칙) 아이디어의 H-problem
role: 11-validation-criteria.md가 정한 지표 R, W, T를 공개 자료의 과거 행동 흔적으로 측정한 결과
updated: 2026-12-06
data: validation-data/codebook.md, problem-sample.jsonl, problem-labels-coder1.jsonl, workarounds.jsonl, tools.jsonl
---

# H-problem evidence: recurrence, workarounds, tools

## Summary

- **판정(11의 규칙): Hold.** R = 3.9%(3/76), W = 18, T = 7이다. R이 15% 미만이라 Pass가 아니고, W가 3 이상이라 Kill도 아니다. 작성자 이력을 확인한 표본이 30개 이상(80개 글, 76명)이므로 R은 판정에 쓴다.
- **κ는 모든 필드에서 0.6 이상이다.** 두 번째 분류자가 codebook과 표본만 보고 독립적으로 분류했다. `incident_type` κ = 0.86, `recurrence` κ = 1.00(두 분류자 모두 같은 3건을 yes로 표시), `workaround` κ = 0.71, `repeat_in_post` κ = 0.87이다. 11의 강등 규칙은 적용되지 않는다. `recurrence`는 yes가 3건뿐이라 기대 일치도가 0.905로 높아서, κ = 1.00이 분류 기준의 견고함을 강하게 보여 주지는 않는다.
- **R은 "보고"를 어떻게 세느냐에 크게 흔들린다.** 11은 "같은 유형의 사고를 2회 이상 보고한 작성자 비율"이라고 정의한다. 이 문서는 codebook에서 데이터를 보기 전에 보고 = 별도의 글로 정했고, 그 값이 3.9%다. 한 글 안에서 "또 났다", "재부팅할 때마다"처럼 이전 발생을 밝힌 작성자는 13명(17.1%)이다. 둘을 합치면 21.1%(16/76)이고, 이 정의라면 Pass 조건(R ≥ 15%, W ≥ 10, T ≥ 2)을 모두 넘는다. 판정은 사전에 정한 엄격한 정의를 따른다.
- **사람들이 재발을 막으려고 직접 시간을 쓴다는 근거는 강하다.** 서로 다른 작성자 18명의 우회책을 찾았다. 그중 10건이 디스크(prune cron, 로그 회전 daemon.json)이고 4건이 인증서 만료 검사 스크립트다. 13건은 작성자가 자기 사고를 계기로 들었다.
- **기존 도구는 많지만 모두 "알리기"에서 멈춘다.** T에 든 7개(Uptime Kuma, Netdata, Beszel, Dozzle, Gatus, Glances, earlyoom)는 earlyoom을 빼면 탐지와 알림만 한다. 배포 시점에 규칙을 강제하는 Docker authz plugin(opa-docker-authz 109 stars, casbin 221, twistlock/authz 245)은 모두 stars 1,000 미만이다. 이 빈자리가 ratchet의 자리라는 해석은 `[INFERENCE]`다.
- **가장 큰 한계는 공개 글이 재발을 잘 드러내지 않는다는 점이다.** 별도 글로 재발을 남기는 사람은 적고, 조용히 고친 사람은 보이지 않는다. R = 3.9%는 "재발이 드물다"의 증거라기보다 "공개 이력으로는 재발이 잘 안 보인다"의 증거에 가깝다 `[INFERENCE]`.

| Metric | 11의 정의 | 값 | 문턱 | 비고 |
|---|---|---|---|---|
| R | 이력 확인 작성자 중 같은 유형 사고를 2회 이상 보고한 비율 | **3.9%** (3/76) | Pass ≥ 15%, Kill < 5% | 별도 글 기준. 민감도: 글 안 반복 포함 21.1% |
| W | 대상 유형 우회책의 독립 사례 수 | **18** | Pass ≥ 10, Kill < 3 | 작성자 기준 중복 제거 |
| T | stars ≥ 1,000이고 12개월 안 release·commit이 있는, 문제를 일부 푸는 도구 수 | **7** | Pass ≥ 2 | stars와 활동만 보면 14개. 대상 유형을 직접 다루는 것만 셌다 |
| κ | 두 분류자의 Cohen's kappa | `incident_type` 0.86, `recurrence` 1.00, `workaround` 0.71, `repeat_in_post` 0.87 | < 0.6이면 한 단계 낮춤 | 강등 없음. 오케스트레이터가 `problem-labels-coder2.jsonl`로 계산 |

| Verdict rule (11) | 결과 |
|---|---|
| Pass: R ≥ 15% 그리고 W ≥ 10 그리고 T ≥ 2 | 아니다(R 미달) |
| Kill: R < 5% 그리고 W < 3 | 아니다(W 충족) |
| Hold: 그 밖 | **해당** |

## Method

### Codebook first

분류 규칙은 `validation-data/codebook.md`에 먼저 썼다. 사고 유형은 06의 Taxonomy 행을 코드 16개로 옮겼고, 한 글에 한 코드만 붙도록 우선순위(자원 고갈 → 오류 메시지가 가리키는 유형 → 확정 원인 → 증상)를 정했다. "같은 유형 재발"은 같은 코드의 별도 글로, 우회책은 사고 뒤에도 남아 반복 동작하는 장치로 정의했다.

표본을 고르는 도중, 라벨을 붙이기 전에 경계 규칙 세 가지를 더했다. 구체적 사고를 서술한 기능 요청은 사고 글로 본다, 상태 모니터 봇이 자동으로 연 issue는 보고가 아니다, 스레드에서 사고가 아니라고 확인된 글은 뺀다. 라벨을 붙이며 한 가지를 더 정했다. `other`끼리는 같은 유형으로 세지 않는다(R을 낮추는 쪽). 이 네 가지 추가는 사후 규칙 변경이므로 여기에 밝힌다.

### Sampling

| Source | 후보 수집 | 추출 | 표본 |
|---|---|---|---|
| Coolify, Dokploy GitHub issues + Discussions | GraphQL search. 2025-01-01 ~ 2026-12-06 생성, 키워드 13개(`"no space left"`, `"disk full"`, `"out of memory"`, `OOM`, `"certificate"`, `"502"`, `"bad gateway"`, `"504"`, `"restart loop"`, `"restarting"`, `"went down"`, `"crashed"`, `"unhealthy"`) × issue·discussion | 저장소별 후보를 URL 정렬 후 seed 42로 섞고, 앞에서부터 읽어 codebook 1절을 만족하는 글만 저장소별 15개까지 | 15 + 15 |
| CapRover, Dokku | 같은 방법. 후보가 적어(27, 47) 저장소별 12개 | | 12 + 12 |
| r/selfhosted, r/homelab | Arctic Shift API(Reddit 아카이브) 제목 검색. 2025-01-01 이후, 키워드 10개. r/homelab은 4개 키워드가 timeout이라 키워드 6개(`crashed`, `went down`, `outage`, `OOM`, `died`, `stopped working`)로 다시 수집해 seed 7로 섞음 | 같은 방법, 12개와 10개 | 12 + 10 |
| Hacker News | Algolia API. comment 키워드 검색은 자기 서버 사고가 거의 없어(127건 중 0건) story 검색으로 바꿈. 제출자가 글쓴이 본인인 사고 글만 | 읽은 순서대로 | 5 |
| 합계 | | | **81개 글, 77명** |

- reddit.com 직접 접근은 403(봇 차단)이라 Arctic Shift를 썼다. 그래서 삭제·제거된 글의 본문은 일부 비어 있다.
- CapRover #2252(침해 의심)는 스레드에서 Certificate Transparency 로그를 본 정상 스캔이라는 설명이 나와 경계 규칙에 따라 빼고, 순서상 다음 사고 글(#2401)로 바꿨다.
- 같은 작성자의 글이 표본에 두 번 든 경우가 4명이다(vkctl, khromov, bakatz, Fab_Terminator). R은 작성자 단위로 셌다.

### Author history

| Platform | 이력 범위 | 방법 | 확인한 작성자 |
|---|---|---|---|
| GitHub | 작성자가 연 모든 저장소의 issue와 discussion | GraphQL `author:X is:issue`, `author:X`(DISCUSSION) 각 100건. issue가 100건을 넘는 13명은 표본 저장소 전체와 유형 키워드 5묶음으로 추가 검색 | 50 / 51 |
| Reddit | 작성자의 모든 subreddit 게시물 | Arctic Shift `posts/search?author=` 최신 100건 | 21 / 21 |
| Hacker News | 작성자의 story와 comment | Algolia `tags=author_X` 전체 | 5 / 5 |

- 제목에 사고 단서가 있는 글을 고른 뒤 본문을 열어 사고 글인지 확인하고, 사고 글이면 유형과 무관하게 `author_other_incident_urls`에 적었다. 같은 발생의 cross-post와 후속 글은 적지 않았다.
- GitHub의 andreashohage는 검색이 표본 글조차 돌려주지 않아 이력 확인 불가로 처리했다. 그래서 확인 작성자는 76명이다.
- Reddit 작성자 6명은 게시물이 100건 이상이라 최신 100건만 봤다.
- 다른 사람 글에 단 댓글은 GitHub와 Reddit 모두 범위 밖이다. "나도 또 났다"는 댓글형 재발 보고는 세지 않았다.

### Sampling bias

| Bias | 방향 |
|---|---|
| 도움을 구하는 사람이 과대 대표된다 | 표본은 문제를 공개적으로 물은 사람들이다. 혼자 고치고 아무것도 남기지 않은 사람은 보이지 않는다 |
| 재발을 별도 글로 남기는 사람은 드물다 | 같은 문제가 다시 나면 대개 원래 스레드에 댓글을 달거나 아무 말 없이 고친다. 별도 글 기준의 R은 실제 재발률의 하한이다 `[INFERENCE]` |
| 키워드 표집 | 키워드에 걸리는 유형(프록시, 크래시, 인증서)이 많아진다. 유형 분포는 실제 빈도가 아니다 |
| 이슈 트래커는 플랫폼 결함 모음이다 | GitHub 54건 중 다수가 플랫폼 업그레이드 뒤의 고장이다(06 S2와 같은 편향) |
| r/homelab은 하드웨어 사고가 많다 | r/homelab 10건 중 6건이 `other`(정전, 하드웨어 고장, 무선 간섭)다 |
| 분류자 2인 | 1차 라벨은 이 문서 작성자가, 2차 라벨은 1차 라벨을 보지 않은 독립 분류자가 붙였다. 두 분류자 모두 LLM 에이전트이고 같은 모델 계열이라 오류가 같은 방향으로 겹칠 수 있다 |

## Results: R

### Recurrence by definition

| Definition | 작성자 | 비율 | 판정 사용 |
|---|---|---|---|
| `recurrence` = yes: 같은 유형의 별도 글이 있다(codebook 3.2) | 3 / 76 | **3.9%** | 예 |
| `repeat_in_post` = yes: 표본 글 자체가 이전 발생을 밝힌다(codebook 3.3) | 13 / 76 | 17.1% | 아니오(민감도) |
| 둘 중 하나 | 16 / 76 | 21.1% | 아니오(민감도) |
| `other`끼리도 같은 유형으로 셀 때(별도 글 기준) | 5 / 76 | 6.6% | 아니오(민감도) |
| 유형과 무관하게 다른 사고 글이 하나라도 있는 작성자 | 26 / 76 | 34.2% | 아니오(참고) |

### Recurrence by platform

| Platform | 확인 작성자 | 별도 글 재발 | 글 안 반복 |
|---|---|---|---|
| GitHub | 50 | 3 | 6 |
| Reddit | 21 | 0 | 6 |
| Hacker News | 5 | 0 | 1 |

### The three recurring authors

| Author | 표본 글 | 같은 유형의 별도 글 | Type |
|---|---|---|---|
| vkctl | [dokploy#4040](https://github.com/Dokploy/dokploy/issues/4040) 재시작 후 첫 요청 504 (2026-03) | [dokploy#3053](https://github.com/Dokploy/dokploy/issues/3053) 업데이트 후 모든 앱 404 (2025-11) | `proxy_routing` |
| khromov | [caprover#2307](https://github.com/caprover/caprover/issues/2307) 업데이트 후 로그인 불가 (2025-06) | [caprover#2466](https://github.com/caprover/caprover/issues/2466) 업데이트 기능 고장 (2026-08) | `platform_self_defect` |
| AntoineReibel | [dokku#8929](https://github.com/dokku/dokku/issues/8929) 0.38.26 업그레이드가 설정을 되돌림 (2026-08) | [dokku#8875](https://github.com/dokku/dokku/issues/8875) 0.38.25 마이그레이션에서 설정 변수가 효력을 잃음 (2026-07) | `config_env` |

세 건 모두 **플랫폼 업그레이드가 원인**이다. 사용자 앱이나 자원 고갈의 재발은 별도 글로 남은 사례가 없다. 글 안 반복 13건은 성격이 다르다. 재부팅·reload 때마다 깨지는 프록시(dokploy#1345, Reddit 1iebr37), 며칠마다 사라지는 컨테이너(dokku#8213), 10분마다 끊기는 Redis 연결(coolify discussion 5309), 몇 달마다 죽는 호스트(Reddit 1p917et)처럼 같은 장애가 고쳐지지 않은 채 주기적으로 돌아오는 경우다.

### Incident type distribution (coder 1, κ = 0.86)

| Type | GitHub | Reddit | HN | Total |
|---|---|---|---|---|
| `proxy_routing` | 13 | 1 | 0 | 14 |
| `crash_loop` | 12 | 1 | 0 | 13 |
| `platform_self_defect` | 12 | 0 | 0 | 12 |
| `other` | 0 | 11 | 0 | 11 |
| `config_env` | 6 | 2 | 0 | 8 |
| `disk_full` | 2 | 3 | 0 | 5 |
| `cert_acme` | 3 | 1 | 0 | 4 |
| `oom_runtime` | 2 | 0 | 1 | 3 |
| `host_runtime_drift` | 2 | 1 | 0 | 3 |
| `external_dependency` | 0 | 2 | 1 | 3 |
| `db_connection` | 2 | 0 | 0 | 2 |
| `performance` | 0 | 0 | 2 | 2 |
| `security` | 0 | 0 | 1 | 1 |
| 합계 | 54 | 22 | 5 | 81 |

키워드 표집이므로 이 분포는 빈도 추정이 아니다. 두 분류자가 갈린 10건은 대부분 `platform_self_defect`와 `crash_loop`, `proxy_routing`, `config_env` 사이의 경계다(P002, P005, P006, P018, P021, P027, P032, P038, P045, P050).

표본 글 81개 중 `workaround` = true는 7개다. 그중 ratchet 대상 유형은 3개(P057 Pi-hole watchdog, P069 tmpfs drop-in, P078 XDP 방화벽 데몬)다.

## Results: W

`validation-data/workarounds.jsonl`에 18건을 적었다. 작성자는 모두 다르다.

| Target type | 건수 | 대표 사례 |
|---|---|---|
| `disk_full` | 10 | Dokploy VPS 2대가 차서 배포 실패 → 6시간마다 사용률 70% 초과 시 prune하는 cron [W01]. "세 번째에는 자동화한다" systemd timer 정리 스크립트 [W03]. 로그 20–28GB → daemon.json 로그 회전 [W04–W08] |
| `cert_acme` | 4 | Let's Encrypt 만료 메일 종료(2025-06-04) 뒤 직접 만든 만료 검사 cron [W09–W12] |
| `crash_loop` | 2 | Pi-hole이 하룻밤 50회 이상 크래시 → 3단 self-healing watchdog [W14]. 본 서버와 분리한 watchdog 기계 [W17] |
| `oom_build` | 1 | Dokploy 빌드가 OOM으로 취소 → 컨테이너 메모리 상한, DB 캐시 상한, swap [W13] |
| `oom_runtime` | 1 | 에이전트 프로세스가 새벽 3시마다 메모리 누수로 사망 → 다른 기계에서 SSH로 감시·재시작 [W16] |

| Count | 값 |
|---|---|
| 독립 사례(작성자 기준) | **18** |
| 그중 작성자가 자기 사고를 계기로 든 것 | 13 |
| 블로그 / Reddit / HN / repo | 12 / 4 / 1 / 1 |

다음은 확인했지만 W에서 뺐다.

| 후보 | 뺀 이유 |
|---|---|
| sonarops.it SSL 가이드 | 회사 제품 페이지의 가이드(codebook 5절 제품 홍보 제외) |
| Reddit 1qat310 nginx 자동 재시작 도구 | 상용 도구 홍보 글 |
| liuu.org XDP 방화벽 데몬 | 네트워크 공격 방어라 대상 유형 경계 밖으로 판단. 넣으면 19 |
| jakesaunders.dev 침해 후 UFW | `security`는 W 대상 유형이 아니다 |
| loopwerk.io BuildKit cache mount | `performance`는 W 대상 유형이 아니다 |
| xda-developers 메모리 상한 글 | 본문을 가져오지 못해 읽지 못했다 |

검색은 web search 4회, GitHub issue 본문 검색 11회, Reddit 제목 검색 8회, HN comment 검색 10회로 했다. 검색 결과 상위에서 찾은 것이라 W는 존재 증명이지 규모 추정이 아니다. 디스크와 인증서에 쏠린 것은 그 두 주제로 글이 많이 쓰였기 때문이다.

## Results: T

`validation-data/tools.jsonl`에 22개를 적었다. stars와 날짜는 모두 2026-12-06에 `gh api repos/<repo>`, `releases/latest`, 기본 브랜치 최근 commit으로 확인했다.

| Tool | Stars | Last release | Last commit | 다루는 부분 | T |
|---|---|---|---|---|---|
| louislam/uptime-kuma | 95,251 | 2.5.13 (2026-12-01) | 2026-12-05 | 가동 감시, 인증서 만료 알림 | ✓ |
| netdata/netdata | 81,796 | v2.13.0 (2026-11-19) | 2026-12-06 | 디스크·메모리 기본 알림 | ✓ |
| nicolargo/glances | 34,056 | v5.0.0 (2026-12-05) | 2026-12-05 | 디스크·메모리 임계 경고 | ✓ |
| henrygd/beszel | 27,901 | v0.21.2 (2026-11-12) | 2026-12-01 | 서버·Docker 지표 알림 | ✓ |
| amir20/dozzle | 15,092 | v11.6.1 (2026-12-05) | 2026-12-06 | 로그 패턴, OOM kill, unhealthy 이벤트 알림 | ✓ |
| TwiN/gatus | 13,050 | v5.38.0 (2026-10-28) | 2026-12-02 | 응답·인증서 만료 조건 알림 | ✓ |
| rfjakob/earlyoom | 4,432 | v1.9.0 (2025-09-16) | 2026-10-26 | 메모리 고갈 전 프로세스 종료(자동 완화) | ✓ |
| google/cadvisor | 19,566 | v0.61.1 (2026-11-18) | 2026-11-20 | 컨테이너 지표 수집만 | 제외: 자체 탐지 없음 |
| prometheus/node_exporter | 14,011 | v1.13.1 (2026-11-19) | 2026-12-03 | 호스트 지표 수집만 | 제외: 자체 탐지 없음 |
| healthchecks/healthchecks | 10,583 | v5.0.3 (2026-10-27) | 2026-12-04 | cron 침묵 탐지 | 제외: 대상 유형을 직접 보지 않음 |
| containrrr/watchtower | 24,559 | v1.7.1 (2023-11-11) | 2025-12-17 | 이미지 자동 업데이트 | 제외: archived, 대상 밖 |
| willfarrell/docker-autoheal | 2,037 | 없음 | 2025-09-09 | unhealthy 컨테이너 재시작 | 제외: 12개월 안 활동 없음 |
| crowdsecurity/crowdsec | 15,949 | v1.8.2 (2026-10-26) | 2026-12-04 | 공격 탐지·차단 | 제외: `security`는 대상 밖 |
| bcicen/ctop | 17,860 | v0.7.7 (2022-03-22) | 2022-08-01 | 컨테이너 top | 제외: 활동 없음 |
| spotify/docker-gc | 5,005 | 없음 | 2021-02-01 | 이미지 정리 | 제외: archived |
| stepchowfun/docuum | 719 | v0.27.4 (2026-12-01) | 2026-12-05 | 이미지 LRU 정리 | 제외: stars 미달 |
| enix/x509-certificate-exporter | 970 | v4.2.4 (2026-11-02) | 2026-11-03 | 인증서 만료 메트릭 | 제외: stars 미달 |
| open-policy-agent/opa-docker-authz | 109 | v0.11 (2026-10-06) | 2026-11-09 | Docker authz plugin으로 정책 강제 | 제외: stars 미달 |
| apache/casbin-docker-plugin | 221 | v1.1.0 (2025-07-22) | 2025-07-22 | Docker authz plugin | 제외: stars·활동 미달 |
| twistlock/authz | 245 | 없음 | 2020-06-11 | Docker authz plugin | 제외: stars·활동 미달 |
| crazy-max/diun, jesseduffield/lazydocker | 5,152 / 53,572 | — | — | 업데이트 알림 / TUI | 제외: 대상 밖 |

- stars ≥ 1,000과 12개월 안 활동만 보면 14개다. 그중 대상 유형을 탐지하거나 완화하지 않는 7개를 뺐다. 어느 쪽이든 문턱 T ≥ 2를 넘는다.
- 표의 7개 중 6개는 **탐지·알림**이고 1개(earlyoom)는 호스트 단위의 사후 완화다. 배포 요청을 거부하는 도구, 사고에서 규칙을 만드는 도구는 stars 1,000을 넘는 것이 없다.
- 플랫폼 자체도 일부를 푼다. Coolify(67,899 stars)는 디스크 임계 기반 cleanup이 있고(06의 [15]), Dokploy(38,917)는 Docker cleanup 토글이 있다. 이들은 이 검증의 "기존 도구"가 아니라 ratchet이 올라탈 기반이라서 T에 넣지 않았다.

## Reference only: feature requests and survey

11은 기능 요청과 반응 수를 판정 지표로 쓰지 않는다. 참고로만 적는다(2026-12-06 확인).

| Request | Reactions | State |
|---|---|---|
| [dokploy#319](https://github.com/Dokploy/dokploy/issues/319) Ability to roll back service deployments (2024-08) | 68 (👍 61) | closed |
| [coolify discussion 4661](https://github.com/coollabsio/coolify/discussions/4661) Resource Limitations and Reservations (2024-12) | 29 upvotes | open |
| [coolify#589](https://github.com/coollabsio/coolify/issues/589) Rollback to specific commit (2022-09) | 9 | closed |
| [dokploy#2771](https://github.com/Dokploy/dokploy/issues/2771) Docker-compose rollback (2025-10) | 8 | open |
| [coolify#1915](https://github.com/coollabsio/coolify/issues/1915) Resource Limits missing from Docker Compose (2024-03) | 5 | closed |
| [dokploy#3601](https://github.com/Dokploy/dokploy/issues/3601) Notification when server resources are soon maxed (2026-02) | 4 | open |
| [coolify discussion 12476](https://github.com/coollabsio/coolify/discussions/12476) Atomic deployment groups with health checks and automatic rollback (2026-11) | 1 upvote | open |
| [dokploy#5634](https://github.com/Dokploy/dokploy/issues/5634) Disk usage threshold notifications (2026-10) | 0 | open |
| [dokploy#6200](https://github.com/Dokploy/dokploy/issues/6200) Configurable Docker cleanup with disk threshold (2026-12) | 0 | open |

"policy", "guardrail", "quota"로 찾은 결과 중 배포 정책 강제를 요청한 글은 찾지 못했다. 반응 수가 가장 많은 요청은 롤백과 자원 상한이다.

**Self-hosting user survey.** selfh.st 2026 Self-Host User Survey(2026-11-12 공개)가 있다. 완료 응답 6,221명으로 2025년(4,081명)보다 52% 늘었다.

| Item (2026) | 값 |
|---|---|
| 주 목적 | 개인 5,243, 개인+기업 961, 기업 17 |
| 직업 분야 | 기술 4,761, 비기술 1,271 (n = 6,032) |
| 컨테이너 사용 | 6,028 / 6,221. Docker 5,454 |
| 하드웨어 | 소비자 하드웨어 3,841, 저전력 기기 3,059, 클라우드 VPS 2,207 (복수 응답) |
| 관리 플랫폼 | Portainer 1,090, Dockhand 991, Komodo 491 … Coolify 78 (n = 3,262) |
| 업데이트 방식 | 수동 2,821, 경우에 따라 2,474, 자동 733 |
| AI 사용 | 3,761 / 6,221. 용도 1위 문제 해결 3,249 |

설문은 **사고, 장애, 재발을 묻지 않는다.** 응답자는 개인 홈랩, 기술 직군, 남성(5,726/6,058)에 치우친 자기 선택 표본이다. ratchet의 대상인 "Coolify류 PaaS로 서비스를 운영하는 사람"은 관리 플랫폼 응답자 중 Coolify 78명 정도로 작게 잡힌다.

## What this cannot answer

- **실제 재발률.** 공개 글은 재발의 하한만 보여 준다. 같은 사람이 같은 사고를 몇 번 겪는지는 운영 로그나 인터뷰가 있어야 안다.
- **재발이 비용이 되는가.** 글 안 반복 13건은 같은 장애가 주기적으로 돌아온다는 것을 보여 주지만, 그 사람이 그 때문에 얼마나 시간을 잃는지는 알 수 없다.
- **ratchet을 쓰겠는가(H-solution).** W와 T는 사람들이 이미 무언가를 만든다는 것만 보여 준다. 서버가 규칙을 강제하는 방식을 받아들일지는 시험하지 않았다.
- **Discord.** Coolify와 Dokploy의 주 지원 채널은 Discord이고 조사하지 않았다.
- **유형 분포의 빈도.** 키워드 표집이라 어느 유형이 더 흔한지는 06의 S3 같은 별도 측정이 필요하다.

## Unverified

- κ의 독립성: 두 분류자가 같은 모델 계열의 LLM 에이전트다. 사람 분류자와의 일치도는 재지 않았다.
- GitHub 이력: search API가 쿼리당 100건까지만 돌려줘 issue가 수백 건인 작성자 13명은 키워드 추가 검색으로 보완했다. 키워드에 안 걸리는 사고 글은 놓쳤을 수 있다.
- Reddit 이력: Arctic Shift 아카이브를 썼다. 삭제된 글과 최신 100건 밖의 글은 보지 못했다. 6명은 100건에서 잘렸다.
- Reddit 계정 신뢰도: Fab_Terminator는 여러 subreddit에 일반 질문을 대량 게시하는 계정이라 실제 사고 보고인지 의심스럽다 `[INFERENCE]`. 두 글 모두 `other`라 R에는 영향이 없다.
- W의 블로그 날짜와 작성자는 각 페이지의 표시를 그대로 적었다. kha333n, deepakness의 실명 여부는 확인하지 않았다.
- dozzle의 알림 기능은 README가 아니라 `docs/guide/alerts-and-webhooks.md`에서 확인했다. 기능이 무료 판에 모두 있는지는 확인하지 않았다.
- xda-developers 메모리 상한 글은 검색 요약만 봤다.

## Sources

데이터

1. 표본 글 81개와 작성자 이력 URL: `validation-data/problem-sample.jsonl`. 라벨: `validation-data/problem-labels-coder1.jsonl`. 우회책: `validation-data/workarounds.jsonl`. 도구: `validation-data/tools.jsonl`. 분류 규칙: `validation-data/codebook.md`.

API와 수집 경로 (모두 2026-12-06)

2. GitHub GraphQL search, REST `repos/*`, `releases/latest`, `commits`, `search/issues`: https://docs.github.com/en/graphql/reference/queries#search
3. Arctic Shift Reddit archive API: https://arctic-shift.photon-reddit.com/api/posts/search
4. Hacker News Algolia API: https://hn.algolia.com/api
5. 대상 저장소: https://github.com/coollabsio/coolify , https://github.com/Dokploy/dokploy , https://github.com/caprover/caprover , https://github.com/dokku/dokku

재발 사례

6. https://github.com/Dokploy/dokploy/issues/4040 , https://github.com/Dokploy/dokploy/issues/3053
7. https://github.com/caprover/caprover/issues/2307 , https://github.com/caprover/caprover/issues/2466
8. https://github.com/dokku/dokku/issues/8929 , https://github.com/dokku/dokku/issues/8875

우회책 (workarounds.jsonl의 W01–W18)

9. https://deepakness.com/raw/docker-journal-cache-bloat-fix
10. https://www.ceamkrier.com/post/solve-high-disk-usage-vps-automate-docker-cleanup/
11. https://dev.to/merbayerp/docker-ate-56-gb-of-disk-in-a-day-building-a-cleanup-automation-49d6
12. https://ntietz.com/blog/til-docker-log-rotation
13. https://kha333n.com/blog/docker-container-logs-filling-disk
14. https://heitorpb.github.io/bla/careful-with-docker-logs
15. https://blog.einverne.info/post/2021/08/limit-docker-logs-size.html
16. https://linuxhandbook.com/docker-log-space-issue/
17. https://blog.slackware.nl/lets-encrypt-ssl-certificate-expiry-warning-emails
18. https://kalfeher.com/expiry-checker
19. https://aruljohn.com/blog/monitor-lets-encrypt-certificate-expiry-dates
20. https://github.com/MacSteini/SSL-Expiry-Reminder-Service
21. https://tgmarinhopro.com/en/blog/wiredtiger-cache-oom-docker-dokploy-en
22. https://www.reddit.com/r/selfhosted/comments/1r1np67/ , https://www.reddit.com/r/homelab/comments/1x0io9n/ , https://www.reddit.com/r/selfhosted/comments/1re8sqb/ , https://www.reddit.com/r/homelab/comments/1xaspe6/
23. https://news.ycombinator.com/item?id=48023229

도구

24. https://github.com/louislam/uptime-kuma , https://github.com/netdata/netdata , https://github.com/nicolargo/glances , https://github.com/henrygd/beszel , https://github.com/amir20/dozzle (알림: https://github.com/amir20/dozzle/blob/master/docs/guide/alerts-and-webhooks.md), https://github.com/TwiN/gatus , https://github.com/rfjakob/earlyoom
25. https://github.com/open-policy-agent/opa-docker-authz , https://github.com/apache/casbin-docker-plugin , https://github.com/twistlock/authz

설문

26. selfh.st, 2026 Self-Host User Survey Results (2026-11-12): https://selfh.st/survey/2026-results/ , 데이터 https://r2.selfh.st/surveys/annual/2026.json
27. selfh.st, 2025 Self-Host User Survey Results: https://selfh.st/survey/2025-results/ , 데이터 https://raw.githubusercontent.com/selfhst/cdn/main/assets/surveys/annual/2025-results.json

배경

28. Let's Encrypt, "Ending Support for Expiration Notification Emails" (2025-01-22): https://letsencrypt.org/2025/01/22/ending-expiration-emails/
29. 06-incident-taxonomy.md (사고 유형), 10-ratchet-design.md (규칙 모델), 11-validation-criteria.md (판정 기준)
