# RoboCar Gaussian splat mapping

This UCSD ECE 148 project turns a moving OAK-D camera recording into a 3D scene you can explore in SuperSplat. The Raspberry Pi records RGB video. COLMAP estimates camera poses and sparse 3D points from overlapping frames. Splatfacto trains the Gaussian scene on the UCSD GPU. A Mac handles file transfers and viewing.

Run the Mac commands from the repository’s `mapping/` directory. The GPU commands use the course workspace’s `~/robocar-splats` directory.

## Real recording

The team processed 448 video frames from `earlier_clip_01.mp4`. Nerfstudio extracted 112 images and COLMAP produced two separate models. **Model 1 registered 110 of the 112 images (98.21%)** and supplied the geometry for the completed training run `earlier_clip_01_model1`.

| COLMAP model | Registered images | Sparse points | Mean reprojection error |
| --- | ---: | ---: | ---: |
| 0 | 5 / 112 | 144 | 0.346 px |
| **1** | **110 / 112** | **8,013** | **0.743 px** |

The initial Nerfstudio summary described model 0. Training explicitly selected `colmap/sparse/1`. The full per-model measurements are in [colmap_models.csv](results/colmap_models.csv).

## Export the run that already finished

**In the GPU pod**, paste this to find the latest checkpointed run for this experiment and export the trained Gaussians. If you trained the experiment more than once, compare the printed config path with the one shown under **Training Finished** before choosing which run to share.

```bash
cd ~/robocar-splats
checkpoint=$(find outputs/earlier_clip_01_model1/splatfacto -type f -path '*/nerfstudio_models/step-*.ckpt' | LC_ALL=C sort | tail -n 1)
if [ -n "$checkpoint" ]; then
  config="${checkpoint%/nerfstudio_models/*}/config.yml"
  echo "Using $config"
  ns-export gaussian-splat --load-config "$config" --output-dir exports/earlier_clip_01_model1 &&
    ls -lh exports/earlier_clip_01_model1/splat.ply
else
  echo "Use the config.yml path printed under Training Finished. No checkpoint was found at this experiment path."
fi
```

**In a new Mac Terminal window**, copy that export from the ECE 148 course workspace. Enter your UCSD username at the first prompt.

```bash
printf 'UCSD username: '
read -r ucsd_user
cluster="$ucsd_user@dsmlp-login.ucsd.edu"
course_project="/dsmlp/workspaces-fs05/ECE148_FA26_001/home/$ucsd_user/robocar-splats"
local_exports="$HOME/Documents/RoboCar/exports"
mkdir -p "$local_exports" &&
scp "$cluster:$course_project/exports/earlier_clip_01_model1/splat.ply" "$local_exports/earlier_clip_01_model1.ply" &&
open -R "$local_exports/earlier_clip_01_model1.ply"
```

Drag the selected PLY into the editor in Chrome. To publish the real scene with the repository, attach this PLY to a GitHub Release and paste its release link into your repository README. For continued training, also retain the complete experiment output folder and its input dataset on your course storage. [SuperSplat editor](https://superspl.at/editor) · [GitHub release assets](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases)

To archive the underlying real run on your Mac as well, reuse `cluster` and `course_project` from the block above. These commands retrieve the input MP4, extracted frames, both COLMAP models, and the saved training configs and checkpoints. The PLY by itself is sufficient for SuperSplat.

```bash
backup="$HOME/Documents/RoboCar/cluster-backup"
mkdir -p "$backup/data" "$backup/outputs" &&
scp "$cluster:$course_project/earlier_clip_01.mp4" "$backup/" &&
scp -r "$cluster:$course_project/data/earlier_clip_01" "$backup/data/" &&
scp -r "$cluster:$course_project/outputs/earlier_clip_01_model1" "$backup/outputs/"
```

## Files

| File or directory | Use |
| --- | --- |
| [record_rgb.py](capture/record_rgb.py) | Record OAK-D RGB on the Pi with DepthAI v3. Writes H.264, timestamps and a capture summary. |
| [pull_videos.py](capture/pull_videos.py) | Copy finished MP4s to the Mac and watch for new recordings. [Mac instructions](capture/README.md) |
| [splat_pipeline.sh](reconstruction/splat_pipeline.sh) | Process video or images, inspect every sparse model, select one to train, and export the trained run. |
| [export_bag_images.py](rosbag/export_bag_images.py) and [requirements-bag.txt](rosbag/requirements-bag.txt) | Optional Mac utility for extracting JPEGs and timestamps from a ROS 2 MCAP bag. |
| [examples/splat_test_scene](examples/splat_test_scene/) | The original generator and camera poses for the 32-view colored-block practice scene. |
| [Mac first session](docs/setup/START_HERE_MAC.md) and [complete original setup guide](docs/setup/README.md) | Mac setup references for the Pi, camera and class software. |

## Reproduce the workflow

### 1. Choose your input on the Mac

**Existing MP4.** Go directly to step 2. Choose footage where the camera moves past stationary objects and sees the same details from multiple positions.

**MP4s from the team's controller recorder.** When the recorder starts writing MP4s, open a Mac Terminal on the same network as the Pi. If your teammate keeps the existing container and recording folder, run this from `mapping/` and leave the window open.

```bash
python3 capture/pull_videos.py --container robocar_team5 --watch
```

Each finished MP4 appears in `~/Documents/RoboCar/recordings/` under its original run folder. Press Control-C to stop. If the teammate picks a different directory, pass it with `--source`. For uploads from the Pi host or a one-time copy, see the [Mac transfer commands](capture/README.md). Continue with step 2 once you have a clip.

**New OAK-D recording with the standalone recorder.** From the mapping directory on the Mac, run the block below with the Pi powered and on the same network. The team's Pi already has `~/robocar-splats/.venv` with system Python 3.11 and DepthAI v3, plus FFmpeg on the Pi host. Change the hostname for another car. When the recorder prints `Recording to`, move the camera slowly around the subject.

```bash
pi_login=pi@ucsdrobocar-148-05.local
take="map_$(date +%Y%m%d_%H%M%S)"
ssh "$pi_login" "
  cd ~/robocar-splats &&
  .venv/bin/python -u - --output sessions/$take --seconds 30 --fps 15 &&
  cd sessions/$take &&
  ffmpeg -nostdin -n -loglevel error -framerate 15 -i video.h264 -c:v copy video.partial.mp4 &&
  mv -n video.partial.mp4 video.mp4
" < capture/record_rgb.py
```

In a second Mac Terminal, run `python3 capture/pull_videos.py --watch` from `mapping/`. The standalone recorder saves to the Pi host. Its videos appear in `~/Documents/RoboCar/sessions/` on the Mac. Open the session’s `video.mp4` in QuickTime and continue with step 2.

**Older ROS bag (optional).** The separate recording `run_002/bag` contains `metadata.yaml` and `bag_0.mcap`. Keep the entire directory together. If it is still inside the car container, retrieve it from the Mac.

```bash
dest="$HOME/Documents/RoboCar/recordings"
mkdir -p "$dest" &&
ssh pi@ucsdrobocar-148-05.local 'mkdir -p ~/robocar-exports && docker cp robocar_team5:/home/projects/recordings/run_002 ~/robocar-exports/' &&
scp -r pi@ucsdrobocar-148-05.local:/home/pi/robocar-exports/run_002 "$dest/"
```

From the mapping directory, use Python 3.10 or newer to list the image topics. Select the color camera topic printed by the first command. The script copies existing JPEG data directly and converts common raw 8-bit color images or PNGs to JPEG.

```bash
python3 -m venv .venv-bag &&
.venv-bag/bin/python -m pip install -r rosbag/requirements-bag.txt
bag="$HOME/Documents/RoboCar/recordings/run_002/bag"
.venv-bag/bin/python rosbag/export_bag_images.py "$bag"
```

```bash
printf 'Paste the exact RGB topic name: '
read -r color_topic
.venv-bag/bin/python rosbag/export_bag_images.py "$bag" --topic "$color_topic" --output recordings/run_002_frames
```

The resulting `images/` folder goes into COLMAP. `frames.csv` records each image's source message index, bag time and camera-header time. To sample a long recording, add `--stride 4` to the extraction command to keep every fourth image from the chosen topic. Use a fresh output directory for each extraction.

### 2. Copy the software and input to UCSD

**On the Mac**, run this from the mapping directory of this repository. This is the course filesystem used for ECE 148 Fall 2026. For another course or quarter, get its path with `workspace --list` on the login server and update `course_project`.

```bash
printf 'UCSD username: '
read -r ucsd_user
cluster="$ucsd_user@dsmlp-login.ucsd.edu"
course_project="/dsmlp/workspaces-fs05/ECE148_FA26_001/home/$ucsd_user/robocar-splats"
ssh "$cluster" "mkdir -p '$course_project'" &&
scp -r reconstruction/splat_pipeline.sh examples "$cluster:$course_project/"
```

For an MP4, choose the clip in Finder. The example uses the original name on the cluster. For a different recording, use a new clip and dataset name throughout.

```bash
clip=$(osascript -e 'POSIX path of (choose file with prompt "Choose the RoboCar MP4")') &&
scp "$clip" "$cluster:$course_project/earlier_clip_01.mp4"
```

For the bag route, upload the extracted folder.

```bash
scp -r recordings/run_002_frames "$cluster:$course_project/"
```

### 3. Enter the GPU pod

**On the Mac**, run `ssh "$cluster"`. Once the prompt says `dsmlp-login`, run `kubectl get pods`. If `robocar-splats` is running, enter it with `kubesh robocar-splats`. If it is pending, give the scheduler time and check again. If the pod is absent, launch it from the login server.

```bash
REQUESTS_CA_BUNDLE=/etc/ssl/certs/ca-certificates.crt \
launch.sh -W ECE148_FA26_001 -N robocar-splats \
  -g 1 -c 4 -m 32 -l gpu-class=medium -v a5000 -s \
  -i ghcr.io/nerfstudio-project/nerfstudio:latest -- /bin/sleep infinity
```

The next commands run at the prompt ending in `@robocar-splats`. The recorded session used an NVIDIA RTX A5000 with PyTorch 2.1.2+cu118. The container tag above is the one used for this run and can change over time.

### 4. Recover poses and choose a COLMAP model

**In the GPU pod**, process the MP4 and inspect *every* model.

```bash
cd ~/robocar-splats
bash splat_pipeline.sh process earlier_clip_01.mp4 data/earlier_clip_01 &&
bash splat_pipeline.sh models data/earlier_clip_01
```

The video command targets about 100 frames. Nerfstudio extracted 112 in this run. If the dataset is already processed, run only the `models` command. For the bag route, substitute `bash splat_pipeline.sh process run_002_frames/images data/run_002`, then inspect `data/run_002`. Model numbers are assigned separately for each reconstruction.

### 5. Train and export

For the measured real clip, model 1 covered the scene. Run this from `~/robocar-splats` inside the GPU pod.

```bash
bash splat_pipeline.sh train data/earlier_clip_01 1 earlier_clip_01_model1
```

Training writes `config.yml` and checkpoints in a timestamped experiment directory. The shell helper takes an explicit model number so Splatfacto loads that model's poses and sparse points. After **Training Finished**, use the export and Mac download commands at the top of this page. To export a specific training run, pass its config path to the helper.

```bash
printf 'Paste the path ending in config.yml: '
read -r config
bash splat_pipeline.sh export "$config" exports/selected_run
```

### Optional practice run

The colored-block example uses 32 known camera poses. After uploading the example in step 2, run these commands in the GPU pod to recreate the original 32 images, camera metadata and 6,500 seed points and train the example. If you already generated the dataset, reuse it and run only the training command. After training, `ns-export` writes the Gaussian PLY that opens in SuperSplat.

```bash
cd ~/robocar-splats &&
mkdir -p data/practice &&
python3 examples/splat_test_scene/generate.py data/practice/colored_blocks.zip &&
python3 -m zipfile -e data/practice/colored_blocks.zip data/practice &&
ns-train splatfacto --data "$PWD/data/practice/splat_test_scene" --experiment-name splat_test_scene --max-num-iterations 1000 --vis tensorboard
```

## References

[Nerfstudio custom datasets](https://docs.nerf.studio/quickstart/custom_dataset.html) · [Splatfacto training and export](https://docs.nerf.studio/nerfology/methods/splat.html) · [COLMAP reconstruction](https://colmap.github.io/tutorial.html) · [OAK-D video encoding](https://docs.luxonis.com/software-v3/depthai/depthai-components/nodes/video_encoder/) · [ROS bag reader](https://ternaris.gitlab.io/rosbags/topics/highlevel.html) · [UCSD DSMLP command-line guide](https://support.ucsd.edu/its?id=kb_article_view&sysparm_article=KB0032269)
