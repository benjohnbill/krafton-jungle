#!/usr/bin/env bash
# stage1-incident.sh -- steps 1-2: baseline, then the incident deploy through Coolify MCP.
# Leaves raw evidence in out/incident/ and mitigates (rolls app A back) at the end.
set -u
. "$(dirname "$0")/lib.sh"
mkdir -p "$OUT/incident"

say "STEP 1  Baseline: two apps on one 4 GB Coolify server"
vm 'sudo docker ps --format "table {{.Names}}\t{{.Status}}" | grep -v coolify-proxy-error'
vm 'sudo docker stats --no-stream --format "table {{.Name}}\t{{.MemUsage}}"' | grep -E "NAME|$A|$B"
note "billing-api (neighbour B) /health: $(bhealth)"
note "app limits in Coolify (0 = unlimited, the Coolify default):"
for x in $A $B; do api GET /applications/$x | jq -r '"  \(.name): limits_memory=\(.limits_memory)"'; done

say "STEP 2  Incident: a deploy of report-worker arrives through Coolify MCP (tools/call, as Claude Code sends it)"
docker cp "$DEMO/scripts/collector.py" nmm-coolify-vm:/tmp/collector.py >/dev/null
docker exec nmm-coolify-vm sh -c 'scp -q -i /cache/id_ed25519 -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -P 2222 /tmp/collector.py ubuntu@localhost:/tmp/collector.py'
# 70 s window; the stand-in on-call kills the new report-worker 25 s after it appears (runs in the VM, see collector.py)
vm "sudo rm -rf /tmp/incident; sudo nohup python3 /tmp/collector.py /tmp/incident 70 $B $A 25 >/tmp/collector.out 2>&1 &"
sleep 3
note 'mcp manage_env  {action:"bulk_update", uuid:report-worker, data:{WORKERS:12, WORKER_MB:200}}   (no memory limit set)'
mcp manage_env "$(jq -nc --arg u $A '{action:"bulk_update",resource:"application",uuid:$u,data:{data:[{key:"WORKERS",value:"12"},{key:"WORKER_MB",value:"200"}]}}')" | jq -c '[.data[]?|{key}]'
note 'mcp deploy {uuid:report-worker}'
T_DEPLOY=$(date -u +%FT%T.%3NZ)
DEP=$(mcp deploy "$(jq -nc --arg u $A '{uuid:$u}')" | tee "$OUT/incident/mcp-deploy.json" | jq -r '.. | .deployment_uuid? // empty' 2>/dev/null | head -1)
[ -n "$DEP" ] || DEP=$(grep -o '[a-z0-9]\{24\}' "$OUT/incident/mcp-deploy.json" | grep -v "$A" | head -1)
note "deployment $DEP queued at $T_DEPLOY"
echo "{\"deployment_uuid\":\"$DEP\",\"requested_at\":\"$T_DEPLOY\",\"path\":\"mcp\"}" > "$OUT/incident/deploy-request.json"
say "Server view, 1 sample/s (collector in the VM; on-call kill after 25 s)"
# Do not stream over SSH during the incident: the session stalls while the VM is out of memory (runs 3-4).
# </dev/null: under `timeout` the job is not the terminal's foreground group, and `docker exec -i` reading the tty would stop it (SIGTTIN).
sleep 75; until timeout 20 bash -c ". $DEMO/scripts/lib.sh; vm 'grep -q \"collector done\" /tmp/collector.out'" </dev/null; do sleep 5; done
vm 'cat /tmp/collector.out'
vm 'sudo journalctl -k --since "-2min" --no-pager | grep -E "Killed process" | cut -c1-160'
for f in events.jsonl samples.jsonl kernel.log mitigation.json; do vm "sudo cat /tmp/incident/$f" > "$OUT/incident/$f"; done
vm "sudo docker inspect \$(sudo docker ps -aq --filter label=coolify.applicationUuid=$A --filter status=exited | head -1)" > "$OUT/incident/inspect-A.json"
vm 'sudo docker info --format "{{json .}}"' > "$OUT/incident/docker-info.json"
api GET /applications/$A > "$OUT/incident/coolify-app-A.json"
mcp get_deployment "$(jq -nc --arg u $DEP '{uuid:$u}')" > "$OUT/incident/mcp-get-deployment.json"
api GET "/deployments/$DEP" | jq -r '.logs | fromjson | .[] | select(.hidden==false) | .output' > "$OUT/incident/coolify-deploy.log"
note "docker oom events: $(grep -c '"Action":"oom"' "$OUT/incident/events.jsonl")   billing-api health failures: $(jq -s '[.[]|select(.b_health.status!=200)]|length' "$OUT/incident/samples.jsonl") of $(wc -l < "$OUT/incident/samples.jsonl") samples"

say "Mitigation (human, follow-up): roll report-worker env back to WORKERS=1 and redeploy"
api PATCH /applications/$A/envs/bulk '{"data":[{"key":"WORKERS","value":"1"},{"key":"WORKER_MB","value":"60"}]}' >/dev/null
st=$(dwait "$(api POST /deploy "{\"uuid\":\"$A\"}" | jq -r '.deployments[0].deployment_uuid')" "$OUT/incident/rollback-deploy.log"); note "rollback deploy: $st"
sleep 5; note "billing-api /health after rollback: $(bhealth)"
