#!/bin/sh
# Entrypoint for the nmm-authz-a DinD container.
# Starts the ratchet plugin (unless LAYOUT=none) before dockerd, because dockerd
# validates --authorization-plugin at startup and fails if the plugin is missing.
set -e
mkdir -p /run/docker/plugins /run/ratchet /var/log/ratchet /etc/ratchet /etc/docker
[ -f /etc/ratchet/rules.json ] || cp /spike/rules/rules.json /etc/ratchet/rules.json
case "${LAYOUT:-single}" in
  single)
    nohup /spike/scripts/supervise.sh single /spike/bin/ratchet-authz -mode single >/dev/null 2>&1 &
    ;;
  front)
    nohup /spike/scripts/supervise.sh eval  /spike/bin/ratchet-authz -mode eval -sock /run/ratchet/eval.sock >/dev/null 2>&1 &
    nohup /spike/scripts/supervise.sh front /spike/bin/ratchet-authz -mode front >/dev/null 2>&1 &
    ;;
  none|missing) ;;  # missing: configure the plugin but do not start it (F startup test)
esac
if [ "${LAYOUT:-single}" != none ]; then
  for i in $(seq 50); do [ -S /run/docker/plugins/ratchet.sock ] && break; sleep 0.1; done
  echo '{"authorization-plugins": ["ratchet"]}' > /etc/docker/daemon.json
else
  echo '{}' > /etc/docker/daemon.json
fi
export DOCKER_TLS_CERTDIR=""
exec dockerd-entrypoint.sh dockerd --host=unix:///var/run/docker.sock
