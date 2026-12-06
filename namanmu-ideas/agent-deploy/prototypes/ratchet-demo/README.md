---
scope: 나만무 ratchet — 사고 1건이 규칙이 되어 모든 배포 경로에서 재발을 막는 흐름의 throwaway 시연
role: 재현 절차, 측정값, storyboard 3종. 제품 코드가 아니다. 판정 문서(11–15)는 건드리지 않는다
updated: 2026-12-06
---

# Ratchet demo

격리된 KVM VM 안의 Coolify v4.7.10 서버 하나에서 아래 흐름을 한 번에 돌렸다. 모든 단계는 실제로 실행했고, 출력은 `out/`에 있다. 한 단계만 시뮬레이션이다(9f, 아래 Storyboard c).

```text
baseline(A, B) → MCP 배포 사고(B OOM) → 사고 기록 자동 생성 → LLM 규칙 제안 → replay
→ 오탐 검사 + scope 조정 → 터미널 승인 → plugin에 규칙 반영(daemon 재시작 없음)
→ docker run · Coolify API · Coolify UI로 같은 실수 → 거부, 한도 있는 배포 → 통과
```

## Result

| Step | 결과 | 근거 |
|---|---|---|
| 1 Baseline | report-worker(A, 78 MiB)와 billing-api(B, 465 MiB). 둘 다 Coolify 기본값 `limits_memory=0`(무제한) | `out/01-incident.log` |
| 2 Incident | MCP `manage_env` + `deploy`로 A를 WORKERS=12×200 MB로 배포(`is_mcp: true`). 새 A가 3 s 만에 2.4 GiB. host 가용 메모리 2262 → 51 MiB. kernel OOM killer가 **B를 8번** 죽였고(docker `oom` 이벤트 8건, exit 137), B health probe 70개 중 33개 실패(16:30:42.5–16:31:14.0). 대기 중 on-call 대역(collector)이 25 s 뒤 A를 kill | `out/incident/`, `out/01-incident.cast` |
| 3 Incident record | `build_incident.py`가 docker events, `docker inspect`, `/proc/meminfo`, cgroup `memory.current`, B `/health`, `journalctl -k`에서 기록을 만든다. 손으로 쓴 값은 없다. `impact_at`=첫 probe 실패, `causal_containers`=사고 배포가 만든 컨테이너 | `out/records/`, `out/03-incident-record.log` |
| 4 Proposal | `completion` 1회(8.6 s). LLM은 proposer view만 본다(label, 피해 시각, 정상 기록 없음). 결과: template `require-memory-limit` Gate, mode `audit`, `memory_bytes > 0` + `<= host RAM/2` | `out/proposals/` |
| 5 Replay | check.py: V valid. A의 create(16:30:38.590)에서 발화, 피해(16:30:42.546) **3.6 s 전** | `out/05-06-replay-fp.log` |
| 6 FP + scope | 지금 서버의 두 앱 모두 걸린다(둘 다 무제한). 14의 정상 기록 37/48에 걸린다. scope를 코드로 정했다: 새 create는 enforce, 기존 무제한 앱 B는 audit만(label 예외). 사고를 낸 A는 예외에서 뺀다 | `out/scope.json` |
| 7 Approval | 터미널 `read -p` 프롬프트. 녹화에서는 `rec.py --answer`가 `y`를 입력했다(로그에 표시) | `out/02-enforce.cast` |
| 8 Enforcement | 승인 → 첫 거부 **1223 ms**(SSH로 VM에 복사 포함). VM 안 파일 교체 → 첫 거부 **104 ms**. dockerd PID 7598 → 7598 | `out/enforce/enforce-timing.json` |
| 9a `docker run` | 거부. 명령 wall time **68 ms**, plugin 판정 0.66 ms | `out/enforce/9a-docker-run-nolimit.txt` |
| 9b Coolify API | 배포 `failed`. create 요청 판정 0.18 ms. 배포 요청부터 실패까지 약 9 s(이미지 build 포함). 기존 A 컨테이너는 유지 | `out/enforce/9b-*` |
| 9c Coolify UI | 헤드리스 Chromium이 Redeploy를 눌렀다. 배포 로그 화면에 빨간 글씨로 거부 메시지. 클릭부터 실패까지 약 7 s | `out/enforce/9c-coolify-ui-deploy.png`, `.txt` |
| 9d Compliant | `docker run --memory 256m` 통과. Coolify `limits_memory=512m` 배포 `finished`. 같은 12×200 MB 부하에서 A는 **자기 512 MiB 한도 안에서** OOM(`OOMKilled=true`), B는 health 200 유지 | `out/enforce/9d-*`, `out/02-enforce.log` |
| 9e Grandfathered | B 재배포 `finished`. plugin은 `audit: would deny`만 기록 | `out/enforce/9e-*`, `plugin-journal.log` |
| 9f Simulated upgrade | DB에서 A의 `limits_memory`를 `'0'`으로 되돌린 뒤 재배포 → 거부. 실행 중인 A는 512m 유지 | `out/enforce/9f-*` |

### Denial message as Coolify shows it

Coolify API 배포 로그, UI 배포 화면, `docker run` 모두 같은 줄이다(`out/enforce/9b-coolify-api-deploy.log`):

```text
service:bse9xogegtwhj6biblp3y1tu-20261206T163725:1 Error response from daemon: authorization denied by plugin ratchet: [R-DEMO-01 rev 20] Memory limit is missing. An unlimited container can use all host RAM and get neighbouring apps OOM-killed. (incident DEMO-01) Fix: Set a memory limit for the app (for example in Coolify: Resource Limits > Maximum Memory Limit). Base it on the app's peak RSS plus some headroom, and keep it at or below half of host RAM.
```

규칙 ID, revision, 원인 사고, 이유, 고치는 방법이 한 줄에 다 들어 있다. 메시지와 fix 문장은 LLM 제안의 `message`, `fixHint`를 그대로 썼다. UI에서는 이 줄이 `Deployment failed: Rolling update failed ... docker compose ... up --build -d` 아래에 나온다. 화면 하단의 "No notifications enabled" 팝업이 메시지 일부를 가린다(`9c-coolify-ui-deploy.png`).

### Latency, read carefully

| Path | 측정 | 값 |
|---|---|---|
| `docker run` | 명령 시작 → 거부 출력 (VM 안) | 68 ms |
| 모든 경로 | plugin 판정 시간 (`took=`) | 0.18–0.73 ms |
| Coolify API | `POST /deploy` → 배포 `failed` | 약 9 s (16:37:24.9 → 16:37:33.9) |
| Coolify UI | Redeploy 클릭(16:37:42) → 로그에 거부(16:37:49.8) | 약 7–8 s |

"약 1 s 안에 거부"는 **create 요청 기준으로는 성립하고, Coolify 배포 기준으로는 성립하지 않는다.** Coolify는 helper 컨테이너를 띄우고 이미지를 build한 뒤에야 `containers/create`를 부른다. 그래서 사람이 보는 대기는 6–9 s다. 거부를 build 앞으로 당기려면 Coolify 쪽 사전 검사(배포 설정을 읽는 검사)가 필요하다 `[INFERENCE]`.

## Storyboards

세 storyboard는 **같은 실행**(위 표, 같은 `out/`)을 쓰고 framing만 다르다. 장면 번호는 위 Step 번호와 같다.

### (a) An AI agent made the mistake

| Scene | Caption |
|---|---|
| First | "Claude Code가 '리포트 워커 좀 빠르게 해 줘'를 받아 MCP로 Coolify에 배포했다. 코드는 맞았다. 메모리 한도는 아무도 묻지 않았다." |
| 1 | 4 GB 서버 하나에 앱 두 개. 둘 다 Coolify 기본값, 메모리 무제한. |
| 2 | 에이전트가 `manage_env` → `deploy`. 배포는 `finished`. 3초 뒤 결제 API가 OOM으로 8번 죽는다. 에이전트의 화면에는 성공만 보인다. |
| 3 | 서버가 docker 이벤트와 커널 로그로 사고 기록을 직접 만든다. 누가 배포했는지(`is_mcp: true`)도 남는다. |
| 4 | LLM이 기록만 보고 규칙을 제안한다: "앱 컨테이너는 메모리 한도 필수." |
| 5 | Replay: 이 규칙이 있었다면 피해 3.6초 전, 배포 순간에 막았다. |
| 6 | 그대로 켜면 지금 돌고 있는 결제 API도 막힌다. 기존 앱은 감시만, 새 배포는 강제로 범위를 좁힌다. |
| 7 | 사람이 터미널에서 `y`. |
| 8 | 1.2초 뒤 서버 전체에 반영. Docker 재시작 없음. |
| 9 | 에이전트가 다시 같은 배포를 하면 Coolify가 거부 메시지를 돌려준다: 규칙 ID, 이유, 고치는 법. 에이전트는 이 문장을 읽고 `limits_memory`를 넣어 다시 배포할 수 있다 `[INFERENCE]`. 사람이 UI에서 눌러도, `docker run`으로 우회해도 같은 문장이다. |

관찰: **보여 줄 수 있다.** 사고 배포는 실제로 Coolify MCP endpoint로 들어갔고 Coolify가 `is_mcp: true`로 기록했다. 다만 Claude Code 본체가 아니라 같은 JSON-RPC `tools/call`을 curl로 보냈다. 거부 메시지를 받은 에이전트가 스스로 고치는 장면은 돌리지 않았다.

### (b) A teammate made it at night

| Scene | Caption |
|---|---|
| First | "새벽 1시, 팀원이 리포트 워커 동시성을 12로 올리고 배포 버튼을 눌렀다. 아침에 결제 API가 밤새 재시작한 로그가 남아 있었다." |
| 1 | 같은 서버, 같은 두 앱. |
| 2 | 배포는 성공으로 끝난다. 결제 API가 OOM으로 죽고 다시 뜨기를 반복한다. on-call이 30초 만에 워커를 내린다. |
| 3 | 회고 문서를 쓰는 대신 서버가 사고 기록을 만든다. |
| 4–6 | 제안, replay(3.6초 앞), 오탐 검사와 범위 조정은 (a)와 같다. |
| 7 | 다음 날 아침 리드가 승인한다. |
| 8 | 규칙이 켜진다. |
| 9 | 다른 팀원이 다음 주에 UI에서 같은 실수를 한다. 배포 화면에 빨간 줄로 "왜 막혔고 어떻게 고치는지"가 나온다. 한도를 넣으면 같은 부하에서도 워커만 자기 한도 안에서 죽고 결제 API는 멀쩡하다(9d). |

관찰: **보여 줄 수 있다.** 실제 실행에서는 사고 배포가 MCP였으므로 "UI 버튼" 장면은 9c의 UI 재현으로 대신한다. 사고 시점의 배포 경로를 UI로 바꾸려면 stage1의 MCP 호출을 `ui_deploy.py`로 바꾸면 된다. 그 실행은 하지 않았다. "on-call 30초"는 사람이 아니라 collector가 25 s 뒤 자동으로 kill한 것이다.

### (c) A platform upgrade reset a default

| Scene | Caption |
|---|---|
| First | "아무도 배포 설정을 바꾸지 않았다. Coolify를 업그레이드했더니 마이그레이션이 워커의 메모리 한도를 기본값(무제한)으로 되돌렸다." |
| 1–8 | 사고와 규칙화는 (a)와 같다. 사고 원인 설명만 "업그레이드 뒤 첫 재배포"로 바뀐다. |
| 9f | 규칙이 켜진 뒤 같은 일이 다시 일어난다: A의 `limits_memory`가 `'0'`으로 돌아간 상태에서 Coolify가 재배포한다. 거부. 한도가 있는 기존 컨테이너는 그대로 돈다. |

관찰: **기술적으로는 보이지만 시뮬레이션이다.** 9f는 Coolify 업그레이드를 실행하지 않았다. `coolify-db`에서 `UPDATE applications SET limits_memory='0'`을 직접 실행해 "마이그레이션이 값을 되돌렸다"를 흉내 냈다. 기본값 자체는 실제다(`information_schema`에서 `limits_memory` 기본값 `'0'` 확인, `out/01-incident.log` Step 1). 실제 Coolify 버전에서 이런 마이그레이션이 있었는지는 확인하지 않았다. 12가 찾은 업그레이드 재발 3건은 Dokku 설정 되돌림(`config_env`)이었고 메모리 한도가 아니다. 그래서 이 storyboard를 쓰려면 "시뮬레이션"이라고 화면에 밝혀야 한다. 또 이 장면에서 규칙이 막는 것은 **재배포**뿐이다. 업그레이드가 실행 중인 컨테이너를 재생성하지 않고 설정만 바꾸면, 다음 배포 전까지 아무것도 걸리지 않는다.

### Which storyboard the prototype supports

| Storyboard | 이 실행으로 보여 줄 수 있나 | 실제 / 시뮬레이션 | 약한 지점 |
|---|---|---|---|
| (a) AI agent | 예 | 실제 MCP 경로(`is_mcp: true`) | Claude Code 본체는 아니다. 에이전트가 거부 메시지로 스스로 고치는 장면이 없다 |
| (b) Teammate at night | 예 | 사고는 MCP, 재발 시도는 실제 UI | 사고 장면의 경로가 UI가 아니다. on-call은 스크립트다 |
| (c) Platform upgrade | 부분적 | 기본값은 실제, "업그레이드"는 DB UPDATE로 흉내 | 실제 업그레이드 재현이 없다. 12의 업그레이드 재발 사례와 사고 종류가 다르다 |

## Files

| Path | Content |
|---|---|
| `app/Dockerfile` | A와 B가 같이 쓰는 앱. env로 상주 메모리(`CACHE_MB`), worker 수와 크기(`WORKERS`, `WORKER_MB`)를 정한다 |
| `scripts/lib.sh` | VM SSH, Coolify API, Coolify MCP(`tools/call`), B health helper |
| `scripts/collector.py` | VM 안에서 1 s마다 표본, docker events, kernel OOM 줄을 모으고 on-call 대역으로 A를 kill |
| `scripts/stage1-incident.sh` | Step 1–2 |
| `scripts/build_incident.py` | Step 3. `out/records/{incidents,proposer-view}/DEMO-01.json` |
| `scripts/propose_demo.py` | Step 4. `validation-data/rules/propose.py`의 SYSTEM, TASK, OUT_SCHEMA를 그대로 쓴다 |
| `scripts/replay.py` | Step 5–6. `validation-data/rules/check.py`의 `CelRule`, `score`를 그대로 쓴다 |
| `scripts/compile_rule.py` | 승인된 CEL을 spike plugin의 `rules.json`으로 바꾼다. `memory_bytes > 0`만 옮길 수 있다 |
| `scripts/stage2-enforce.sh` | Step 7–9 |
| `scripts/rec.py` | asciicast v2 녹화기(stdlib). asciinema가 호스트에 없고 설치하지 않았다 |
| `rules/rules-r0-empty.json`, `rules/rules-r20-approved.json` | plugin 설치 때의 빈 규칙, 승인 후 규칙 |
| `out/01-incident.cast`, `out/02-enforce.cast` | 터미널 녹화. `asciinema play`나 asciinema-player로 재생 |
| `out/*.log` | 같은 녹화의 텍스트 |
| `out/incident/` | 사고 원자료 |
| `out/enforce/` | 거부 로그, Coolify 배포 JSON, UI screenshot, plugin journal, 시간 측정 |
| `out/incident-run{1,2}-thrash/`, `out/incident-run{4,5}-partial/` | 실패한 앞선 실행. 아래 Notes |

## Reproduce

모든 Docker 자원 이름은 `nmm-`로 시작한다. 호스트 daemon 설정은 바꾸지 않는다. VM 4 GiB, 컨테이너 상한 5 GiB.

```bash
AD=~/dev/learning/krafton-jungle/namanmu-ideas/agent-deploy
S=$AD/spikes/authz; DEMO=$AD/prototypes/ratchet-demo

# 0. VM + Coolify + API/MCP token: spikes/authz/README.md "Phase B"의 첫 블록 그대로
#    (cloud image, ssh key, nmm-qemu:local, nmm-net, nmm-coolify-vm, install.sh, tinker로 token)

# 0b. plugin을 빈 규칙으로 설치 (dockerd reload, 재시작 없음)
(cd $S/plugin && CGO_ENABLED=0 go build -trimpath -ldflags='-s -w' -o ../bin/ratchet-authz .)
docker exec nmm-coolify-vm mkdir -p /tmp/x && docker cp $DEMO/rules/rules-r0-empty.json nmm-coolify-vm:/tmp/x/rules.json
docker exec nmm-coolify-vm sh -c 'O="-q -i /cache/id_ed25519 -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null"; ssh $O -p 2222 ubuntu@localhost mkdir -p /tmp/ratchet && scp $O -P 2222 /spike/bin/ratchet-authz /spike/scripts/watchdog.sh /tmp/x/rules.json /spike/coolify/vm-install-plugin.sh ubuntu@localhost:/tmp/ratchet/'
$S/coolify/vm.sh 'sudo docker pull -q alpine:3.22; sudo docker pull -q python:3.13-alpine; sudo sh /tmp/ratchet/vm-install-plugin.sh'

# 1. 앱 A, B 만들기 (Dockerfile build pack). uuid는 ~/.cache/nmm-vm/ids에 저장
SV=$($S/coolify/api.sh call GET /servers | jq -r '.[0].uuid')
P=$($S/coolify/api.sh call POST /projects '{"name":"nmm-shop"}' | jq -r .uuid)
DF=$(base64 -w0 $DEMO/app/Dockerfile)
mk() { $S/coolify/api.sh call POST /applications/dockerfile "$(jq -nc --arg p $P --arg s $SV --arg d "$DF" --arg n $1 \
  '{project_uuid:$p,server_uuid:$s,environment_name:"production",name:$n,dockerfile:$d,ports_exposes:"8080",instant_deploy:false}')" | jq -r .uuid; }
B=$(mk billing-api); A=$(mk report-worker)
env() { $S/coolify/api.sh call POST /applications/$1/envs "$(jq -nc --arg k $2 --arg v $3 '{key:$k,value:$v}')"; }
env $B APP_NAME billing-api; env $B CACHE_MB 450
env $A APP_NAME report-worker; env $A WORKERS 1; env $A WORKER_MB 60
echo "A=$A B=$B P=$P SV=$SV" > ~/.cache/nmm-vm/ids
for x in $B $A; do $S/coolify/api.sh wait $($S/coolify/api.sh deploy $x) | tail -1; done

# 2. Step 1-2 (약 2.5분). 녹화 + 텍스트
cd $DEMO && mkdir -p out/incident
python3 scripts/rec.py out/01-incident.cast -- bash scripts/stage1-incident.sh > out/01-incident.log 2>&1

# 3. Step 3
python3 scripts/build_incident.py out > out/03-incident-record.log

# 4. Step 4 -- omp eval Python cell:
#    exec(open("<DEMO>/scripts/propose_demo.py").read()); await propose_demo(completion)

# 5-6. Step 5-6 (checker image: python:3.13-slim + cel-expr-python cel-python pyyaml jsonschema protobuf)
printf 'FROM python:3.13-slim\nRUN pip install --no-cache-dir cel-expr-python cel-python pyyaml jsonschema protobuf\n' | docker build -q -t nmm-rules:local -
source scripts/lib.sh; mkdir -p out/live
vm 'sudo docker inspect $(sudo docker ps -q --filter label=coolify.type=application)' > out/live/inspect-live.json
R=$AD/validation-data/rules
docker run --rm --user $(id -u):$(id -g) -v $R:/rules:ro -v $PWD:/demo nmm-rules:local python /demo/scripts/replay.py /demo/out | tee out/05-06-replay-fp.log
docker run --rm --user $(id -u):$(id -g) -v $R:/rules:ro -v $PWD:/demo nmm-rules:local python /demo/scripts/compile_rule.py /demo/out 20 > rules/rules-r20-approved.json

# 7-9. Step 7-9 (약 3분). 사람이 직접 y를 치려면 rec.py의 --answer를 빼고 터미널에서 실행
docker build -q -t nmm-pw:local -f $S/coolify/Dockerfile.pw $S/coolify/
python3 scripts/rec.py out/02-enforce.cast --answer 'Approve R-DEMO-01.*\[y/N\] $=y' -- bash scripts/stage2-enforce.sh > out/02-enforce.log
```

### Cleanup

```bash
docker rm -f nmm-coolify-vm nmm-pw nmm-rules 2>/dev/null
docker volume rm nmm-coolify-vm
docker network rm nmm-net
docker rmi nmm-qemu:local nmm-pw:local nmm-rules:local mcr.microsoft.com/playwright/python:v1.65.3-noble
rm -rf ~/.cache/nmm-vm
docker ps -a --filter name=nmm- ; docker volume ls --filter name=nmm-
```

## Notes

- **사고 재현이 쉽지 않았다.** 처음 두 번은 메모리 압박이 VM 전체를 멈췄다. run 1(8×380 MB)에서는 OOM killer가 B만이 아니라 `systemd`, `sd-pam`, Coolify의 `postgres`까지 죽였고, Coolify 배포는 SSH banner timeout으로 끝났다(`out/incident-run1-thrash/`). run 2(6×400 MB)에서는 A의 worker가 먼저 죽어 B는 멀쩡했다. 12×200 MB로 바꾸자 B(상주 450 MB, 단일 프로세스)가 OOM killer의 첫 희생자가 됐다. 즉 "이웃이 죽는다"는 결과는 부하 모양에 따라 달라진다. run 4, 5는 사고 자체는 같았지만 녹화 스크립트가 멈춰 partial로 남겼다(VM이 메모리 부족일 때 SSH가 멈춘다. `timeout` 아래에서 `docker exec -i`가 SIGTTIN으로 멈춘다).
- B의 `restarts=40`은 run 1–5에 걸쳐 누적된 값이다. 최종 run(run 6)에서 늘어난 재시작은 8번이다(24 → 32는 run 5, 32 → 40은 run 6).
- **spike plugin에는 CEL 엔진이 없다.** `compile_rule.py`는 `container.memory_bytes > 0` 한 줄만 plugin의 `memory_limit_required`로 옮긴다. LLM이 제안한 두 번째 검증 `memory_bytes <= host.mem_total_bytes / 2`는 시행되지 않았다(`rules-r20-approved.json`의 `source.not_compiled`). replay와 오탐 검사는 두 검증을 모두 쓴 CEL 규칙으로 했다. 즉 검증한 규칙과 시행한 규칙이 정확히 같지는 않다.
- LLM은 `mode: audit`을 제안했다. 이유로 "billing-api도 한도가 없어서 enforce면 다음 재배포가 막힌다"고 썼다. 시행 범위(새 배포 enforce + 기존 앱 audit)는 LLM이 아니라 `replay.py`의 고정 코드가 정했다.
- Coolify helper 이미지 예외(`coollabsio/coolify-helper:`)는 13과 같은 이유로 넣었다. 같은 13의 retag 우회는 여기서도 그대로다.
- 9d에서 A의 컨테이너는 512 MiB 한도 안에서 OOM이 났다(`OOMKilled=true`). 즉 규칙은 A를 고치지 않는다. 피해를 A 안에 가둔다.
- `out/`의 공인 IP는 `<public-ip-redacted>`로 바꿨다. token과 비밀번호는 버린 VM의 것이다.
