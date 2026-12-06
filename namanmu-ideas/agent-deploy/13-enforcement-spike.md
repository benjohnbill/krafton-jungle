---
scope: 나만무 ratchet 검증 — H-method-enforce (Docker authorization plugin으로 모든 배포 경로에 규칙 강제)
role: 11이 정한 P, L, F, U를 격리 환경 실험으로 잰 결과와 11에 따른 판정. 재현 절차는 spikes/authz/README.md
updated: 2026-12-06
sources_checked: 2026-12-06
---

# Enforcement spike: Docker authz plugin

## Summary

- **판정 (11 기준): Pass.** 11의 네 조건을 모두 만족했다. 단 L은 "지연 차이의 p95"를 "p95끼리의 차이"로 읽은 결과다. 다른 읽기에서는 실험 설계에 따라 결과가 갈린다(아래 L 항목). 문턱이 적절했는지에 대한 판단은 11의 규칙대로 15에 넘긴다.

| Metric | 11의 Pass 조건 | 측정값 | 충족 |
|---|---|---|---|
| P | Coolify 포함 모든 시험 경로에서 100% | **6/6 = 100%** (Coolify UI, Coolify API, Coolify MCP, `docker run`, Engine API 직접 호출, `docker compose up`) | 예 |
| L | p95 ≤ 50 ms | 권장 구성(front+eval), 요청마다 켬/끔 교대, n=300씩: create p95 127.30 ms(켬) vs 127.53 ms(끔), **차이 −0.23 ms**. 짝지은 차이의 p95는 29.14 ms | 예 (읽기 주의) |
| F | 완화책 적용 후 create 외의 요청(조회, 로그, 정지)이 계속 동작 | 완화책 없음: plugin이 죽으면 모든 요청이 32–47 s 뒤 실패하고, 멈추면 모든 요청이 무기한 대기한다. 완화책(front/eval 분리 + 감독 + watchdog) 적용 후: ps·logs·stop이 evaluator 장애 때 0.04–1.3 s, front 장애 때 1.0–4.1 s 안에 성공 | 예 |
| U | 규칙 변경에 daemon 재시작 불필요 | 규칙 revision 1→5(DinD), 10→13(VM) 변경 동안 dockerd PID 불변. plugin 자체도 SIGHUP reload로 붙였다 | 예 |

- **Kill 조건에 가장 가까운 사례는 `ctr` 직접 실행이다.** containerd socket으로 만든 컨테이너는 plugin도 사후 차단도 보지 못했다. 이 경로는 11의 목표 경로 목록에 없고 호스트 root 권한이 필요해서 판정에 넣지 않았다. 이것을 "우회 경로"로 세면 11의 Kill 조건이 문자 그대로는 성립한다. 판정 해석은 15에서 정한다.

- **Coolify의 세 경로가 모두 같은 지점에서 막힌다.** UI의 Deploy 버튼, REST API, MCP `deploy` 도구 모두 Coolify helper 안의 `docker compose up`이 `POST /containers/create`를 부르는 순간 거부됐다. 거부 `Msg`(규칙 ID, revision, 고치는 방법)가 Coolify 배포 로그, UI 배포 화면, MCP `get_deployment`의 `log_summary`에 그대로 보인다. 실패한 배포는 이전 버전 컨테이너를 그대로 둔다.
- **Coolify에서는 예외(exemption) 없이 쓸 수 없다.** Coolify는 배포마다 메모리 상한이 없는 helper 컨테이너(`docker run ... -v /var/run/docker.sock ... coollabsio/coolify-helper`)를 만든다. 예외가 없으면 규칙을 지키는 배포까지 전부 실패한다. 이미지 이름으로 예외를 주면, 아무 이미지를 그 이름으로 retag해서 상한 없이 실행할 수 있다(실측). authz 요청에는 호출자 정보가 없다(TLS가 없으면 `User`가 비어 있다). 그래서 "누가 만들었나"로 예외를 줄 수 없다.
- **운영 위험은 plugin 장애보다 daemon 설정 쪽에 더 크다.** (1) plugin 이름 오타를 넣고 SIGHUP을 보내면 dockerd가 약 15 s 뒤 fatal로 종료한다. Docker 문서는 reload가 실패해도 "실행을 멈추지 않는다"고 쓴다. (2) `authorization-plugins` key가 없는 설정으로 reload하면 강제가 조용히 꺼진다. 그런데 `docker info`는 계속 `[ratchet]`을 보여 준다. (3) plugin이 없으면 dockerd가 시작하지 않는다(약 15 s 재시도 후 종료).
- **plugin은 daemon과 같은 JSON 해석기로 body를 읽어야 한다.** 정확한 key 이름으로 찾는 Python plugin은 `{"HostConfig":{"Memory":67108864},"hostConfig":{"Memory":0}}`을 허용했다. daemon은 이 요청으로 메모리 상한 0인 컨테이너를 만들었다(실측). Go `encoding/json`으로 읽는 plugin은 같은 요청을 거부했다. plugin 언어로 Go를 고른 이유다.
- **사후 차단(events watcher)은 오래 도는 컨테이너만 멈춘다.** watcher는 상한 없는 컨테이너의 시작 이벤트 뒤 243–368 ms에 kill을 보냈다(n=12). 즉시 끝나는 작업은 kill 전에 부작용을 끝냈다. `ctr`로 containerd에 직접 만든 컨테이너는 authz plugin도 watcher도 보지 못한다. 이 경로는 11의 목표 경로 밖이고 호스트 root 권한이 필요하다.

## Method

### Source reading

Docker 문서와 moby `docker-v29.10.1` tag(실험한 daemon과 같은 버전, commit `54cd494`)의 소스를 읽고 실험으로 확인할 점을 정했다.

| 확인한 점 | 근거 | 실험에서 본 것 |
|---|---|---|
| 요청 흐름: API handler마다 middleware가 `AuthZReq` → handler → `AuthZRes`를 부른다. plugin이 하나라도 거부하면 거부 | `pkg/authorization/middleware.go` `WrapHandler`, `authz.go` `AuthZRequest` [3][4] | 일치 |
| body는 `Content-Type: application/json`일 때만 plugin에 간다. 4 MiB를 넘으면 요청 자체를 실패시킨다 | `authz.go` `sendBody`, `maxBodySize` [4] | text/plain·Content-Type 없음 요청은 plugin이 빈 body를 받는다. 5 MiB body는 HTTP 500 |
| plugin 오류는 거부로 처리된다(fail-closed) | 문서 [1], `authz.go` "plugin %s failed with error" [4] | 일치 |
| plugin 호출에 timeout이 없다. 연결 실패만 1, 2, 4, 8 s backoff로 최대 30 s 재시도한다 | `pkg/plugins/client.go` `NewClient`(timeout 0), `callWithRetry`, `defaultTimeOut = 30s` [5]; `plugins.go` `activateWithLock` [6] | 죽음: 32–47 s 후 실패. 멈춤: 무기한 대기 |
| plugin은 첫 요청 때 lazy하게 연결되고 client가 캐시된다. socket 경로는 매 연결마다 다시 dial한다 | `plugin.go` `initPlugin`(sync.Once) [7] | plugin 프로세스를 교체해도 daemon 재시작이 필요 없다 |
| 시작 때와 reload 때 `validateAuthzPlugins`를 부른다. reload 때 실패하면 `log.Fatal` | `daemon/command/daemon.go` L310, L548–561 [8] | 오타 이름: dockerd 종료. 이미 활성화된 plugin이 죽은 상태의 reload: 캐시 덕에 통과 |
| `authorization-plugin`은 SIGHUP으로 reload 가능한 옵션이다 | dockerd 문서 [2] | 일치. 다만 `docker info`는 reload를 반영하지 않는다 |
| create handler는 body를 Go `encoding/json`으로 decode한다. 빈 body는 "config cannot be empty"로 거부 | `daemon/internal/runconfig/config.go` `decodeCreateRequest`, `httputils.CheckForJSON` [9][10] | 대소문자 접힘·중복 key 시험의 근거 |

### Plugin

`spikes/authz/plugin/main.go`(Go stdlib만, 약 400줄). Go를 고른 이유는 두 가지다. (1) Docker 문서가 plugin에 daemon과 같은 decode 의미론(Go `encoding/json.Unmarshal`)을 요구한다 [1]. Go는 같은 라이브러리를 쓰므로 대소문자 무시 key 매칭과 "마지막 중복 key가 이긴다"는 규칙이 저절로 같다. 이 차이가 실제 우회가 된다는 것은 아래 P에서 Python plugin으로 확인했다. (2) 10이 정한 구현 언어와 같다.

| 항목 | 동작 |
|---|---|
| 평가 대상 (gated) | `POST /containers/create`, `POST /containers/{id}/update`, `POST /services/create`, `POST /services/{id}/update`. API version prefix 유무와 관계없이 URL을 decode한 path로 판단 |
| 규칙 | `memory_limit_required`: create는 `HostConfig.Memory <= 0`(없음 포함)이면 거부. update는 `Memory < 0`(상한 제거)이면 거부. service는 `TaskTemplate.Resources.Limits.MemoryBytes` |
| 나머지 요청 | body를 보지 않고 바로 허용. `AuthZRes`는 항상 바로 허용 |
| 규칙 파일 | JSON. gated 요청마다 `stat`해서 mtime이나 size가 바뀌면 다시 읽는다. 잘못된 파일이나 삭제는 마지막 정상 snapshot을 유지한다. snapshot이 하나도 없으면 gated 요청을 거부한다 |
| mode | `enforce`, `audit`(기록만), `off`. 예외: 이미지 prefix, 이름 prefix, label |
| 구성 | `single`: 한 프로세스. `front`+`eval`: front가 plugin socket을 받고, gated 요청만 eval에 1.5 s timeout으로 넘긴다. eval이 죽거나 늦으면 gated 요청만 거부한다(fail-closed). 나머지는 front가 즉시 허용한다 |

### Environments

| Phase | 환경 | 버전 |
|---|---|---|
| A | `docker:dind` 컨테이너 `nmm-authz-a` (privileged, 3 GiB). 진입점이 plugin을 먼저 띄우고 `/etc/docker/daemon.json`의 `authorization-plugins`로 dockerd를 시작한다 | Docker Engine 29.10.1 (API 1.57), Compose v5.8.0 |
| B | 컨테이너 `nmm-coolify-vm` 안의 QEMU/KVM VM (Ubuntu 24.04.5 cloud image, 4 vCPU, 4 GiB). 공식 설치 스크립트로 Coolify 설치. plugin은 systemd service 3개(front, eval, watchdog, `Restart=always`, `Before=docker.service`) | Coolify v4.7.10, Docker Engine 29.10.1, Compose v5.8.1, kernel 6.8.0-147 |

Phase B의 UI는 같은 Docker network의 headless Chromium(Playwright 1.65.3)으로 조작했다. API token은 VM 안에서 `php artisan tinker`로 만들었다. MCP는 instance와 team 설정에서 켰다.

## P: path coverage

### Result per path

| # | Path | 상한 없는 생성 | 거부가 사용자에게 보이는 방식 | Log |
|---|---|---|---|---|
| 1 | `docker run` (`docker create` 포함) | 막힘 | CLI: `Error response from daemon: authorization denied by plugin ratchet: [R-0012 rev 1] ... Fix: ...` | `logs/p-paths-single.tsv` |
| 2 | Engine API 직접 호출 (curl, unix socket) | 막힘 (HTTP 403) | JSON `{"message":"authorization denied by plugin ratchet: ..."}` | 같음 |
| 3 | `docker compose up` | 막힘 | compose 출력에 같은 메시지. exit 1 | 같음 |
| 4 | Coolify UI (Deploy 버튼) | 막힘 | 배포 화면 로그에 빨간 글씨로 거부 메시지. 상태 Failed, Source "Manual" | `logs/coolify-ui-deploy-nolimit.png`, `.txt` |
| 5 | Coolify REST API (`POST /api/v1/deploy`) | 막힘 | `GET /api/v1/deployments/{uuid}`의 `status=failed`와 log | `logs/coolify-api-rev11-*.log` |
| 6 | Coolify MCP (`create_application` + `deploy`) | 막힘 | `get_deployment`의 `log_summary`에 거부 메시지. 배포 기록 `is_mcp: true` | `logs/coolify-mcp-*.json`, `.log` |

**P = 6/6 = 100%.** 같은 경로에서 상한을 준 생성은 모두 성공했다(`docker run --memory 64m`, compose `mem_limit`, compose `deploy.resources.limits.memory`, Coolify `limits_memory: 256m`).

### Engine API variants (path 2)

직접 호출 경로는 우회 시도를 16개 만들어 시험했다. 상한 없는 컨테이너가 생긴 경우는 없었다.

| Variant | 결과 | 막은 주체 |
|---|---|---|
| 기본, version prefix 없음, `Memory: -1` | 403 | plugin |
| 소문자 key (`hostconfig.memory`), `\u0048ostConfig` escape key | 403 | plugin (Go decode가 daemon과 같다) |
| 중복 key + 대소문자 접힘 (`HostConfig` 64 MiB 뒤에 `hostConfig` 0) | 403 | plugin |
| `Content-Type: application/json; charset=utf-8` | 403 | plugin |
| `Content-Type: text/plain`, Content-Type 없음, 빈 body | 403 | plugin. body가 plugin에 오지 않으므로 "상한 없음"으로 본다. plugin이 없어도 daemon이 400으로 거부한다 [10] |
| `/containers%2Fcreate`, `/x/../containers/create` | 403 | plugin (decode한 path로 판단) |
| `//containers/create` | 301 redirect | 라우터. 생성 없음 |
| `/CONTAINERS/create` | 404 | 라우터 |
| 5 MiB body | 500 "request body too large for authorization plugin" | middleware |
| 상한 있는 컨테이너에 `update {"Memory": -1}` | 403, 상한 유지 | plugin |
| swarm `service create` (상한 없음), `service update --limit-memory 0` | 거부 | plugin |

**Decode mismatch 시연.** 같은 socket에 json.loads로 정확한 key만 찾는 Python plugin을 올렸다. 중복·대소문자 접힘 key 요청이 201로 통과했고, daemon이 만든 컨테이너의 `HostConfig.Memory`는 0이었다(`logs/decode-mismatch.tsv`). 같은 key를 정확히 중복한 요청은 Python도 마지막 값을 써서 거부했다.

### Bypasses found

| Bypass | 11의 목표 경로인가 | 사후 차단으로 막히나 | 설명 |
|---|---|---|---|
| `ctr -n moby run` (containerd socket 직접) | 아니다 | 아니다. `docker ps`와 `docker events`에 나타나지 않는다 | root 권한이 필요하다. 같은 권한이면 `daemon.json`에서 plugin을 빼고 reload할 수도 있다 |
| 예외 이미지로 retag (`docker tag nginx:alpine coollabsio/coolify-helper:x` 후 `docker run`) | `docker run` 경로 안 | 실험한 watcher(상한 0이면 kill)는 막는다. 그러면 정상 Coolify helper도 죽인다 | Coolify를 쓰려면 helper 예외가 필요해서 생긴다. helper 이름이 진행 중인 Coolify 배포 uuid와 같은지 확인하는 예외는 시험하지 않았다 `[INFERENCE]` |
| 규칙 이전에 만든 컨테이너의 재시작 | 아니다 (생성이 아니다) | — | start·restart와 restart policy는 평가하지 않는다. plugin을 붙이기 전 VM의 컨테이너 7개(Coolify 6개, 대조 앱 1개)가 모두 `Memory=0`이었다(`logs/coolify-container-memory-before.txt`) |
| BuildKit 빌드 단계 | 아니다 | — | gRPC는 authz 대상이 아니다 [1]. 시험하지 않았다 |

`docker compose up`이 서비스 두 개 중 하나만 거부당하면, 허용된 서비스는 `created` 상태로 남는다(`compose-mixed`). Coolify의 rolling update는 새 컨테이너 생성이 거부되면 이전 컨테이너를 유지했다. Coolify 자체 컨테이너를 upgrade처럼 다시 만들면(`compose up --force-recreate redis`) 생성이 거부되고 기존 `coolify-redis`는 계속 돌았다.

## L: latency

같은 dockerd에서 plugin을 SIGHUP reload로 켜고 끄며 상한 있는 `POST /containers/create`(alpine, 64 MiB)의 왕복 시간을 Python `http.client`로 쟀다. 생성한 컨테이너는 시간 밖에서 지웠다. 끔 상태 확인은 `docker info`가 아니라 거부 probe로 했다(이유는 U 참조).

| Run | Layout | Design | n (each) | create p50 on / off | create p95 on / off | **diff of p95** | paired diff p95 |
|---|---|---|---|---|---|---|---|
| single-b1 | single | 요청마다 교대 | 300 | 85.40 / 80.81 | 122.00 / 127.56 | **−5.56** | 34.50 |
| front-b1 | front+eval | 요청마다 교대 | 300 | 85.35 / 80.56 | 127.30 / 127.53 | **−0.23** | 29.14 |
| single | single | 25개 블록 교대 | 200 | 70.18 / 66.29 | 95.17 / 88.13 | 7.05 | 32.50 |
| front | front+eval | 25개 블록 | 200 | 90.70 / 74.12 | 148.73 / 148.58 | 0.15 | 84.78 |
| front-r2 | front+eval | 25개 블록 | 300 | 76.39 / 70.48 | 137.98 / 110.97 | 27.01 | 53.29 |
| front-n600 | front+eval | 50개 블록 | 600 | 78.46 / 66.88 | 125.17 / 96.60 | 28.56 | 57.07 |

단위는 ms. 원자료는 `logs/latency-*.csv`.

| 직접 잰 plugin 비용 | p50 | p95 | n |
|---|---|---|---|
| plugin 안 판정 시간, single (gated 요청) | 0.104 ms | 0.197 ms | 1176 |
| plugin 안 판정 시간, front→eval (gated 요청) | 0.572 ms | 0.999 ms | 250 |
| `GET /containers/json` 왕복 증가분 (fast path, b1 run) | +0.85–0.91 ms | +1.12–1.20 ms | 300 |

- **11의 L을 "켬 p95 − 끔 p95"로 읽으면 모든 run에서 50 ms 이하다(최대 28.56 ms).** 판정에 쓴 값은 권장 구성인 front-b1의 −0.23 ms다.
- **"짝지은 차이의 p95"로 읽으면 결과가 설계에 달린다.** 요청마다 교대한 run은 29–35 ms로 통과다. 블록 교대 run 4개 중 3개는 53–85 ms로 문턱을 넘는다. 짝지은 차이에는 두 표본 각각의 잡음이 들어간다. create 자체의 p95가 약 90–150 ms로 흔들리기 때문에 차이의 꼬리가 plugin 비용(약 1 ms)보다 잡음을 더 반영한다 `[INFERENCE]`.
- 요청마다 교대하는 설계는 블록 run의 흔들림을 본 **뒤에** 바꿨다. 사전 등록된 설계가 아니다. 블록 run 결과도 지우지 않고 위 표에 남겼다.
- 블록 run에서 켬 쪽 p50이 4–17 ms 높게 나온 원인은 찾지 못했다. plugin 안 판정 시간(1 ms 미만)으로는 설명되지 않는다.

## F: failure mode

### Without mitigation (single process, no supervisor)

| Scenario | create (상한 없음) | create (상한 있음) | ps | logs | stop | Log |
|---|---|---|---|---|---|---|
| 정상 | 거부 0.03 s | 성공 0.16 s | 0.06 s | 0.04 s | 1.33 s | `logs/f-failure.tsv` |
| plugin 죽음 (SIGKILL, socket 파일 남음) | 실패 32.05 s | 실패 32.05 s | 실패 47.05 s | 실패 47.05 s | 실패 47.06 s | 같음 |
| plugin 멈춤 (모든 handler에서 120 s sleep) | 45 s client timeout까지 대기 | 대기 | 대기 | 대기 | 대기 | 같음 |

죽음일 때의 오류는 `plugin ratchet failed with error: Post "http://plugin.moby.localhost/AuthZPlugin.AuthZReq": dial unix /run/docker/plugins/ratchet.sock: connect: connection refused`다. CLI 명령은 `/_ping`과 본 요청을 차례로 보내서 retry 시간이 더해진다(47 s). 멈춤일 때 daemon 쪽 timeout은 없다. plugin이 답할 때까지 요청이 묶인다. 두 경우 모두 이미 실행 중인 컨테이너는 계속 돌았다(`ctr task ls`로 RUNNING 확인).

### With mitigation (front + eval + supervisor + watchdog)

완화책은 세 가지를 겹친다. (1) front/eval 분리: front는 규칙 파일도 body도 보지 않는 작은 프로세스다. gated 요청만 eval에 1.5 s timeout으로 넘긴다. (2) supervisor: 프로세스가 끝나면 0.2 s 뒤 다시 띄운다(DinD는 shell loop, VM은 systemd `Restart=always`, `RestartSec=200ms`). (3) watchdog: 0.5 s마다 `GET /_ping` 판정을 1 s timeout으로 물어 2번 실패하면 front를 SIGKILL한다.

| Scenario | create (상한 없음) | create (상한 있음) | ps | logs | stop (`-t 1`) |
|---|---|---|---|---|---|
| eval 죽음 (재시작 안 함) | 거부 0.03 s, "evaluator unavailable ... (fail-closed)" | 거부 0.04 s | 0.05 s | 0.04 s | 1.28 s |
| eval 멈춤 (600 s sleep) | 거부 1.54 s, "context deadline exceeded" | 거부 1.54 s | 0.05 s | 0.04 s | 1.30 s |
| front 죽음 (SIGKILL, supervisor가 재시작) | 규칙대로 거부 1.05 s | 성공 1.13 s | 1.06 s | 1.04 s | 2.26 s |
| front 멈춤 (SIGSTOP, watchdog이 kill) | 규칙대로 거부 3.75 s | 성공 3.83 s | 3.77 s | 3.75 s | 4.99 s |

VM(systemd)에서 같은 시험의 결과: front SIGKILL 직후 `docker ps` 1.15 s, front SIGSTOP 직후 4.10 s, eval SIGSTOP 중 `docker ps` 0.11 s와 상한 있는 create 거부 1.57 s. `systemctl restart docker`는 plugin이 먼저 떠 있어 12.9 s에 끝났고, 컨테이너 7개(Coolify 6개, 앱 1개)가 restart policy로 돌아왔다(`logs/coolify-vm-failure.tsv`).

**완화책이 실험으로 확인됐다.** evaluator(규칙 평가, 파일 읽기 등 복잡한 부분)가 죽거나 멈춰도 조회·로그·정지는 지연 없이 동작하고, 생성만 거부된다. front가 죽거나 멈추면 모든 요청이 1–4 s 늦어지지만 실패하지 않는다. front와 supervisor가 함께 멈추면 완화책 없는 경우로 돌아간다. 그래서 front는 작게 유지해야 한다.

### Daemon lifecycle

| Scenario | 결과 | Log |
|---|---|---|
| plugin 없이 dockerd 시작 (`authorization-plugins: ["ratchet"]`) | 1, 2, 4, 8 s 재시도 후 `failed to validate authorization plugin: plugin "ratchet" not found`로 종료 (약 15 s) | `logs/f-start-plugin-missing.log` |
| 없는 plugin 이름(오타)을 넣고 SIGHUP | 약 15 s 재시도 후 `level=fatal msg="Error validating authorization plugin"`. dockerd 종료, DinD 컨테이너 종료 | `logs/f-reload-typo.log` |
| 활성화된 plugin이 죽은 상태에서 SIGHUP | reload 성공(이미 캐시된 plugin), dockerd 유지. 이후 요청은 위 "plugin 죽음"처럼 실패 | `logs/f-reload-plugin-down.log` |

dockerd 문서는 reload가 실패해도 "won't stop execution"이라고 쓴다 [2]. 소스는 authz plugin 검증 실패에 `log.Fatal`을 부른다 [8]. 실측은 소스와 같다. 운영 절차에서 `daemon.json`의 plugin 이름을 바꾸는 일은 dockerd 재시작과 같은 위험으로 다뤄야 한다.

## U: rule update

| Step | 규칙 파일 | 상한 없음 / 64m / 256m | 결과 |
|---|---|---|---|
| rev 1 | enforce | 거부 | 0.03 s |
| rev 2 | audit | 허용 (기록만) | 즉시 반영 |
| rev 3 | enforce, `min_bytes` 128 MiB | 64m 거부, 256m 허용 | 즉시 반영 |
| rev 4 | 깨진 JSON | 64m 거부 (`rev 3` 메시지) | 마지막 정상 snapshot 유지 |
| (삭제) | 파일 없음 | 64m 거부 (`rev 3`) | 유지 |
| rev 5 | enforce | 거부, 64m 허용 | 즉시 반영 |

dockerd PID는 처음과 끝이 같았다(36 → 36, `logs/u-update.log`). VM에서도 rev 10 → 11(helper 예외 추가) → 12(audit) → 13(enforce)을 dockerd 재시작 없이 바꿨다. plugin 자체도 실행 중인 dockerd에 `daemon.json` 수정 + `systemctl reload docker`로 붙였다. MainPID는 7674 → 7674였다(`logs/coolify-plugin-install.log`). 이 결과는 Docker 문서의 "You do need to restart the Docker daemon to add a new plugin" [1]과 다르고, 같은 문서의 reload 설명과 같다.

**규칙 변경에 daemon 재시작은 필요 없다.** 대신 reload에는 함정이 둘 있다.

| 함정 | 실측 | Log |
|---|---|---|
| `authorization-plugins` key가 없는 `daemon.json`으로 reload하면 강제가 꺼진다 | `{}`로 reload 후 상한 없는 `docker run` 허용 | `logs/reload-toggle.tsv` |
| `docker info`의 `Plugins.Authorization`은 reload를 반영하지 않는다 | 강제가 꺼진 동안에도 `[ratchet]` 표시 | 같음 |

Coolify 설치 스크립트는 `daemon.json`을 jq로 병합하고 다른 key를 보존한다 [13]. 그래서 설치 스크립트가 plugin 설정을 지우지는 않는다. 다른 도구나 사람이 파일을 덮어쓰면 강제가 조용히 꺼지므로, 강제 여부는 `docker info`가 아니라 거부 probe로 감시해야 한다.

## Fallback: events watcher

10의 대안(E3 detect-and-revert)을 시험했다. plugin을 끈 뒤 `docker events --filter event=start`를 받아 `HostConfig.Memory == 0`이면 `docker kill`하는 shell watcher를 돌렸다(`logs/events-watcher.log`).

| 대상 | 결과 |
|---|---|
| 상한 없는 무한 loop 컨테이너 10개 | 모두 kill. 시작 이벤트 → kill 251–333 ms. kill 전에 loop를 215–240회 돌았다(값이 남은 4개 기준) |
| 즉시 끝나는 작업 (`echo > /out/short`) | kill 전에 부작용 완료, exit 0 |
| compose 서비스 (상한 없음) | kill, 368 ms |
| 상한 있는 컨테이너 | 유지 |
| `ctr`로 만든 컨테이너 | 보지 못함. 계속 RUNNING |

사후 차단은 메모리 고갈처럼 시간이 걸리는 피해는 막을 수 있다. 시작 직후의 부작용(데이터 migration, 외부 호출)은 막지 못한다. authz plugin 장애 때의 보조 수단으로는 쓸 수 있다 `[INFERENCE]`.

## What this cannot answer

- 실제 운영 서버의 부하, 여러 클라이언트의 동시 요청, 장기 실행에서의 지연과 안정성. 측정은 단일 클라이언트, 순차 요청이다.
- Coolify의 다른 경로: git webhook 배포, UI에서 새 리소스 생성 흐름, one-click Service(compose template), database, preview 배포, 예약 작업, backup helper. 이번 UI 시험은 API로 만든 앱을 UI의 Deploy 버튼으로 배포한 것이다. 모두 같은 helper와 `docker compose`를 쓴다는 소스 근거는 있지만 실측하지 않았다 `[INFERENCE]`.
- 규칙을 지킬 수 없는 Coolify 내부 컨테이너의 전체 목록. helper 외에 proxy(traefik), sentinel, error-pages 등도 상한이 없다. Coolify가 이들을 다시 만드는 기능(proxy 재시작, upgrade)이 예외 없이는 실패한다는 점은 redis 재생성으로 한 번만 확인했다.
- 사용자가 거부 메시지를 보고 실제로 고치는지(H-solution).
- 여러 plugin이 연결된 체인, TLS 기반 호출자 식별, rootless Docker.

## Unverified

- helper 컨테이너 이름을 진행 중인 Coolify 배포 uuid와 대조하는 예외는 retag 우회를 막을 수 있다 `[INFERENCE]`. 구현하지 않았다.
- dockerd가 fatal로 종료한 뒤 실제 호스트(systemd, live-restore 꺼짐)에서 컨테이너가 어떻게 되는지. DinD에서는 컨테이너 전체가 종료됐다. VM에서는 이 시나리오를 돌리지 않았다.
- 규칙 파일 재로딩은 mtime과 size만 본다. 같은 mtime 해상도 안에서 같은 크기로 두 번 바뀌면 두 번째 변경을 놓칠 수 있다 `[INFERENCE]`. inode나 hash 비교로 고칠 수 있다.
- front 멈춤 회복 중 Docker CLI의 `HEAD /_ping` 한 건이 빈 `Msg`로 거부됐다는 daemon 로그가 있다. 그 요청은 CLI가 이미 취소한 상태(status 499)였다. 원인은 확인하지 않았다.
- 블록 교대 L run에서 켬 쪽 p50이 더 높게 나온 원인.

## Sources

1. Docker docs, Access authorization plugin — https://docs.docker.com/engine/extend/plugins_authorization/ (2026-12-06 확인)
2. Docker docs, dockerd reference, Configuration reload behavior — https://docs.docker.com/reference/cli/dockerd/#configuration-reload-behavior
3. moby `docker-v29.10.1`, `pkg/authorization/middleware.go` — https://github.com/moby/moby/blob/docker-v29.10.1/pkg/authorization/middleware.go
4. moby `docker-v29.10.1`, `pkg/authorization/authz.go` — https://github.com/moby/moby/blob/docker-v29.10.1/pkg/authorization/authz.go
5. moby `docker-v29.10.1`, `pkg/plugins/client.go` — https://github.com/moby/moby/blob/docker-v29.10.1/pkg/plugins/client.go
6. moby `docker-v29.10.1`, `pkg/plugins/plugins.go` — https://github.com/moby/moby/blob/docker-v29.10.1/pkg/plugins/plugins.go
7. moby `docker-v29.10.1`, `pkg/authorization/plugin.go` — https://github.com/moby/moby/blob/docker-v29.10.1/pkg/authorization/plugin.go
8. moby `docker-v29.10.1`, `daemon/command/daemon.go` (`validateAuthzPlugins`, `reloadConfig`) — https://github.com/moby/moby/blob/docker-v29.10.1/daemon/command/daemon.go
9. moby `docker-v29.10.1`, `daemon/internal/runconfig/config.go` — https://github.com/moby/moby/blob/docker-v29.10.1/daemon/internal/runconfig/config.go
10. moby `docker-v29.10.1`, `daemon/server/httputils/httputils.go` (`CheckForJSON`) — https://github.com/moby/moby/blob/docker-v29.10.1/daemon/server/httputils/httputils.go
11. Coolify v4.7.10, `app/Jobs/ApplicationDeploymentJob.php` (helper `docker run`, L3740–3753) — https://github.com/coollabsio/coolify/blob/v4.7.10/app/Jobs/ApplicationDeploymentJob.php
12. Coolify v4.7.10, `routes/ai.php` (MCP route, middleware), `app/Mcp/Tools/Deploy.php`, `app/Mcp/Concerns/CallsRestApi.php` — https://github.com/coollabsio/coolify/tree/v4.7.10/app/Mcp
13. Coolify install script (daemon.json 병합, "Configuring Docker daemon" 단계) — https://cdn.coollabs.io/coolify/install.sh (2026-12-06 확인)
14. Ubuntu 24.04 cloud image — https://cloud-images.ubuntu.com/noble/current/ (SHA256 `04e8f246…6c94` 확인)
15. 실험 코드와 원자료 — `spikes/authz/` (README.md에 재현 명령)
