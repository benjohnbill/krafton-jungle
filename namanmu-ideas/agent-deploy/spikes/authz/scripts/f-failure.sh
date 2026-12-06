#!/bin/sh
# F: daemon behaviour when the plugin dies or hangs, before and after mitigation.
# Run inside nmm-authz-a: /spike/scripts/f-failure.sh <scenario>
# Each probe prints: scenario <TAB> op <TAB> rc <TAB> seconds <TAB> message
T=${T:-45}
SC=$1
probe() { # label cmd...
  l=$1; shift
  f=$(mktemp); s=$(date +%s.%N); timeout $T "$@" >$f 2>&1; rc=$?; e=$(date +%s.%N)
  m=$(grep -v '^$' $f | tail -1 | head -c 220); rm -f $f
  printf '%s\t%s\trc=%s\t%.2fs\t%s\n' "$SC" "$l" "$rc" "$(echo "$e - $s" | bc)" "$m"
}
ops() { # run the four operations concurrently so a hang does not serialize them
  probe create-nolimit docker create alpine:3.22 & 
  probe create-limit   docker create --memory 64m alpine:3.22 &
  probe ps             docker ps -q &
  probe logs           docker logs --tail 1 nmm-f-app &
  probe stop           docker stop -t 1 nmm-f-stopme &
  wait
}
prep() {
  docker rm -f nmm-f-app nmm-f-stopme >/dev/null 2>&1
  docker run -d --name nmm-f-app --memory 64m nginx:alpine >/dev/null
  docker run -d --name nmm-f-stopme --memory 64m alpine:3.22 sleep 3000 >/dev/null
  docker ps -aq --filter status=created | xargs -r docker rm >/dev/null
}
case $SC in
  baseline-healthy) prep; ops ;;
  baseline-dead)    prep; touch /run/ratchet/single.nosupervise; kill -9 $(cat /run/ratchet/single.pid); sleep 0.3; ops ;;
  baseline-hang)    prep; echo "sleep_all 120000" > /run/ratchet/fault; ops ;;
  mitig-healthy)    prep; ops ;;
  mitig-eval-dead)  prep; touch /run/ratchet/eval.nosupervise; kill -9 $(cat /run/ratchet/eval.pid); sleep 0.3; ops ;;
  mitig-eval-hang)  prep; echo "sleep_all 600000" > /run/ratchet/fault; ops ;;
  mitig-front-dead) # front killed under supervisor: requests issued right after the kill
                    prep; kill -9 $(cat /run/ratchet/front.pid); ops ;;
  mitig-front-hang) # front SIGSTOPped under watchdog + supervisor
                    prep; kill -STOP $(cat /run/ratchet/front.pid); ops ;;
  *) echo "unknown scenario"; exit 2 ;;
esac
