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
