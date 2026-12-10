"""Launch the F710, manual teleop, OAK-D, and optionally the RoboCar VESC."""

import sys
from pathlib import Path

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess, IncludeLaunchDescription, Shutdown
from launch.conditions import IfCondition, UnlessCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution, PythonExpression
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    teleop_script = Path(__file__).resolve().with_name("robocar_manual_teleop.py")
    if not teleop_script.is_file():
        raise FileNotFoundError(f"Place robocar_manual_teleop.py next to this launch file: {teleop_script}")

    preview = LaunchConfiguration("preview")
    start_camera = LaunchConfiguration("start_camera")
    camera_topic = LaunchConfiguration("camera_topic")
    capture_format = LaunchConfiguration("capture_format")
    record_python = LaunchConfiguration("record_python")
    calibration = PathJoinSubstitution([
        FindPackageShare("ucsd_robocar_lane_detection2_pkg"),
        "config",
        "ros_racer_calibration.yaml",
    ])

    camera_launch = PathJoinSubstitution([
        FindPackageShare("ucsd_robocar_sensor2_pkg"),
        "launch",
        "camera_oakd.launch.py",
    ])
    camera = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(camera_launch),
        condition=IfCondition(PythonExpression([
            "'", start_camera, "' == 'true' and '", capture_format, "' == 'bag'",
        ])),
    )

    lidar = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(PathJoinSubstitution([
            FindPackageShare("ucsd_robocar_sensor2_pkg"), "launch", "lidar_ld06.launch.py",
        ])),
        condition=IfCondition(PythonExpression(["'", capture_format, "' in ('lidar', 'both')"])),
    )

    joystick = Node(
        package="joy",
        executable="joy_node",
        parameters=[{"autorepeat_rate": 20.0}],
        output="screen",
        on_exit=[Shutdown(reason="Joystick node exited")],
    )

    actuator = Node(
        package="ucsd_robocar_actuator2_pkg",
        executable="vesc_twist_node",
        parameters=[calibration, {"cmd_timeout_sec": 0.25}],
        remappings=[("/cmd_vel", "/manual/cmd_vel")],
        condition=UnlessCondition(preview),
        output="screen",
    )

    teleop = ExecuteProcess(
        sigterm_timeout="30",
        cmd=[
            sys.executable, "-u", str(teleop_script),
            "--ros-args", "-p", ["preview:=", preview],
            "-p", ["camera_topic:=", camera_topic],
            "-p", ["capture_format:=", capture_format],
            "-p", ["record_python:=", record_python],
        ],
        output="screen",
        on_exit=[Shutdown(reason="Manual teleop exited")],
    )

    return LaunchDescription([
        DeclareLaunchArgument(
            "preview",
            default_value="true",
            choices=["true", "false"],
            description="Publish preview commands with the VESC off.",
        ),
        DeclareLaunchArgument(
            "start_camera",
            default_value="true",
            choices=["true", "false"],
            description="Start the OAK-D camera driver.",
        ),
        DeclareLaunchArgument(
            "camera_topic",
            default_value="/camera/color/image_0",
            description="Image topic recorded by the gamepad toggle.",
        ),
        DeclareLaunchArgument(
            "capture_format",
            default_value="bag",
            choices=["bag", "mp4", "lidar", "both"],
            description="Choose a camera bag, camera MP4, LD06 scan bag, or both MP4 and LD06.",
        ),
        DeclareLaunchArgument(
            "record_python",
            default_value=sys.executable,
            description="Python interpreter with DepthAI v3 for MP4 recording.",
        ),
        camera,
        lidar,
        joystick,
        actuator,
        teleop,
    ])
