#!/bin/sh
# Swap the Go plugin for the naive Python plugin on the same socket, send the
# duplicate/case-folded key body, and record the memory the daemon applied.
# Run: docker exec nmm-authz-a /spike/scripts/decode-mismatch.sh
V=$(docker version --format '{{.Server.APIVersion}}')
touch /run/ratchet/single.nosupervise; kill $(cat /run/ratchet/single.pid); sleep 0.5
python3 /spike/scripts/naive_plugin.py & PY=$!; sleep 1
for body in '{"Image":"alpine:3.22"}' '{"Image":"alpine:3.22","HostConfig":{"Memory":67108864},"hostConfig":{"Memory":0}}' '{"Image":"alpine:3.22","HostConfig":{"Memory":67108864},"HostConfig":{"Memory":0}}'; do
  code=$(curl -s --unix-socket /var/run/docker.sock -o /tmp/r.json -w '%{http_code}' -H 'Content-Type: application/json' -d "$body" "http://d/v$V/containers/create")
  id=$(jq -r '.Id // empty' /tmp/r.json)
  mem=$([ -n "$id" ] && docker inspect -f '{{.HostConfig.Memory}}' $id)
  printf 'naive-python\t%s\thttp%s\tapplied_mem=%s\n' "$body" "$code" "$mem"
  [ -n "$id" ] && docker rm -f $id >/dev/null
done
kill $PY; sleep 0.3
rm -f /run/ratchet/single.nosupervise
nohup /spike/scripts/supervise.sh single /spike/bin/ratchet-authz -mode single >/dev/null 2>&1 &
sleep 1; docker info --format 'restored go plugin: {{.Plugins.Authorization}}'
