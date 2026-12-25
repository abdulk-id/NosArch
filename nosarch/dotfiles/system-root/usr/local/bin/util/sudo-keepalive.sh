#!/bin/sh
# Managed by NosArch

# Sourced by nosarch-package, never run.

set -eu

start_sudo_keepalive() {
    sudo --validate || return 1

    while true; do
        sudo --non-interactive --validate
        sleep 60
    done 2>/dev/null &

    export SUDO_KEEPALIVE_PID=$!
}

stop_sudo_keepalive() {
    # Always succeed: callers run under `set -e`, and the keepalive may never have been started
    if [ -n "${SUDO_KEEPALIVE_PID:-}" ]; then
        kill "$SUDO_KEEPALIVE_PID" 2>/dev/null || true
    fi

    return 0
}
