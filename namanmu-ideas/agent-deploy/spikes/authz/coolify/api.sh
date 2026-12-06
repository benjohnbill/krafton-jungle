#!/bin/sh
# api.sh -- Coolify REST helpers, run from the host. Calls go through the nmm-coolify-vm container.
# Token: ~/.cache/nmm-vm/coolify-token (created with tinker, see README).
#   api.sh call METHOD PATH [JSON]
#   api.sh new-app NAME [MEMORY]       -> prints app uuid (Docker image nginx:alpine)
#   api.sh deploy APP_UUID              -> prints deployment uuid
#   api.sh wait DEPLOYMENT_UUID         -> polls until finished/failed, prints status and the log lines
T=$(cat ~/.cache/nmm-vm/coolify-token)
call() {
  docker exec nmm-coolify-vm curl -s -X "$1" -H "Authorization: Bearer $T" -H 'Content-Type: application/json' \
    ${3:+-d "$3"} "http://localhost:8000/api/v1$2"
}
case $1 in
  call) shift; call "$@" ;;
  new-app)
    S=$(call GET /servers | jq -r '.[0].uuid')
    P=$(call GET /projects | jq -r '.[] | select(.name=="nmm") | .uuid')
    [ -n "$P" ] || P=$(call POST /projects '{"name":"nmm"}' | jq -r .uuid)
    body=$(jq -nc --arg p "$P" --arg s "$S" --arg n "$2" --arg m "${3:-0}" \
      '{project_uuid:$p, server_uuid:$s, environment_name:"production", name:$n,
        docker_registry_image_name:"nginx", docker_registry_image_tag:"alpine", ports_exposes:"80",
        limits_memory:$m, instant_deploy:false}')
    call POST /applications/dockerimage "$body" | jq -r '.uuid // .' ;;
  deploy) call POST /deploy "{\"uuid\":\"$2\"}" | jq -r '.deployments[0].deployment_uuid // .' ;;
  wait)
    for i in $(seq 120); do
      st=$(call GET "/deployments/$2" | jq -r .status)
      case $st in finished|failed|cancelled*) break ;; esac
      sleep 2
    done
    echo "status=$st"
    call GET "/deployments/$2" | jq -r '.logs | fromjson | .[] | select(.hidden==false) | .output' ;;
esac
