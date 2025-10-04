# file: systemd/scripts/logs/export.sh
#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="/home/samhillman/Documents/PersonalProjects/MonitorBot/MonitorBot"
OUT_DIR="$REPO_ROOT/logs/journal_exports"
mkdir -p "$OUT_DIR"

SINCE="${1:--24h}"

for ident in browser-ms rust-monitor vgg-login; do
  ts="$(date +%Y%m%d-%H%M%S)"
  for prio in info warning err; do
    journalctl --user -t "$ident" -p "$prio" --since "$SINCE" -o short-iso > "$OUT_DIR/${ident}.${prio}.${ts}.log" || true
  done
done

echo "Exported to $OUT_DIR"
