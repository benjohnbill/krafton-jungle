#!/bin/sh
# Runs with the authz plugin disabled (reload), so the watcher is the only guard.
# Run inside nmm-authz-a: /spike/scripts/events-test.sh
set -u
echo '{"authorization-plugins": []}' > /etc/docker/daemon.json; kill -HUP $(pidof dockerd); sleep 1
: > /var/log/ratchet/watcher.log
nohup /spike/scripts/events-watcher.sh >/dev/null 2>&1 & W=$!
sleep 1
docker volume create nmm-ev-out >/dev/null
# (1) long-running non-compliant container: how long did it live, how much work did it do?
for i in 1 2 3 4 5 6 7 8 9 10; do
  docker run -d --name nmm-ev-long$i -v nmm-ev-out:/out alpine:3.22 sh -c "i=0; while :; do i=\$((i+1)); echo \$i > /out/long$i; done" >/dev/null
done
# (2) short job that finishes its side effect immediately
docker run -d --name nmm-ev-short -v nmm-ev-out:/out alpine:3.22 sh -c 'echo side-effect-done > /out/short' >/dev/null
# (3) compliant container must survive
docker run -d --name nmm-ev-ok --memory 64m alpine:3.22 sleep 300 >/dev/null
# (4) compose and (5) containerd-direct
docker compose -f /spike/compose/no-limit.yaml up -d >/dev/null 2>&1
ctr --address /var/run/docker/containerd/containerd.sock -n moby run -d docker.io/library/alpine:3.22 nmm-ev-ctr sleep 300 >/dev/null 2>&1
sleep 4
echo "# watcher kills: start_event_ns killed_ns id name -> window_ms"
awk '{printf "%s\twindow_ms=%.1f\n", $4, ($2-$1)/1e6}' /var/log/ratchet/watcher.log
echo "# work done before kill (loop iterations written by each long container)"
docker run --rm --memory 32m -v nmm-ev-out:/out alpine:3.22 sh -c 'for f in /out/long*; do printf "%s\t%s\n" $(basename $f) $(cat $f); done; printf "short\t%s\n" "$(cat /out/short 2>/dev/null)"'
echo "# state"
docker ps -a --format '{{.Names}}\t{{.Status}}' | grep -E 'nmm-ev|nmmnolimit'
printf 'ctr-task\t%s\n' "$(ctr --address /var/run/docker/containerd/containerd.sock -n moby task ls | grep nmm-ev-ctr)"
# cleanup
kill $W; pkill -f 'docker events' ; docker compose -f /spike/compose/no-limit.yaml down >/dev/null 2>&1
docker rm -f $(docker ps -aq --filter name=nmm-ev) >/dev/null 2>&1; docker volume rm nmm-ev-out >/dev/null
ctr --address /var/run/docker/containerd/containerd.sock -n moby task kill -s KILL nmm-ev-ctr >/dev/null 2>&1; sleep 1
ctr --address /var/run/docker/containerd/containerd.sock -n moby task rm nmm-ev-ctr >/dev/null 2>&1
ctr --address /var/run/docker/containerd/containerd.sock -n moby container rm nmm-ev-ctr >/dev/null 2>&1
echo '{"authorization-plugins": ["ratchet"]}' > /etc/docker/daemon.json; kill -HUP $(pidof dockerd)
