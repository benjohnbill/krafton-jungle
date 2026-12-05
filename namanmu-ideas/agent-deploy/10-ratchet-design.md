---
scope: 나만무 아이디어 조사 3차 Q10 — 사고가 날 때마다 강해지는 서버(ratchet)의 구체 설계
role: 07의 운영 하네스(M1–M9, N1) 위에 규칙 모델, 승격 파이프라인, 규칙 생명주기, 사용자 표면, 공유 규칙 팩(간단히), 5주 범위와 데모 루프를 정한다
updated: 2026-12-06
sources_checked: 2026-12-06
---

# Q10: Ratchet design

## Summary

- **판정: 5주 안에 만들 수 있다. 단, 07의 범위를 줄여야 하고 핵심은 "LLM이 규칙을 쓴다"가 아니라 "서버가 규칙을 모든 배포 경로에 강제한다"이다.** 07의 N1(Promotion, Nice 0.5–1 pw)을 제품의 중심으로 올리면 Ops-on-Coolify와 합쳐 약 12.5–18.5 pw가 된다. 07의 M2·M4를 규칙 엔진에 흡수하고, M8(verification contract)과 GitHub issue 인계를 Nice로 내리고, H1-ops의 자체 Stage 1 엔진을 포기해야 15 pw 근처에 맞는다 `[INFERENCE]`.
- **"모든 배포 경로"의 실제 강제 지점은 Docker Engine authorization plugin이다.** Docker daemon은 HTTP API 요청마다 plugin에 허용/거부를 묻고, 모든 plugin이 허용해야 요청이 처리된다 [6]. 그래서 Coolify UI, Coolify API, git webhook, Coolify MCP, 사람의 `docker run` 중 무엇으로 배포해도 `POST /containers/create`에서 규칙이 걸린다 `[INFERENCE]`. OPA가 같은 구조의 `opa-docker-authz`를 이미 유지한다 [7]. 대가는 fail-closed다. plugin이 오류를 내면 daemon이 요청을 거부한다 [6]. plugin은 create·update만 평가하고 나머지는 바로 허용하는 작은 독립 프로세스로 둔다.
- **규칙 형식: 작은 YAML envelope + CEL 식 + 고정 action catalog.** LLM은 먼저 규칙 template을 고르고 parameter를 채운다. 자유 CEL은 Nice다. CEL은 선형 시간에 평가되고, mutation이 없고, Turing-complete가 아니다 [22]. 그래서 공유 팩으로 남의 규칙을 받아도 임의 코드를 실행하지 않는다. Rego는 생태계가 가장 크지만, LLM 파이프라인 연구에서도 positive test 통과율이 82.2%에 그친다 [27]. 사람이 읽기도 어렵다. Kyverno ValidatingPolicy는 YAML+CEL에 Audit/Deny가 있어 형태가 가장 가깝다. 하지만 JSON payload는 CLI로만 평가하고 Engine SDK는 아직 "planned"다 [18]. 그래서 envelope 모양만 빌린다.
- **승격 파이프라인에서 LLM은 한 곳에만 있다.** 사고 기록을 읽고 template과 parameter, 근거 문장을 structured output으로 낸다 [29]. 그 뒤는 모두 결정적이다: schema·CEL 타입 검사, catalog 검사, **replay**(이 사고의 기록된 입력에 규칙이 걸리는가, 몇 분 먼저 걸리는가), **false-positive backtest**(지난 30일 정상 배포와 현재 LKG 중 몇 개를 막는가), 충돌 검사, audit 모드, 사람 승인(URL mode 페이지 [30]), enforce.
- **ratchet 불변식: 강제되는 규칙 집합은 사람의 승인으로만 바뀐다.** 규칙 추가뿐 아니라 끄기, 완화, 예외(override)도 URL mode 승인 페이지를 거친다. 어떤 에이전트든 규칙을 *제안*할 수는 있지만 *강제·완화*는 못 한다. Claude Code hook도 tool call을 막을 수 있지만 그 세션 안에서만 막는다 [31]. 서버 쪽 규칙은 배포 주체와 무관하게 걸린다.
- **사용자에게 보이는 "나아짐"은 세 가지 숫자로 보여 준다: 규칙이 막은 배포 수, 같은 유형 사고의 재발 수(목표 0), 사람이 override한 수(오탐 신호).** "막은 사고 수"라는 표현은 쓰지 않는다. 막힌 배포가 실제로 사고를 냈을지는 알 수 없기 때문이다. 표면은 MCP resource(사용자 에이전트가 "왜 막혔나"를 묻는 곳), 주간 Markdown 보고서, 승인 페이지에 붙은 규칙 이력 화면이다.
- **추천 데모: 메모리 한도 없는 앱이 이웃 앱을 굶긴 사고 → "앱 컨테이너는 메모리 한도 필수" 규칙.** Coolify의 앱 메모리 한도 기본값은 `'0'`(무제한)이다 [13]. 규칙의 parameter(권장 한도)가 사고 데이터(관측 RSS)에서 나오므로 "사고에서 배운 규칙"이 자연스럽다. 측정 결과: 같은 결함을 두 번 주입했을 때 첫 회에는 이웃 앱이 느려지거나 죽고, 둘째 회에는 결함 앱만 자기 한도 안에서 OOM 재시작한다. 두 번째 배포는 MCP 경로와 Coolify UI 경로 모두에서 1초 안에 거부된다 `[INFERENCE]`. 빈도가 가장 높은 유형(인증서, 06에서 S3 293건)은 대안 데모 B(도메인 HTTP-01 사전 검사)로 둔다.

## 1. Building blocks from 07

07의 부품이 ratchet에서 어떻게 바뀌는지 먼저 정리한다 [1].

| 07 component | Ratchet에서의 역할 | 변화 |
|---|---|---|
| M1 Deploy record, queue, LKG | replay의 입력 저장소. deploy마다 **정규화된 container spec**과 그때의 규칙 집합 hash를 추가로 남긴다 | 확장 |
| M2 Pre-deploy gates G1–G6 | 하드코딩한 검사 대신 `Gate` 규칙으로 바꾼다. 기본 규칙 집합(default pack)이 된다 | **R1·R4로 흡수** |
| M3 Event watcher, signal, correlator | `Guard` 규칙의 입력 스트림. 10초 간격 지표 표본(디스크, 메모리, 컨테이너 RSS)을 7일 보관해 replay에 쓴다 | 확장 |
| M4 결정적 remediation | 하드코딩한 규칙 대신 `Guard` 규칙 + catalog action으로 바꾼다 | **R3로 흡수** |
| M5 Action catalog, policy, 승인 페이지 | 규칙이 부를 수 있는 action의 상한이자 규칙 승인 페이지 | 재사용 |
| M6 LLM 진단·보고서 | 보고서와 규칙 제안이 같은 입력 묶음을 쓴다. 호출 1–2회로 줄인다 | 축소 |
| M7 인계 (GitHub issue + MCP) | MCP resource는 규칙 표면과 합친다. GitHub issue는 Nice | 축소 |
| M8 Verification contract | `Probe` 규칙의 한 종류로 본다. 5주에는 health 검사만 | **Nice로 하향** |
| M9 장애 주입 앱, 측정 | 데모 A용 메모리 누수 앱과 부하 생성기 | 교체 |
| N1 Promotion | **제품의 중심** | **Must로 상향** |

07의 Layer 5 promotion 정의("같은 유형의 사고가 반복되면 LLM이 어느 위 계층에서 막을지 제안하고, 사람이 승인하면 Layer 1–3에 들어간다")를 그대로 따른다 [1]. 다만 "반복되면"을 "한 번이라도 나면"으로 바꾼다. 첫 사고에서 규칙을 audit 모드로 만들어 두면 반복을 기다리지 않아도 된다 `[INFERENCE]`.

## 2. Rule model

### 2.1 What a rule is

규칙은 "어떤 입력에서, 어떤 조건이면, 어떤 결정적 결과를 낸다"를 적은 데이터다. 코드는 아니다. 종류는 넷이다.

| Kind | 평가 시점 | 입력 | 결과 | Pyramid layer [5] | 예 |
|---|---|---|---|---|---|
| `Gate` | 배포 전. MCP 배포 도구 + Docker authz의 `containers/create`·`containers/{id}/update` | 정규화된 container spec, host facts, deploy context | allow / warn / deny + 고치는 방법 | Static analysis | 메모리 한도 필수, healthcheck 필수, 새 도메인의 DNS 검사 |
| `Guard` | 상시 | M3 signal 스트림과 지표 창(window) | catalog action 1개 (T0–T1만, T2는 승인 요청) | Verification (runtime) | 디스크 80% 5분 지속 → build cache 정리 |
| `Probe` | 주기 실행 | 플랫폼이 실행하는 검사(TLS, HTTP, 프록시 API) | signal 발생 → Guard가 받는다 | Verification | 인증서 남은 일수, 모든 route 응답 |
| `Baseline` | 주기 실행(drift 감지) | 호스트·daemon 설정 | 위반 보고 + T2 수정 제안 | Codebase (플랫폼 기본값) | daemon 기본 로그 회전 |

설계 결정:

- **Gate는 거부만 한다. 고치지 않는다.** Docker authz plugin의 응답은 `Allow`, `Msg`, `Err`뿐이라 요청을 바꿀 수 없다 [6]. 그래서 수정은 오류 메시지(`fixHint`)를 받은 배포 주체가 한다. Tan이 말한 "helpful lint error"의 운영판이다 [5]. 사용자의 코딩 에이전트가 오류를 읽고 Compose를 고쳐 다시 배포한다.
- **CEL 식은 순수 함수다. I/O는 fact provider가 한다.** DNS 조회나 외부에서의 80번 포트 도달 확인처럼 네트워크가 필요한 값은 규칙이 `requiresFacts`로 선언한다. 엔진은 그 값을 미리 계산해 `facts`로 넘긴다. 그래야 replay가 같은 입력으로 같은 결과를 낸다 `[INFERENCE]`.
- **Guard의 시간 조건은 Prometheus 문법을 빌린다.** `for`(조건이 이 시간 동안 유지되어야 발화)와 창 안의 횟수다. Prometheus는 `for` 동안 조건이 계속 참인지 매 평가마다 확인하고, 그 전에는 pending 상태로 둔다 [26].
- **action은 규칙 안에 쓰지 않고 catalog 이름으로 참조한다.** 07의 tier(T0 read-only, T1 reversible, T2 승인 필요, T3 금지)를 그대로 쓴다 [1]. 규칙은 T3을 부를 수 없고, T2는 "승인 요청 생성"으로만 부른다. 공유 팩의 규칙도 이 상한을 넘지 못한다.

### 2.2 Normalized input schema

규칙은 Compose 파일이나 Docker API body를 직접 보지 않는다. 엔진이 두 경로의 입력을 같은 모양으로 정규화한다. 그래서 규칙을 한 번 쓰면 MCP 경로와 Docker authz 경로에서 같이 동작한다.

| Path | 원본 | 정규화 방법 |
|---|---|---|
| MCP 배포 도구 (이른 gate, 풍부한 문맥) | Compose | `docker compose config`로 canonical form을 만든 뒤 서비스별 spec 추출 [1] |
| Docker authz (늦은 gate, 모든 경로) | `POST /containers/create` JSON body | `HostConfig.Memory`(바이트, 기본 0) [9], `HostConfig.LogConfig`, `HostConfig.Privileged`, `HostConfig.Binds`/`Mounts`, `Config.Healthcheck`, `Config.Labels`에서 추출 [9] |

| Field | 뜻 |
|---|---|
| `container.app`, `container.platform` | 앱 식별자(Coolify label), 플랫폼 자체 컨테이너 여부(Coolify, proxy, harness는 `true`) |
| `container.image`, `container.image_digest` | 이미지와 digest |
| `container.memory_bytes` | 0이면 무제한 |
| `container.log.driver`, `container.log.effective_max_size_bytes` | daemon 기본값까지 반영한 실제 회전 크기. 0이면 무제한 |
| `container.healthcheck.defined` | `HEALTHCHECK`가 있고 `NONE`이 아닌가 |
| `container.privileged`, `container.mounts[]` | 07 Layer 1 금지 항목 검사용 |
| `container.routes[]` | Traefik label에서 뽑은 `host`, `tls`, `certresolver` |
| `deploy.path` | `mcp` / `docker-api` |
| `deploy.recreates_verified` | 이 spec이 이전에 verified된 deploy와 같은가(롤백 판별) |
| `app.peak_rss_bytes_7d` | M3 표본에서 계산한 7일 최대 RSS |
| `host.mem_total_bytes`, `host.public_ips`, `host.daemon.*` | 호스트 사실 |
| `facts.*` | `requiresFacts`로 요청한 외부 사실(DNS 등) |

`effective_max_size_bytes`가 필요한 이유: daemon의 `log-opts` 기본값은 **새로 만드는 컨테이너에만** 적용되고 기존 컨테이너는 바뀌지 않는다 [10]. create body에 `LogConfig`가 비어 있어도 daemon 기본값이 있으면 회전된다. 그래서 body만 보면 오탐이 난다 `[INFERENCE]`.

### 2.3 Format options

| Option | LLM이 생성 | 사람이 읽기 | 엔진 내장 (Go / TS) | 공유 팩 안전성 | Guard(시간 창) 적합 | 테스트·replay 도구 | 5주 비용 |
|---|---|---|---|---|---|---|---|
| OPA/Rego | 가능하나 까다롭다. 전체 파이프라인(schema 검증, lint, compile, 자동 테스트)을 붙인 Prose2Policy도 compile 95.3%, positive test 82.2% [27]. Rego 수리 전용 벤치마크와 multi-agent 연구가 따로 있을 정도다 [28] | 낮음. declarative semantics | Go 라이브러리. JS는 `npm-opa-wasm` [14] | 좋음(sandbox) | 상태가 없어 창 집계는 밖에서 | `opa test`. Docker authz용 `opa-docker-authz` v0.11 (2026-10-06) [7] | 중간–높음. 팀이 Rego를 배워야 한다 |
| Conftest | Rego와 같다 | Rego와 같다 | CLI. `deny`/`warn`/`violation` 규칙, Dockerfile 등 여러 형식 파싱 [15] | 좋음 | 해당 없음(파일 검사 전용) | `conftest test` | 낮음. 단 배포 전 파일 검사만 덮는다 |
| Kyverno ValidatingPolicy (`evaluation.mode: JSON`) | YAML + CEL이라 쉬운 편 | 좋음. 다만 Kubernetes 모양 필드가 많다 | Go. JSON payload는 Kyverno CLI(`kyverno apply --json`)로 평가하고 Engine SDK는 "planned" [18][19]. CLI의 `--audit-warn`은 ValidatingPolicy에 "currently has no effect" [19] | 좋음 | 해당 없음 | Kyverno CLI, Chainsaw [18] | 중간. 배포마다 CLI 호출 지연과 Kubernetes 개념 부담. 이전 범용 도구 `kyverno-json`은 archived이고 JMESPath 방식은 deprecated [20] |
| **CEL + 작은 YAML envelope (선택)** | 쉬운 편. Kubernetes ValidatingAdmissionPolicy가 쓰는 식 언어라 공개 예제가 많다 [21] `[INFERENCE]` | 좋음. 식이 C/JS 문법과 비슷하다 [22] | Go `cel-go` v0.33.4 [23], TS `@marcbachmann/cel-js` 8.0.0(MIT, 무의존, 타입 검사 환경 지원) [24] | 좋음. 선형 시간, 부작용 없음, Turing-complete 아님 [22] | envelope에 `for`·`window`를 둔다 | 직접 만든다(작다) | 낮음–중간 |
| 순수 YAML DSL (template + parameter만) | 가장 쉽다. schema가 출력을 강제한다 [29] | 가장 좋다 | 언어 무관 | 가장 좋다 | template별 구현 | template별 테스트 | 낮음. 단 template 밖의 새 조건을 못 쓴다 |
| 코드 plugin (TS/Go 함수) | LLM이 가장 잘 쓴다 | 규칙이 늘면 읽기 어렵다 | 그대로 | **나쁘다.** 공유 팩이 Docker 권한을 가진 프로세스 안에서 임의 코드를 실행한다 | 자유 | 단위 테스트 | 낮음. 그러나 공유 팩 구상과 충돌한다 |

**선택: template 우선 + CEL escape hatch** `[INFERENCE]`.

1. 5주 Must에서는 **template 5–6개**를 둔다. LLM은 template을 고르고 parameter와 메시지를 채운다. 출력은 JSON schema로 강제된다(Claude structured outputs는 constrained decoding으로 schema 준수를 보장한다 [29]).
2. template은 내부적으로 CEL 식으로 펼쳐진다. 사람이 승인 화면에서 보는 것은 펼쳐진 YAML이다.
3. Nice: template에 없는 조건은 LLM이 CEL을 직접 쓴다. 같은 검증 파이프라인(타입 검사, replay, backtest)을 통과해야 한다.
4. envelope 모양은 Kyverno ValidatingPolicy의 `validations[].expression`/`message`/`messageExpression`, `validationActions`(Deny/Audit/Warn) [18], Falco의 `desc`/`priority`/`tags` [25], Prometheus의 `for` [26]에서 빌린다. 익숙한 모양이라 사람과 LLM 모두 읽기 쉽고, 나중에 Kyverno 형식으로 내보내는 길도 열어 둔다.
5. 구현 언어: authz plugin은 Go가 자연스럽다. Docker가 `go-plugins-helpers`에 `authorization` 패키지를 둔다 [8]. 하네스 전체를 TS로 쓰면 plugin만 Go로 두고 `cel-go`를 쓴다. 이때 TS 쪽 검증기는 `cel-js`를 쓴다. 두 구현의 결과가 다를 수 있으므로 replay는 plugin과 같은 엔진으로 돌린다 `[INFERENCE]`.

### 2.4 Rule envelope

`apiVersion` 값은 이름이 정해지지 않아 쓴 자리표시자다.

```yaml
apiVersion: ratchet/v0
kind: Gate                       # Gate | Guard | Probe | Baseline
metadata:
  id: R-0012                     # 안정 ID. 내용이 바뀌면 revision만 오른다
  revision: 1
  title: App containers must have a memory limit
  template: require-memory-limit # template에서 왔으면 이름, 자유 CEL이면 생략
  tags: [oom, noisy-neighbor]
  origin:                        # provenance. 공유 팩에서 왔으면 pack 이름과 버전
    incident: INC-0042
    proposer: llm                # llm | human | agent:<name> | pack:<name>@<ver>
    approvedBy: owner
    approvedAt: 2026-12-06T09:12:00Z
spec:
  mode: enforce                  # off | audit | warn | enforce
  match: "!container.platform"
  validations:
    - expression: "container.memory_bytes > 0"
      message: "Memory limit is missing. In INC-0042, app 'leaky' grew to 1.7 GiB and starved 'blog'."
    - expression: "container.memory_bytes <= host.mem_total_bytes / 2"
      message: "Memory limit is above 50% of host RAM."
  fixHintExpression: >
    "Set limits.memory in Coolify (Resource Limits) or deploy.resources.limits.memory in compose. "
    + "Suggested: " + string(app.peak_rss_bytes_7d * 3 / 2 / 1048576) + "Mi"
  grandfather: verified-deploys  # 이전에 verified된 spec을 다시 만드는 롤백은 허용
  reviewAfter: 90d
```

### 2.5 Example rules derived from incident types in 06

| # | 사고 유형 (06) [2] | 빈도 신호 [2] | 사고에서 나온 규칙 | Kind | 결정적 결과 | 비고 |
|---|---|---|---|---|---|---|
| 1 | OOM: 앱 메모리 누수·폭주 (B) | S3 memory 23, S1 2/23 | `R-0012` 앱 컨테이너 메모리 한도 필수, 상한은 호스트 RAM의 50%. 권장값은 관측 peak RSS × 1.5 + `R-0013` 같은 deploy에서 `oom` 1시간 2회 → probation 중이면 LKG 롤백, 아니면 재시작 후 freeze | Gate + Guard | create 거부 / T1 롤백·재시작 | **데모 A.** Coolify 기본 한도 `'0'` [13]. Docker의 `Memory` 기본값 0 [9] |
| 2 | Disk full: 로그 (A) | S3 disk 25, S1 3/23 | `R-0003` daemon 기본 로그 회전(Baseline, 위반 시 T2 수정 제안) + `R-0004` 실제 회전 크기 0인 컨테이너 거부(Gate) + `R-0005` 디스크 80%가 5분 지속되면 build cache·dangling image 정리, 90%면 새 배포 freeze(Guard) | Baseline + Gate + Guard | 거부 / T1 정리 / T2 제안 | json-file `max-size` 기본값은 -1(무제한) [10]. Coolify 설치 스크립트는 `max-size: 10m, max-file: 3`을 넣지만 **실행 중 컨테이너가 있거나 네트워크 pool이 이미 있으면 건너뛴다** [12]. 이미 Docker를 쓰던 서버에 Coolify를 깔면 회전이 없을 수 있다 `[INFERENCE]`. 정리는 volume을 제외하고 LKG 이미지를 보호한다 [1] |
| 3 | Proxy 502: 생성된 설정 오류 (플랫폼 결함, A) | S3 proxy 129. S2 플랫폼 결함 예: 빈 `routers: {}`가 모든 라우팅을 멈춤 [2] | `R-0021` 프록시 설정이 바뀐 직후 Traefik router 수가 절반 아래로 줄었는데 앱 변경이 없으면 직전 설정으로 복구하고 reload. 이어서 모든 route를 probe | Guard + Probe | T1 설정 복구 | router 목록과 오류는 Traefik API `/api/http/routers`, `/api/rawdata`로 읽는다 [33]. 공유 팩 후보 1순위(플랫폼 결함은 모든 사용자에게 같다) |
| 4 | Cert expiry / ACME failure (A/C) | S3 cert 293(2위) | `R-0030` 6시간마다 각 route의 TLS 검사. 남은 일수가 14일 미만이거나 기본(self-signed) 인증서면 signal 발생. 이를 받은 Guard가 프록시 재시작 1회(T1)를 하고 알린다 + `R-0031` 새 도메인을 붙이는 배포는 DNS가 이 서버 IP를 가리키고 외부에서 80번 포트가 열려 있어야 허용 | Probe + Guard + Gate | 거부 / T1 재시작 | HTTP-01은 80번 포트에서만 된다 [34]. Let's Encrypt 만료 메일 종료(2025-06-04)와 64일 인증서(2027-02-10부터) [2]. 14일은 예시 값이다. 갱신 시점 제안 표준(ARI)이 RFC 9773으로 있다 [35]. **데모 B** |
| 5 | Crash loop after deploy (B) | S1 배포 2/90, 운영 0/23, S3 55 | `R-0040` 배포 후 24시간 안에 exit≠0 `die`가 10분에 3회 → LKG 롤백(마이그레이션을 실행한 배포면 승인 요청) + `R-0041` route가 있는 앱은 healthcheck 필수 + 이 앱의 probation을 30분에서 24시간으로 늘림 | Guard + Gate | T1 롤백 / 거부 | 롤백은 DB schema를 되돌리지 못한다 [2]. 실패 이미지 digest를 거부 목록에 넣는 규칙은 같은 digest 재배포만 막아서 약하다 |

규칙 4의 `R-0031`을 펼친 모양이다.

```yaml
apiVersion: ratchet/v0
kind: Gate
metadata:
  id: R-0031
  revision: 1
  title: A new TLS domain must pass HTTP-01 preflight
  template: domain-preflight
  origin: { incident: INC-0051, proposer: llm }
spec:
  mode: audit
  requiresFacts: [dns, http01_reachable]
  match: >
    container.routes.exists(r, r.tls && r.certresolver != "" && !(r.host in deploy.known_hosts))
  validations:
    - expression: >
        container.routes.all(r, !r.tls || r.host in deploy.known_hosts ||
          facts.dns[r.host].exists(ip, ip in host.public_ips))
      message: "DNS for the new domain does not point to this server. ACME HTTP-01 will fail silently."
    - expression: "facts.http01_reachable"
      message: "Port 80 is not reachable from outside. HTTP-01 works only on port 80."
```

`facts.http01_reachable`는 서버 안에서 확인할 수 없다. 외부 지점에서 요청해야 한다. 5주 범위에서는 DNS 검사만 Must로 두고 외부 도달 검사는 Nice로 둔다 `[INFERENCE]`.

## 3. Enforcement points

"어떤 에이전트나 사람이 배포하든"을 실제로 지키는 자리를 고른다.

| Option | 덮는 배포 경로 | 약점 | 판정 |
|---|---|---|---|
| E1 플랫폼 MCP/API 배포 도구의 gate | 우리 MCP와 API만 | Coolify UI, git webhook, Coolify MCP, `docker run`은 우회한다. 07이 지적한 "Coolify MCP `deploy`가 queue를 우회한 버그"와 같은 모양의 구멍이다 [1] | Must. 문맥이 가장 풍부하고(Compose, 빌드 계획) 빌드 전에 거부해 빠르다 |
| **E2 Docker authz plugin** | Docker HTTP API를 쓰는 모든 경로 | plugin이 오류를 내면 daemon이 요청을 거부한다(fail-closed) [6]. gRPC 호출(`POST /grpc` 포함)은 검사하지 않는다 [6]. TLS 없이는 호출자를 구분할 수 없다(`User`가 TLS 인증서 CN에서 온다) [6] | **Must.** ratchet의 차별점이 여기서 나온다 |
| E3 detect-and-revert | Docker `create`/`start` 이벤트를 보고 위반 컨테이너를 멈춤 | 이미 실행된 뒤에 멈춘다. 짧은 시간 동안 위반 컨테이너가 돈다 | E2가 2주차 판정에서 실패할 때의 후퇴 경로 |
| E4 Coolify 내부 hook | Coolify 배포 | 이 조사에서 Coolify에 배포 거부 hook이 있는지 확인하지 않았다 | 조사 안 함 |

E2 설계 `[INFERENCE]`:

| 항목 | 결정 | 근거 |
|---|---|---|
| 평가 대상 | `POST /containers/create`, `POST /containers/{id}/update`만 평가한다. 나머지 요청(`events`, `logs`, `ps` 등)은 body를 보지 않고 바로 허용 | 모든 요청이 plugin을 거친다 [6]. 빠른 경로가 없으면 지연과 장애면이 커진다 |
| 호출자 구분 | 사용자 구분 대신 label로 구분한다. 플랫폼 컨테이너(Coolify, proxy, harness)는 이름·label allowlist | daemon TLS를 켜지 않으면 `User`가 비어 있다 [6] |
| 롤백 허용 | `grandfather: verified-deploys`. create body의 정규화 hash가 verified deploy와 같으면 새 규칙에 걸려도 허용 | 새 규칙이 LKG 재생성을 막으면 롤백이 실패한다 |
| fail-closed 대비 | plugin은 DB나 네트워크에 의존하지 않는 독립 프로세스다(systemd, 재시작 정책). 승인된 규칙 집합을 컴파일된 파일 snapshot으로 읽는다. 평가 오류는 "이 규칙 skip + 기록"으로 처리하고, plugin 자체의 오류만 daemon에 오류로 돌려준다. 끄는 절차(`daemon.json`에서 제거 후 설정 reload 또는 daemon 재시작)를 runbook에 둔다 | daemon은 plugin 오류를 거부로 처리한다 [6]. 같은 문서가 "plugin을 추가하려면 daemon 재시작이 필요하다"와 "daemon 재시작 없이 불러올 수 있다(dockerd 설정 reload)"를 함께 쓴다 [6]. 어느 쪽인지는 실측해야 한다. 재시작이면 실행 중 컨테이너가 영향을 받으므로 설치 시점에 한 번만 한다 `[INFERENCE]` |
| 오류 메시지 | `Msg`에 `R-0012: <message> Fix: <fixHint>`를 넣는다. Coolify 배포 로그에 그대로 보인다 | 거부 시 `Msg`가 client에 돌아간다 [6] |
| 범위 밖 | 빌드(BuildKit gRPC), 이미지 pull | gRPC는 authz 대상이 아니다 [6]. ratchet은 "무엇이 실행되는가"만 강제한다 |

Coolify가 로컬 서버에도 SSH로 `docker` CLI를 실행하므로 모든 Coolify 배포가 Docker HTTP API를 거쳐 E2에 걸린다고 추정한다. 실측하지 않았다 `[INFERENCE]`.

## 4. Promotion pipeline

### 4.1 Flow

```text
Incident closed (M3/M4: mitigated, report draft)
        │
        ▼
[P1] Evidence bundle (deterministic)
     incident timeline, signals, actions; container specs of involved apps;
     LKG..suspect deploy diff; metric window; host facts; incident class (06 taxonomy);
     existing rule set; template catalog + input schema
        │
        ▼
[P2] Proposer (LLM, structured output)  ──► 0..2 RuleProposal
     { template | cel, params, kind, mode_suggestion, rationale, expected_hit: signal refs }
        │
        ▼
[P3] Validate (deterministic, all must pass; up to 2 LLM retries with error feedback)
     V1 schema + CEL type check against input schema
     V2 catalog check (T0/T1 only, T2 = approval request, no T3), facts declared
     V3 replay-positive: fires on this incident's recorded input, and before impact
     V4 backtest-negative: verified deploys (30d), current LKGs, healthy metric windows (7d)
     V5 overlap/conflict with existing rules
     V6 fixture pair: minimal bad input denied, minimal good input allowed
        │
        ▼
[P4] Shadow: mode=audit for N days (would-block / would-fire logged, nothing enforced)
        │
        ▼
[P5] Human approval on platform URL page (MCP elicitation URL mode / approval_required + URL)
     shows: YAML, provenance, V3 lead time, V4 hits list, audit results, compliance debt
     choices: enforce / warn / keep audit / reject / edit numeric params (→ re-run P3)
        │
        ▼
[P6] Enforce: rule set revision++, compiled snapshot pushed to authz plugin + guard runner
     every decision logged with rule id + revision + ruleset hash
```

### 4.2 Where the LLM is, what is deterministic

| Step | 담당 | 이유 |
|---|---|---|
| P1 증거 묶기 | 결정적 | 기록에서 모으기만 한다. 앱 로그는 redact하고 신뢰하지 않는 데이터 블록으로 감싼다 [1] |
| P2 template 선택, parameter, 근거 문장 | **LLM** | 사고 서사를 읽고 "어느 층에서 막을지" 고르는 판단 |
| P3 검증 V1–V6 | 결정적 | LLM 출력은 compile 성공만으로 믿을 수 없다. Prose2Policy도 compile 95.3%에 비해 positive test 82.2%다 [27] |
| P4 shadow | 결정적 | 같은 엔진이 `audit` 모드로 평가만 한다. Gatekeeper `dryrun`/`warn` [16], Kubernetes `validationActions: [Audit]` [21]과 같은 단계다 |
| P5 승인 | **사람** | 규칙은 미래의 모든 배포를 바꾼다. 07 tier로는 T2 이상이다 |
| P6 강제 | 결정적 | authz plugin과 guard runner |
| 실패 시 | 결정적 | 검증을 통과한 제안이 없으면 "규칙 없음, 이유"를 보고서에 남긴다. 억지로 규칙을 만들지 않는다 |

**template-first인 이유.** 5주 Must의 사고 유형(메모리, 로그·디스크, 프록시, 인증서, crash)은 06의 분류로 이미 정해져 있다. 그래서 "유형 → template" 대응 자체는 결정적으로 만들 수 있다. LLM이 더하는 값은 세 가지다. (a) 사고 증거에서 parameter 고르기(예: 관측 RSS로 권장 한도), (b) 사람과 에이전트가 읽을 메시지와 근거 쓰기, (c) 06 표에 없는 사고에서 template이나 CEL을 제안하기(Nice). (a)와 (b)만으로도 데모가 성립한다. LLM API가 죽어도 template 대응표가 대신 제안할 수 있다 `[INFERENCE]`.

**Prompt injection 경계.** 사고 증거에는 앱 로그가 들어간다. 공격자는 로그를 조작해 정상 배포를 막는 규칙(가용성 공격)이나 완화 제안을 유도할 수 있다. 막는 방법: 제안은 규칙 추가만 가능하고 완화·삭제는 못 한다. action은 catalog로 제한된다. V4 backtest가 정상 배포를 막는 규칙을 거른다. 마지막은 사람 승인이다 `[INFERENCE]`.

### 4.3 Validation details

| Check | 입력 | 통과 조건 | 실패 시 |
|---|---|---|---|
| V1 parse·type | 규칙 YAML, 입력 schema | YAML schema 통과, 모든 CEL 식이 bool로 타입 검사됨(`cel-go`/`cel-js` 타입 검사 환경 [23][24]) | LLM에 오류 반환, 재시도 |
| V2 catalog | action 이름, tier | T3 없음, T2는 `request_approval`로만 | 거부 |
| V3 replay-positive | **Gate**: 사고 앱의 기록된 container spec + 그때의 host facts. **Guard**: 기록된 signal·지표 스트림을 시간순으로 다시 흘린다 | 반드시 걸린다. Guard는 영향 시각(예: 이웃 앱 p95 악화 시작)보다 먼저 발화해야 한다. **lead time**을 기록한다 | "이 사고를 못 잡는 규칙"이므로 거부 |
| V4 backtest-negative | 지난 30일 verified deploy의 spec, 현재 모든 앱의 LKG spec, 사고가 없던 7일 지표 창 | `enforce` 제안이면 0건이어야 한다. 1건 이상이면 목록을 **compliance debt**로 승인 화면에 보이고 기본 모드를 `warn` 또는 `audit`로 낮춘다 | 모드 하향 또는 거부 |
| V5 overlap·conflict | 기존 규칙 | 같은 template·같은 대상이면 기존 규칙 revision 제안으로 합친다. 같은 대상에 상반된 action이면 거부 | 병합 또는 거부 |
| V6 fixture pair | LLM이 함께 낸 최소 나쁜 입력과 최소 좋은 입력 | 나쁜 것 deny, 좋은 것 allow | 재시도 |

V4가 가장 중요한 점검이다. 데모 A에서 실제로 걸린다. 메모리 한도 규칙은 사고 앱뿐 아니라 한도가 없는 다른 정상 앱(`shop`, `blog`)도 다음 재배포에서 막는다. 이것을 숨기지 않고 "이 규칙을 enforce하면 2개 앱이 다음 배포에서 막힌다. 각 앱의 권장 한도는 다음과 같다"로 보여 주는 것이 승인 화면의 핵심이다. 롤백은 `grandfather`로 계속 허용된다 `[INFERENCE]`.

Probe 규칙은 과거 probe를 다시 실행할 수 없다. 그래서 V3에는 사고 때 저장한 증거(인증서 체인, 응답)를 fixture로 쓰고, V4는 "지금 모든 target에 실행해 정상 target에서 발화하지 않는가"로 대신한다.

### 4.4 Shadow (audit) period

| Kind | 기본 audit 기간 | 근거 |
|---|---|---|
| Gate | 7일 또는 배포 5회 중 늦은 쪽 | 배포가 드문 소형 서버에서는 날짜만으로는 표본이 없다 `[INFERENCE]` |
| Guard | 7일 | 하루·주 주기 부하를 한 번은 본다 `[INFERENCE]` |
| Probe | 2회 주기 | 주기 자체가 길다 |

사람은 승인 화면에서 **fast-track**(audit 생략)을 고를 수 있다. 이 선택은 규칙 기록에 남는다. V4 backtest가 과거 데이터로 audit을 미리 해 본 셈이라 fast-track을 허용한다. 데모는 fast-track을 쓴다.

### 4.5 Approval surface

[02](02-agent-protocols.md)의 결론을 그대로 쓴다 [3]. 승인은 서버가 강제한다. elicitation은 사용자에게 승인을 전달하는 수단이다. 클라이언트가 지원하지 않으면 도구가 `approval_required`와 URL을 돌려준다. 규칙 승인에는 **URL mode만** 쓴다. URL mode에서는 URL 말고 다른 데이터가 client에 노출되지 않는다 [30]. form mode는 Claude Code가 hook으로 자동 응답할 수 있어 승인 강도가 약하다 [3].

| Actor | 할 수 있는 것 |
|---|---|
| 플랫폼 LLM | 제안 |
| 사용자의 코딩 에이전트 (MCP) | 제안(`propose_rule`), 조회(`list_rules`, `explain_block`), override 요청 |
| 사람 (URL 페이지) | enforce, 완화, 끄기, override 승인, 거절 |

## 5. Rule lifecycle

| Concern | 설계 | 참고 |
|---|---|---|
| Versioning | 규칙 ID는 고정, 내용이 바뀌면 `revision` +1. revision은 immutable이다. 강제 중인 규칙 집합 전체에 hash를 붙이고, 모든 gate·guard 결정과 deploy record에 hash를 남긴다. 그래서 "왜 그때 막혔나"를 재현할 수 있다 | 07 immutable deploy record [1] |
| Modes | `off` → `audit` → `warn` → `enforce`. 위로 올리거나 아래로 내리는 것 모두 사람 승인이 필요하다 | Kubernetes VAP는 `Deny`와 `Warn`을 함께 쓰지 못한다 [21]. 여기서도 한 규칙은 한 모드만 갖는다 |
| Rollback of a rule | 이전 revision을 다시 활성화한다. 새 revision 하나로 기록된다(되돌림도 기록) | |
| Disable | `off` 전환. 승인 필요. 이유를 남긴다 | ratchet 불변식 |
| Override (break-glass) | 배포 1건, 1시간 유효한 일회용 ticket. URL 페이지에서 사람이 발급한다. 사용 내역은 규칙의 override 수로 집계된다 | Kyverno `PolicyException`(세밀한 예외, 보상 통제) [18]의 축소판 |
| Conflicts | Gate는 거부만 하므로 AND로 합성되어 충돌이 없다(authz chain도 모두 허용해야 허용 [6]). Guard끼리는 한 사고에 action 1개만 실행한다. 우선순위는 tier가 낮은 것(덜 파괴적인 것) 먼저, 같은 tier면 먼저 승인된 규칙. Baseline끼리 같은 설정 key에 다른 값이면 V5에서 거부한다 | |
| Built-in invariants | 07 Layer 1(T3 금지, volume 보호, LKG 이미지 보호)은 규칙이 아니라 코드다. 규칙으로 끌 수 없다 | [1] |
| Expiry / review | `reviewAfter`(기본 90일)가 지나면 검토 항목을 만든다. 발화 0회·override 0회면 "audit로 내리기"를 제안하고, override가 많으면 "parameter 완화"를 제안한다. **자동 삭제나 자동 완화는 없다** | |
| Value metrics | 아래 표 | Kyverno PolicyReport [18], Gatekeeper audit의 위반 집계 [17] |

| Metric | 정의 | 읽는 법 |
|---|---|---|
| `evaluations` | 평가 횟수 | 규칙이 살아 있는가 |
| `would_block` / `would_fire` | audit 모드에서 걸린 횟수 | 승인 판단 자료 |
| `blocks` / `fires` | enforce 모드에서 막거나 실행한 횟수 | 규칙의 일 |
| `overrides` | 사람이 break-glass로 통과시킨 횟수 | **오탐의 대리 지표** |
| `confirmed_fp` | 사용자가 "이 거부는 잘못됐다"고 표시한 수 | 정밀도 = 1 − confirmed_fp / blocks |
| `recurrence` | 규칙의 origin 사고와 같은 유형의 사고가 enforce 이후 난 횟수 | **결과 지표. 목표 0** |
| `lead_time` | V3에서 잰 "사고 영향보다 얼마나 먼저 잡는가" | 규칙의 층이 맞는가 |

"막은 사고 수"는 지표로 쓰지 않는다. 막힌 배포가 사고를 냈을지는 반사실이라 알 수 없다. 대신 `blocks`와 `recurrence`를 함께 보인다 `[INFERENCE]`.

## 6. "Improves over time", visible to users

| Surface | 내용 | 대상 | 5주 |
|---|---|---|---|
| Gate 오류 메시지 | `R-0012: Memory limit is missing … Fix: … Suggested: 465Mi` + 규칙 링크 | 배포한 에이전트나 사람. 가장 자주 보는 표면이다 | Must |
| MCP resources·tools | `ratchet://rules`, `ratchet://rules/{id}`(YAML, revision 이력, 지표, origin 사고), `ratchet://timeline`(사고 → 규칙 → 막은 배포 연결). 도구 `explain_block(deploy_id)`, `propose_rule` | 사용자의 코딩 에이전트. "왜 막혔나, 어떻게 고치나"를 스스로 답한다 | Must |
| 주간 보고서 | Markdown. 이번 주 사고(유형, MTTR), 제안·승인·거절된 규칙, 규칙별 blocks·overrides, compliance debt(아직 규칙을 못 맞춘 앱), 유형별 재발 수 | 사람. 07의 인계 채널을 재사용해 MCP resource로 두고, GitHub issue는 Nice | Must (Markdown + MCP) |
| 규칙 이력 화면 | 승인 페이지 옆 한 화면. 규칙 수 증가, 사고 → 규칙 연결, 규칙별 지표 | 사람, 발표 | Must(최소) |
| 규칙 Git mirror | 서버의 규칙 집합을 사용자 저장소(예: `infra/ratchet/`)에 읽기 전용으로 내보내고, revision마다 commit | 리뷰 이력, Exit | Nice |

**rules-as-code를 사용자 저장소에 둘 것인가.**

| Option | 장점 | 약점 | 판정 |
|---|---|---|---|
| 서버 DB가 원본 | 배포 주체가 규칙을 못 바꾼다 | Git 리뷰 흐름이 없다 | 5주 기본 |
| 서버가 원본 + Git mirror(쓰기는 서버만) | 리뷰 이력과 Exit가 생긴다. 저장소의 diff로 "서버가 강해진 기록"이 남는다 | mirror 구현 비용 | Nice |
| Git이 원본(GitOps, PR merge = 승인) | 익숙하다 | **저장소 쓰기 권한을 가진 코딩 에이전트가 규칙 파일을 지우거나 완화하는 PR을 merge할 수 있다.** branch protection은 사용자 GitHub 설정에 달려 있어 플랫폼이 보장하지 못한다 | Skip. "배포 주체와 무관한 강제"와 충돌한다 |

## 7. Shared rule packs (light)

선행 사례와 생태계 설계는 [09-shared-rule-sets.md](09-shared-rule-sets.md)가 다룬다 [37]. 여기서는 ratchet 쪽 접점만 정한다.

| Step | 설계 |
|---|---|
| Export 대상 | `enforce`로 N일 이상 돌고 `confirmed_fp = 0`인 규칙 |
| 익명화 (결정적) | 규칙 본문과 parameter만 남긴다. app 이름, 도메인, IP, label 값, 이미지 이름, 사고 본문은 지운다. 앱을 특정하는 `match`(예: 특정 app label)는 일반 `match`로 바꾸거나 export를 막는다. 마지막에 정규식 검사로 도메인·IP·비밀값 패턴이 남았는지 확인하고, 남았으면 export를 막는다 |
| 첨부 증거 | 사고 유형(06 분류), 플랫폼과 버전 범위(예: Coolify 4.5.x), V3 통과 여부와 lead time, enforce 일수, blocks, overrides 수 |
| Import | 팩은 데이터(YAML + CEL)뿐이다. 코드는 없다. 모든 규칙은 **`audit` 모드로 들어온다.** origin은 `pack:<name>@<version>`. 로컬에서 V1, V2, V4(로컬 backtest)를 돌린다. 로컬 사고가 없으므로 V3은 생략한다. audit 결과를 본 뒤 사람이 하나씩 승격한다 |
| 상한 | 팩 규칙은 로컬 action catalog 안의 action만 부를 수 있다. T2 이상은 승인 요청뿐이다 |
| 1순위 팩 | 플랫폼 결함 규칙(예: `R-0021` 프록시 router 붕괴 복구). 06에서 돌던 앱에 영향을 준 이슈 50건이 거의 모두 플랫폼 결함이었다 [2]. 같은 버전을 쓰는 모든 사용자에게 같은 결함이 난다 |

CEL을 고른 이유가 여기서 다시 나온다. 코드 plugin이었다면 팩 import가 곧 Docker 권한을 가진 프로세스에서 남의 코드를 실행하는 일이 된다.

## 8. Five-week scope

### 8.1 Components

Effort는 4명 × 5주, 구현 가용량 약 15 pw, AI 코딩 도구 적극 사용을 가정한 추정이다. 모두 `[INFERENCE]`.

| ID | Component | Priority | Effort (pw) |
|---|---|---|---|
| R1 | 규칙 schema, loader, CEL 컴파일·타입 검사, 입력 정규화(Compose 경로 + Docker body 경로 + host facts), 모드, 결정 로그 | Must | 1.5–2 |
| R2 | 강제 지점: MCP 배포 gate(E1) + Docker authz plugin(E2: create/update만 평가, allowlist, grandfather, fail-closed 대비) | Must | 1–1.5 |
| R3 | Guard runner: `for`·window 상태 기계, M3 signal 연결, catalog action 실행(롤백, 재시작, 정리, freeze) | Must | 0.5–1 |
| R4 | 기본 규칙 집합 8–10개(07 Layer 1–2 항목을 규칙으로) + template 5–6개 | Must | 0.5–1 |
| R5 | Proposer: 증거 묶음, structured output, template 대응표 fallback | Must | 0.5–1 |
| R6 | 검증·replay: V1–V6, container spec·지표 표본 기록(10초, 7일), backtest | Must | 1.5–2 |
| R7 | 생명주기·승인: revision, 모드 전환, override ticket, 지표 집계. M5 승인 페이지 재사용 | Must | 1–1.5 |
| R8 | 표면: MCP resources·tools, 주간 Markdown 보고서, 최소 규칙 이력 화면 | Must | 0.5–1 |
| NR1 | 자유 CEL 제안 | Nice | 0.5 |
| NR2 | `Probe` kind(TLS 남은 일수, 도메인 DNS 사전 검사) → 데모 B | Nice | 0.5–1 |
| NR3 | 규칙 Git mirror | Nice | 0.5 |
| NR4 | 팩 export/import | Nice | 0.5–1 |
| — | Kyverno·Rego 형식 export, 서명된 팩 registry, 자동 완화, multi-server 동기화, 규칙 편집 UI | Skip | — |

07 부품의 재조정:

| 07 | 원래 (pw) [1] | 이 안 (pw) | 조치 |
|---|---|---|---|
| M1 deploy record, LKG (Coolify 위) | 0.5–1 | 0.5–1 | 유지 |
| Coolify adapter | 1–2 | 1–1.5 | 유지(롤백, 앱 조회만) |
| M2 gates | 1–1.5 | 0 | R1·R2·R4로 흡수. G2(Railpack plan)는 Coolify가 빌드하므로 Skip. G6은 M8과 함께 Nice |
| M3 event watcher | 1–1.5 | 1–1.5 | 유지 + 지표 기록 |
| M4 remediation | 1–1.5 | 0.5 | R3로 흡수, catalog action 구현만 남는다 |
| M5 catalog, policy, 승인 페이지 | 1–1.5 | 1–1.5 | 유지(규칙 승인과 공유) |
| M6 LLM 진단·보고서 | 1–1.5 | 0.5 | 호출 1회, R5와 증거 묶음 공유 |
| M7 인계 | 1–1.5 | 0.5 | MCP 배포 도구 + incident resource만. GitHub issue는 Nice |
| M8 verification contract | 1 | 0 | Nice(health 검사는 Coolify가 한다 [1]) |
| M9 데모 | 0.5 | 0.5 | 메모리 누수 앱 + 부하 생성기 + 측정 |
| **07 소계** | 9–13.5 | **5.5–7.5** | |
| **Ratchet R1–R8** | — | **7–11** | |
| **합계** | | **12.5–18.5** | 범위 중간이 15 pw를 넘는다 |

15 pw에 맞추는 장치:

1. **2주차 말 판정 gate.** LLM 없이 손으로 쓴 `R-0012` 하나로 "두 번째 배포 거부"가 MCP 경로와 Coolify UI 경로 모두에서 되는지 확인한다. 안 되면 E2(authz)를 E3(detect-and-revert)로 바꾼다.
2. R6의 Guard replay는 데모 A의 지표(메모리)만 먼저 한다. 다른 지표는 4주차 이후.
3. H1-ops의 자체 Stage 1 엔진(07의 14.5–19.5 pw안)은 **이 안과 함께 갈 수 없다.** 인프라 Depth는 Docker admission control과 정책 엔진에서 얻는다.

### 8.2 Schedule and ownership

| Week | A: rules engine | B: enforcement | C: runtime | D: LLM + surfaces |
|---|---|---|---|---|
| 1 | R1 schema, CEL, 정규화 | M1, Coolify adapter | M3 + 지표 기록, 누수 앱 | MCP 서버 뼈대, M5 승인 페이지 |
| 2 | R4 기본 규칙 | R2 MCP gate + authz plugin | R3 guard runner, catalog action | R7 모드·revision. **판정: 손으로 쓴 규칙으로 차단 데모** |
| 3 | R6 replay·backtest | authz 안정화(fail-closed, grandfather) | 사고 상관, 데모 A 사고 재현 | R5 proposer, M6 보고서 |
| 4 | V5·V6, 지표 집계 | E2 성능·오류 시험 | 데모 측정 자동화 | R8 표면, 주간 보고서, 이력 화면 |
| 5 | Nice(NR2 또는 NR4) | 보안 점검(injection, allowlist) | 데모 반복 측정 | 발표 자료 |

### 8.3 Demo loop (Demo A: memory)

| Step | 무슨 일이 일어나나 | 부품 | 측정 |
|---|---|---|---|
| 0. Baseline | 2–4 GB VPS에 Coolify. 앱 `shop`, `blog`가 돈다(한도 없음, Coolify 기본값 [13]). 기본 규칙 집합이 enforce 중이다(메모리 한도 규칙은 앱마다 값이 달라 **기본 집합에 없다**) | R4 | 규칙 수 표시: "default 9, learned 0" |
| 1. Deploy | 사용자의 Claude Code가 MCP로 `leaky` v1 배포. gate 통과 | E1, M1 | deploy record에 container spec 저장 |
| 2. Incident | 부하 생성기가 `leaky`의 누수 경로를 호출. RSS 증가 → 호스트 MemAvailable 10% 미만 → `blog` p95 악화 또는 OOM kill | M3, M9 | `blog` p95, 오류율. MTTD(첫 임계 초과 → 사고 열림) |
| 3. Mitigate | 기본 Guard: 메모리 압박의 원인 컨테이너(RSS 최대, 최근 배포)를 재시작한다(T1). 30분에 3회를 넘으면 freeze | R3, M4 | 완화 시간, `blog` 회복 시간 |
| 4. Propose | 사고 종료 → 증거 묶음 → LLM이 template `require-memory-limit`를 고르고 parameter(상한 50%, 앱별 권장 = peak RSS × 1.5)와 메시지를 낸다 | R5, M6 | 제안 지연, 토큰·비용 |
| 5. Replay | V3: `leaky` v1의 기록된 spec(`memory_bytes = 0`)에서 거부 → "배포 시점, 즉 사고 N분 전에 잡았을 것". V4: `shop`, `blog`도 걸린다 → compliance debt 2건과 앱별 권장 한도 표시 | R6 | V3 결과와 lead time, V4 hit 수 |
| 6. Approve | Claude Code의 도구가 `approval_required` + URL 반환 → 사람이 페이지에서 fast-track enforce | R7, M5 | 승인까지 클릭 수 |
| 7. Second deploy, agent path | Claude Code가 `leaky` v2(누수는 고쳤지만 한도는 없음)를 배포 → E1이 거부, 구조화된 오류와 권장 한도 반환 → 에이전트가 Compose에 한도를 넣고 다시 배포 → 통과 | E1 | 거부 지연(목표 1초 미만), 고친 배포 통과까지 시간 |
| 8. Second deploy, other path | 사람이 Coolify UI에서 `blog`를 Redeploy → Docker authz가 `containers/create` 거부 → Coolify 배포 로그에 `R-0012` 메시지 | E2 | 거부 여부. **"어떤 경로로 배포해도 막힌다"의 증거** |
| 9. Re-inject | 모든 앱에 한도를 넣은 뒤 같은 누수를 다시 주입 → `leaky`만 자기 한도에서 OOM(`oom` 이벤트) → `R-0013`이 재시작 | R3 | **`blog` p95가 2단계와 달리 변하지 않음.** recurrence(호스트 메모리 압박 사고) = 0 |
| 10. Show | 규칙 이력: INC-0042 → R-0012 → blocks 2. 주간 보고서 미리보기 | R8 | "default 9, learned 1, blocks 2, overrides 0, recurrence 0" |

데모의 측정 가능한 결과는 두 가지다. (1) 같은 결함 주입에 대한 이웃 앱 영향: 첫 회 p95 악화 또는 다운, 둘째 회 변화 없음. (2) 두 배포 경로에서의 거부와 거부 지연 `[INFERENCE]`.

데모 메시지 `[INFERENCE]`: "사고는 한 번 났다. 서버는 그 사고에서 규칙을 하나 배웠고, 사람이 승인한 뒤에는 누가 어떤 경로로 배포하든 같은 사고의 조건을 거부한다. LLM은 규칙의 초안을 썼을 뿐, 강제는 서버가 한다."

### 8.4 Demo candidates compared

| Demo | 06 빈도 | 사고 → 완화 | "두 번째 배포 거부"의 선명함 | 위험 | 판정 |
|---|---|---|---|---|---|
| **A. 메모리 한도 없음 → 이웃 앱 피해** | S3 memory 23, S1 OOM 2–3/23 | 재시작(T1)으로 실제 완화된다 | 높음. 한도 없는 배포를 두 경로에서 거부 | 호스트 OOM이 하네스나 authz plugin을 죽일 수 있다. 하네스 프로세스의 OOM 점수를 낮추고 자체 한도를 둔다 `[INFERENCE]` | **추천** |
| B. 도메인 HTTP-01 실패 → 새 도메인 사전 검사 | S3 cert 293(최다) | 새 도메인 실패는 플랫폼이 고칠 수 없다(C). 갱신 실패는 프록시 재시작(A) | 높음. DNS가 다른 곳을 가리키는 새 도메인 배포 거부 | 실제 도메인과 Let's Encrypt staging 필요. 외부 80번 포트 검사는 서버 밖 지점이 필요 | 대안(NR2) |
| C. 지연 crash loop → healthcheck·probation 규칙 | S1 운영 0/23 | LKG 롤백(T1) | 중간. healthcheck가 있어도 지연 crash는 못 막는다 | 규칙이 사고와 직접 맞지 않는다 | 비추천 |
| D. 로그로 디스크 가득 참 → 로그 회전 규칙 | S3 disk 25, S1 3/23 | 로그 truncate, 정리 | 중간 | 새로 설치한 Coolify는 daemon 기본 회전(10m × 3)을 이미 넣는다 [12]. 데모 환경에서는 사고가 재현되지 않을 수 있다 | 기본 규칙 예시로만 |

## Interpretation

### Cost

- 07 범위를 줄이면 Ops-on-Coolify + ratchet은 약 12.5–18.5 pw다. 범위 중간이 15 pw를 넘는다. 2주차 판정 gate, M8·GitHub issue의 Nice 하향, 자체 엔진 포기가 있어야 맞는다 `[INFERENCE]`.
- 숨은 비용은 authz plugin이다. fail-closed라서 plugin 장애가 서버 전체 배포·운영 정지로 번진다 [6]. 테스트와 끄는 절차가 일정에 들어가야 한다.
- LLM 비용은 사고당 호출 1–3회라 07의 event-driven 추정(사고당 약 0.6달러, Sonnet 5.5)과 같은 수준이다 [1] `[INFERENCE]`.

### Depth

- 팀이 설명할 수 있게 되는 것: admission control(Kubernetes의 개념을 Docker daemon authz에 옮김), CEL과 타입 검사, 정책 모드(audit/warn/enforce)와 단계적 도입, replay·backtest로 규칙의 오탐을 미리 재는 법, provenance와 immutable revision, fail-closed 설계, LLM 출력을 결정적 검증으로 감싸는 법.
- 면접 소재 `[INFERENCE]`: "왜 LLM이 규칙을 강제하지 않나", "왜 Rego가 아니라 CEL인가", "authz plugin이 죽으면 어떻게 되나", "막은 사고 수를 왜 지표로 쓰지 않나".

### Differentiation

| Capability | Claude Code 혼자 (+ Coolify MCP, scheduled tasks, hooks) | Ratchet | Differentiator? |
|---|---|---|---|
| 사고에서 규칙 초안 쓰기 | 가능. Kyverno·Rego도 쓸 수 있다 | 가능 | **아니다** |
| 사고 보고서 | 가능 | 가능 | **아니다** |
| 규칙을 자기 세션의 배포에 적용 | 가능. `PreToolUse` hook이 tool call을 막는다 [31] | — | 아니다 |
| 규칙을 **다른 에이전트, 사람, Coolify UI, webhook** 배포에 적용 | 불가. hook은 그 client의 세션 안에서만 돈다 [31] | Docker authz가 모든 HTTP API 배포에 강제 [6] | **그렇다** |
| 과거 배포 spec과 지표로 replay·backtest | 기록이 없다. 매 실행이 새 세션이다 [4] | deploy record와 지표 표본을 쌓는다 | **그렇다** |
| 규칙 강제·완화의 단방향성(사람 승인만) | 규칙이 prose(CLAUDE.md) 또는 client 설정이라 에이전트나 사용자가 바꿀 수 있다 | 서버 불변식 | **그렇다** |
| 규칙의 가치 측정(blocks, overrides, recurrence) | 불가 | 내장 | 그렇다 |
| 다른 사용자의 사고에서 나온 규칙 받기 | 불가 | 팩(Nice) | 그렇다(장기) |

결론: LLM 부분은 차별점이 아니다. 차별점은 **강제 지점(daemon), 기록(replay), 단방향 승인**이다. README의 2차 결론과 같은 방향이다 [4].

**기존 제품이 이미 하는가.**

| 제품군 | 하는 것 | 빠진 것 |
|---|---|---|
| Kyverno, OPA Gatekeeper | audit → enforce 단계적 도입(Gatekeeper `dryrun`/`warn`/`deny` [16], Kyverno `Audit`/`Deny` [18]), 기존 자원의 주기 audit [17] | Kubernetes 대상. 규칙은 사람이 쓴다. 사고에서 규칙을 만드는 루프가 없다 |
| `opa-docker-authz` | Docker daemon에서 Rego로 허용·거부 [7] | 강제 장치뿐이다. 규칙 생성, 생명주기, 측정이 없다. 이 안은 같은 장치를 쓰는 제품 계층이다 |
| Datadog Bits, Resolve.ai | 에이전트 행동마다 Allow/Ask/Deny guardrail [36] | 에이전트 **행동**을 제한하는 guardrail이고, 배포 승인 규칙이 아니다. Kubernetes·클라우드 대상 [36] |
| Coolify | 디스크 임계 정리, health gate, 설치 시 로그 회전 [2][12] | 배포 거부 규칙, 사고 → 규칙 루프 없음 |
| Google SRE postmortem | 사고 기록과 재발 방지 action item을 사람이 관리한다 [32] | 사람의 절차다. ratchet은 이 action item 중 결정적 검사로 바꿀 수 있는 것을 자동으로 제안하고 강제한다 |

이 문서의 확인 범위에서는 "사고 → 규칙 제안 → replay 검증 → 승인 → daemon 강제"를 묶은 제품을 찾지 못했다. 선행 사례 전수 조사는 이 문서의 범위가 아니다 `[INFERENCE]`.

## Unverified

- Coolify의 모든 배포 경로(UI, API, webhook, Coolify MCP)가 Docker HTTP API를 거쳐 authz plugin에 걸리는지. Coolify가 로컬 서버에도 SSH + `docker` CLI를 쓴다는 이해에 기댄 추정이다. 실측하지 않았다.
- Coolify에 배포 전 거부 hook(E4)이 있는지 조사하지 않았다.
- Coolify 앱 메모리 한도 기본값 `'0'`은 2023-03-27 migration에서 확인했다 [13]. 이후 migration에서 바뀌었는지는 확인하지 않았다.
- 컨테이너 메모리 한도가 없을 때 호스트 OOM killer가 컨테이너 프로세스를 죽이면 Docker `oom` 이벤트가 나는지 확인하지 않았다. 데모 A의 감지는 호스트 MemAvailable과 컨테이너 RSS 표본에 기대도록 설계했다.
- Compose가 `logging.driver`만 지정하고 options를 비웠을 때 daemon의 `log-opts` 기본값이 적용되는지 확인하지 않았다. `effective_max_size_bytes` 계산이 여기에 달려 있다.
- authz plugin의 요청당 지연과, Coolify 배포 중 거부가 Coolify 상태를 어떻게 남기는지(실패 표시, 이전 컨테이너 유지) 실측하지 않았다.
- authz plugin을 붙일 때 daemon 재시작이 필요한지. Docker 문서가 두 가지로 쓴다 [6]. Coolify 배포 로그에 거부 `Msg`가 그대로 보이는지도 확인하지 않았다.
- `cel-js`와 `cel-go`의 결과 차이, `cel-js`가 Kubernetes·Kyverno 확장 함수를 지원하는지 확인하지 않았다.
- template 방식 LLM 제안의 정확도는 측정하지 않았다. Prose2Policy 수치 [27]는 접근 제어 Rego 생성에 대한 것이라 이 설계에 그대로 옮길 수 없다.
- audit 기간(7일, 배포 5회), 디스크 임계(80%/90%), 인증서 임계(14일), 메모리 상한(50%)은 예시 값이다.
- 모든 effort 수치와 합계.

## Sources

1. [07-ops-harness-design.md](07-ops-harness-design.md) — M1–M9, N1, Layer mapping, action tier, 5주 bundle
2. [06-incident-taxonomy.md](06-incident-taxonomy.md) — 사고 유형, 빈도 신호, 플랫폼 결함 표본
3. [02-agent-protocols.md](02-agent-protocols.md) — 승인 강도 비교, URL mode 폴백
4. [README.md](README.md) — 1·2차 결론
5. AI Engineer CODE 2026, Lauren Tan, "All Code Is Slop (Except Mine)" — https://ai.engineer/code/2026/talks/lauren-tan (07 [1] 경유)
6. Docker docs, Access authorization plugin — https://docs.docker.com/engine/extend/plugins_authorization/
7. open-policy-agent/opa-docker-authz (v0.11, 2026-10-06) — https://github.com/open-policy-agent/opa-docker-authz
8. docker/go-plugins-helpers (`authorization` package) — https://github.com/docker/go-plugins-helpers
9. Docker Engine API v1.57 swagger (`HostConfig`, `Resources.Memory` default 0, `/containers/create`, `/containers/{id}/update`) — https://github.com/moby/moby/blob/master/api/swagger.yaml
10. Docker docs, JSON File logging driver (`max-size` default -1, daemon change applies to newly created containers only) — https://docs.docker.com/engine/logging/drivers/json-file/
11. Docker docs, Configure logging drivers — https://docs.docker.com/engine/logging/configure/
12. Coolify `scripts/install.sh` (daemon `log-opts` 설정 조건, main `3680688`) — https://github.com/coollabsio/coolify/blob/main/scripts/install.sh
13. Coolify migration `2023_03_27_081716_create_applications_table.php` (`limits_memory` default `'0'`) — https://github.com/coollabsio/coolify/blob/main/database/migrations/2023_03_27_081716_create_applications_table.php
14. open-policy-agent/opa (v1.23.0, 2026-11-26), npm-opa-wasm — https://github.com/open-policy-agent/opa , https://github.com/open-policy-agent/npm-opa-wasm
15. open-policy-agent/conftest README and docs — https://github.com/open-policy-agent/conftest , https://www.conftest.dev/
16. Gatekeeper, Handling Constraint Violations (`enforcementAction: deny|dryrun|warn`) — https://open-policy-agent.github.io/gatekeeper/website/docs/violations
17. Gatekeeper, Audit — https://open-policy-agent.github.io/gatekeeper/website/docs/audit
18. Kyverno, ValidatingPolicy (`validationActions`, `evaluation.mode: JSON`, PolicyException, PolicyReports, Engine SDK planned) — https://kyverno.io/docs/policy-types/validating-policy/
19. Kyverno CLI `kyverno apply` reference (`--json`, `--audit-warn` no effect for ValidatingPolicy) — https://github.com/kyverno/website/blob/main/src/content/docs/docs/kyverno-cli/reference/kyverno_apply.md
20. kyverno/kyverno-json README (archived, JMESPath deprecated) — https://github.com/kyverno/kyverno-json
21. Kubernetes, Validating Admission Policy (`validationActions: Deny|Warn|Audit`) — https://kubernetes.io/docs/reference/access-authn-authz/validating-admission-policy/
22. CEL spec README (linear time, mutation free, not Turing-complete) — https://github.com/cel-expr/cel-spec
23. cel-expr/cel-go (v0.33.4, 2026-11-17) — https://github.com/cel-expr/cel-go
24. marcbachmann/cel-js (`@marcbachmann/cel-js` 8.0.0, MIT) — https://github.com/marcbachmann/cel-js
25. Falco, Basic Elements of Falco Rules — https://falco.org/docs/concepts/rules/basic-elements/
26. Prometheus, Alerting rules (`for`, `keep_firing_for`) — https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/
27. Gupta, Sreenivasamurthy, "Prose2Policy (P2P): A Practical LLM Pipeline for Translating Natural-Language Access Policies into Executable Rego", arXiv:2603.15799 (2026-03-16) — https://arxiv.org/abs/2603.15799
28. Zhang et al., "RegoMender: A Multi-agent Framework for Automated Rego Policy Repair", ASE 2026, arXiv:2610.29456 — https://arxiv.org/abs/2610.29456
29. Claude API docs, Structured outputs — https://platform.claude.com/docs/en/build-with-claude/structured-outputs
30. MCP Elicitation (2026-07-28), URL mode — https://modelcontextprotocol.io/specification/2026-07-28/client/elicitation
31. Claude Code docs, Hooks (`PreToolUse` can block a tool call) — https://code.claude.com/docs/en/hooks
32. Google SRE Book, Postmortem Culture — https://sre.google/sre-book/postmortem-culture/
33. Traefik, API & Dashboard (`/api/http/routers`, `/api/rawdata`) — https://doc.traefik.io/traefik/reference/install-configuration/api-dashboard/
34. Let's Encrypt, Challenge Types (HTTP-01 port 80 only) — https://letsencrypt.org/docs/challenge-types/
35. RFC 9773, ACME Renewal Information (ARI) Extension — https://www.rfc-editor.org/rfc/rfc9773
36. [05-ai-sre-landscape.md](05-ai-sre-landscape.md) — Datadog Bits, Resolve.ai guardrail
37. [09-shared-rule-sets.md](09-shared-rule-sets.md) — 공유 규칙 집합 선행 사례 (3차 조사, 별도 문서)
