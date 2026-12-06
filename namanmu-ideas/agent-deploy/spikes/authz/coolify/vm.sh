#!/bin/sh
# vm.sh CMD...  -- run a command in the Phase B VM over SSH (through the nmm-coolify-vm container).
exec docker exec -i nmm-coolify-vm ssh -q -i /cache/id_ed25519 -o StrictHostKeyChecking=no \
  -o UserKnownHostsFile=/dev/null -o ServerAliveInterval=15 -p 2222 ubuntu@localhost "$@"
