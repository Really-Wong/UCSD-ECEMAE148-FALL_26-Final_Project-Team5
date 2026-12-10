#!/usr/bin/env bash
set -e
source /opt/robocar/install/setup.bash
case "${1:-preview}" in
    preview) preview=true ;;
    drive) preview=false ;;
    *) echo 'Use preview or drive.' >&2; exit 2 ;;
esac
exec ros2 launch /opt/robocar/manual_capture.launch.py capture_format:=both preview:="$preview"
