#!/bin/sh
# watchdog.sh NAME SOCK -- probe the plugin socket every 0.5 s with a synthetic
# AuthZReq (GET /_ping). Two failed probes (1 s timeout each) => SIGKILL the
# supervised process; supervise.sh (or systemd Restart=always) then restarts it.
# Mitigation for a hung plugin. KILL_CMD overrides the kill (e.g. systemctl kill).
name=$1; sock=$2; fails=0
while true; do
  if curl -s -m 1 --unix-socket "$sock" -H 'Content-Type: application/json' \
       -d '{"RequestMethod":"GET","RequestUri":"/_ping"}' http://p/AuthZPlugin.AuthZReq | grep -q '"Allow":true'; then
    fails=0
  else
    fails=$((fails+1))
    if [ $fails -ge 2 ]; then
      echo "$(date +%s.%N) unresponsive, SIGKILL" >> /var/log/ratchet/$name.watchdog.log
      if [ -n "$KILL_CMD" ]; then sh -c "$KILL_CMD"; else kill -9 "$(cat /run/ratchet/$name.pid)" 2>/dev/null; fi; fails=0
    fi
  fi
  sleep 0.5
done
