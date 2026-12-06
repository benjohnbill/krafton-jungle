# lib.sh -- shared helpers for the ratchet demo. Source it; needs ~/.cache/nmm-vm/{coolify-token,ids}.
# All calls reach the VM through the nmm-coolify-vm container; nothing touches the host daemon
# except `docker exec`/`docker cp` into nmm-* containers.
DEMO=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
SPIKE=$(cd "$DEMO/../../spikes/authz" && pwd)
OUT=$DEMO/out
mkdir -p "$OUT"
. ~/.cache/nmm-vm/ids            # A=<report-worker uuid> B=<billing-api uuid> P=<project> SV=<server>
TOKEN=$(cat ~/.cache/nmm-vm/coolify-token)

vm()  { docker exec -i nmm-coolify-vm ssh -q -i /cache/id_ed25519 -o StrictHostKeyChecking=no \
          -o UserKnownHostsFile=/dev/null -o ServerAliveInterval=15 -p 2222 ubuntu@localhost "$@"; }
api() { docker exec nmm-coolify-vm curl -s -X "$1" -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
          ${3:+-d "$3"} "http://localhost:8000/api/v1$2"; }
# mcp TOOL ARGS_JSON -> the tool's text result (JSON-RPC tools/call on Coolify's /mcp, as Claude Code's MCP client sends it)
mcp() { docker exec nmm-coolify-vm curl -s -X POST -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
          -H 'Accept: application/json, text/event-stream' \
          -d "$(jq -nc --arg n "$1" --argjson a "$2" '{jsonrpc:"2.0",id:1,method:"tools/call",params:{name:$n,arguments:$a}}')" \
          http://localhost:8000/mcp | sed -n 's/^data: //p;/^{/p' | jq -r '.result.content[0].text'; }
now() { date +%s.%N; }
ms()  { awk -v a="$1" -v b="$2" 'BEGIN{printf "%.0f", (b-a)*1000}'; }
ts()  { date -u +%H:%M:%S.%3N; }
say() { printf '\n\033[1;36m[%s] %s\033[0m\n' "$(ts)" "$*"; }
note(){ printf '\033[0;90m[%s] %s\033[0m\n' "$(ts)" "$*"; }
# wait for a Coolify deployment, print status; full visible log goes to $2
dwait() {
  local st
  for i in $(seq 150); do
    st=$(api GET "/deployments/$1" | jq -r .status)
    case $st in finished|failed|cancelled*) break ;; esac
    sleep 1
  done
  api GET "/deployments/$1" | jq -r '.logs | fromjson | .[] | select(.hidden==false) | .output' > "$2"
  echo "$st"
}
# B health: HTTP status of billing-api inside the coolify network, plus its container state
bhealth() { vm 'c=$(sudo docker ps -aq --filter label=coolify.applicationUuid='"$B"' | head -1)
  ip=$(sudo docker inspect -f "{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}" $c 2>/dev/null)
  code=$(curl -s -o /dev/null -m 1 -w "%{http_code}" http://$ip:8080/health)
  echo "$code $(sudo docker inspect -f "{{.State.Status}} restarts={{.RestartCount}} oom={{.State.OOMKilled}}" $c)"'; }
