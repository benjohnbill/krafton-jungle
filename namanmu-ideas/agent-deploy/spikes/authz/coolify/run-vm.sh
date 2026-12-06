#!/bin/sh
# Boots an Ubuntu 24.04 cloud image under KVM inside the nmm-coolify-vm container.
# /vm is a docker volume (disk overlay + seed); /cache holds the downloaded base image.
set -e
BASE=/cache/noble-server-cloudimg-amd64.img
mkdir -p /vm
if [ ! -f /vm/disk.qcow2 ]; then
  qemu-img create -f qcow2 -F qcow2 -b $BASE /vm/disk.qcow2 40G
  sed "s|__PUBKEY__|$(cat /cache/id_ed25519.pub)|" /spike-coolify/user-data > /tmp/user-data
  cloud-localds /vm/seed.img /tmp/user-data /spike-coolify/meta-data
fi
exec qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m ${VM_MEM:-4096} \
  -drive file=/vm/disk.qcow2,if=virtio -drive file=/vm/seed.img,if=virtio,format=raw \
  -netdev user,id=n0,hostfwd=tcp::2222-:22,hostfwd=tcp::8000-:8000,hostfwd=tcp::6001-:6001,hostfwd=tcp::8080-:80 \
  -device virtio-net-pci,netdev=n0 -nographic -serial mon:stdio
