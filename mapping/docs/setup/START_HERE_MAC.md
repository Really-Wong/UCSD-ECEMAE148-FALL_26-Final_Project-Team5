# Start Here: Your First RoboCar Session on a Mac

The recorder referenced in this original setup guide is in [mapping/capture/record_rgb.py](../../capture/record_rgb.py). For the completed GPU run, see the [mapping walkthrough](../../README.md).

Assumption: the car is assembled, and you have not completed any software setup. The first goal is a 30-second camera recording you can watch on your Mac.

## 1. Open the full instructions and Terminal

Extract the ZIP. Put `README.md`, `START_HERE_MAC.md`, and `record_rgb.py` directly inside `Documents/RoboCar`.

Press **Command-Space**, type **Terminal**, and press Return. In that local Mac tab:

```zsh
cd ~/Documents/RoboCar
ls
mkdir -p sessions exports
open -a TextEdit README.md
```

The full guide explains fresh SD-card setup, errors, camera permissions, manual control, GPU access, and reconstruction. Keep it open while following this checklist.

## 2. Get the Pi login and network details

You need the Pi username, password, hostname/IP, and Wi-Fi network. If its card has never been configured, complete step 1 of `README.md` before continuing.

Power the Pi and connect your Mac to a local network that can reach it. A class hostname is only an example; use the real address provided for your robot.

## 3. Connect from the Mac

Press **Command-T** for a second local Terminal tab. Substitute your actual account and robot number:

```zsh
ssh pi@ucsdrobocar-148-XX.local
```

Verify the new host identity when prompted, then enter the Pi password. Password typing is invisible. This tab is now **PI**; your original tab is still **MAC**.

In the PI tab:

```bash
hostname
uname -m
cat /etc/os-release
python3 --version
df -h .
```

Check the environment against step 4 of the full guide before installing.

## 4. Install the camera software on the Pi

PI tab, outside any Docker container:

```bash
sudo apt update
sudo apt install -y python3-venv python3-pip libusb-1.0-0 usbutils ffmpeg
mkdir -p ~/robocar-splats/sessions
cd ~/robocar-splats
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install 'depthai>=3,<4'
```

Connect the OAK-D to the Pi with a USB data cable, then check it:

```bash
lsusb
python -c "import depthai as dai; print(dai.Device.getAllAvailableDevices())"
```

If no camera appears, use step 6 of the full guide to resolve power, cable, permissions, or another camera application's ownership.

## 5. Copy the recorder from the Mac

Return to your original, local MAC tab:

```zsh
cd ~/Documents/RoboCar
scp ./record_rgb.py 'pi@ucsdrobocar-148-XX.local:~/robocar-splats/'
```

Use your actual Pi account/address here too.

## 6. Record while stationary

PI tab:

```bash
cd ~/robocar-splats
source .venv/bin/activate
python record_rgb.py --output sessions/camera_test_01 --seconds 30 --fps 15
```

The script records RGB with H.264 encoding on the OAK-D. It saves the stream and timing information on the Pi, and does not command the motors. Choose a new session name each time.

When it finishes, still on PI:

```bash
ffmpeg -framerate 15 -i sessions/camera_test_01/video.h264 -c:v copy sessions/camera_test_01/video.mp4
```

## 7. Copy it to the Mac and watch it

Local MAC tab:

```zsh
cd ~/Documents/RoboCar
scp -r 'pi@ucsdrobocar-148-XX.local:~/robocar-splats/sessions/camera_test_01' ./sessions/
open ./sessions/camera_test_01/video.mp4
open -a TextEdit ./sessions/camera_test_01/summary.json
```

A clear video plus reasonable timing statistics is your first milestone. MP4 playback can hide original capture gaps, so keep and inspect the timing summary. The full guide includes an additional decoded-frame check with FFprobe.

## After this works

Continue with steps 10-18 of `README.md`: establish manual driving, record a moving scene, request a remote GPU session, install/test Nerfstudio, process your images, train, export, and view the result in SuperSplat on the Mac.

Your Mac is the only personal computer required. This Splatfacto workflow still needs the robot's Pi and a remote Linux NVIDIA GPU computer. Exact drive commands and GPU allocation commands depend on your controller, existing class image, and computing service.

## Remember which tab you are using

| Tab | What belongs there |
| --- | --- |
| MAC | `scp`, local `cd`, Finder/video opening, SSH connections |
| PI | `apt`, the camera environment, recording, video conversion |
| GPU | `nvidia-smi`, Nerfstudio installation, COLMAP processing, Splatfacto training/export |

Use `hostname` to check the computer, `exit` to leave a remote shell, and **Control-C** to stop a running command.
