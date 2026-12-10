#!/usr/bin/env bash
# Provision / control the computer-use eval VM (QEMU/KVM, Ubuntu).
#
#   ./provision_vm.sh provision   download cloud image, build guest,
#                                 first boot, install desktop+agent,
#                                 take the "clean" snapshot
#   ./provision_vm.sh start       boot guest (SSH on 127.0.0.1:2222)
#   ./provision_vm.sh stop        shut guest down
#   ./provision_vm.sh reset       stop, revert to clean snapshot,
#                                 start, wait for SSH  (per scenario)
#   ./provision_vm.sh status      show state
#
# Host needs: qemu-system-x86_64, qemu-img, cloud-localds
# (cloud-image-utils), KVM (/dev/kvm), ~15 GB disk, 4 GB RAM spare.
# Guest: Ubuntu 24.04, GNOME (ubuntu-desktop-minimal), autologin
# user "grace", accessibility on, screen lock off, guest_agent.py
# in ~grace. State is frozen by the clean snapshot; every scenario
# starts from reset, so runs are comparable.
set -euo pipefail

DIR="${EVAL_VM_DIR:-$HOME/.cache/aiva-computeruse-vm}"
IMG_URL="https://cloud-images.ubuntu.com/noble/current/noble-server-cloudimg-amd64.img"
BASE="$DIR/base.img"
DISK="$DIR/guest.qcow2"
SEED="$DIR/seed.iso"
KEY="$DIR/id_ed25519"
PIDFILE="$DIR/qemu.pid"
SSH_PORT="${EVAL_VM_SSH_PORT:-2222}"
RAM_MB="${EVAL_VM_RAM_MB:-4096}"
CPUS="${EVAL_VM_CPUS:-2}"
HERE="$(cd "$(dirname "$0")" && pwd)"

mkdir -p "$DIR"

ssh_guest() {
    ssh -p "$SSH_PORT" -i "$KEY" -o StrictHostKeyChecking=no \
        -o UserKnownHostsFile=/dev/null -o BatchMode=yes \
        grace@127.0.0.1 "$@"
}

wait_ssh() {
    for _ in $(seq 1 60); do
        if ssh_guest true 2>/dev/null; then return 0; fi
        sleep 2
    done
    echo "guest SSH did not come up on port $SSH_PORT" >&2
    return 1
}

running() { [ -f "$PIDFILE" ] && kill -0 "$(cat "$PIDFILE")" 2>/dev/null; }

cmd_start() {
    if running; then echo "already running"; return 0; fi
    qemu-system-x86_64 \
        -enable-kvm -m "$RAM_MB" -smp "$CPUS" \
        -drive "file=$DISK,format=qcow2,if=virtio" \
        -drive "file=$SEED,format=raw,if=virtio,readonly=on" \
        -netdev "user,id=net0,hostfwd=tcp:127.0.0.1:$SSH_PORT-:22" \
        -device virtio-net-pci,netdev=net0 \
        -display none -vga std \
        -pidfile "$PIDFILE" -daemonize
    wait_ssh
    echo "guest up, ssh -p $SSH_PORT grace@127.0.0.1"
}

cmd_stop() {
    if running; then
        ssh_guest "sudo poweroff" 2>/dev/null || true
        for _ in $(seq 1 30); do running || break; sleep 1; done
        if running; then kill "$(cat "$PIDFILE")" || true; fi
    fi
    rm -f "$PIDFILE"
    echo "guest stopped"
}

cmd_reset() {
    cmd_stop
    qemu-img snapshot -a clean "$DISK"
    cmd_start
}

cmd_provision() {
    command -v qemu-system-x86_64 >/dev/null || {
        echo "install qemu-system-x86 qemu-utils cloud-image-utils" >&2
        exit 1; }
    [ -e /dev/kvm ] || { echo "/dev/kvm missing (enable KVM)" >&2; exit 1; }
    if [ ! -f "$BASE" ]; then
        echo "downloading Ubuntu 24.04 cloud image..."
        curl -L -o "$BASE" "$IMG_URL"
    fi
    [ -f "$KEY" ] || ssh-keygen -t ed25519 -N "" -f "$KEY" -q
    qemu-img create -f qcow2 -b "$BASE" -F qcow2 "$DISK" 20G >/dev/null

    cat > "$DIR/user-data" <<EOF
#cloud-config
users:
  - name: grace
    sudo: ALL=(ALL) NOPASSWD:ALL
    shell: /bin/bash
    ssh_authorized_keys:
      - $(cat "$KEY.pub")
ssh_pwauth: false
package_update: true
packages:
  - ubuntu-desktop-minimal
  - gedit
  - nautilus
  - xdotool
  - python3-pyatspi
  - gnome-screenshot
  - openssh-server
runcmd:
  - systemctl enable ssh gdm
  - printf '[daemon]\nAutomaticLoginEnable=true\nAutomaticLogin=grace\n' > /etc/gdm3/custom.conf
  - sudo -u grace gsettings set org.gnome.desktop.interface toolkit-accessibility true
  - sudo -u grace gsettings set org.gnome.desktop.screensaver lock-enabled false
  - sudo -u grace gsettings set org.gnome.desktop.session idle-delay 0
EOF
    printf 'instance-id: aiva-computeruse\nlocal-hostname: grace-vm\n' \
        > "$DIR/meta-data"
    cloud-localds "$SEED" "$DIR/user-data" "$DIR/meta-data"

    echo "first boot (desktop install takes a while)..."
    cmd_start
    ssh_guest "cloud-init status --wait" || true
    scp -P "$SSH_PORT" -i "$KEY" -o StrictHostKeyChecking=no \
        -o UserKnownHostsFile=/dev/null \
        "$HERE/guest_agent.py" grace@127.0.0.1:~/guest_agent.py
    ssh_guest "mkdir -p ~/eval"
    cmd_stop
    qemu-img snapshot -c clean "$DISK"
    echo "provisioned; clean snapshot taken. Start with: $0 start"
}

cmd_status() {
    if running; then echo "running (pid $(cat "$PIDFILE"))";
    else echo "stopped"; fi
    [ -f "$DISK" ] && qemu-img snapshot -l "$DISK" || echo "no disk yet"
}

case "${1:-}" in
    provision) cmd_provision ;;
    start)     cmd_start ;;
    stop)      cmd_stop ;;
    reset)     cmd_reset ;;
    status)    cmd_status ;;
    *) echo "usage: $0 provision|start|stop|reset|status" >&2; exit 2 ;;
esac
