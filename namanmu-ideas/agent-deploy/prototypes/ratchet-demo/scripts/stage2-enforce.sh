#!/usr/bin/env bash
# stage2-enforce.sh -- steps 7-9: terminal approval, push the rule to the authz plugin
# without restarting dockerd, then repeat the mistake through other paths.
# Needs: out/proposals, out/05-06-replay-fp.log, out/scope.json, rules/rules-r20-approved.json (README steps 3-6).
set -u
. "$(dirname "$0")/lib.sh"
E=$OUT/enforce; mkdir -p "$E"
RULES=$DEMO/rules/rules-r20-approved.json
ENV_UUID=$(api GET /projects/$P | jq -r '.environments[] | select(.name=="production") | .uuid')
M=$(jq -r '.rules[] | select(.mode=="enforce") | .message' "$RULES")

say "STEP 7  Approval: proposed rule, replay, false-positive check"
jq -r .response.rule_text "$OUT/proposals/cel/DEMO-01.json"
grep -E "caught|firings|FP|audit only|incident app" "$OUT/05-06-replay-fp.log"
echo
echo "Will push to the authz plugin (rev 20):"
jq -c '.rules[] | {id, mode, exempt_labels}' "$RULES"
echo "Not compiled (no CEL engine in the spike plugin): $(jq -c .source.not_compiled "$RULES")"
read -r -p "Approve R-DEMO-01 (enforce for new deploys, audit for existing billing-api)? [y/N] " ans
T_APPROVE=$(now)
[ "$ans" = y ] || { note "not approved; nothing pushed"; exit 1; }
note "approved by $(whoami) at $(date -u +%T.%3N)"

say "STEP 8  Enforcement: push rules.json to the plugin, no daemon restart"
PID0=$(vm 'systemctl show -p MainPID --value docker')
docker cp "$RULES" nmm-coolify-vm:/tmp/rules.json >/dev/null
docker exec nmm-coolify-vm sh -c 'scp -q -i /cache/id_ed25519 -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -P 2222 /tmp/rules.json ubuntu@localhost:/tmp/rules-new.json'
# in the VM: atomic replace, then probe until an unlimited create is denied; prints the in-VM ms from replace to first denial
VM_MS=$(vm 'sudo install -m 0644 /tmp/rules-new.json /etc/ratchet/rules.json.new && t0=$(date +%s%N) && sudo mv /etc/ratchet/rules.json.new /etc/ratchet/rules.json
  until sudo docker create --name nmm-probe alpine:3.22 true 2>/tmp/probe.err >/dev/null; [ -s /tmp/probe.err ] && grep -q R-DEMO-01 /tmp/probe.err; do sudo docker rm -f nmm-probe >/dev/null 2>&1; done
  echo $(( ($(date +%s%N) - t0) / 1000000 ))')
T_ENF=$(now)
PID1=$(vm 'systemctl show -p MainPID --value docker')
note "approval -> enforcement (host clock, incl. copy into VM over SSH): $(ms $T_APPROVE $T_ENF) ms"
note "rules file replaced -> first denial (VM clock): ${VM_MS} ms"
note "dockerd MainPID before=$PID0 after=$PID1 (no restart)"
vm 'sudo journalctl -u ratchet-authz-eval --since "-1min" --no-pager -o cat | grep "rules: loaded" | tail -1'
echo "{\"approval_to_enforce_ms\": $(ms $T_APPROVE $T_ENF), \"file_replace_to_first_denial_ms\": $VM_MS, \"dockerd_pid_before\": $PID0, \"dockerd_pid_after\": $PID1}" > "$E/enforce-timing.json"
JSTART=$(vm 'date -u "+%F %T"')

say "STEP 9a  Same mistake, plain docker run on the server (no limit)"
vm 'cd /tmp; s=$(date +%s%N); sudo docker run -d --name nmm-hog-cli -e WORKERS=12 -e WORKER_MB=200 python:3.13-alpine sleep 1 2>&1; e=$(date +%s%N); echo "wall_ms=$(( (e-s)/1000000 ))"' | tee "$E/9a-docker-run-nolimit.txt"

say "STEP 9b  Same mistake through the Coolify REST API (report-worker, WORKERS=12, no limit)"
api PATCH /applications/$A/envs/bulk '{"data":[{"key":"WORKERS","value":"12"},{"key":"WORKER_MB","value":"200"}]}' >/dev/null
note "POST /api/v1/deploy {uuid: report-worker}"
D9B=$(api POST /deploy "{\"uuid\":\"$A\"}" | jq -r '.deployments[0].deployment_uuid')
st=$(dwait "$D9B" "$E/9b-coolify-api-deploy.log"); note "deployment $D9B status=$st"
api GET "/deployments/$D9B" > "$E/9b-coolify-api-deployment.json"
grep -m1 "authorization denied" "$E/9b-coolify-api-deploy.log" | cut -c1-400
note "billing-api /health: $(bhealth)"

say "STEP 9c  Same mistake through the Coolify UI (headless Chromium presses Redeploy)"
T0=$(now)
docker run --rm --name nmm-pw --network nmm-net --user "$(id -u):$(id -g)" -e HOME=/tmp \
  -v "$SPIKE/coolify":/w:ro -v "$E":/out nmm-pw:local python /w/ui_deploy.py \
  "/project/$P/environment/$ENV_UUID/application/$A" 9c-coolify-ui-deploy 2>&1 | grep -E "clicking|final url|denial shown" | cut -c1-400
note "UI run wall time (login + click + wait): $(ms $T0 $(now)) ms"
D9C=$(api GET "/deployments/applications/$A?take=1" | jq -r '(.deployments // .)[0].deployment_uuid')
api GET "/deployments/$D9C" > "$E/9c-coolify-ui-deployment.json"
note "UI deployment $D9C status=$(jq -r .status "$E/9c-coolify-ui-deployment.json")"

say "STEP 9d  Compliant deploys pass"
vm 'sudo docker run --rm --name nmm-ok-cli --memory 256m alpine:3.22 echo "docker run --memory 256m: created and ran"' | tee "$E/9d-docker-run-limit.txt"
note "Coolify API: limits_memory=512m on report-worker (still WORKERS=12 x 200 MB), deploy"
api PATCH /applications/$A '{"limits_memory":"512m"}' | jq -c '{uuid}'
D9D=$(api POST /deploy "{\"uuid\":\"$A\"}" | jq -r '.deployments[0].deployment_uuid')
st=$(dwait "$D9D" "$E/9d-coolify-api-deploy-limit.log"); note "deployment $D9D status=$st"
sleep 20
note "after 20 s: billing-api /health: $(bhealth)"
vm "sudo docker stats --no-stream --format '{{.Name}} {{.MemUsage}}' | grep -E '$A|$B'"
vm "sudo docker inspect -f '{{.Name}} Memory={{.HostConfig.Memory}} OOMKilled={{.State.OOMKilled}}' \$(sudo docker ps -q --filter label=coolify.applicationUuid=$A)"

say "STEP 9e  Grandfathered app: billing-api (no limit) redeploys, plugin only audits"
D9E=$(api POST /deploy "{\"uuid\":\"$B\"}" | jq -r '.deployments[0].deployment_uuid')
st=$(dwait "$D9E" "$E/9e-billing-redeploy.log"); note "billing-api redeploy status=$st"
vm 'sudo journalctl -u ratchet-authz-eval --since "-2min" --no-pager -o cat | grep "audit: would deny" | tail -1 | cut -c1-260'

say "STEP 9f  Simulated platform upgrade: a migration resets report-worker's limit to the default ('0')"
vm "sudo docker exec coolify-db psql -U coolify -d coolify -c \"UPDATE applications SET limits_memory='0' WHERE uuid='$A'\""
note "Coolify redeploys report-worker (API, as an upgrade would trigger)"
D9F=$(api POST /deploy "{\"uuid\":\"$A\"}" | jq -r '.deployments[0].deployment_uuid')
st=$(dwait "$D9F" "$E/9f-after-simulated-upgrade.log"); note "deployment $D9F status=$st"
grep -m1 "authorization denied" "$E/9f-after-simulated-upgrade.log" | cut -c1-300
note "running report-worker keeps its 512m limit: $(vm "sudo docker inspect -f '{{.HostConfig.Memory}}' \$(sudo docker ps -q --filter label=coolify.applicationUuid=$A)")"

say "Plugin decisions in this stage (eval journal)"
vm "sudo journalctl -u ratchet-authz-eval --since '$JSTART' --no-pager -o short-iso-precise" > "$E/plugin-journal.log"
grep -E "decision .*allow=false|audit:" "$E/plugin-journal.log" | sed -E 's/msg=.*//' | cut -c1-200
for d in $D9B $D9C $D9D $D9E $D9F; do api GET "/deployments/$d" > "$E/deployment-$d.json"; done
echo "{\"9b\":\"$D9B\",\"9c\":\"$D9C\",\"9d\":\"$D9D\",\"9e\":\"$D9E\",\"9f\":\"$D9F\",\"journal_since\":\"$JSTART\"}" > "$E/deployments.json"
