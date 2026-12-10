# LiDAR-only 2D mapping

Team 5 uses an LDROBOT STL-19P on the car and processes recorded scans on a Mac. The input is a ROS 2 bag containing `sensor_msgs/msg/LaserScan`. Cartographer estimates how the scanner moved by aligning overlapping scans, then combines them into a 2D occupancy map. The scanner must stay level with its Z axis up. This workflow uses the scanner as its tracking frame and runs without wheel odometry, an IMU, camera images, or a GPU.

**Already have a recording?** Start with [Mac setup](#1-set-up-the-mac), then [copy the run](#3-copy-a-run-from-the-car-to-the-mac) and [build its map](#4-inspect-and-map-the-recording).

## 1. Set up the Mac

Install [Docker Desktop for Mac](https://docs.docker.com/desktop/setup/install/mac-install/) for your chip, open it, and wait for the engine to start. Run the following in **Mac Terminal**.

```bash
open -a Docker
export PATH="/Applications/Docker.app/Contents/Resources/bin:$HOME/.docker/bin:$PATH"
docker version
```

Look for both a Client and a Server version. From a fresh checkout, run:

```bash
git clone https://github.com/Really-Wong/Robocar2026FallTeam5.git
cd Robocar2026FallTeam5/mapping/slam
mkdir -p bags outputs
bash lidar.sh setup
```

If you already have the checkout, enter its `mapping/slam` folder. If you are using the original team ZIP, use `cd ~/Downloads/Team05-LiDAR` instead. Run all subsequent Mac commands from that LiDAR folder. Setup builds a local Docker image with ROS 2 Jazzy, the bag readers, and Cartographer.

## 2. Test with the simulated room

**Mac Terminal**

```bash
bash lidar.sh demo && open outputs
```

Open `map.png` inside the newly printed `demo-…` folder. The demo generates 301 scans over 30 seconds at 10 Hz in a 7 × 5 m room with a square pillar. Look for the four outside walls and the visible sides of the pillar. White is observed free space, dark edges are occupied, and gray is unknown. A gray wedge can extend behind the pillar where the laser could not see. This test exercises the entire file-to-map workflow before a car recording is available.

## 3. Copy a run from the car to the Mac

For portable capture, use the Pi host recordings folder. From the Mac terminal inside the copied SLAM folder, run:

```bash
printf 'Pi SSH login (user@hostname): ' && read -r pi_login
printf 'Run folder: ' && read -r run
mkdir -p bags
scp -r "$pi_login:robocar-recordings/$run" bags/
```

Continue with section 4. For recordings made in the original course container, use the alternative procedure below.

The team keeps recordings inside the Pi's `robocar_team5` Docker container at `/home/projects/recordings`. First copy the selected run onto the Pi host, then use `scp` from the Mac. Keep the entire run folder so a split bag retains all its MCAP segments and metadata.

**Pi host, in the SSH terminal.** If your prompt starts with `Docker_Container@`, type `exit` once to return to `pi@…`. Set `run` to `run_014` or `run_009`.

```bash
run=run_014
docker exec robocar_team5 ls /home/projects/recordings
mkdir -p ~/lidar-transfer
docker cp "robocar_team5:/home/projects/recordings/$run" ~/lidar-transfer/
find "$HOME/lidar-transfer/$run" -type f
```

**Mac Terminal, in the LiDAR folder.** Set the same run here because the two terminals have independent variables. For `pi_host`, use the hostname or IPv4 address that works for SSH from this Mac.

```bash
run=run_014
pi_host=ucsdrobocar-148-05.local
mkdir -p bags
scp -r "pi@${pi_host}:lidar-transfer/$run" bags/
find "bags/$run" -type f
```

**If SSH uses a link-local IPv6 address** such as one starting with `fe80::`, get the Pi's address from the **Pi SSH terminal**:

```bash
echo "$SSH_CONNECTION" | awk '{print $3}'
```

Back on the **Mac** on the same Wi-Fi network, use the address up to the first percent sign. The Mac supplies its own Wi-Fi interface after the percent sign. Quotes and brackets keep `scp` from treating the first IPv6 colon as the start of a file path.

```bash
run=run_014
printf 'Pi IPv6 address: '
read -r pi_v6
wifi_dev=$(networksetup -listallhardwareports | awk '/Hardware Port: Wi-Fi/ {getline; print $2; exit}')
scp -r "pi@[${pi_v6%%%*}%${wifi_dev}]:lidar-transfer/$run" bags/
find "bags/$run" -type f
```

For `run_009`, the transferred files were `bags/run_009/lidar/metadata.yaml` and `bags/run_009/lidar/lidar_0.mcap`. Use the directory containing `metadata.yaml` for each run. Check the listing for `run_014` before assuming it has the same layout.

## 4. Inspect and map the recording

**Mac Terminal**. Here are the commands for `run_014`. Change the first line to `run=run_009` to process the earlier run.

```bash
run=run_014
bag="bags/$run/lidar"
bash lidar.sh inspect "$bag" &&
bash lidar.sh map "$bag" &&
open outputs
```

Inspect reports the scan topic, sensor frame, scan count, duration, average rate, and number of in-range returns. For a moving run, check that its duration is close to the drive time and that it has repeated scans with usable distances. If you were given a **single MCAP file** without a bag directory, pass the actual file path in both commands. For multiple LaserScan topics, select the physical scanner by adding `--topic /your_topic` to both commands.

Open the PNG in the new `car-…` folder printed by the mapper. Each execution creates a separate output folder.

| Output | How to use it |
| --- | --- |
| `map.png` | Open on the Mac to inspect the occupancy map. |
| `map.pgm` and `map.yaml` | Keep together when loading the map in ROS. The YAML stores the image path, resolution, origin, and thresholds. |
| `map.pbstream` | Saved Cartographer mapping state, including submaps and the pose graph. |

The processor reads the original scan timestamps, copies the selected stream into a temporary bag, and runs Cartographer offline using its 2D trajectory builder. It exports the map at 5 cm per pixel. For a first drive, make a slow loop through an area with corners, then revisit the starting spot. Check whether the walls from both passes line up. A stationary recording is enough to check file compatibility and ranges.

## 5. Check or record live scans on the car

If a teammate already gave you a bag, use sections 3 and 4. For a new recording, check that the driver is already publishing before starting a second copy of it.

**Pi host**

```bash
lsusb
ls -l /dev/serial/by-id/
docker exec -it robocar_team5 bash
```

**Inside the car container**

```bash
source /opt/ros/jazzy/setup.bash
source ~/ldlidar_ros2_ws/install/setup.bash
ls -l /dev/ttyUSB0
ros2 node list
ros2 topic list -t
```

Look for a topic with type `sensor_msgs/msg/LaserScan`. Use the actual topic name below. With the driver already running, check the rate, press Ctrl+C, then record a **fresh** run. If the team's normal launcher is already recording this drive, get the finished run from it.

```bash
scan_topic=/scan
ros2 topic hz "$scan_topic"
```

```bash
run=run_test_001
mkdir -p "/home/projects/recordings/$run"
ros2 bag record -s mcap -o "/home/projects/recordings/$run/lidar" "$scan_topic"
```

Press Ctrl+C at the end of the drive and wait for the recorder to close the files. Check the saved topics and message counts:

```bash
ros2 bag info "/home/projects/recordings/$run/lidar"
```

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Mac prints `docker: command not found` | Run the Mac setup commands above. If `open -a Docker` cannot find the app, install Docker Desktop first. |
| `scp` says it could not resolve hostname `fe80` | Follow the bracketed IPv6 example in section 3 and use the Mac's interface for the connection. |
| The Pi shell says `ros2: command not found` | Enter `robocar_team5` and source the Jazzy environment there. |
| Only `/rosout` and `/parameter_events` appear | No LaserScan publisher is visible in that ROS environment. Check the driver terminal and its ROS domain before recording. |
| The scanner spins but the driver reports a publish timeout | Compare serial devices on the Pi and inside Docker. Check the port the driver opened, the sensor's 230400 baud setting, and whether another process is reading the same port. A USB reconnect can leave a stale device in the container. |
| The mapper cannot find the bag or scan topic | Run `find "bags/$run" -type f`. Use the folder holding `metadata.yaml` or a standalone MCAP. Inspect the listed message types to confirm the recording includes a ROS 2 LaserScan. |
| The map shows doubled walls | Check scan rate and timestamp continuity first. Compare a slow loop with clear corners to see whether repeated observations of a wall align. |
