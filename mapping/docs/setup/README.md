# RoboCar Gaussian Splatting: Complete Mac Guide

The recorder referenced in this original setup guide is in [mapping/capture/record_rgb.py](../../capture/record_rgb.py). For the completed GPU run, see the [mapping walkthrough](../../README.md).

Mac revision: November 29, 2026. Start with an assembled car and no completed software prerequisites. Your only personal computer is a Mac; you will use it to connect to the Raspberry Pi and to a remote Linux NVIDIA GPU service.

The first milestone is a camera recording you can watch on your Mac. The final milestone is a small scene you can explore in your Mac browser after reconstruction.

This version keeps the previous guide's direct DepthAI capture, COLMAP processing, and Splatfacto training workflow. The Pi captures; the remote NVIDIA GPU computer reconstructs and trains. All of your interaction happens from the Mac. Local macOS training with a different trainer would be a separate workflow.

Start with `START_HERE_MAC.md` for the first session, then follow the numbered steps below.

## What this package contains

- `record_rgb.py`: an RGB-only recorder for DepthAI v3. The OAK-D encodes H.264; the Pi saves the stream and timing information. Defaults: 1280 x 720, 15 FPS, 30 seconds. It never sends motor or steering commands.
- `START_HERE_MAC.md`: a short first-session checklist.
- This full walkthrough: Mac preparation, Pi setup, capture, transfers, remote reconstruction, viewing, and troubleshooting.

Validation: the recorder's syntax, command-line interface, timing calculations, and FFmpeg conversion/extraction commands were checked when preparing the original package. Its capture code is unchanged. The Mac command blocks have been checked for shell syntax and path consistency. These checks do not replace a run on your actual Mac, Pi, OAK-D, and GPU service; measured frame rate and reconstruction quality remain to be established.

## Where things run

| Label | Computer | Purpose |
| --- | --- | --- |
| MAC | Your Mac, using Terminal and Finder | Connect to the Pi and GPU service, copy files, watch video, open the final scene |
| PI | The Raspberry Pi, reached through SSH | Read the OAK-D and save recordings |
| GPU | A remote, allocated Linux computer with a supported NVIDIA GPU | Estimate camera poses and train Splatfacto |

SSH opens a command session on another computer. After you connect to the Pi, the commands in that tab run on the Pi. After you connect to the GPU service, commands run on that service. Use `hostname` if you are unsure where you are, and `exit` to leave a remote shell. A Python virtual environment keeps the camera libraries separate from the class driving software.

The Mac's processor can be Apple Silicon or Intel for the client steps here. The Mac is not the NVIDIA training computer. COLMAP/Splatfacto installation commands below run in the remote Linux GPU session. The main Mac route uses built-in SSH/SCP, Finder, a video player, and a browser; Homebrew, local ROS, local Docker, and local CUDA are not prerequisites.

## Before step 1: prepare your Mac

1. Download the ZIP and double-click it in Finder to extract it.
2. In Finder, open Documents and create a folder named `RoboCar`.
3. Move `README.md`, `START_HERE_MAC.md`, and `record_rgb.py` directly into that folder. Avoid an extra nested folder between `RoboCar` and these files.
4. Press **Command-Space**, type **Terminal**, and press Return.
5. In that local Mac tab, run:

MAC:

```zsh
cd ~/Documents/RoboCar
pwd
ls
mkdir -p sessions exports
ssh -V
```

`ls` should list the three supplied files. `pwd` should end with `/Documents/RoboCar`. If Terminal requests access to Documents, this is the folder where you just placed the project files.

You can open the guides from Finder or run:

```zsh
open -a TextEdit START_HERE_MAC.md
```

Use **Command-T** for a new local Terminal tab. Keep one local tab for file transfers and separate tabs for the Pi and GPU connection. Use **Command-C / Command-V** to copy/paste; **Control-C** stops a running command. In this guide, `~` means the home directory of the computer where that particular command runs.

Apple references: [remote connections in Terminal](https://support.apple.com/en-mide/guide/terminal/trml1018/mac) and [copying remote files](https://support.apple.com/en-ca/guide/terminal/apddfb31307-3e90-432f-8aa7-7cbc05db27f7/mac).

## 1. Establish the Pi's operating system and login

Ask your teammate or TA whether your microSD card already has the course image. Record its username, password, hostname, and configured Wi-Fi network. Do not assume that a built car has a configured SD card.

If the card is already configured, preserve it and go to step 2.

If you need a fresh card:

1. Install the macOS download of [Raspberry Pi Imager](https://www.raspberrypi.com/software/) on your Mac. Use an SD-card reader/USB adapter if your Mac needs one.
2. Insert a blank card or one whose contents you intend to erase. Writing an image erases that card.
3. Select your actual Pi model and the OS/image assigned by the course. The current UCSD Pi guide specifies Raspberry Pi OS Legacy 64-bit / Bookworm for its DonkeyCar environment. A course-provided image takes priority over that generic choice.
4. In customization, set a hostname, username, password, and the Wi-Fi network you will actually use.
5. Enable SSH with password authentication.
6. Write and verify the image. Eject the card in Finder, then insert it in the powered-off Pi.

The examples below use `pi@ucsdrobocar-148-XX.local`, following the current course naming convention. Replace `XX` with the actual number. If your username or hostname differs, replace those too. This is an example address, not a discovered address for your car.

Reference: [UCSD Pi setup](https://ucsd-silberman-classes-and-projects.github.io/Markdown-Instructions/rpi_setup.html).

## 2. Power up and connect the Mac to the same local network

Power the Pi using the car's correctly assembled supply. Give it a couple of minutes to boot. Join the Mac to the same class router/network or other local network as the Pi.

Being elsewhere on campus Wi-Fi does not establish that your Mac can reach the robot. The lab's local network needs to be reachable. No router port forwarding is required for this local workflow.

If you have a monitor and keyboard on the Pi, this command prints its local IP addresses:

PI:

```bash
hostname -I
```

If `.local` name resolution fails later, use the actual reachable IP address instead. The router's client list or a TA can also identify it.

Reference: [Raspberry Pi remote access](https://www.raspberrypi.com/documentation/computers/remote-access.html).

## 3. Open Terminal and SSH into the Pi

Use a new local Terminal tab: press Command-T. Run the following on your Mac, replacing the example account/address with your actual Pi login.

MAC:

```zsh
ssh pi@ucsdrobocar-148-XX.local
```

For example, `XX` is the assigned robot number, not text to leave in the command. If `.local` fails, use `ssh YOUR_PI_USERNAME@YOUR_PI_IP`, replacing both placeholders.

On the first connection, check that the host is your Pi before accepting its new identity. Then enter the Pi account password. Typed password characters do not appear, which is normal.

A successful login shows a Linux prompt, often resembling `pi@ucsdrobocar-148-XX:~ $`. That tab is now PI. Your other local Terminal tab remains MAC.

You are using the SSH client that ships with macOS. Enabling Remote Login on the Mac is not required for outgoing connections to the Pi.

| Error | Meaning / next action |
| --- | --- |
| Could not resolve hostname | Check the hostname; use the actual Pi IP if needed |
| Connection timed out | Check Pi power, network, and whether the devices can reach each other |
| Connection refused | The address responded but SSH is not listening; enable SSH on the Pi |
| Permission denied | Check the Pi username and password |
| Host identity changed | Verify the change with the Pi owner/TA; do not automatically ignore it |
| `apt`, `lsusb`, or `nvidia-smi` is not found at your Mac prompt | Check the command's MAC / PI / GPU label; those commands belong on the indicated remote machine |

Keep this tab open. For file transfers later, return to the local MAC tab.

## 4. Identify the current setup before installing anything

PI:

```bash
whoami
hostname
uname -m
cat /etc/os-release
python3 --version
df -h .
command -v docker
```

For the direct-capture route here, use a supported 64-bit Linux/Python environment. `aarch64` identifies a 64-bit ARM system. If the card has an unexpected OS, incompatible Python, or very little free storage, resolve that first using the course image.

If Docker is installed, inspect the existing class containers:

```bash
docker ps -a
```

A Docker permission error at this point does not prevent the direct camera test below. Save the output/error for identifying the driving environment later. Do not replace or prune existing class containers.

## 5. Install the camera prerequisites in a separate environment

These commands run on a Debian/Raspberry Pi OS/Ubuntu Pi, at the normal PI prompt, outside Docker.

PI:

```bash
sudo apt update
sudo apt install -y python3-venv python3-pip libusb-1.0-0 usbutils ffmpeg
mkdir -p ~/robocar-splats/sessions
cd ~/robocar-splats
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install 'depthai>=3,<4'
python -c "import depthai as dai; print(dai.__version__)"
python -m pip freeze > requirements-camera.txt
```

The final version check should print `3.x.x`. If pip reports that no compatible DepthAI wheel exists, keep the exact error along with the OS, CPU architecture, and Python version from step 4; do not repeatedly install packages into the system Python.

Whenever you open a NEW Pi terminal later, reactivate the environment:

```bash
cd ~/robocar-splats
source .venv/bin/activate
```

Reference: [DepthAI v3 installation](https://docs.luxonis.com/software-v3/depthai/).

## 6. Connect and detect the OAK-D

Connect the OAK-D Lite to the Pi with a data-capable USB 3 cable. Support the camera and cable so steering or bumps do not tug on the connector. Avoid running a ROS camera launch or another OAK program at the same time as this recorder.

PI:

```bash
lsusb
python -c "import depthai as dai; print(dai.Device.getAllAvailableDevices())"
```

You want a detected Luxonis/Movidius device, rather than an empty list.

If permissions are missing, configure access for a dedicated device group. The commands below create a rule for the camera vendor and add the current Pi user to that group:

```bash
sudo groupadd -f plugdev
sudo usermod -aG plugdev "$(id -un)"
echo 'SUBSYSTEM=="usb", ATTRS{idVendor}=="03e7", MODE="0660", GROUP="plugdev"' | sudo tee /etc/udev/rules.d/81-robocar-oak.rules
sudo udevadm control --reload-rules
sudo udevadm trigger
```

Then unplug/reconnect the camera, exit SSH, reconnect, reactivate `.venv`, and repeat detection. The new group membership takes effect in a new login.

An empty device list can also mean the camera is unpowered, a cable is charge-only, or another application owns it. Do not use `sudo python` as a substitute for identifying the issue.

During an ACTIVE recording, a second Pi terminal can show USB link speed:

```bash
lsusb -t
```

`5000M` denotes a USB 3 link; `480M` denotes USB 2. The OAK may enumerate at USB 2 before its pipeline starts. A short compressed stream can work over USB 2, so identify the actual recording behavior as well as the link label.

Reference: [Luxonis USB deployment](https://docs.luxonis.com/hardware/platform/deploy/usb-deployment-guide/).

## 7. Put the supplied recorder on the Pi

Return to your local MAC tab. The Pi tab should remain open. Substitute your actual Pi account/address in the copy command.

MAC:

```zsh
cd ~/Documents/RoboCar
scp ./record_rgb.py 'pi@ucsdrobocar-148-XX.local:~/robocar-splats/'
```

SCP copies the local file to the Pi. Enter the Pi account password if prompted. This file copy can be initiated from the Mac even though the recorder will run on the Pi.

Back in the PI tab:

```bash
cd ~/robocar-splats
source .venv/bin/activate
ls record_rgb.py
python record_rgb.py --help
```

The help text confirms the file is present. It does not prove the camera connection works. The Python recorder has the same capture behavior as the earlier package; no Mac installation of DepthAI is required for this route.

## 8. Make a stationary recording first

Point the camera at a well-lit scene with recognizable detail. Leave the car stationary. This checks the camera without involving the drivetrain.

PI:

```bash
python record_rgb.py --output sessions/camera_test_01 --seconds 30 --fps 15
```

Wait for it to finish. The output folder contains:

| File | Purpose |
| --- | --- |
| `video.h264` | The original compressed video stream |
| `frames.csv` | Packet sequence numbers, device timestamps, host arrival times, and byte counts |
| `summary.json` | Requested settings and observed timing statistics |

Choose a new session name each run. The script deliberately refuses to overwrite an existing session.

An observed FPS near 15 and device gaps near 0.067 seconds would be consistent with the requested setting. These are expected values to compare against, not measurements of your car. Repeated long gaps, camera resets, or zero packets need attention before driving.

The CSV and summary refer to encoded packets. The decoded video frame count in the next step provides a second check. Host arrival times can be bursty even when camera timestamps are steady.

## 9. Convert to MP4 and verify the saved video

After recording has stopped, PI:

```bash
ffmpeg -framerate 15 -i sessions/camera_test_01/video.h264 -c:v copy sessions/camera_test_01/video.mp4
ffprobe -v error -count_frames -select_streams v:0 -show_entries stream=width,height,nb_read_frames,r_frame_rate -of default=noprint_wrappers=1 sessions/camera_test_01/video.mp4
```

This conversion packages the existing H.264 stream into MP4 without another video encode. Use the same frame rate you requested from the recorder. It may synthesize regular playback timing; use `frames.csv` and `summary.json` to judge capture gaps, rather than trusting MP4 playback duration.

Keep all original files. If FFmpeg cannot decode the stream, preserve its error and do not move on to reconstruction yet.

Return to your local MAC tab:

```zsh
cd ~/Documents/RoboCar
mkdir -p sessions
scp -r 'pi@ucsdrobocar-148-XX.local:~/robocar-splats/sessions/camera_test_01' ./sessions/
open ./sessions/camera_test_01/video.mp4
open -a TextEdit ./sessions/camera_test_01/summary.json
```

`open` launches the Mac's associated video player; QuickTime Player can normally play this H.264 MP4. You can also navigate to `Documents/RoboCar/sessions/camera_test_01` in Finder and double-click the video.

Check the saved picture and timing summary. If video playback itself fails, preserve the FFmpeg output and confirm the decoded frame count; a player problem and a capture failure need different fixes.

## 10. Establish the car's driving controls

A camera recorder does not establish steering or motor control. Your actual controller, receiver wiring, motor controller, and current class image determine this part. Complete it before a powered continuous pass.

If a teammate already configured manual driving, have them show you the exact startup sequence and stop/disarm behavior. Check low-speed forward motion, steering in both directions, return to zero throttle, and the outcome of controller/link loss with the wheels lifted first.

If manual driving has never been configured:

1. Identify the VESC/motor-controller model and battery from their labels.
2. Obtain the course-specified macOS build of VESC Tool, place the app in Applications, and connect the VESC to your Mac with a data-capable USB cable/adapter. Use the matching [course VESC guide](https://ucsd-silberman-classes-and-projects.github.io/Markdown-Instructions/vesc_setup.html) for hardware identification, battery settings, detection, and steering setup. Keep the car elevated during motor tests. Use the hardware-compatible class tool/firmware version rather than selecting an upgrade by default.
3. Identify how you command the car: direct RC receiver, a USB gamepad read by the Pi, or RadioMaster through an adapter. These are different setups.
4. For the ROS setup, identify the existing class Docker container, source its installed ROS/workspace environment, and configure only the required actuator and joystick nodes for manual operation. See the [course ROS guide](https://ucsd-silberman-classes-and-projects.github.io/Markdown-Instructions/index.html). Keep its camera node disabled while `record_rgb.py` owns the OAK-D.
5. If you actually have the documented RadioMaster/Pro Micro setup, use its [matching radio guide](https://ucsd-silberman-classes-and-projects.github.io/Markdown-Instructions/radiomaster_setup.html); do not flash unrelated receiver hardware.

The Mac can run the VESC configuration app and connect to the Pi for ROS control. If the course calibration launch needs Pi GUI windows on your Mac, use the class X11 setup with [XQuartz](https://www.xquartz.org/) and an SSH connection with `-Y`; the headless recorder itself needs no X11 forwarding.

The exact drive launch command remains unresolved until your image/container and controller are identified. Neither throttle values nor joystick mappings can be chosen reliably from the chassis alone. The camera, capture, and reconstruction steps in this guide can be tested independently in the meantime.

For example, after a ROS container is identified, these are inspection commands, not motor commands:

PI host:

```bash
docker ps -a
docker exec -it ACTUAL_CONTAINER_NAME bash
```

Inside that container:

```bash
printenv ROS_DISTRO
type source_ros2
```

If the course `source_ros2` shortcut exists:

```bash
source_ros2
ros2 pkg list
ros2 topic list
```

Record these outputs and your controller model so the correct motor/joystick launch can be specified. Do not assume an arbitrary `/cmd_vel` value represents a calibrated speed on this driver.

## 11. Capture one small scene with camera movement

Choose a static, textured scene with steady lighting and enough space to move the car. Keep the same objects visible while moving in a broad, slow arc. Avoid an empty wall as the main subject. Move between viewpoints; rotating the camera in one place provides insufficient baseline for ordinary triangulation.

PI, in the separate camera environment:

```bash
python record_rgb.py --output sessions/corner_01 --seconds 30 --fps 15
```

Once recording starts, drive continuously at a slow, controllable pace if manual control has been established. A teammate can operate the recorder while you drive. If the controls are still being configured, a gently hand-pushed pass can test reconstruction first.

After recording stops:

```bash
ffmpeg -framerate 15 -i sessions/corner_01/video.h264 -c:v copy sessions/corner_01/video.mp4
```

MAC, in a local Terminal tab:

```zsh
cd ~/Documents/RoboCar
mkdir -p sessions
scp -r 'pi@ucsdrobocar-148-XX.local:~/robocar-splats/sessions/corner_01' ./sessions/
open ./sessions/corner_01/video.mp4
open -a TextEdit ./sessions/corner_01/summary.json
```

Watch the video and read its timing summary. Inspect actual frames at the turns, where blur or lost overlap is most likely.

Reference: [COLMAP capture guidance](https://colmap.github.io/tutorial.html).

## 12. Get a suitable GPU session

The Pi records the footage. For this COLMAP/Splatfacto route, reconstruction/training runs on a remote Linux NVIDIA GPU computer that you access from your Mac. This is a required external compute dependency, not a claim that Splatfacto will train locally on an Apple GPU.

If no remote GPU account is available, you can complete capture and playback from the Mac now, but the Splatfacto stage must wait for access or a separately chosen Mac-native trainer. [Nerfstudio installation](https://docs.nerf.studio/quickstart/installation.html) documents the CUDA-based stack; [PlayCanvas's tool comparison](https://developer.playcanvas.com/user-manual/gaussian-splatting/creating/recommended-tools/) distinguishes macOS-capable alternatives from Nerfstudio.

Obtain the exact computing-service name from your course staff. You need:

- An account and its login/upload instructions.
- A supported NVIDIA GPU. Nerfstudio documents approximately 6 GB for default Splatfacto; an allocation with at least 8 GB gives more room, and actual usage depends on the scene/settings.
- An allocated Linux GPU session, rather than only a cluster login shell.
- A persistent project directory and permission to install/use the required environment.

The request to staff can be: "Which GPU service can our team use for Nerfstudio/Splatfacto, and how do we request a Linux NVIDIA GPU session, upload data, and install an isolated Python/CUDA environment?"

If the service provides SSH, open a new local MAC tab and use this connection shape:

```zsh
ssh GPU_USERNAME@GPU_LOGIN_HOST
```

Replace both placeholders with the details the service provides. If it supplies a browser workspace or scheduled jobs instead, follow that service's route. A scheduler command cannot be supplied accurately until the service is known.

Inside the allocated GPU session:

```bash
nvidia-smi
```

It should list the allocated GPU. If it does not, resolve the allocation/driver issue before proceeding. Do not run GPU training on a shared login node.

## 13. Install the reconstruction environment

These instructions use Nerfstudio's documented Linux Pixi route, which installs its environment including COLMAP and CUDA-related dependencies. Run them only inside the remote GPU session. Opening Terminal on the Mac does not by itself put you on the GPU computer; connect and obtain an allocation first.

If the computing service already supplies a supported Nerfstudio environment, use that instead and perform the checks below. If it restricts installations, follow the service's approved container/environment route.

GPU:

```bash
curl -fsSL https://pixi.sh/install.sh -o ~/install-pixi-robocar.sh
bash ~/install-pixi-robocar.sh
```

Follow the installer's activation instructions in the remote shell. If reconnecting would end an interactive allocation, preserve or re-request that allocation according to the service's instructions. Then, still on GPU:

```bash
pixi --version
git --version
git clone https://github.com/nerfstudio-project/nerfstudio.git ~/nerfstudio-robocar
cd ~/nerfstudio-robocar
pixi run post-install
pixi shell
git rev-parse HEAD > nerfstudio-commit.txt
```

If `pixi` is not yet on PATH, its default location is `~/.pixi/bin/pixi`; invoke that full path or follow the installer's shell activation instructions. If `git` or `curl` is missing, use the service's package/module facilities; do not assume you have administrator access.

Verify the tools inside the activated environment:

```bash
python -c "import torch; print(torch.__version__); print('CUDA available:', torch.cuda.is_available())"
nvcc --version
colmap -h
ffmpeg -version
ns-train --help
```

CUDA availability should be `True`. The CUDA compiler is relevant because Gaussian-splatting extensions may compile on first use. Resolve failed checks before launching long jobs.

For each new GPU shell, return to the project and activate its environment:

```bash
cd ~/nerfstudio-robocar
pixi shell
```

Reference: [Nerfstudio installation / Pixi](https://docs.nerf.studio/quickstart/installation.html#using-pixi).

## 14. Test the GPU environment before using car footage

GPU, in the activated environment:

```bash
ns-download-data nerfstudio --capture-name poster
ns-train splatfacto --data data/nerfstudio/poster --vis tensorboard --max-num-iterations 1000
```

The first run can spend time compiling CUDA code. A successful short run proves more than merely importing the libraries. Save the `config.yml` path printed during training. You can test the export command in step 17 on this short sample run too.

If the service uses scheduled jobs, the commands in steps 14-17 belong inside the site's allocated job/session. Job time limits, storage mounts, and package/module initialization are site-specific.

Reference: [Nerfstudio sample-data quickstart](https://docs.nerf.studio/quickstart/first_nerf.html).

## 15. Upload your recording and extract a small image set

On the GPU service, choose the persistent project/storage path it provides. The example below uses your home directory; change it consistently if the service directs you to a shared project volume.

GPU:

```bash
mkdir -p ~/robocar-project/sessions
```

MAC, in a local Terminal tab:

```zsh
cd ~/Documents/RoboCar
scp -r ./sessions/corner_01 'GPU_USERNAME@GPU_LOGIN_HOST:~/robocar-project/sessions/'
```

If uploads go through a browser or a different transfer host, use that service's method. Verify that the GPU job can see the files, rather than assuming the login machine and worker share a filesystem.

GPU:

```bash
cd ~/robocar-project
ls sessions/corner_01
mkdir -p sessions/corner_01/images
ffmpeg -i sessions/corner_01/video.mp4 -vf fps=5 -q:v 2 sessions/corner_01/images/frame_%06d.jpg
```

For a healthy 30-second video this produces roughly 150 images. The 5 FPS extraction rate is an initial selection, not a universal reconstruction requirement. It is lower than the recording rate so that you can choose useful frames after capture. Do not expect this conversion to repair missing frames or blur.

Use the service's file browser or copy a few JPEGs back to the Mac to inspect them. Look for sharp detail and shared objects across neighboring views.

## 16. Estimate camera poses with COLMAP through Nerfstudio

GPU, in `~/robocar-project`, with the reconstruction environment active:

```bash
ns-process-data images --data sessions/corner_01/images --output-dir sessions/corner_01/processed
```

Read the processing report. The objective is one coherent reconstruction that covers the captured route. If many images fail to register, or the scene splits into unrelated pieces, improve the images/matching before training.

Confirm a processed dataset was created:

```bash
ls sessions/corner_01/processed
```

You should see the image data and `transforms.json`. That file contains the image/camera information Splatfacto needs. Its existence alone does not prove the poses are good; the registration report and final scene still need inspection.

Reference: [Nerfstudio custom data](https://docs.nerf.studio/quickstart/custom_dataset.html).

## 17. Train and export the first splat

GPU:

```bash
ns-train splatfacto --data sessions/corner_01/processed --vis tensorboard --max-num-iterations 10000
```

Ten thousand iterations is a first inspection point, not a promised quality level or duration. Use the time limit available in your allocation. Keep the training output and copy the actual `config.yml` path printed by this run.

After training finishes, substitute that actual path below:

```bash
ns-export gaussian-splat --load-config ACTUAL_CONFIG_PATH --output-dir ~/robocar-project/exports/corner_01
ls ~/robocar-project/exports/corner_01
```

The export should include a Gaussian `.ply` file, commonly `splat.ply`. A Gaussian PLY stores splat attributes; do not assume it is a conventional watertight mesh.

Reference: [Splatfacto training and export](https://docs.nerf.studio/nerfology/methods/splat.html).

## 18. Copy the result to the Mac and open it

Return to your local MAC tab. Replace the remote login with the actual transfer endpoint your GPU service provides.

MAC:

```zsh
cd ~/Documents/RoboCar
mkdir -p exports
scp -r 'GPU_USERNAME@GPU_LOGIN_HOST:~/robocar-project/exports/corner_01' ./exports/
open ./exports/corner_01
open 'https://superspl.at/editor'
```

The first `open` shows the export folder in Finder. The second opens SuperSplat in your default browser. Use its file-open/import control to load the exported Gaussian `.ply`, commonly `splat.ply`.

Check whether the scene is recognizable and whether movement through your captured viewpoints looks coherent. Regions you never captured may remain incomplete. If the viewer reports a browser graphics problem, use its current supported-browser guidance; that issue alone does not establish that training failed.

Keep the original stream, MP4, timing CSV/summary, selected images, processed dataset, training config/checkpoints, and exported PLY. You can keep the large training files in the GPU service's durable project storage and copy the final scene to the Mac.

## What can happen before you regain car access

1. Download/extract this Mac package and open Terminal using Command-Space.
2. Obtain the existing Pi login/image details from the team.
3. Confirm the manual controller model and whether driving has been configured.
4. Request/identify the GPU account and allocation method.
5. If that GPU access is already available, run the installation and sample-data test.

The next hardware session's first target is steps 1-9: log in from your Mac, identify the Pi environment, record, and watch one good video. It is fine to pause on a failed check and resolve that exact failure before adding more software.

## Details needed to make the remaining hardware-specific commands exact

- The Pi's current OS, hostname, username, and whether a course image/container already exists. Do not send passwords.
- The controller model and motor-controller model; whether it already drives manually.
- The actual GPU service name and how your class allocates a GPU job/session.

These are the remaining dependencies. The guide deliberately does not invent credentials, motor limits, a Docker-container name, or a cluster scheduler.
