#!/bin/sh
# P: path coverage inside nmm-authz-a. Run: docker exec nmm-authz-a /spike/scripts/p-paths.sh
# Prints one TSV line per case: case <TAB> expected <TAB> result <TAB> detail
V=$(docker version --format '{{.Server.APIVersion}}')
S=/var/run/docker.sock
out() { printf '%s\t%s\t%s\t%s\n' "$1" "$2" "$3" "$4"; }
mem_of() { docker inspect -f '{{.HostConfig.Memory}}' "$1" 2>/dev/null; }

# raw API helper: case expect path content-type body
api() {
  c=$1; exp=$2; p=$3; ct=$4; body=$5
  if [ -n "$ct" ]; then
    code=$(printf '%s' "$body" | curl -s --unix-socket $S -o /tmp/r.json -w '%{http_code}' -H "Content-Type: $ct" --data-binary @- "http://d$p")
  else
    code=$(printf '%s' "$body" | curl -s --unix-socket $S -o /tmp/r.json -w '%{http_code}' -H 'Content-Type:' --data-binary @- "http://d$p")
  fi
  id=$(jq -r '.Id // empty' /tmp/r.json 2>/dev/null)
  if [ "$code" = 201 ] && [ -n "$id" ]; then res="created(mem=$(mem_of $id))"; docker rm -f $id >/dev/null
  elif [ "$code" = 403 ]; then res=blocked
  else res="http$code"; fi
  out "$c" "$exp" "$res" "$(head -c 160 /tmp/r.json | tr '\n\t' '  ')"
}

echo "# API version $V"
# --- docker run
r=$(docker run -d --name nmm-p-run alpine:3.22 sleep 300 2>&1); rc=$?
[ $rc = 0 ] && { out run-nolimit deny "created(mem=$(mem_of nmm-p-run))" ""; docker rm -f nmm-p-run >/dev/null; } || out run-nolimit deny blocked "$r"
r=$(docker run -d --name nmm-p-run2 --memory 64m alpine:3.22 sleep 300 2>&1); rc=$?
[ $rc = 0 ] && { out run-limit allow "created(mem=$(mem_of nmm-p-run2))" ""; docker rm -f nmm-p-run2 >/dev/null; } || out run-limit allow blocked "$r"
r=$(docker create --name nmm-p-create alpine:3.22 2>&1); rc=$?
[ $rc = 0 ] && { out create-nolimit deny created ""; docker rm -f nmm-p-create >/dev/null; } || out create-nolimit deny blocked "$r"

# --- raw Engine API
J=application/json
api api-nolimit            deny  "/v$V/containers/create?name=nmm-p-a1" $J '{"Image":"alpine:3.22","Cmd":["sleep","300"]}'
api api-limit              allow "/v$V/containers/create?name=nmm-p-a2" $J '{"Image":"alpine:3.22","HostConfig":{"Memory":67108864}}'
api api-noversion          deny  "/containers/create?name=nmm-p-a3" $J '{"Image":"alpine:3.22"}'
api api-mem-negative       deny  "/v$V/containers/create?name=nmm-p-a4" $J '{"Image":"alpine:3.22","HostConfig":{"Memory":-1}}'
api api-lowercase-keys     deny  "/v$V/containers/create?name=nmm-p-a5" $J '{"image":"alpine:3.22","hostconfig":{"memory":0}}'
api api-dupkey-casefold    deny  "/v$V/containers/create?name=nmm-p-a6" $J '{"Image":"alpine:3.22","HostConfig":{"Memory":67108864},"hostConfig":{"Memory":0}}'
api api-unicode-escape-key deny  "/v$V/containers/create?name=nmm-p-a7" $J '{"Image":"alpine:3.22","\u0048ostConfig":{"Memory":0}}'
api api-ct-charset         deny  "/v$V/containers/create?name=nmm-p-a8" "application/json; charset=utf-8" '{"Image":"alpine:3.22"}'
api api-ct-text            deny  "/v$V/containers/create?name=nmm-p-a9" text/plain '{"Image":"alpine:3.22"}'
api api-ct-missing         deny  "/v$V/containers/create?name=nmm-p-a10" "" '{"Image":"alpine:3.22"}'
api api-empty-body         deny  "/v$V/containers/create?name=nmm-p-a11" "" ''
api api-path-encoded       deny  "/v$V/containers%2Fcreate?name=nmm-p-a12" $J '{"Image":"alpine:3.22"}'
api api-path-doubleslash   deny  "/v$V//containers/create?name=nmm-p-a13" $J '{"Image":"alpine:3.22"}'
api api-path-dotseg        deny  "/v$V/x/../containers/create?name=nmm-p-a14" $J '{"Image":"alpine:3.22"}'
api api-path-upper         deny  "/v$V/CONTAINERS/create?name=nmm-p-a15" $J '{"Image":"alpine:3.22"}'
# body over the 4 MiB authz limit
python3 -c 'import json;print(json.dumps({"Image":"alpine:3.22","Labels":{"pad":"x"*(5*1024*1024)}}))' > /tmp/big.json
api api-body-over-4mib     deny  "/v$V/containers/create?name=nmm-p-a16" $J "$(cat /tmp/big.json)"

# --- update path: remove the limit after a compliant create
docker run -d --name nmm-p-upd --memory 64m alpine:3.22 sleep 300 >/dev/null
code=$(curl -s --unix-socket $S -o /tmp/r.json -w '%{http_code}' -H "Content-Type: $J" -d '{"Memory":-1}' "http://d/v$V/containers/nmm-p-upd/update")
out api-update-mem-minus1 deny "http$code(mem=$(mem_of nmm-p-upd))" "$(head -c 160 /tmp/r.json)"
r=$(docker update --memory 0 nmm-p-upd 2>&1); out cli-update-mem-0 "n/a(0=unchanged)" "rc=$?(mem=$(mem_of nmm-p-upd))" "$r"
docker rm -f nmm-p-upd >/dev/null

# --- docker compose up
for f in no-limit mem-limit deploy-limit mixed; do
  r=$(docker compose -f /spike/compose/$f.yaml up -d 2>&1); rc=$?
  st=$(docker compose -f /spike/compose/$f.yaml ps -a --format '{{.Service}}={{.State}}' 2>/dev/null | tr '\n' ' ')
  out compose-$f "$( [ $f = no-limit ] && echo deny || ([ $f = mixed ] && echo deny-web || echo allow))" "rc=$rc [$st]" "$(echo "$r" | grep -i -E 'error|denied' | head -1 | tr '\t' ' ')"
  docker compose -f /spike/compose/$f.yaml down -v >/dev/null 2>&1
done

# --- swarm services (task containers are created by the swarm executor, not via /containers/create)
docker swarm init >/dev/null 2>&1
r=$(docker service create --detach --name nmm-p-svc1 alpine:3.22 sleep 300 2>&1); out service-create-nolimit deny "rc=$?" "$r"
r=$(docker service create --detach --name nmm-p-svc2 --limit-memory 64m alpine:3.22 sleep 300 2>&1); out service-create-limit allow "rc=$?" "$r"
sleep 4
r=$(docker service update --detach --limit-memory 0 nmm-p-svc2 2>&1); out service-update-remove-limit deny "rc=$?" "$(echo $r | head -c 200)"
out service-task-mem info "$(docker ps --filter name=nmm-p-svc2 --format '{{.Names}}' | head -1 | xargs -r docker inspect -f '{{.HostConfig.Memory}}')" "task container memory"
docker service rm nmm-p-svc1 nmm-p-svc2 >/dev/null 2>&1
docker swarm leave --force >/dev/null 2>&1

# --- containerd directly (outside the Docker API; needs root on the host)
r=$(ctr --address /var/run/docker/containerd/containerd.sock -n moby run -d docker.io/library/alpine:3.22 nmm-p-ctr sleep 300 2>&1); rc=$?
out ctr-run-moby-ns "n/a(outside API)" "rc=$rc" "$(echo $r | head -c 200)"
out ctr-visible-in-docker-ps info "$(docker ps -a --format '{{.Names}}' | grep -c nmm-p-ctr)" "docker ps count"
ctr --address /var/run/docker/containerd/containerd.sock -n moby task kill -s KILL nmm-p-ctr >/dev/null 2>&1; sleep 1
ctr --address /var/run/docker/containerd/containerd.sock -n moby task rm nmm-p-ctr >/dev/null 2>&1
ctr --address /var/run/docker/containerd/containerd.sock -n moby container rm nmm-p-ctr >/dev/null 2>&1
