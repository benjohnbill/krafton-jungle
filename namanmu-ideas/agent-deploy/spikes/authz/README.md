---
scope: 나만무 ratchet 검증 — H-method-enforce 실험 코드와 로그
role: 13-enforcement-spike.md의 재현 절차. 결과 해석은 13에 있다
updated: 2026-12-06
---

# Authz enforcement spike

13-enforcement-spike.md의 측정을 다시 돌리는 절차다. 모든 Docker 자원 이름은 `nmm-`로 시작한다. 호스트 Docker daemon 설정은 건드리지 않는다.

## Layout

| Path | Content |
|---|---|
| `plugin/main.go` | Docker authorization plugin (`ratchet-authz`). Go stdlib만 쓴다. `-mode single`, `-mode front`, `-mode eval` |
| `rules/rules.json` | 규칙 파일. plugin이 요청마다 mtime·size를 보고 다시 읽는다 |
| `scripts/dind-start.sh` | Phase A DinD 진입점. plugin을 먼저 띄우고 dockerd를 시작한다 (`LAYOUT=single\|front\|none\|missing`) |
| `scripts/supervise.sh`, `scripts/watchdog.sh` | 완화책: 재시작 감독, 무응답 감시 |
| `scripts/p-paths.sh` | P: `docker run`, Engine API 변형 16개, `docker compose up`, swarm service, `ctr` |
| `scripts/decode-mismatch.sh`, `scripts/naive_plugin.py` | JSON 해석 차이로 생기는 우회 시연 (Python plugin) |
| `scripts/latency.py` | L: plugin 켬/끔을 SIGHUP reload로 바꾸며 `POST /containers/create` 지연 측정 |
| `scripts/f-failure.sh` | F: plugin 죽음·멈춤 때 create, ps, logs, stop |
| `scripts/u-update.sh` | U: daemon 재시작 없이 규칙 변경 |
| `scripts/events-watcher.sh`, `scripts/events-test.sh` | 10의 사후 차단 fallback |
| `compose/*.yaml` | compose 시험 파일 |
| `coolify/` | Phase B: KVM VM, Coolify 설치, plugin systemd 설치, API·MCP·UI 구동 스크립트 |
| `logs/` | 측정 원자료 |

## Phase A (DinD)

```bash
S=$PWD   # this directory
(cd plugin && CGO_ENABLED=0 go build -trimpath -ldflags='-s -w' -o ../bin/ratchet-authz .)

docker run -d --name nmm-authz-a --privileged --memory 3g -e LAYOUT=single \
  -v $S:/spike:ro -v nmm-authz-a-data:/var/lib/docker \
  --entrypoint /spike/scripts/dind-start.sh docker:dind
docker exec nmm-authz-a sh -c 'apk add -q curl jq coreutils python3 bc; for i in alpine:3.22 busybox:latest nginx:alpine; do docker pull -q $i; done'

# P (paths) and the decode-mismatch demo
docker exec nmm-authz-a /spike/scripts/p-paths.sh > logs/p-paths-single.tsv
docker exec nmm-authz-a /spike/scripts/decode-mismatch.sh > logs/decode-mismatch.tsv

# L (single layout). Block size 1 = plugin toggled before every request.
docker exec nmm-authz-a python3 /spike/scripts/latency.py single-b1 300 1
docker exec nmm-authz-a cat /tmp/latency-single-b1.csv > logs/latency-single-b1.csv

# F baseline (single layout)
docker exec nmm-authz-a /spike/scripts/f-failure.sh baseline-healthy
docker exec -e T=60 nmm-authz-a /spike/scripts/f-failure.sh baseline-dead
docker exec nmm-authz-a sh -c 'rm -f /run/ratchet/single.nosupervise; nohup /spike/scripts/supervise.sh single /spike/bin/ratchet-authz -mode single >/dev/null 2>&1 &'
docker exec nmm-authz-a /spike/scripts/f-failure.sh baseline-hang; docker exec nmm-authz-a rm -f /run/ratchet/fault

# switch to the mitigation layout (front + eval + supervisor + watchdog) without restarting dockerd
docker exec nmm-authz-a sh -c '
touch /run/ratchet/single.nosupervise; kill $(cat /run/ratchet/single.pid); sleep 0.5; rm -f /run/ratchet/single.nosupervise
nohup /spike/scripts/supervise.sh eval  /spike/bin/ratchet-authz -mode eval -sock /run/ratchet/eval.sock >/dev/null 2>&1 &
nohup /spike/scripts/supervise.sh front /spike/bin/ratchet-authz -mode front >/dev/null 2>&1 &
nohup /spike/scripts/watchdog.sh front /run/docker/plugins/ratchet.sock >/dev/null 2>&1 &'

# F with mitigation. Restart eval after mitig-eval-dead, clear the fault after mitig-eval-hang.
for s in mitig-healthy mitig-eval-dead; do docker exec nmm-authz-a /spike/scripts/f-failure.sh $s; done
docker exec nmm-authz-a sh -c 'rm -f /run/ratchet/eval.nosupervise; nohup /spike/scripts/supervise.sh eval /spike/bin/ratchet-authz -mode eval -sock /run/ratchet/eval.sock >/dev/null 2>&1 &'
docker exec nmm-authz-a /spike/scripts/f-failure.sh mitig-eval-hang; docker exec nmm-authz-a rm -f /run/ratchet/fault
docker exec nmm-authz-a /spike/scripts/f-failure.sh mitig-front-dead
docker exec nmm-authz-a /spike/scripts/f-failure.sh mitig-front-hang

# U, L (front layout), events fallback
docker exec nmm-authz-a /spike/scripts/u-update.sh
docker exec nmm-authz-a python3 /spike/scripts/latency.py front-b1 300 1
docker exec nmm-authz-a /spike/scripts/events-test.sh

# daemon start with the plugin configured but not running (separate container; exits by itself)
docker run -d --name nmm-authz-f --privileged -e LAYOUT=missing -v $S:/spike:ro --entrypoint /spike/scripts/dind-start.sh docker:dind
sleep 40; docker logs nmm-authz-f 2>&1 | tail -3; docker rm nmm-authz-f
```

`latency.py`는 결과 CSV를 컨테이너의 `/tmp`에 쓴다. `docker cp`는 이 경로를 읽지 못해서 `docker exec ... cat`으로 꺼낸다. 블록 설계 실행(`latency.py front 200 25` 등)도 `logs/`에 남겼다.

## Phase B (Coolify in a KVM VM)

```bash
mkdir -p ~/.cache/nmm-vm && cd ~/.cache/nmm-vm
curl -fLO https://cloud-images.ubuntu.com/noble/current/noble-server-cloudimg-amd64.img
ssh-keygen -q -t ed25519 -N '' -f id_ed25519
cd $S
docker build --platform linux/amd64 -t nmm-qemu:local -f coolify/Dockerfile.qemu coolify/
docker network create nmm-net
docker run -d --name nmm-coolify-vm --network nmm-net --device /dev/kvm --memory 5g -e VM_MEM=4096 \
  -v nmm-coolify-vm:/vm -v ~/.cache/nmm-vm:/cache:ro -v $S/coolify:/spike-coolify:ro -v $S:/spike:ro \
  nmm-qemu:local /spike-coolify/run-vm.sh
sleep 60
coolify/vm.sh 'curl -fsSL https://cdn.coollabs.io/coolify/install.sh -o /tmp/install.sh && sudo env ROOT_USERNAME=nmmadmin ROOT_USER_EMAIL=nmm@example.com ROOT_USER_PASSWORD="Nmm-spike-Passw0rd!" AUTOUPDATE=false bash /tmp/install.sh'

# API + MCP enabled, root token for team 0 (throwaway VM)
coolify/vm.sh 'sudo docker exec coolify php artisan tinker --execute "\$s=App\Models\InstanceSettings::get(); \$s->is_api_enabled=true; \$s->is_mcp_server_enabled=true; \$s->save(); \$t=App\Models\Team::find(0); \$t->is_mcp_server_enabled=true; \$t->save(); echo App\Models\User::find(0)->createToken(\"nmm-spike\", [\"root\"], null, 0)->plainTextToken;"' | tail -1 > ~/.cache/nmm-vm/coolify-token

# control deploy without the plugin
A=$(coolify/api.sh new-app nmm-control); coolify/api.sh wait $(coolify/api.sh deploy $A)

# install the plugin (systemd units), added to the running dockerd with SIGHUP
jq '.revision=10' rules/rules.json > /tmp/rules.json && docker cp /tmp/rules.json nmm-coolify-vm:/tmp/rules.json
docker exec nmm-coolify-vm sh -c 'ssh -q -i /cache/id_ed25519 -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -p 2222 ubuntu@localhost mkdir -p /tmp/ratchet && scp -q -i /cache/id_ed25519 -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -P 2222 /spike/bin/ratchet-authz /spike/scripts/watchdog.sh /tmp/rules.json /spike/coolify/vm-install-plugin.sh ubuntu@localhost:/tmp/ratchet/'
coolify/vm.sh 'sudo docker pull -q alpine:3.22; sudo sh /tmp/ratchet/vm-install-plugin.sh'

# API path: redeploy with rev 10 (no exemption), then rev 11 (helper image exempt)
coolify/api.sh wait $(coolify/api.sh deploy $A)
docker cp coolify/rules-coolify.json nmm-coolify-vm:/tmp/rules11.json   # then copy into the VM as above and mv over /etc/ratchet/rules.json
coolify/api.sh wait $(coolify/api.sh deploy $A)
N=$(coolify/api.sh new-app nmm-api-new); coolify/api.sh wait $(coolify/api.sh deploy $N)

# MCP path (JSON-RPC to /mcp)
coolify/mcp.sh tools/call '{"name":"create_application","arguments":{"action":"docker_image","data":{...}}}'
coolify/mcp.sh tools/call '{"name":"deploy","arguments":{"uuid":"<app uuid>"}}'

# UI path (headless Chromium on nmm-net)
docker build -t nmm-pw:local -f coolify/Dockerfile.pw coolify/
docker run --rm --name nmm-pw --network nmm-net --user $(id -u):$(id -g) -e HOME=/tmp \
  -v $S/coolify:/w:ro -v $S/logs:/out nmm-pw:local python /w/ui_deploy.py \
  /project/<p>/environment/<e>/application/<a> coolify-ui-deploy-nolimit
```

## Cleanup

```bash
docker rm -f nmm-coolify-vm nmm-authz-a nmm-pw
docker volume rm nmm-coolify-vm nmm-authz-a-data
docker network rm nmm-net
docker rmi nmm-qemu:local nmm-pw:local mcr.microsoft.com/playwright/python:v1.65.3-noble ubuntu:noble
rm -rf ~/.cache/nmm-vm
docker ps -a --filter name=nmm- ; docker volume ls --filter name=nmm-
```

## Notes

- 로그의 공인 IP는 `<public-ip-redacted>`로 바꿨다. VM의 root 비밀번호와 API token은 버린 VM의 것이다.
- `bin/`은 `.gitignore`에 있다. 빌드로 다시 만든다.
