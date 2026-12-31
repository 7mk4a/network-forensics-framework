#!/usr/bin/env bash
# Run Zeek and Suricata on a capture, on the analysis VM.
#   ./analyze.sh benign-01.pcap     -> benign-01/zeek/, benign-01/suricata/
set -euo pipefail
pcap=$(realpath "${1:?"usage: $0 <file.pcap>"}")
out=${pcap%.pcap}
config=${SURICATA_CONFIG:-/etc/suricata/suricata.yaml}
image=${ZEEK_IMAGE:-zeek/zeek:lts}

if ! sudo grep -Eq '^[[:space:]]*community-id:[[:space:]]*(true|yes)' "$config"; then
    echo "Community ID is off in $config. Turn it on with:" >&2
    printf '%s\n' "  sudo sed -i.bak -E 's/^( *community-id:).*/\1 true/' $config" >&2
    exit 1
fi
[ ! -e "$out" ] || { echo "$out already exists; remove it to run again" >&2; exit 1; }
mkdir -p "$out/zeek" "$out/suricata"

zeek_args=(-C -r "/data/$(basename "$pcap")" LogAscii::use_json=T
    frameworks/files/hash-all-files policy/protocols/conn/community-id-logging)
docker run --rm --user "$(id -u):$(id -g)" -v "$(dirname "$pcap")":/data:ro -v "$out/zeek":/logs \
    -w /logs "$image" zeek "${zeek_args[@]}"
sudo suricata -c "$config" -r "$pcap" -l "$out/suricata" -k none
sudo chown -R "$(id -u):$(id -g)" "$out/suricata"

{
    printf 'zeek_version\t%s\n' "$(docker run --rm "$image" zeek --version)"
    printf 'suricata_version\t%s\n' "$(suricata -V)"
    printf 'zeek_command\tzeek %s\n' "${zeek_args[*]}"
    printf 'suricata_command\tsuricata -r %s -l . -k none\n' "$(basename "$pcap")"
} > "$out/tools.tsv"
wc -l "$out"/zeek/*.log "$out/suricata/eve.json"
