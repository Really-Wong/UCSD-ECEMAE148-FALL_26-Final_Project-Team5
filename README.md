# UCSD RoboCar · Fall 2026 · Team 5

This ECE 148 team repository includes the car's Gaussian splat mapping workflow. An OAK-D records RGB footage on the Raspberry Pi. COLMAP estimates the camera path, then Splatfacto trains a 3D scene on the UCSD GPU cluster for viewing in SuperSplat.

## Manual driving and recording

The team’s ROS 2 [launch file](manual_capture.launch.py) starts the F710 and teleoperation node. The [teleop script](robocar_manual_teleop.py) handles recording from the controller. The mapping guide covers direct MP4 recordings and previously captured ROS bags.

## Gaussian splat mapping

Start with the [mapping guide](mapping/README.md) for recording, transfer, reconstruction, training and export. For the real test clip, COLMAP model 1 recovered poses for **110 of 112 frames** and produced **8,013 sparse 3D points**.

| Directory | Contents |
| --- | --- |
| [Capture](mapping/capture/) | OAK-D recorder for the Raspberry Pi and automatic MP4 transfer to a Mac |
| [ROS bags](mapping/rosbag/) | Offline extraction of color images and timestamps from a ROS 2 bag |
| [Reconstruction](mapping/reconstruction/) | Video or image processing, COLMAP model inspection, Splatfacto training and PLY export |
| [Examples](mapping/examples/) | Reproducible colored-block practice scene and its known camera poses |
| [Results](mapping/results/) | Measured registration and reprojection statistics for both COLMAP models |
| [Setup notes](mapping/docs/) | Original Mac and Raspberry Pi setup guides |
# UCSD RoboCar · Team 5

Drive the car with a gamepad and capture OAK-D video and LiDAR scans in one numbered run. Use the video to train a 3D Gaussian splat or the laser scans to build a 2D occupancy map.
Link to the presentation: https://docs.google.com/presentation/d/1sUqdZmD5JCKdZTxtylmCmj8ZbdGTkvFY_pnFDYdO26w/edit?usp=sharing

## Start on the car

On a 64-bit Raspberry Pi with Docker running, download and extract the project or clone it. Open a terminal in the project folder. Connect the camera, scanner and gamepad receiver.

```bash
bash setup/capture.sh setup
bash setup/capture.sh preview
```

Tap Record to start and again to save. Check for a saved MP4 and a positive scan count, then press Ctrl+C. For driving, connect the VESC, center the right stick and start the launcher:

```bash
bash setup/capture.sh drive
```

Tap Drive to enable manual control. New recordings go to `~/robocar-recordings/run_NNN/` on the Pi. [Full setup, controls, transfer and image download instructions](setup/START.md)

## Where to go

| Task | Folder or guide |
| --- | --- |
| Install or share the Pi setup | [setup/](setup/START.md) |
| Edit the ROS launcher, gamepad controls or camera recorder | [code/](code/) |
| Connect sensors and verify readings | [LiDAR](sensor-guides/LIDAR.md) 
| Build a 3D scene from an MP4 | Copy [mapping/splat/](mapping/splat/) and follow its [GPU guide](mapping/splat/GUIDE.md). |
| Build a 2D map from a scan bag | Copy [mapping/slam/](mapping/slam/) to the mapping computer. Inside it run `bash lidar.sh setup`, then `bash lidar.sh demo`. [Use your own recording](sensor-guides/LIDAR.md#4-inspect-and-map-the-recording) |
