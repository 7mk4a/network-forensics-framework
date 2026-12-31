#!/usr/bin/env bash
# Produce one benign scenario on lab-victim and log the time of every step.
#   ./benign-traffic.sh benign-01
#   ./benign-traffic.sh benign-02 <user on lab-server>
# For benign-02, run `ssh-copy-id <user>@10.10.10.20` once BEFORE the capture starts.
set -euo pipefail
name=${1:?"usage: $0 benign-01 | benign-02 <user>"}
log=$PWD/$name-steps.tsv
: > "$log"

step() {
    local status=0 started
    started=$(date -u +%Y-%m-%dT%H:%M:%S.%3NZ)
    echo "[$started] $1"
    bash -c "$1" > /dev/null || status=$?
    printf '%s\t%s\t%s\n' "$started" "$status" "$1" >> "$log"
    sleep 2
}

case "$name" in
    benign-01)
        step 'dig www.lab.test'
        step 'curl -s http://www.lab.test/'
        step 'curl -s http://www.lab.test/about' ;;
    benign-02)
        user=${2:?"usage: $0 benign-02 <user on lab-server>"}
        [[ $user =~ ^[a-z_][a-z0-9_-]*$ ]] || { echo "bad user name" >&2; exit 1; }
        step 'curl -s -O http://files.lab.test/report.pdf'
        step "ssh -o BatchMode=yes $user@10.10.10.20 'ls; exit'"
        sha256sum report.pdf ;;
    *) echo "unknown scenario: $name" >&2; exit 1 ;;
esac

if awk -F'\t' '$2 != 0 { bad = 1 } END { exit !bad }' "$log"; then
    echo "A step FAILED (second column of $log is not 0). Fix it and capture again." >&2
    exit 1
fi
echo "All steps worked. Steps saved in $log"
