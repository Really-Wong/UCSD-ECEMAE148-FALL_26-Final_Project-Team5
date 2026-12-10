# RoboCar driving, recording and mapping

Use a gamepad to drive the car and record camera video and 2D laser scans together. Each press of Record starts a numbered folder on the Pi. The same recording can supply a 2D LiDAR map and a 3D Gaussian splat.

## 1. Set up the Pi once

Use a **64-bit Raspberry Pi running Linux** with Docker Engine, Bash, and internet access. Connect the OAK-D Lite, the supported LDROBOT scanner with its CP2102 adapter, and the Logitech F710 receiver. For driving, also connect and power the VESC. Open a terminal on the Pi or SSH into it. Run `docker info` and confirm that it shows a Server section. [Docker installation for Debian](https://docs.docker.com/engine/install/debian/)

Download and extract the project ZIP, then open a terminal **in the extracted folder containing `setup/` and `code/`**. Alternatively, clone the repository:

```bash
git clone https://github.com/Really-Wong/Robocar2026FallTeam5.git
cd Robocar2026FallTeam5
```

Install the driving and recording software. This builds a local Docker image called `robocar-capture:jazzy` from ROS 2 Jazzy and the hardware driver sources. Run this once, and again when updating the software.

```bash
bash setup/capture.sh setup
```

**If your team gave you a prebuilt image archive**, use `docker load -i robocar-capture-arm64.tar` in place of the build command. Keep the extracted project folder for its start script. Both installation methods work independently of any previous team container. [Sharing an image](#share-the-image)

## 2. Make a parked test recording

Close any other car launcher using these devices. From the project folder on the Pi, run:

```bash
bash setup/capture.sh preview
```

Tap the F710 **Record** button (usually **Y**, ROS button 3). Wait for the camera packet count to increase, then tap Record again. Look for **both** a saved MP4 path and a positive LiDAR scan count. Press **Ctrl+C** after both recorders finish.

## 3. Drive and record

Place the car on a stand for the first control test. From the same folder, run:

```bash
bash setup/capture.sh drive
```

| Action | Control |
| --- | --- |
| Start a recording | Tap Record while parked |
| Enable driving | Center the right stick and tap **Drive** (usually **B**, ROS button 1) |
| Steer and control throttle | Move the right stick sideways to steer and vertically for throttle |
| Park | Center the stick, wait for the wheels to stop, then tap Drive to disable motion |
| Save the run | Tap Record again and wait for the saved video and scan count |

Repeat for another run. Press **Ctrl+C** to end the session. On subsequent days, open the project folder on the Pi and run `bash setup/capture.sh drive`.

## 4. Get the recording and build a map

Open **robocar-recordings** in the Pi user's home folder. Each `run_NNN/rgb/video.mp4` is a playable video. Give the entire `run_NNN/lidar/` folder to the person making the 2D map. Run folders stay on the Pi when the launcher exits. To save elsewhere, set `RECORDINGS_DIR` to an absolute host path before launch.

To copy a run, open a terminal **on your laptop**, substitute your Pi login, hostname and run number, then run:

```sh
scp -r USER@PI_HOST:~/robocar-recordings/run_NNN .
```

- **LiDAR scans → 2D occupancy map** [LiDAR mapping instructions](../sensor-guides/LIDAR.md). Start with the mapping-machine setup, then use the run you copied above.
- **Camera video → 3D Gaussian splat** [Video upload and reconstruction commands](../mapping/splat/GUIDE.md#upload-one-mp4).

## If a device is missing

On the Pi, run `ls -l /dev/serial/by-id/`. Identify the CP2102 adapter for the scanner and the ChibiOS adapter for the VESC. The launcher resolves these names each time you start. If multiple adapters match, set `LIDAR_DEVICE` or `VESC_DEVICE` to the full path of the correct device before launching. After reconnecting a device, end the session and launch again. A bag with zero scans needs another capture after the scanner is working.

## Share the image


## Create a download on a configured 64-bit Pi

From the project folder on the Pi, run:

```bash
bash setup/capture.sh setup
bash setup/capture.sh preview
```

Check that the parked test saves video and a positive scan count. After a successful drive test, export that same image:

```bash
docker save -o robocar-capture-arm64.tar robocar-capture:jazzy
sha256sum robocar-capture-arm64.tar > robocar-capture-arm64.tar.sha256
```

Share the tar file, checksum and matching project ZIP. On a second Pi, put the tar and checksum in the same folder and run:

```bash
sha256sum -c robocar-capture-arm64.tar.sha256 &&
docker load -i robocar-capture-arm64.tar
```

Extract the project ZIP, enter its folder and run `bash setup/capture.sh preview`. The image contains the drivers and software. Recordings stay outside it.

## Publish an image through GitHub

After the workflow reaches the repository’s default branch, a maintainer can open **Actions → Publish Raspberry Pi capture image → Run workflow**. A successful run publishes an ARM64 image to GitHub Container Registry with the commit SHA and the `jazzy` tag. Set the package visibility to public if teammates should download without signing in. Check that the workflow succeeded and the package exists before giving out the pull command.

On another Pi, from the matching project folder:

```bash
docker pull ghcr.io/really-wong/robocar-capture:jazzy &&
docker tag ghcr.io/really-wong/robocar-capture:jazzy robocar-capture:jazzy &&
bash setup/capture.sh preview
```

## Optional camera-only tools

For a standalone camera check without gamepad control, copy `code/standalone/record_rgb.py` to the Pi. In a Python environment with DepthAI v3 and FFmpeg available, run `python3 record_rgb.py --help` for capture options. The ROS launcher uses the separate recorder in `code/record_rgb.py`.

To watch a Pi folder from a Mac, run the downloader from the repository root. Set `--host` to the SSH login and `--source` to the absolute recordings path on that Pi:

```bash
python3 code/standalone/pull_videos.py --host USER@PI_HOST --source /home/USER/robocar-recordings --watch
```

Remove `--watch` for a single transfer. For a recording inside a course container, add `--container CONTAINER_NAME` and pass the recordings path inside that container.
