#!/bin/sh
# supervise.sh NAME CMD...  -- restart CMD whenever it exits (mitigation for a dead plugin).
# Writes the child pid to /run/ratchet/NAME.pid and restart events to /var/log/ratchet/NAME.sup.log.
name=$1; shift
while true; do
  "$@" >>/var/log/ratchet/$name.log 2>&1 &
  echo $! > /run/ratchet/$name.pid
  echo "$(date +%s.%N) start pid=$!" >> /var/log/ratchet/$name.sup.log
  wait $!
  echo "$(date +%s.%N) exit code=$?" >> /var/log/ratchet/$name.sup.log
  [ -f /run/ratchet/$name.nosupervise ] && exit 0
  sleep 0.2
done
