FROM ros:jazzy-ros-base
RUN apt-get update && apt-get install -y --no-install-recommends \
    ros-jazzy-cartographer-ros ros-jazzy-rosbag2-py ros-jazzy-ros2bag \
    ros-jazzy-rosbag2-storage-mcap ros-jazzy-rosbag2-storage-default-plugins \
    python3-pil && rm -rf /var/lib/apt/lists/*
COPY process.py /opt/team05/process.py
WORKDIR /work
CMD ["python3", "/opt/team05/process.py", "--help"]
