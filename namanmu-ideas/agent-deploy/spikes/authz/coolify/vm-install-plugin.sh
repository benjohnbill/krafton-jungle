#!/bin/sh
# Runs inside the Phase B VM as root. Installs the ratchet plugin as systemd
# services (front + eval + watchdog), then adds it to the running dockerd with
# a config reload (SIGHUP), not a restart. Expects /tmp/ratchet/{ratchet-authz,watchdog.sh,rules.json}.
set -eu
install -m 0755 /tmp/ratchet/ratchet-authz /usr/local/bin/ratchet-authz
install -m 0755 /tmp/ratchet/watchdog.sh /usr/local/bin/ratchet-watchdog
mkdir -p /etc/ratchet /var/log/ratchet
[ -f /etc/ratchet/rules.json ] || install -m 0644 /tmp/ratchet/rules.json /etc/ratchet/rules.json
cat > /etc/systemd/system/ratchet-authz-eval.service <<'U'
[Unit]
Description=ratchet authz evaluator
Before=docker.service
[Service]
ExecStartPre=/bin/mkdir -p /run/ratchet
ExecStart=/usr/local/bin/ratchet-authz -mode eval -sock /run/ratchet/eval.sock -rules /etc/ratchet/rules.json
Restart=always
RestartSec=200ms
OOMScoreAdjust=-900
[Install]
WantedBy=multi-user.target
U
cat > /etc/systemd/system/ratchet-authz-front.service <<'U'
[Unit]
Description=ratchet authz plugin front (Docker authorization plugin socket)
Before=docker.service
[Service]
ExecStartPre=/bin/mkdir -p /run/docker/plugins /run/ratchet
ExecStart=/usr/local/bin/ratchet-authz -mode front -sock /run/docker/plugins/ratchet.sock -backend /run/ratchet/eval.sock
Restart=always
RestartSec=200ms
OOMScoreAdjust=-900
[Install]
WantedBy=multi-user.target
U
cat > /etc/systemd/system/ratchet-authz-watchdog.service <<'U'
[Unit]
Description=ratchet authz watchdog (SIGKILL the front when it stops answering)
After=ratchet-authz-front.service
[Service]
Environment=KILL_CMD="systemctl kill -s KILL ratchet-authz-front.service"
ExecStart=/usr/local/bin/ratchet-watchdog front /run/docker/plugins/ratchet.sock
Restart=always
[Install]
WantedBy=multi-user.target
U
mkdir -p /etc/systemd/system/docker.service.d
cat > /etc/systemd/system/docker.service.d/ratchet.conf <<'U'
[Unit]
Wants=ratchet-authz-front.service ratchet-authz-eval.service
After=ratchet-authz-front.service ratchet-authz-eval.service
U
systemctl daemon-reload
systemctl enable --now ratchet-authz-eval.service ratchet-authz-front.service ratchet-authz-watchdog.service
for i in $(seq 50); do [ -S /run/docker/plugins/ratchet.sock ] && break; sleep 0.1; done
pid0=$(systemctl show -p MainPID --value docker)
cp /etc/docker/daemon.json /etc/docker/daemon.json.pre-ratchet 2>/dev/null || echo '{}' > /etc/docker/daemon.json.pre-ratchet
jq '. + {"authorization-plugins": ["ratchet"]}' /etc/docker/daemon.json.pre-ratchet > /etc/docker/daemon.json
systemctl reload docker
sleep 2
pid1=$(systemctl show -p MainPID --value docker)
echo "dockerd MainPID before=$pid0 after=$pid1"
cat /etc/docker/daemon.json
docker run --rm alpine:3.22 true 2>&1 | head -1 || true
