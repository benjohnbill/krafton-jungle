#!/bin/sh
# mcp.sh METHOD [PARAMS_JSON] -- one JSON-RPC call to Coolify's MCP endpoint (/mcp, streamable HTTP).
T=$(cat ~/.cache/nmm-vm/coolify-token)
body=$(jq -nc --arg m "$1" --argjson p "${2:-{\}}" '{jsonrpc:"2.0", id:1, method:$m, params:$p}')
docker exec nmm-coolify-vm curl -s -X POST -H "Authorization: Bearer $T" -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' -d "$body" http://localhost:8000/mcp
