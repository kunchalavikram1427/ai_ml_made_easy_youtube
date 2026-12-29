#!/bin/bash
set -euo pipefail
used=$(df --output=pcent / | tail -1 | tr -d ' ')
echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) root filesystem ${used} used"
