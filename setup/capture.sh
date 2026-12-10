#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
image=${CAPTURE_IMAGE:-robocar-capture:jazzy}
mode=${1:-preview}
case "$mode" in
    setup) exec docker build -f setup/Dockerfile -t "$image" . ;;
    preview|drive) ;;
    *) echo 'Usage: ./capture.sh setup|preview|drive' >&2; exit 2 ;;
esac
docker image inspect "$image" >/dev/null 2>&1 || {
    echo 'Install the image first with ./capture.sh setup or docker load.' >&2
    exit 1
}
device() {
    local override=$1 pattern=$2
    local -a matches
    if [[ -n "$override" ]]; then
        matches=("$override")
    else
        shopt -s nullglob
        matches=(/dev/serial/by-id/*"$pattern"*)
    fi
    if [[ ${#matches[@]} != 1 ]] || [[ ! -c "${matches[0]}" ]]; then
        echo "Select the $pattern port using LIDAR_DEVICE or VESC_DEVICE. Check /dev/serial/by-id/." >&2
        return 1
    fi
    readlink -f "${matches[0]}"
}
lidar=$(device "${LIDAR_DEVICE:-}" CP2102)
args=(--device "$lidar:/dev/team-lidar")
if [[ "$mode" == drive ]]; then
    vesc=$(device "${VESC_DEVICE:-}" ChibiOS)
    args+=(--device "$vesc:/dev/ttyACM0")
fi
out=${RECORDINGS_DIR:-$HOME/robocar-recordings}
mkdir -p "$out"
exec docker run --rm -it --name robocar-capture \
    "${args[@]}" -v /dev/input:/dev/input -v /dev/bus/usb:/dev/bus/usb \
    --device-cgroup-rule='c 13:* rw' --device-cgroup-rule='c 189:* rw' \
    -v "$out:/home/projects/recordings" "$image" "$mode"
