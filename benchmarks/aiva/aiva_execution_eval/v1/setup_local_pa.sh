#!/usr/bin/env bash
# Local PA services for execution eval --env-backend local.
#
# Real protocols, local only, frozen/resettable state:
#   IMAP     pymap (in-memory)      127.0.0.1:8143  user grace
#   SMTP     aiosmtpd (sink)        127.0.0.1:8025
#   CalDAV + CardDAV  Radicale      127.0.0.1:5232  user grace
#
# Usage:
#   ./setup_local_pa.sh install   # create venv + pip install servers
#   ./setup_local_pa.sh start     # start all three (background)
#   ./setup_local_pa.sh stop
#   ./setup_local_pa.sh status
#
# Then: python3 execution_eval.py --mock-good --env-backend local
#
# No real account is ever touched. Alternatives that speak the same
# protocols work unchanged (client is stdlib smtplib/imaplib/HTTP):
# GreenMail (SMTP+IMAP, Java/docker) or Dovecot+Postfix for mail;
# Baikal/Nextcloud for CalDAV/CardDAV. Point EXEC_EVAL_* env vars
# (see local_backend.py LocalConfig.from_env) at them.
set -euo pipefail
cd "$(dirname "$0")"
VENV="${EXEC_EVAL_PA_VENV:-$PWD/.pa-venv}"
STATE="${EXEC_EVAL_PA_STATE:-$PWD/.pa-state}"
IMAP_PORT="${EXEC_EVAL_IMAP_PORT:-8143}"
SMTP_PORT="${EXEC_EVAL_SMTP_PORT:-8025}"
DAV_PORT="${EXEC_EVAL_DAV_PORT:-5232}"
USER_NAME="${EXEC_EVAL_IMAP_USER:-grace}"
PASSWORD="${EXEC_EVAL_IMAP_PASSWORD:-grace-local-eval}"

install() {
    python3 -m venv "$VENV"
    "$VENV/bin/pip" install --quiet pymap aiosmtpd radicale
    echo "installed: pymap aiosmtpd radicale into $VENV"
}

write_radicale_config() {
    mkdir -p "$STATE/radicale-collections"
    # htpasswd with plaintext password (Radicale supports plain via
    # htpasswd_encryption = plain); local eval only, loopback only.
    printf '%s:%s\n' "$USER_NAME" "$PASSWORD" > "$STATE/htpasswd"
    cat > "$STATE/radicale.cfg" <<EOF
[server]
hosts = 127.0.0.1:$DAV_PORT
[auth]
type = htpasswd
htpasswd_filename = $STATE/htpasswd
htpasswd_encryption = plain
[rights]
type = authenticated
[storage]
filesystem_folder = $STATE/radicale-collections
EOF
}

start() {
    [ -x "$VENV/bin/pymap" ] || install
    mkdir -p "$STATE"
    write_radicale_config
    nohup "$VENV/bin/pymap" --host 127.0.0.1 --port "$IMAP_PORT" \
        dict --demo-user "$USER_NAME" --demo-password "$PASSWORD" \
        > "$STATE/imap.log" 2>&1 &
    echo $! > "$STATE/imap.pid"
    nohup "$VENV/bin/python" -m aiosmtpd -n \
        -l "127.0.0.1:$SMTP_PORT" > "$STATE/smtp.log" 2>&1 &
    echo $! > "$STATE/smtp.pid"
    nohup "$VENV/bin/radicale" --config "$STATE/radicale.cfg" \
        > "$STATE/dav.log" 2>&1 &
    echo $! > "$STATE/dav.pid"
    sleep 2
    status
}

stop() {
    for name in imap smtp dav; do
        if [ -f "$STATE/$name.pid" ]; then
            kill "$(cat "$STATE/$name.pid")" 2>/dev/null || true
            rm -f "$STATE/$name.pid"
        fi
    done
    echo "stopped"
}

status() {
    python3 - "$IMAP_PORT" "$SMTP_PORT" "$DAV_PORT" <<'EOF'
import socket, sys
for name, port in zip(["imap", "smtp", "dav"], sys.argv[1:]):
    s = socket.socket()
    s.settimeout(2)
    ok = s.connect_ex(("127.0.0.1", int(port))) == 0
    print(f"{name} 127.0.0.1:{port} {'up' if ok else 'DOWN'}")
    s.close()
EOF
}

case "${1:-status}" in
    install) install ;;
    start) start ;;
    stop) stop ;;
    status) status ;;
    *) echo "usage: $0 install|start|stop|status" >&2; exit 2 ;;
esac
