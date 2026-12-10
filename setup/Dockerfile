FROM ros:jazzy-ros-base
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential git ca-certificates python3-colcon-common-extensions \
    libudev-dev libusb-1.0-0 libgl1 libglib2.0-0 ffmpeg python3-venv \
    python3-serial python3-yaml ros-jazzy-joy ros-jazzy-ros2bag \
    ros-jazzy-rosbag2-storage-mcap ros-jazzy-launch-ros && rm -rf /var/lib/apt/lists/*
WORKDIR /opt/robocar
COPY setup/fetch-sources.sh setup/vesc_command_timeout.patch setup/robocar_calibration.patch ./
RUN bash fetch-sources.sh && python3 -m venv --system-site-packages /opt/robocar-python && \
    /opt/robocar-python/bin/pip install --no-cache-dir ./pyvesc depthai==3.1.0 && \
    source /opt/ros/jazzy/setup.bash && colcon build --base-paths src --parallel-workers 1 --cmake-args -DCMAKE_CXX_STANDARD=17 && \
    rm -rf build log
COPY code/manual_capture.launch.py code/robocar_manual_teleop.py code/record_rgb.py ./
ENV PYTHONPATH=/opt/robocar-python/lib/python3.12/site-packages
RUN source install/setup.bash && python3 -c 'from ucsd_robocar_actuator2_pkg.vesc_twist_node import VescTwist; import depthai, yaml' && \
    ros2 pkg executables ldlidar | grep -qx 'ldlidar ldlidar' && \
    ros2 launch ./manual_capture.launch.py --show-args >/dev/null
COPY setup/start.sh /usr/local/bin/start-capture
ENTRYPOINT ["/usr/local/bin/start-capture"]
CMD ["preview"]
