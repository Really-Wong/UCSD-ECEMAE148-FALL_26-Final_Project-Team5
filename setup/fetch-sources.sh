#!/usr/bin/env bash
set -euo pipefail
course=https://github.com/UCSD-Silberman-Classes-and-Projects
fetch() {
    git init -q "$3"
    git -C "$3" fetch -q --depth 1 "$1" "$2"
    git -C "$3" checkout -q --detach FETCH_HEAD
}
mkdir -p src
fetch "$course/ucsd_robocar_actuator2_pkg.git" dff7b3b517c1d854b1e42635bac232b3c723c640 src/ucsd_robocar_actuator2_pkg
fetch "$course/ucsd_robocar_lane_detection2_pkg.git" 0b6dcb933776caf249ade770b7dd812e363beb67 src/ucsd_robocar_lane_detection2_pkg
fetch "$course/ucsd_robocar_sensor2_pkg.git" 1b9bb1234740fa1480cf0b040f485f5b3ba9d251 src/ucsd_robocar_sensor2_pkg
fetch https://github.com/linorobot/ldlidar.git a85055214da78cd89e7a7b43d3aec62829f68d4d src/ldlidar
fetch https://github.com/LiamBindle/PyVESC.git d2f2076afe91dafa920a38a437528819697e05e3 pyvesc
git -C src/ucsd_robocar_actuator2_pkg apply "$PWD/vesc_command_timeout.patch"
git -C src/ucsd_robocar_lane_detection2_pkg apply "$PWD/robocar_calibration.patch"
# Match the fixed device name supplied by capture.sh for any host tty number.
cat > src/ucsd_robocar_sensor2_pkg/config/ld06.yaml <<'YAML'
/**:
  ros__parameters:
    serial_port: "/dev/team-lidar"
    topic_name: scan
    lidar_frame: laser
YAML
