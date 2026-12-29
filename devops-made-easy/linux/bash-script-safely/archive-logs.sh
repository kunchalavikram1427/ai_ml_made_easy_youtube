#!/usr/bin/env bash
# Archive log files into BACKUP_DIR as a dated .tar.gz and print their line counts.
set -euo pipefail

usage() {
  echo "usage: $0 LOGFILE..." >&2
  echo "Set BACKUP_DIR to the folder that should receive the archive." >&2
}

if [ "$#" -lt 1 ]; then
  usage
  exit 1
fi

backup_dir="${BACKUP_DIR:?set BACKUP_DIR to the folder that should receive the archive}"
work_dir="$(mktemp -d)"
trap 'rm -rf "$work_dir"' EXIT
echo "Working in $work_dir"

for file in "$@"; do
  name="$(basename "$file")"
  if [ -e "$work_dir/$name" ]; then
    echo "error: more than one file is named $name; rename one and try again" >&2
    exit 1
  fi
  lines="$(wc -l < "$file")"
  echo "$file: $lines lines"
  cp "$file" "$work_dir/$name"
done

archive="$(mktemp --suffix=.tar.gz "$backup_dir/logs-$(date +%Y%m%d-%H%M%S)-XXXXXX")"
tar -czf "$archive" -C "$work_dir" .
echo "Wrote $archive"
