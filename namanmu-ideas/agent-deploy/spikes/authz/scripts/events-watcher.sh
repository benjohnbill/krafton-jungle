#!/bin/sh
# Fallback from 10 (E3 detect-and-revert): watch Docker events and kill any
# container that started without a memory limit. Logs one line per action:
#   <start_event_ns> <killed_ns> <id> <name>
docker events --filter type=container --filter event=start --format '{{.TimeNano}} {{.Actor.ID}} {{index .Actor.Attributes "name"}}' |
while read tn id name; do
  mem=$(docker inspect -f '{{.HostConfig.Memory}}' "$id" 2>/dev/null) || continue
  if [ "$mem" = 0 ]; then
    docker kill "$id" >/dev/null 2>&1
    echo "$tn $(date +%s%N) $id $name" >> /var/log/ratchet/watcher.log
  fi
done
