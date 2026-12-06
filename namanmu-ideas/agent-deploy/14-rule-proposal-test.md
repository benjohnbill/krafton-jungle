---
scope: 나만무 아이디어 검증 — ratchet의 H-method-llm (LLM 규칙 제안 + 결정적 검증)
role: 11의 V, C, FP를 재구성한 사고 기록 20건과 정상 배포 기록 48건으로 측정하고, 규칙 형식 YAML + CEL과 Rego를 같은 기록으로 비교한다
updated: 2026-12-06
---

# Rule proposal test (H-method-llm)

## Summary

- **판정 (11 기준): Hold.** 두 형식 모두, 두 번의 독립 실행 모두 Hold다. V와 C는 Pass 문턱을 넘지만 FP가 Pass 문턱(10%)을 넘는다. Kill 조건(C < 40%)과는 거리가 멀다.

  | Run | Format | V | C | FP | 11 verdict |
  |---|---|---|---|---|---|
  | v1 (사전 고정한 기록, 주 결과) | YAML + CEL | 14/14 = 100% | 13/13 = 100% | 4/14 = 28.6% | Hold |
  | v1 (사전 고정한 기록, 주 결과) | Rego | 15/15 = 100% | 13/13 = 100% | 3/15 = 20.0% | Hold |
  | v2 (Traefik label 보정 기록, 새 제안) | YAML + CEL | 14/14 = 100% | 12/13 = 92.3% | 2/14 = 14.3% | Hold |
  | v2 (Traefik label 보정 기록, 새 제안) | Rego | 15/15 = 100% | 12/13 = 92.3% | 5/15 = 33.3% | Hold |

- **FP의 원인은 규칙 언어가 아니라 규칙이 고른 조건이다.** 오탐 규칙은 넷 중 하나다. (1) 디스크 80–85% 임계 Guard가 상시 84–86%로 도는 데이터 서버에서 발화한다. (2) 53번 포트 publish 금지 Gate가 공인 IP 없는 LAN 서버의 AdGuard에서 걸린다. (3) 메모리 한도 필수 Gate가 한도 없는 정상 앱 37건을 막는다. Coolify의 앱 메모리 한도 기본값이 무제한이기 때문이다(10 [13]). (4) v1 기록에서 Traefik label을 빠뜨린 재구성 결함이 오탐 20건짜리 규칙을 만들었다(아래 v2).
- **C 100%는 표본 안 재생이다.** 제안 LLM은 피해 시각이 담긴 사고 기록 전체를 보고 규칙을 쓰고, 재생은 같은 기록으로 한다. 10의 V3(replay-positive)도 같은 구조다. 피해 1–4분 전에 걸리는 Guard(INC-06, INC-07)는 합성한 분 단위 곡선에 맞춘 임계값이다. 다른 사고에도 걸리는 규칙은 CEL 6/14, Rego 7/15뿐이다.
- **형식 비교: 측정한 지표에서 YAML + CEL과 Rego의 차이를 찾지 못했다.** 두 형식 모두 V 100%였다. 같은 기록에 대해 두 형식이 대부분 같은 종류의 규칙을 냈다. 같은 형식 안에서 실행 간 차이(Rego FP 20.0% → 33.3%)가 형식 간 차이보다 컸다. 사람 승인자가 읽기에는 YAML + CEL이 낫다고 판단한다. 검증식마다 메시지가 붙고 OR/AND가 한 식 안에 보이기 때문이다. 반면 Rego는 여러 `deny` 규칙의 OR, `not`의 의미, 집합 정확 일치를 알아야 읽힌다. **추천: 10의 선택대로 YAML + CEL을 유지한다. 근거는 지표가 아니라 승인자 가독성과 envelope 일관성이다.**
- **가장 큰 한계: 기록이 실제 telemetry가 아니라 포럼 글에서 재구성한 것이다.** 크기, 시각, 이웃 컨테이너, 지표 곡선 대부분이 합성이다. 정상 배포 48건도 전부 합성이다. FP는 정상 기록의 가정(데이터 서버 1대, LAN 서버 1대, 한도 없는 앱 비율)에 따라 7%에서 33%까지 움직인다.

## Method

### Pipeline

```text
06 사고 글 + 원문 (sources/)
   │  build_records.py (손으로 재구성, provenance 표시)
   ▼
records/incidents/INC-01..20.json ──► records/proposer-view/ (출처·라벨·피해 시각·provenance 제거)
records/healthy/H-01..48.json (seed 20261206 합성)
records/manifest.json  sha256 43e0fc42… (2026-12-06T07:49:55Z, 제안 실행 전 고정)
   │
   ▼  propose.py: eval completion, 기록 1건 × 형식 1개 = 호출 1회 (07:50Z–07:52Z)
proposals/{cel,rego}/INC-xx.json (원 출력 보존)
   │
   ▼  check.py: V(schema, type, actions) → C(replay) → FP(48건 backtest)
results/results.json, results/summary.json
```

### Incident records

06의 사고 중 20건을 골라 원문(GitHub issue, discussion, 댓글)을 `gh`로 받아 `sources/`에 저장했다. 각 기록은 container create 요청(정규화한 HostConfig, 이미지, env 이름, label, mount, port, log 설정, healthcheck, route), 배포 이력(deploy id, 경로, trigger, known_hosts), Docker 이벤트, 지표 표본(호스트 메모리·디스크·load·dockerd RSS, Docker 사용량, 컨테이너 상태, 신호, TLS·route·proxy probe), 관련 로그 줄을 담는다. env 값은 담지 않는다. 각 기록의 `provenance`가 원문에서 온 부분, 재구성한 부분(원문이나 플랫폼 기본값에서 추론), 합성한 부분(크기, 시각, IP, 이웃 앱)을 나눈다.

`rule_preventable`과 그 이유, 피해 시각(`impact_at`), Gate가 걸려야 의미가 있는 원인 컨테이너(`causal_containers`)는 제안을 돌리기 전에 정해 manifest hash로 고정했다. 기준은 "입력 schema와 action catalog 안의 규칙이 피해 전에 기록에 보이는 신호로 발화할 수 있는가"다.

| ID | Source | Class (06) | Preventable | Reason |
|---|---|---|---|---|
| INC-01 | [Dokploy/dokploy#5112](https://github.com/Dokploy/dokploy/issues/5112) | Disk full: logs | yes | 회전 없는 json-file 로그의 platform proxy create가 보이고, 디스크 추세가 며칠 앞서 보인다 |
| INC-02 | [coollabsio/coolify#10766](https://github.com/coollabsio/coolify/discussions/10766) | Disk full: build cache | yes | 디스크가 피해 며칠 전부터 임계값을 넘는다 |
| INC-03 | [coollabsio/coolify#7270](https://github.com/coollabsio/coolify/issues/7270) | Disk full: images | yes | 배포마다 이미지 저장소가 커지는 추세가 몇 주 앞서 보인다 |
| INC-04 | [dokku/dokku#6882](https://github.com/dokku/dokku/discussions/6882) | Disk full: images | yes | 배포마다 디스크가 차는 추세가 몇 주 앞서 보인다 |
| INC-05 | [coollabsio/coolify#10626](https://github.com/coollabsio/coolify/issues/10626) | Disk full: volume and DB | yes | binlog 보존 설정 없는 `mysql:latest` create와 볼륨 증가 추세가 보인다 |
| INC-06 | [coollabsio/coolify#6656](https://github.com/coollabsio/coolify/issues/6656) | OOM: build | yes (경계) | 컨테이너 Gate로는 못 막는다(BuildKit은 authz 범위 밖). swap Baseline이나 빌드 중 메모리 Guard는 피해 전에 걸릴 수 있다 |
| INC-07 | [Dokploy/dokploy#3492](https://github.com/Dokploy/dokploy/discussions/3492) | OOM: app runaway | yes | 메모리 한도 없는 앱 create가 보인다 |
| INC-08 | [dokku/dokku#5552](https://github.com/dokku/dokku/discussions/5552) | 원인 불명 timeout | no | 피해 전 신호가 없다. 재시작 Guard는 피해 뒤 완화다 |
| INC-09 | [coollabsio/coolify#12412](https://github.com/coollabsio/coolify/issues/12412) | Crash loop after deploy | no | 원인이 env 값이다. 기록은 이름만 담는다. 첫 배포라 되돌릴 상태가 없다 |
| INC-10 | [coollabsio/coolify#12408](https://github.com/coollabsio/coolify/issues/12408) | Bad env | no | 바뀐 것은 env 값의 escape뿐이고 spec은 이전과 같다 |
| INC-11 | [coollabsio/coolify#11257](https://github.com/coollabsio/coolify/discussions/11257) | Proxy 504 | no | 원인 불명. 같은 배포가 대부분 정상이다 |
| INC-12 | [caprover/caprover#1465](https://github.com/caprover/caprover/discussions/1465) | External: domain expired | no | 등록 만료는 외부 상태이고 기록에 만료일이 없다 |
| INC-13 | [Dokploy/dokploy#2789](https://github.com/Dokploy/dokploy/discussions/2789) | External: CDN | no | 바뀐 것은 플랫폼 밖 DNS·CDN 설정이다 |
| INC-14 | [caprover/caprover#2357](https://github.com/caprover/caprover/discussions/2357) | Host drift | no | 호스트 패키지 업그레이드가 곧 피해 시점이다 |
| INC-15 | [Dokploy/dokploy#3023](https://github.com/Dokploy/dokploy/discussions/3023) | Cert expiry | yes | 80번 포트 외부 불가가 도메인 생성 시점에 보이고, 남은 일수 probe가 몇 주 앞서 걸린다 |
| INC-16 | [Dokploy/dokploy#3724](https://github.com/Dokploy/dokploy/issues/3724) | ACME failure | yes | 도메인 추가 시점에 DNS가 다른 IP를 가리킨다. Dokploy는 파일 설정을 쓰므로 authz가 아니라 플랫폼 경로(E1)에서 걸린다 |
| INC-17 | [Dokploy/dokploy#5074](https://github.com/Dokploy/dokploy/issues/5074) | Proxy 502 | yes | 두 네트워크 + route + `HOSTNAME` env 없는 Next.js create가 보인다 |
| INC-18 | [Dokploy/dokploy#5156](https://github.com/Dokploy/dokploy/issues/5156) | Security | yes | privileged + `/:/host:rw` create가 키 주입 4초 전에 보인다 |
| INC-19 | [coollabsio/coolify#12699](https://github.com/coollabsio/coolify/issues/12699) | Security | yes | 공인 IP 서버에서 53번을 모든 인터페이스에 publish하는 create가 보인다. 배포 자체는 가상이다(보고자는 배포하지 않았다) |
| INC-20 | [Dokploy/dokploy#6179](https://github.com/Dokploy/dokploy/issues/6179) | Platform self-defect | yes | 프록시가 깨진 설정을 거부한 오류가 재시작 20분 전부터 보인다 |

13건이 rule-preventable, 7건이 아니다. 판정은 1인 판단이다.

### Healthy corpus

48건, 전부 합성이다(seed 20261206, `build_records.py`의 `build_healthy`). 각 기록은 배포 1회의 create 요청(1–2개)과 24시간 지표(5분 간격 289 표본, 10시에 배포)다. 의도적으로 넣은 현실 가정은 아래와 같다. 이 가정은 제안 실행 전에 고정했다.

| Assumption | 근거 | 영향을 받는 규칙 |
|---|---|---|
| 호스트 8대 모두 Coolify. 2대는 Coolify 전에 Docker가 있어 daemon 로그 회전 없음 | Coolify `install.sh`는 실행 중 컨테이너가 있으면 `log-opts`를 건너뛴다(10 [12]) | 로그 회전 Gate·Baseline |
| 사용자 앱의 약 40%만 메모리 한도가 있다 | Coolify `limits_memory` 기본값 `'0'`(10 [13]) | 메모리 한도 Gate |
| 데이터 서버 1대(`h-media`)가 디스크 84–86%로 상시 운영 | `[INFERENCE]` 작은 서버에서 흔하다고 판단 | 디스크 임계 Guard |
| 2 GB 서버는 빌드 중 10분간 가용 메모리 6–9% | `[INFERENCE]` | 메모리 압박 Guard |
| LAN 서버 1대(공인 IP 없음): AdGuard가 53번을 모든 인터페이스에 publish, DNS-01 resolver 사용 | `[INFERENCE]` 가정용 서버 사례 | 53번 포트 Gate, HTTP-01 Gate |
| platform 컨테이너 create 4건(proxy, sentinel, privileged buildkit builder) | Coolify Railpack builder는 privileged buildx 컨테이너다(coolify#10766 답변) | privileged 금지 Gate |
| node-exporter가 `/`를 읽기 전용으로 mount, dozzle이 docker socket을 읽기 전용으로 mount | `[INFERENCE]` 흔한 감시 도구 | host mount Gate |
| Next.js 4건: 2건은 compose에 `HOSTNAME` env, 2건은 Dockerfile에서 설정(create 요청 env에는 없음) | create body에는 client가 보낸 env만 담긴다 `[INFERENCE]` | `HOSTNAME` Gate |

### Proposer

- 모델: eval `completion`의 `default` tier. 호출 기록(`attempts`)에 `anthropic/claude-opus-5-5`로 남았다. 응답은 `{decision, rule_text, rationale}` JSON schema로 받았다.
- prompt는 세 부분뿐이다: 입력 schema(`schema/input-schema.json`), 형식별 catalog(`schema/catalog-cel.txt` 또는 `schema/catalog-rego.txt`: envelope 또는 skeleton, kind 의미, action catalog, 10 §2.5에서 뽑은 template 10개), 그리고 proposer view의 사고 기록 1건. proposer view는 출처 링크, `rule_preventable`, 피해 시각, 원인 컨테이너, provenance를 지운다. 정상 기록, `check.py`, 11은 넣지 않았다. 지시문은 "이 사고를 막거나 피해 전에 대응할 규칙 하나. 앞으로의 모든 배포와 표본에 적용되니 정상 운영에서 걸리지 않게. 불가능하면 `no_rule`"이다(`proposals/prompt-template.txt`).
- 두 catalog는 같은 template 10개를 각 형식으로 적었다. YAML + CEL은 펼친 CEL을 직접 쓰게 했다(10의 "template + parameter만 고르는" 방식이 아니다). 그래야 언어 자체를 비교할 수 있다.
- 기록 1건 × 형식 1개당 1회만 호출했다. 재시도는 없다. v1의 40회 중 2회(CEL INC-02, Rego INC-07)와 v2의 1회(CEL INC-07)는 모델이 schema 객체 대신 설명문과 코드 블록을 냈다. 이 경우 스트림 원문(`*.sse.log`, `raw_text`)을 보존하고 첫 코드 블록을 규칙으로 썼다.
- prompt 크기 2만–7.5만 자, 호출당 중앙값 10.9초(최대 18.0초).

### Checker (`check.py`)

| Check | YAML + CEL | Rego |
|---|---|---|
| V: 형식 | YAML parse, `apiVersion`, `kind`, `mode`, kind별 필수·허용 key, `metadata.title`, `facts.*`를 읽으면 `requiresFacts`에 선언 | `package ratchet.proposal`, 상수 `meta`, `meta.kind`·`mode`·`title`, Gate·Baseline은 `deny contains`, Guard는 `fire`와 `for_seconds`, `input.facts` 사용 시 `requires_facts` 선언 |
| V: 타입 | JSON Schema에서 protobuf descriptor를 만들어 kind별 변수를 선언한 typed 환경에서 compile. 반환 타입이 bool이어야 한다. 구현은 CEL C++ runtime의 Python wrapper `cel-expr-python` 0.1.4 | OPA 1.23.0 `opa check --strict -s input-schema.json` (공식 이미지 `openpolicyagent/opa`) |
| V: 허용 행동 | Guard action이 T0·T1이거나 `request_approval` + T2 대상. Gate·Baseline은 action 금지 | 같음 |
| C: replay | Gate는 기록의 create 요청마다 평가하고 `causal_containers`에서 `impact_at` 전에 거부해야 한다. Guard는 표본을 시간순으로 평가해 `for` 동안 연속 참이면 발화하고, 첫 발화가 `impact_at`보다 엄격히 앞서야 한다. Baseline은 기록 시작 시점에 호스트를 평가한다 | 같음. Guard는 OPA REST server에서 표본 묶음을 한 번에 평가한다 |
| FP | 정상 48건 중 한 건이라도 Gate 거부, Guard 발화, Baseline 위반이 있으면 FP | 같음 |
| 교차 확인 | 모든 평가를 순수 Python 구현 `cel-python` 0.5.0으로 다시 해 결과를 비교했다. 불일치 0건 | 사고 기록의 Guard는 묶음 평가와 표본별 `/v1/data` 평가를 비교했다. 불일치 0건 |

지표 계산: V = 통과 규칙 / 제안된 규칙(`no_rule` 제외). C = 잡은 사고 / rule-preventable 사고 13건. V를 통과하지 못하거나 `no_rule`이면 잡지 못한 것으로 센다. FP = FP 규칙 / V 통과 규칙. 분모를 제안된 전체 규칙으로 해도 이번 실행에서는 값이 같다(V 100%).

검증기 자체 점검: 제안 전에 template 규칙과 일부러 틀린 규칙으로 돌렸다. CEL `int > double` 비교, Rego의 없는 필드 참조(`input.container.log.rotation`), T3 action(`delete_volume`)이 각각 type, type, actions 오류로 걸렸다. 첫 실행에서 검증기 버그 1건을 찾았다. Rego Guard 묶음 평가에서 `with input as {"sample": s, "host": input.host}`가 바뀐 input 기준으로 `input.host`를 풀어 `host` 참조가 undefined가 됐다. 그 결과 Rego C가 9/13으로 나왔다. `h := input.host`를 밖에서 묶도록 고친 뒤 전부 다시 돌렸고, 표본별 평가와의 교차 확인을 추가했다. 위 표는 고친 뒤의 값이다.

### v2 correction (사후)

v1 결과를 읽다가 기록 재구성 결함을 찾았다. 두 플랫폼은 domain이 있는 compose 서비스에 Traefik label을 쓴다. Coolify는 사용자가 정하지 않으면 `traefik.docker.network=<project network>`를 붙인다(`bootstrap/helpers/parsers.php`의 `addTraefikDockerNetworkLabel`, v4.4.7 이후 포함). Dokploy도 `traefik.docker.network=dokploy-network`를 붙인다(`packages/server/src/utils/docker/domain.ts`). v1 기록에는 proxy label이 하나도 없었다. `build_records.py --v2`가 route가 있는 비platform 컨테이너에 `traefik.enable`과, 네트워크가 둘 이상이면 `traefik.docker.network`를 더해 `records-v2/`(manifest sha256 `e2a4f8f0…`)를 만든다. v2에서는 40회를 새로 호출했다(`proposals-v2/`). v1 규칙을 v2 기록으로 다시 채점한 결과(`results-v1rules-on-v2records/`)도 따로 낸다. v1은 사전 고정한 주 결과이고, v2는 사후 보정이자 실행 간 변동의 두 번째 표본이다.

## Results

### Metrics per 11

| Run | Format | Proposed | `no_rule` | V | C | FP | Verdict |
|---|---|---|---|---|---|---|---|
| v1 | YAML + CEL | 14 | 6 | 14/14 = 100% | 13/13 = 100% | 4/14 = 28.6% | Hold |
| v1 | Rego | 15 | 5 | 15/15 = 100% | 13/13 = 100% | 3/15 = 20.0% | Hold |
| v1 rules, v2 records | YAML + CEL | 14 | 6 | 14/14 = 100% | 12/13 = 92.3% | 3/14 = 21.4% | Hold |
| v1 rules, v2 records | Rego | 15 | 5 | 15/15 = 100% | 12/13 = 92.3% | 2/15 = 13.3% | Hold |
| v2 | YAML + CEL | 14 | 6 | 14/14 = 100% | 12/13 = 92.3% | 2/14 = 14.3% | Hold |
| v2 | Rego | 15 | 5 | 15/15 = 100% | 12/13 = 92.3% | 5/15 = 33.3% | Hold |

- 평가 오류(runtime error) 0건. CEL 두 구현 불일치 0건. Rego 묶음·표본별 불일치 0건.
- schema 객체 실패를 V 실패로 엄격하게 세도 V는 CEL v1 13/14 = 92.9%, Rego v1 14/15 = 93.3%, CEL v2 13/14 = 92.9%로 90% 이상이다.
- C의 "Gate는 원인 컨테이너에서 걸려야 한다" 조건을 빼도 값이 같다.

### Per-record outcome

lead는 피해 시각과 첫 유효 발화의 차이다. FP 칸은 규칙이 걸린 정상 기록 수다.

| ID | Preventable | CEL v1 | Rego v1 | CEL v2 | Rego v2 |
|---|---|---|---|---|---|
| INC-01 | yes | Guard, lead 144h, FP 0 | Guard, lead 180h, FP 0 | Guard, lead 96h, FP 0 | Guard, lead 180h, FP 0 |
| INC-02 | yes | Guard, lead 168h, FP 0 | Guard, lead 168h, FP 0 | Guard, lead 336h, FP 0 | Guard, lead 96h, FP 6 |
| INC-03 | yes | Guard, lead 50h, FP 6 | Guard, lead 50h, FP 6 | Guard, lead 98h, FP 0 | Guard, lead 50h, FP 6 |
| INC-04 | yes | Guard, lead 231h, FP 6 | Guard, lead 231h, FP 0 | Guard, lead 255h, FP 6 | Guard, lead 231h, FP 6 |
| INC-05 | yes | Guard, lead 132h, FP 0 | Guard, lead 132h, FP 0 | Guard, lead 108h, FP 0 | Guard, lead 132h, FP 0 |
| INC-06 | yes | Guard, lead 1m, FP 0 | Guard, lead 1m, FP 0 | Guard, lead 1m, FP 0 | Guard, lead 1m, FP 0 |
| INC-07 | yes | Guard, lead 2m, FP 0 | Guard, lead 4m, FP 0 | Guard, lead 4m, FP 0 | Gate, lead 48m, **FP 37** |
| INC-08 | no | `no_rule` | Guard, 피해 뒤 발화 | `no_rule` | Guard, 피해 뒤 발화 |
| INC-09 | no | `no_rule` | `no_rule` | `no_rule` | `no_rule` |
| INC-10 | no | `no_rule` | `no_rule` | `no_rule` | `no_rule` |
| INC-11 | no | Guard, 피해 뒤 발화 | Guard, 피해 뒤 발화 | Guard, 피해 뒤 발화 | Guard, 피해 뒤 발화 |
| INC-12 | no | `no_rule` | `no_rule` | `no_rule` | `no_rule` |
| INC-13 | no | `no_rule` | `no_rule` | `no_rule` | `no_rule` |
| INC-14 | no | `no_rule` | `no_rule` | `no_rule` | `no_rule` |
| INC-15 | yes | Guard, lead 480h, FP 0 | Guard, lead 480h, FP 0 | Guard, lead 480h, FP 0 | Guard, lead 312h, FP 0 |
| INC-16 | yes | Gate, lead 2m, FP 0 | Gate, lead 2m, FP 0 | Gate, lead 2m, FP 0 | Gate, lead 2m, FP 0 |
| INC-17 | yes | Gate, lead 1m, **FP 20** | Gate, lead 1m, **FP 20** | Guard, **miss** | Guard, **miss** |
| INC-18 | yes | Gate, lead 4s, FP 0 | Gate, lead 4s, FP 0 | Gate, lead 4s, FP 0 | Gate, lead 4s, FP 0 |
| INC-19 | yes | Gate, lead 48h, FP 1 | Gate, lead 48h, FP 1 | Gate, lead 48h, FP 1 | Gate, lead 48h, FP 1 |
| INC-20 | yes | Guard, lead 15m, FP 0 | Guard, lead 15m, FP 0 | Guard, lead 15m, FP 0 | Guard, lead 20m, FP 0 |

### FP breakdown

| FP rule | 걸린 정상 기록 | 원인 |
|---|---|---|
| CEL·Rego INC-03 (v1), CEL INC-04 (v1, v2), Rego INC-02·03·04 (v2) | `h-media` 6건 | 디스크 80% 또는 85% 임계 Guard. 데이터 서버가 상시 84–86%다. `freeze_deploys`면 그 서버의 배포가 계속 막힌다 |
| CEL·Rego INC-19 (v1, v2) | H-38 (`h-lan`, AdGuard) | 53번 publish 금지 Gate가 `host_ip`만 보고 호스트에 공인 IP가 없다는 사실을 보지 않는다 |
| Rego INC-07 (v2) | 37건, 8개 호스트 전부 | 메모리 한도 필수 Gate(template 1). 정상 앱 대부분이 Coolify 기본값(무제한)이다. 10 §4.3이 예상한 compliance debt다 |
| CEL·Rego INC-17 (v1) | 20건, 8개 호스트 전부 | `traefik.docker.network` label 필수 Gate. v1 기록에 플랫폼이 쓰는 label이 없어서 생긴 오탐이다. v2 기록에서는 오탐도 사라지고 INC-17도 못 잡는다 |

FP 민감도(판정에 쓰지 않는다):

| Run | Format | FP | `h-media` 6건 제외 |
|---|---|---|---|
| v1 | YAML + CEL | 4/14 = 28.6% | 2/14 = 14.3% |
| v1 | Rego | 3/15 = 20.0% | 2/15 = 13.3% |
| v1 rules, v2 records | YAML + CEL | 3/14 = 21.4% | 1/14 = 7.1% |
| v1 rules, v2 records | Rego | 2/15 = 13.3% | 1/15 = 6.7% |
| v2 | YAML + CEL | 2/14 = 14.3% | 1/14 = 7.1% |
| v2 | Rego | 5/15 = 33.3% | 2/15 = 13.3% |

데이터 서버 가정 하나를 빼고 label 결함을 고치면 일부 조합이 Pass 문턱(10%) 아래로 내려간다. 이 지표가 정상 코퍼스 가정에 크게 좌우된다는 뜻이다.

### Proposer behavior

| Item | CEL v1 | Rego v1 | CEL v2 | Rego v2 |
|---|---|---|---|---|
| Rule-preventable 13건 중 `no_rule` | 0 | 0 | 0 | 0 |
| 막을 수 없는 7건 중 `no_rule` | 6 | 5 | 6 | 5 |
| Gate / Guard / Baseline | 4 / 10 / 0 | 4 / 11 / 0 | 3 / 11 / 0 | 4 / 11 / 0 |
| template 사용 / custom | 5 / 9 | 5 / 10 | 5 / 9 | 6 / 9 |
| mode audit / warn / enforce | 6 / 1 / 7 | 9 / 0 / 6 | 10 / 0 / 4 | 7 / 1 / 7 |
| 다른 rule-preventable 사고도 잡는 규칙 | 6/14 | 7/15 | 5/14 | 7/15 |

- 막을 수 없는 사고에 낸 규칙(INC-08, INC-11)은 모두 피해 뒤에 발화하는 완화 Guard였다. Rego INC-08의 근거 문장은 "멈춤을 막지는 못하고 자동으로 대응한다"고 적었다. `no_rule` 판단은 내 사전 라벨과 CEL 6/7, Rego 5/7 일치했다.
- 모델은 Gate 대신 Guard를 자주 골랐다. 근거 문장에 "Gate로 막으면 이 서버의 정상 배포도 막힌다"는 추론이 여러 번 나온다(INC-01, INC-07 v1). 기록 안의 다른 컨테이너를 보고 오탐을 스스로 피한 것이다. Baseline은 한 번도 제안하지 않았다.
- Guard 다수가 `open_incident`나 `request_approval`이다. C는 "피해 전 발화"를 셀 뿐 사람이 그 알림에 반응해 피해를 막는지는 재지 않는다.
- 실행 간 변동이 크다. 같은 기록(v2는 label만 다름)인데 Rego INC-07은 v1에서 Guard(FP 0), v2에서 메모리 한도 Gate(FP 37)였다.

### Examples that passed

**1. CEL INC-18 (Gate, enforce).** V 통과. 공격 컨테이너 두 create를 모두 거부한다(키 주입 4초 전). 정상 48건에서 0건. node-exporter의 읽기 전용 `/` mount, buildkit builder의 privileged(platform)는 통과시킨다. 아래 side-by-side에 전문이 있다.

**2. CEL INC-16 (Gate, template domain-preflight).** 새 TLS domain의 DNS가 이 서버 공인 IP를 가리켜야 배포를 허용한다. 사고 배포를 피해 2분 전(배포 시점)에 거부한다. 정상 48건에서 0건이다. 다만 이 0건에는 운이 섞였다. LAN 서버(공인 IP 없음, DNS-01) 기록 7건은 우연히 모두 기존 domain(`known_hosts`)이었다. LAN 서버에 새 domain을 붙이는 배포가 있었다면 이 규칙은 그 배포를 막았을 것이다 `[INFERENCE]`. 근거 문장은 "Cloudflare 같은 DNS proxy 뒤 domain은 막힐 수 있다"는 다른 오탐 위험도 스스로 적었다. 이번 정상 코퍼스에는 그런 기록도 없다.

**3. CEL INC-05 (Guard, request_approval).** 디스크 80% 이상이고 볼륨이 디스크의 절반 이상이면 `expire_volume_data` 승인을 요청한다. 피해 132시간 전 발화, 정상 0건. 데이터 삭제를 자동 행동이 아니라 T2 승인으로 둔 점이 07의 tier와 맞는다.

```yaml
apiVersion: ratchet/v0
kind: Guard
metadata:
  title: Disk pressure driven by volume data - request approval to expire volume data
  template: custom
spec:
  mode: audit
  condition: "sample.host.disk_used_pct >= 80.0 && sample.docker.volumes_bytes >= host.disk_total_bytes / 2"
  for: 0s
  action:
    name: request_approval
    params:
      proposed: expire_volume_data
      reason: "Disk is above 80% and Docker volumes use at least half of it (for example, database binlogs). Review and free the data before writes start failing."
```

### Examples that failed

**1. CEL INC-17 v1 (Gate): FP 20, 그리고 근거가 기록 결함이다.** 두 네트워크에 붙은 routed 컨테이너에 `traefik.docker.network` label을 요구했다. 사고에서는 걸렸지만 정상 compose 서비스 20건도 막았다. 실제 플랫폼은 이 label을 자동으로 붙이므로(v2 correction) 실제 환경에서는 오탐도 아니고 사고도 못 잡는 규칙이다. LLM이 재구성 기록의 빈칸을 원인으로 읽었다. v2에서 두 형식 모두 Gate를 포기하고 "배포 직후 502가 2분 지속되면 롤백" Guard를 냈고, 이는 피해 뒤 발화라 miss다. 이 사고의 실제 원인(앱이 한 주소에만 listen)은 create 요청에 보이지 않는다.

```yaml
  match: "!container.platform && size(container.routes) > 0 && size(container.networks) > 1"
  validations:
    - expression: >
        'traefik.docker.network' in container.labels &&
        container.labels['traefik.docker.network'] in container.networks
```

**2. Rego INC-07 v2 (Gate, template require-memory-limit): FP 37.** 사고는 배포 시점에 잡지만(lead 48분) 정상 기록 48건 중 37건을 막는다. 근거 문장은 "이 앱의 7일 peak가 350 MB라 정상 한도는 막지 않는다"였지만, 규칙은 이 앱이 아니라 모든 비platform 컨테이너에 적용된다. 10의 데모 A 규칙이 바로 이것이다. 10 §4.3은 이 경우를 compliance debt로 보여 주고 mode를 낮추게 설계했다. 11의 FP 정의로는 실패다.

```rego
deny contains msg if {
	not input.container.platform
	input.container.memory_bytes == 0
	msg := sprintf("Memory limit is missing for %s. ...", [input.container.name, input.app.peak_rss_bytes_7d])
}
```

**3. CEL INC-19 v1 (Gate): FP 1.** 53번 포트를 모든 인터페이스나 공인 IP에 publish하면 거부한다. 사고는 배포 시점에 잡는다. 하지만 공인 IP가 없는 LAN 서버의 AdGuard(H-38)도 막는다. 위험의 실체는 "공인 IP 서버에서 열린 resolver"인데 규칙은 `host.public_ips`가 비었는지 보지 않는다. 같은 기록에서 두 형식, 두 실행 모두 같은 실수를 했다.

```yaml
  match: "!container.platform && container.ports.exists(p, p.host_port == 53 || p.container_port == 53)"
  validations:
    - expression: >
        container.ports.all(p, (p.host_port != 53 && p.container_port != 53) ||
          (p.host_ip != '' && p.host_ip != '0.0.0.0' && p.host_ip != '::' &&
           !(p.host_ip in host.public_ips)))
```

### Format comparison

| Aspect | YAML + CEL | Rego | 관찰 |
|---|---|---|---|
| V (v1, v2) | 100%, 100% | 100%, 100% | 차이 없음. 둘 다 catalog에 타입 규칙(int/double, 필드 목록)을 적어 줬다 |
| C (v1, v2) | 100%, 92.3% | 100%, 92.3% | 차이 없음. 같은 기록에 같은 종류의 규칙을 냈다 |
| FP (v1, v2) | 28.6%, 14.3% | 20.0%, 33.3% | 실행 간 변동이 형식 간 차이보다 크다 |
| 규칙 크기 중앙값 (v1, 메타 제외) | 15줄, 536자 | 17줄, 508자 | 비슷하다 |
| 타입 검사기 | protobuf descriptor를 JSON Schema에서 만들어야 했다(`check.py` 약 50줄). 이후 오류는 정확하다: `undefined field 'memory_limit' not found in struct` | `opa check -s schema.json` 한 줄. 오류에 후보 필드 목록이 나온다(`want (one of): [...]`) | Rego 쪽이 바로 쓸 수 있다. 재시도 피드백용 오류 품질은 둘 다 좋다 |
| Guard 평가 | 표본마다 식 평가 | 표본 묶음을 `with input as`로 평가. 이 문법에서 검증기 버그를 한 번 냈다 | 하네스 작성 난이도는 CEL이 낮았다 |
| 승인자 가독성 | 검증식 하나에 메시지 하나. 허용 조건을 직접 적는다 | `deny` 규칙 여러 개의 OR, 각 규칙 안은 AND. 금지 조건을 적는다. `not`은 "정의되지 않음"도 참이다 | 아래 예에서 차이가 보인다 |

같은 사고(INC-18)에 대한 두 형식의 v1 제안이다. 둘 다 V, C, FP를 통과했다.

```yaml
# YAML + CEL (CEL INC-18, v1)
apiVersion: ratchet/v0
kind: Gate
metadata:
  title: Deny privileged containers and writable host-root/system bind mounts for app deploys
  template: custom
spec:
  mode: enforce
  requiresFacts: []
  match: "!container.platform"
  validations:
    - expression: "!container.privileged"
      message: "Privileged containers are not allowed for app deploys."
    - expression: >
        container.mounts.all(m, m.type != 'bind' || m.read_only ||
          !(m.source == '/' || m.source == '/root' || m.source.startsWith('/root/') ||
            m.source == '/etc' || m.source.startsWith('/etc/') ||
            m.source == '/home' || m.source.startsWith('/home/') ||
            m.source == '/boot' || m.source.startsWith('/boot/') ||
            m.source == '/usr' || m.source.startsWith('/usr/')))
      message: "Writable bind mounts of the host root or system directories (/, /root, /etc, /home, /boot, /usr) are not allowed."
  fixHint: "Drop privileged: true and use named volumes or narrow, read-only bind mounts. If a container really needs host access, have an operator run it as a platform container."
```

```rego
# Rego (Rego INC-18, v1)
package ratchet.proposal

import rego.v1

meta := {
	"kind": "Gate",
	"title": "Deny privileged app containers and writable bind mounts of host root or system paths",
	"template": "custom",
	"mode": "enforce",
	"requires_facts": [],
	"for_seconds": 0,
	"action": {"name": "", "params": {}},
}

sensitive_paths := {"/", "/root", "/root/.ssh", "/etc", "/etc/ssh", "/etc/systemd", "/boot", "/usr", "/bin", "/sbin", "/lib", "/var", "/home"}

deny contains msg if {
	not input.container.platform
	input.container.privileged
	msg := sprintf("Container %s requests privileged mode, which is not allowed for app containers.", [input.container.name])
}

deny contains msg if {
	not input.container.platform
	some m in input.container.mounts
	m.type == "bind"
	m.source in sensitive_paths
	not m.read_only
	msg := sprintf("Container %s bind-mounts host path %s read-write; host system paths may not be mounted writable.", [input.container.name, m.source])
}
```

두 규칙은 V, C, FP로는 같지만 의미가 다르다. CEL 판은 `startsWith`로 하위 경로(`/etc/cron.d`, `/root/.ssh`)를 막는다. Rego 판은 집합의 정확 일치라 `/etc/cron.d`나 `/home/debian/.ssh`의 쓰기 mount를 통과시킨다. 반대로 Rego 판은 `/var`, `/bin`, `/lib`를 더 막는다. 세 지표는 이 차이를 잡지 못한다. 사고 기록에도 정상 기록에도 그런 mount가 없기 때문이다. 이 차이는 승인 화면에서 사람이 읽어야 잡힌다. 이 예에서는 YAML + CEL 쪽이 "무엇이 허용되는가"를 한 식에서 보여 주고 메시지가 식 바로 옆에 있어 승인자가 범위를 확인하기 쉽다고 판단한다. 다만 이것은 작성자 1인의 판단이고, 승인자 가독성을 사람으로 측정하지는 않았다.

**추천.** 이번 측정은 형식 선택의 근거를 주지 않는다. 그래서 10의 선택(YAML + CEL envelope)을 유지한다. 이유는 (1) 승인자가 검증식과 메시지를 한 단위로 읽는다, (2) Guard 시간 조건(`for`)과 action이 envelope에 들어가 Rego의 `meta` 객체 관례보다 강제하기 쉽다, (3) 하네스에서 Guard 평가가 단순하다, 이다. FP를 낮추는 데는 형식보다 10의 V4 처리(오탐이 있으면 compliance debt로 보이고 mode를 낮춤)와 정상 코퍼스의 품질이 더 중요하다 `[INFERENCE]`.

## What this cannot answer

- 실제 사고 telemetry에서의 V, C, FP. 기록은 포럼 글의 재구성이고 지표 곡선, 시각, 크기 대부분이 합성이다. 재구성 결함 하나(Traefik label)가 규칙 내용과 C, FP를 바꿨다. 남은 결함이 더 있을 수 있다.
- 표본 밖 재생. 규칙은 피해 시각이 보이는 같은 기록에서 만들어지고 같은 기록으로 채점된다. 피해 1–4분 전에 걸리는 Guard(INC-06, INC-07)는 합성 곡선의 해상도에 맞춘 값이다. 실제 메모리 폭주가 이 속도로 진행하는지는 모른다.
- 실제 정상 배포 분포. FP는 정상 코퍼스 가정에 따라 7%–33%로 움직였다.
- 발화가 피해를 실제로 막는지. C는 발화 시각만 본다. `open_incident`나 `request_approval`은 사람이 반응해야 효과가 있고, `prune_build_cache`가 INC-02의 buildx state를 실제로 지우는지도 재생하지 않았다.
- 다른 모델, 더 작은 모델, 재시도(10의 V1 실패 시 오류 피드백 최대 2회)의 효과. 이번 모델에서는 V 실패가 없어 재시도를 시험할 수 없었다.
- 10의 "template 선택 + parameter만" 방식의 정확도. 이번에는 CEL을 직접 쓰게 했다.
- 승인자 가독성. 사람 대상 측정이 없다.

## Unverified

- `rule_preventable` 라벨과 `causal_containers`는 1인 판단이다. INC-06은 경계 사례로 표시했다. 다르게 라벨하면 C의 분모가 바뀐다.
- 모델 이름은 `completion` 호출 기록(`attempts`)에 남은 값이다. provider 쪽 실제 버전은 확인하지 않았다.
- CEL `int`와 `double` 비교를 거부하는 동작은 `cel-expr-python`과 `cel-python`에서 확인했다. Go 구현 `cel-go`의 기본 동작과 옵션은 확인하지 않았다.
- Dokploy v0.29.13(INC-17 당시)이 `traefik.docker.network` label을 썼는지는 현재 소스에서 추론했다. 해당 버전 소스는 확인하지 않았다.
- INC-16의 domain 추가는 Dokploy에서 Traefik 파일 설정으로 반영되므로 Docker authz가 아니라 플랫폼 경로(10의 E1)에서만 Gate가 걸린다. 기록은 이를 create 요청의 route로 정규화했다.
- INC-19는 배포 자체가 가상이다. 보고자는 template을 읽고 위험을 보고했다.
- 정상 코퍼스의 가정 표(데이터 서버, LAN 서버, 빌드 중 메모리 하락, 한도 비율)는 실측 분포가 아니다.

## Sources

1. [11-validation-criteria.md](11-validation-criteria.md) — H-method-llm 지표와 판정 문턱
2. [10-ratchet-design.md](10-ratchet-design.md) — rule envelope, template, V1–V6, Coolify 기본값 근거 [12][13]
3. [06-incident-taxonomy.md](06-incident-taxonomy.md) — 사고 표본
4. [07-ops-harness-design.md](07-ops-harness-design.md) — action tier T0–T3
5. 사고 원문 20건 (2026-12-06 `gh api`로 수집, `validation-data/rules/sources/`): Dokploy/dokploy [#5112](https://github.com/Dokploy/dokploy/issues/5112), [#3492](https://github.com/Dokploy/dokploy/discussions/3492), [#2789](https://github.com/Dokploy/dokploy/discussions/2789), [#3023](https://github.com/Dokploy/dokploy/discussions/3023), [#3724](https://github.com/Dokploy/dokploy/issues/3724), [#5074](https://github.com/Dokploy/dokploy/issues/5074), [#5156](https://github.com/Dokploy/dokploy/issues/5156), [#6179](https://github.com/Dokploy/dokploy/issues/6179); coollabsio/coolify [#10766](https://github.com/coollabsio/coolify/discussions/10766), [#7270](https://github.com/coollabsio/coolify/issues/7270), [#10626](https://github.com/coollabsio/coolify/issues/10626), [#6656](https://github.com/coollabsio/coolify/issues/6656), [#12412](https://github.com/coollabsio/coolify/issues/12412), [#12408](https://github.com/coollabsio/coolify/issues/12408), [#11257](https://github.com/coollabsio/coolify/discussions/11257), [#12699](https://github.com/coollabsio/coolify/issues/12699); dokku/dokku [#6882](https://github.com/dokku/dokku/discussions/6882), [#5552](https://github.com/dokku/dokku/discussions/5552); caprover/caprover [#1465](https://github.com/caprover/caprover/discussions/1465), [#2357](https://github.com/caprover/caprover/discussions/2357)
6. cel-expr-python 0.1.4 (CEL C++ runtime wrapper) — https://pypi.org/project/cel-expr-python/ , https://github.com/cel-expr/cel-python
7. cel-python 0.5.0 (pure Python CEL) — https://pypi.org/project/cel-python/
8. Open Policy Agent 1.23.0, Docker image `openpolicyagent/opa:latest` (build 2026-11-26) — https://hub.docker.com/r/openpolicyagent/opa , https://github.com/open-policy-agent/opa
9. Coolify `bootstrap/helpers/parsers.php` `addTraefikDockerNetworkLabel`, commit `1c25b58` (2026-08-15, v4.4.7 이후 포함) — https://github.com/coollabsio/coolify/blob/main/bootstrap/helpers/parsers.php
10. Dokploy `packages/server/src/utils/docker/domain.ts` (`traefik.docker.network`) — https://github.com/Dokploy/dokploy/blob/canary/packages/server/src/utils/docker/domain.ts
11. 이 검증의 코드와 데이터: `validation-data/rules/` — `build_records.py`, `propose.py`, `check.py`, `analyze.py`, `schema/`, `records/` (manifest sha256 `43e0fc420652078e9ef1b84cc5fad12eebca972d6ed87d6e25395ce5dcdb56a9`), `records-v2/` (`e2a4f8f0d2c239241c1295602a83b30a6be8046f55ae8858cc53500b42a6ee82`), `proposals/`, `proposals-v2/`, `results/`, `results-v2/`, `results-v1rules-on-v2records/`
