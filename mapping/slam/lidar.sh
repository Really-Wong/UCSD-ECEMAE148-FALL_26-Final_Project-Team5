#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
image=team05-lidar:jazzy
if [[ ${1:-} == setup ]]; then
  docker build -t "$image" .
  exit
fi
docker run --rm -v "$PWD:/work" "$image" python3 /opt/team05/process.py "$@"
