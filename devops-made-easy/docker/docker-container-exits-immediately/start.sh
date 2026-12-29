#!/bin/sh
# Stand-in for an app that needs a config file to start.
CONFIG=/config/app.conf

if [ ! -f "$CONFIG" ]; then
  echo "error: $CONFIG not found. Mount a config folder at /config." >&2
  exit 1
fi

echo "Loaded $CONFIG ($(wc -l < "$CONFIG") lines)"
trap 'echo "SIGTERM received, stopping"; exit 0' TERM
echo "Running. Stop me with docker stop."
while true; do sleep 1; done
