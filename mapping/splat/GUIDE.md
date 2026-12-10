# RoboCar mapping command guide

Copy this entire folder for the GPU helper, practice data generator, and optional ROS bag image extractor. In a Nerfstudio GPU environment, run `bash splat_pipeline.sh --help` to see the commands.

Use this guide to take an OAK-D recording from Team 5’s car to a Gaussian splat you can open on a Mac. Copy one code block at a time. Each block names the machine where it runs. Enter just the commands inside the box. A line ending in `\` continues on the next line. A line ending in `&&` runs the next command only after the previous one succeeds.

| What you have now | Where to start |
| --- | --- |
| An MP4 in `~/Documents/RoboCar/recordings/` | [Set the Mac paths](#set-the-mac-paths), then [upload one MP4](#upload-one-mp4) |
| A terminal that says **Training Finished** | [Export the trained scene](#export-the-trained-scene), then [download it to the Mac](#download-and-open-the-splat) |
| An older MCAP bag or the colored-block example | [Extract images from a ROS bag](#extract-images-from-a-ros-bag) or [train the practice scene](#train-the-practice-scene) |

| Terminal | How to recognize it | What runs there |
| --- | --- | --- |
| Mac | An ordinary Terminal tab. `uname -s` prints `Darwin`. | `scp`, QuickTime, Finder and the MP4 downloader |
| Pi host | `pi@ucsdrobocar-148-05` | USB checks, the standalone camera environment and `docker` |
| Car container | `Docker_Container@…:/home/projects` | The F710 controller, ROS 2 and the team recorder |
| DSMLP login | Your UCSD username followed by `@dsmlp-login` | Course storage, GPU requests and pod status |
| GPU pod | A user or numeric ID followed by `@robocar-splats` | COLMAP, Splatfacto and PLY export |

**⌘T** opens another Mac Terminal tab with the usual Terminal settings. Check its prompt. `exit` leaves one remote shell. **Control-C** cancels the command currently in the foreground. Variables such as `run` live in the tab where you set them. The Mac and GPU steps below set their own paths.

## Set the Mac paths

**Mac.** Run the following line by itself. Type your own UCSD login name and press Return when asked.

```sh
printf 'UCSD username: ' && read -r ucsd_user
```

**Mac.** These assignments name the login server, your Fall 2026 course workspace and your local RoboCar folder. `mkdir -p` creates the local folders and also works if they already exist. Keep this tab open for transfers. In a fresh tab, repeat these two blocks.

```sh
cluster="${ucsd_user}@dsmlp-login.ucsd.edu"
project="/dsmlp/workspaces-fs05/ECE148_FA26_001/home/${ucsd_user}/robocar-splats"
local_car="$HOME/Documents/RoboCar"
mkdir -p "$local_car/recordings" "$local_car/sessions" "$local_car/exports"
```

**Mac, once for the team scripts.** This downloads the repository into its own folder alongside your recordings. If you already cloned it here, use `git -C "$local_car/Robocar2026FallTeam5" pull --ff-only` to bring in updates. If you copied just the splat folder, set the mapping variable later in this guide to that local folder. The MP4-to-splat commands below can run directly with the tools in the GPU image.

```sh
git clone https://github.com/Really-Wong/Robocar2026FallTeam5.git "$local_car/Robocar2026FallTeam5"
```

## Upload one MP4

**Mac.** Set a unique name for this recording and select its local file. For `run_006`, change only `run=run_007` to `run=run_006`. The folder name distinguishes clips that are all called `video.mp4`.

```sh
run=run_007
clip="$local_car/recordings/$run/rgb/video.mp4"
```

**Mac, for a timestamped MP4 instead.** Use these two assignments in place of the preceding pair when the file is directly under `recordings/`.

```sh
run=20261129_211458
clip="$local_car/recordings/$run.mp4"
```

**Mac.** `ls -lh` confirms the input exists and shows its size. `ssh` creates your project folder on DSMLP. `scp` copies the file to that folder as, for example, `run_007.mp4`. If you already uploaded this clip, go straight to the GPU. Choose a new run name for different footage.

```sh
ls -lh "$clip" &&
ssh "$cluster" "mkdir -p '$project'" &&
scp "$clip" "${cluster}:${project}/${run}.mp4"
```

When `scp` reaches **100%**, the upload is complete. To view the original at any time, `open -a "QuickTime Player" "$clip"` opens the selected MP4 on the Mac.

## Enter the GPU pod

**Mac.** Open a second local tab and log in to DSMLP. This line asks for your username in that tab, then connects. Complete the usual UCSD password and Duo prompts.

```sh
printf 'UCSD username: ' && read -r ucsd_user && ssh "${ucsd_user}@dsmlp-login.ucsd.edu"
```

**DSMLP login.** The first command lists your courses and storage paths. The certificate setting tells the course utility to use the system’s trusted certificates. The second command lists your pods and their status.

```bash
REQUESTS_CA_BUNDLE=/etc/ssl/certs/ca-certificates.crt workspace --list
kubectl get pods --show-labels
```

If `robocar-splats` is **Running** and ready, this opens a shell inside it. If your current prompt already ends in `@robocar-splats`, continue to the GPU checks.

```bash
kubesh robocar-splats
```

**DSMLP login, only if the pod is absent.** This is the launch request used for the team’s GPU runs. It requests one A5000, four CPU cores and 32 GB of RAM in the ECE 148 workspace. `-s` requests a command-line session. `/bin/sleep infinity` keeps the Nerfstudio container running so a shell can attach to it.

```bash
REQUESTS_CA_BUNDLE=/etc/ssl/certs/ca-certificates.crt \
launch.sh -W ECE148_FA26_001 -N robocar-splats \
  -g 1 -c 4 -m 32 -l gpu-class=medium -v a5000 -s \
  -i ghcr.io/nerfstudio-project/nerfstudio:latest -- /bin/sleep infinity
```

**DSMLP login, if it is Pending.** In another login shell, `kubectl get events` shows recent scheduler and image-pull messages. `launch.sh -h` lists the options installed on this cluster. A scheduling warning reports why the pod cannot start yet. Repeated `Pulling image` lines can be normal during download. Neither gives an ETA. If the launcher says the pod immediately succeeded and was deleted, use the launch command above with the keep-alive argument. A `launch.sh: command not found` at the GPU prompt means you are already in the pod.

```bash
kubectl get events --sort-by=.lastTimestamp | tail -n 20
launch.sh -h
```

**GPU pod.** `pwd` shows your current directory, `nvidia-smi` identifies the allocated GPU, Python checks that PyTorch can use CUDA, and `command -v` locates the programs in the image. The team’s working session reported an RTX A5000 and `CUDA available: True`.

```bash
pwd
nvidia-smi
python -c 'import torch; print("PyTorch:", torch.__version__); print("CUDA available:", torch.cuda.is_available())'
command -v ns-process-data ns-train ns-export colmap ffmpeg
```

If a command mentions a refused connection to `localhost:8080`, reconnect to the DSMLP login host in an interactive SSH session and run `kubectl get pods` there.

## Process video and estimate camera poses

**GPU pod.** `cd` enters the course project. Set `run` to the same name used for the upload. This example selects `run_007.mp4` and names its first dataset. `ls` verifies the clip is visible in the pod.

```bash
cd ~/robocar-splats
run=run_007
dataset="$PWD/data/$run"
ls -lh "$run.mp4"
```

**GPU pod, first pass.** Nerfstudio samples video frames into `images/`. COLMAP matches visual features and estimates camera poses and sparse 3D points. `--num-frames-target` is approximate. `exhaustive` compares all pairs of sampled images. Use a fresh output folder for each pass. If the folder already exists from a completed run, go straight to inspecting the models.

```bash
if [ -e "$dataset" ]; then
  printf 'Already exists. Inspect the models in %s or choose a fresh output folder.\n' "$dataset"
else
  ns-process-data video --data "$run.mp4" --output-dir "$dataset" \
    --num-frames-target 100 --sfm-tool colmap --matching-method exhaustive
fi
```

### Inspect every COLMAP model

**GPU pod.** This loop prints the folder number, registered image count, point count and mean reprojection error for each reconstruction. A **registered image** is a frame for which COLMAP estimated a camera pose. The number in `Model 0` or `Model 1` names a folder under `colmap/sparse/`. The model number applies only to this dataset.

```bash
for dir in "$dataset"/colmap/sparse/*; do
  [ -d "$dir" ] || continue
  echo "Model ${dir##*/}"
  colmap model_analyzer --path "$dir" 2>&1 |
    grep -E 'Registered images:|Points:|Mean reprojection error:'
done
```

Start with the model that registers the most sampled views and check that those views cover the route you want. If nothing prints, check the processing output for errors. If only a few views registered, try the denser pass below or inspect the original video for blur, repeated frames, or a long stationary stretch.

| Team run | Frames in MP4 | Sampled images | Model | Registered images | Sparse points |
| --- | ---: | ---: | ---: | ---: | ---: |
| earlier_clip_01, exhaustive | 448 | 112 | 0 | 5 | 144 |
| earlier_clip_01, exhaustive | 448 | 112 | **1** | **110** | **8,013** |
| run_007, exhaustive, target 100 | 1,177 | 107 | 0 | 2 | 104 |
| run_007, sequential, target 300 | 1,177 | 393 | 0 | 4 | 914 |

On the earlier clip the initial summary showed five registered images. Inspecting all models revealed the 110-view reconstruction. On `run_007`, the four-view model was used for an exploratory training run. Its coverage is too limited to assess a map of the full drive. [Measurements for the earlier clip](results/colmap_models.csv)

### Retry with closer video frames

**GPU pod, optional.** Change the dataset path before processing so both reconstructions stay available. This pass samples more frames and uses sequential matching to compare nearby views. Run the model-inspection loop above again with this new value of `dataset`.

```bash
dataset="$PWD/data/${run}_seq300"
if [ -e "$dataset" ]; then
  printf 'The retry folder already exists. Inspect %s before starting another pass.\n' "$dataset"
else
  ns-process-data video --data "$run.mp4" --output-dir "$dataset" \
    --num-frames-target 300 --sfm-tool colmap --matching-method sequential
fi
```

## Train the selected model

**GPU pod.** Set the dataset and model number explicitly. These lines reproduce the `run_007` exploratory choice. For the earlier successful run, set `dataset="$PWD/data/earlier_clip_01"` and `model=1`. For another recording use the directory and model you just inspected.

```bash
cd ~/robocar-splats
dataset="$PWD/data/run_007_seq300"
model=0
```

**GPU pod.** `experiment` gives the output a recognizable name. `ns-train splatfacto` starts Gaussian splat training. The trailing `colmap` arguments load poses and sparse points from the selected numbered folder. `--vis tensorboard` selects the training logger. Keep the session open while the iteration count increases.

```bash
experiment="${dataset##*/}_model${model}"
ns-train splatfacto --data "$dataset" \
  --experiment-name "$experiment" --vis tensorboard \
  colmap --colmap-path "colmap/sparse/$model"
```

If you used the earlier interactive command and see `Model number to train:`, enter just the number from the model-inspection step and press Return. Control-C at that question returns to the shell before training begins. When **Training Finished** appears, copy the entire **Config File** path ending in `config.yml`.

## Export the trained scene

**GPU pod, after Training Finished.** From the project directory, paste this block and then enter the exact config path when prompted. The config determines which saved run gets exported. For example, a path containing `outputs/run_007_seq300_model0/splatfacto/` belongs to the denser model-0 experiment. If you lost the printed path, `find outputs -type f -name config.yml | sort` lists saved configurations so you can match the experiment and timestamp.

```bash
cd ~/robocar-splats && read -rp "Paste the Config File path: " config
```

**GPU pod.** The first two lines extract the experiment name from the usual `outputs/EXPERIMENT/splatfacto/TIMESTAMP/config.yml` layout. `ns-export gaussian-splat` reads the checkpoint named by that config and writes `splat.ply`. The checks catch a mistyped config and flag an existing export. For a fresh export of a different training timestamp under the same experiment, add a suffix to `out` before running the conditional.

```bash
experiment_dir=${config%/splatfacto/*}
experiment=${experiment_dir##*/}
out="exports/$experiment"
if [ ! -s "$config" ]; then
  printf 'Config file not found at %s\n' "$config"
elif [ -e "$out/splat.ply" ]; then
  ls -lh "$out/splat.ply"
else
  ns-export gaussian-splat --load-config "$config" --output-dir "$out" &&
  ls -lh "$out/splat.ply"
fi
```

## Download and open the splat

**Mac.** Return to the local transfer tab from [Set the Mac paths](#set-the-mac-paths). Set `export_name` to the folder shown by the GPU export. The command copies just the trained PLY from course storage and gives it a recognizable local filename. `open -R` highlights the downloaded file in Finder.

```sh
export_name=run_007_seq300_model0
dest="$local_car/exports/$export_name.ply"
scp "${cluster}:${project}/exports/${export_name}/splat.ply" "$dest" &&
open -R "$dest"
```

Open the editor on the Mac with the command below. Drag the highlighted PLY into the editor or choose **File → Import**. Orbit the scene to see where the reconstructed coverage ends. The practice dataset’s `points.ply` contains its starting point cloud. The trained splat comes from the export in this step. [SuperSplat import instructions](https://developer.playcanvas.com/user-manual/supersplat/editor/import-export/)

```sh
open "https://superspl.at/editor"
```

**Mac, optional backup.** This saves the original MP4, the processed dataset with poses and the experiment’s configs and checkpoints. Set the three names for the same run. Large dataset and checkpoint transfers can take longer than copying the PLY alone.

```sh
run=run_007
dataset_name=run_007_seq300
export_name=run_007_seq300_model0
backup="$local_car/cluster-backup"
mkdir -p "$backup/data" "$backup/outputs" &&
scp "${cluster}:${project}/${run}.mp4" "$backup/" &&
scp -r "${cluster}:${project}/data/${dataset_name}" "$backup/data/" &&
scp -r "${cluster}:${project}/outputs/${export_name}" "$backup/outputs/"
```

When the files you need are on course storage and the run has finished, `exit` leaves the pod shell. On the **DSMLP login host**, run `kubectl get pods` to check whether the allocation is still running. If you are finished with your own `robocar-splats` pod, `kubectl delete pod robocar-splats` releases its GPU and ends processes in that pod. [UCSD course cluster instructions](https://ucsd-silberman-classes-and-projects.github.io/Markdown-Instructions/donkeysim.html#s8)

## Extract images from a ROS bag

**Mac, older runs such as run_002.** First copy your complete run to the laptop. Keep `metadata.yaml` and all MCAP segments together. The extractor requires Python 3.10 or newer. Check with `python3 --version`. `cd` selects the mapping tools, `venv` creates a separate Python environment, and `pip` installs the ROS bag reader and Pillow. Calling the extractor with only the bag path lists image topics and message counts.

```sh
cd "$local_car/Robocar2026FallTeam5/mapping/splat" &&
python3 -m venv .venv-bag &&
.venv-bag/bin/python -m pip install -r rosbag/requirements-bag.txt &&
bag="$local_car/recordings/run_002/bag" &&
.venv-bag/bin/python rosbag/export_bag_images.py "$bag"
```

**Mac.** Run this line by itself and enter the exact RGB topic name printed above.

```sh
printf 'RGB topic: ' && read -r topic
```

**Mac.** The extractor writes numbered JPEGs and `frames.csv` to a new directory. Add `--stride 4` if you want every fourth image message. `scp -r` uploads the extracted folder to the course project. Set the Mac path variables first if you opened another tab.

```sh
frames="$local_car/recordings/run_002_frames"
.venv-bag/bin/python rosbag/export_bag_images.py "$bag" --topic "$topic" --output "$frames" &&
ssh "$cluster" "mkdir -p '$project'" &&
scp -r "$frames" "${cluster}:${project}/"
```

**GPU pod.** With a fresh `data/run_002` output directory, this reconstructs poses from the JPEGs. Continue at [Inspect every COLMAP model](#inspect-every-colmap-model), using this dataset. Direct MP4 recordings go through `ns-process-data video` instead.

```bash
cd ~/robocar-splats
dataset="$PWD/data/run_002"
if [ -e "$dataset" ]; then
  printf 'Dataset already exists. Inspect %s or select a new output directory.\n' "$dataset"
else
  ns-process-data images --data run_002_frames/images --output-dir "$dataset" \
    --sfm-tool colmap --matching-method exhaustive
fi
```

## Train the practice scene

**Mac.** `ssh` makes the project folder. `scp` copies the repository’s helper script and example generator to your course storage. You can also run this block to install just the mapping tools for an existing project.

```sh
mapping="$local_car/Robocar2026FallTeam5/mapping/splat"
ssh "$cluster" "mkdir -p '$project'" &&
scp -r "$mapping/splat_pipeline.sh" "$mapping/examples" "${cluster}:${project}/"
```

**GPU pod.** `mkdir` creates a practice directory. The generator creates a ZIP with the original 32 colored-block images, their known camera poses, and 6,500 colored seed points. Python’s `zipfile` extracts it. If already generated and extracted, continue with the training command alone. These known poses let the practice scene go straight to training.

```bash
cd ~/robocar-splats &&
mkdir -p data/practice &&
python3 examples/splat_test_scene/generate.py data/practice/colored_blocks.zip &&
python3 -m zipfile -e data/practice/colored_blocks.zip data/practice
```

**GPU pod.** This trains for 1,000 iterations, a short test of the GPU and export pipeline. To see the result, use [Export the trained scene](#export-the-trained-scene) with the config it prints, then set `export_name=splat_test_scene` in the Mac download command.

```bash
ns-train splatfacto --data "$PWD/data/practice/splat_test_scene" \
  --experiment-name splat_test_scene --max-num-iterations 1000 --vis tensorboard
```

## Shortcuts for the same commands

**GPU pod, in `~/robocar-splats` after copying the helper above.** Use these in place of the corresponding longer commands. The example shows the earlier clip and its measured model number. Run each command when its input is ready.

| Command | What it does |
| --- | --- |
| `bash splat_pipeline.sh --help` | Prints the supported commands and argument order. |
| `bash splat_pipeline.sh process earlier_clip_01.mp4 data/earlier_clip_01` | Extracts frames from a video and runs exhaustive matching in a fresh directory. It also accepts a folder of images. |
| `bash splat_pipeline.sh models data/earlier_clip_01` | Lists the statistics from every COLMAP model in this dataset. |
| `bash splat_pipeline.sh train data/earlier_clip_01 1 earlier_clip_01_model1` | Trains using model 1 from the earlier clip and names the experiment. |
| `bash splat_pipeline.sh export "$config" exports/earlier_clip_01_model1` | Exports the run identified by the config path you supplied. An existing `splat.ply` prompts you to choose another export directory. |


## Practice dataset details


Use this 32-view synthetic scene to test Splatfacto training. Each RGB image is 320 × 240. The tracked `transforms.json` contains the camera intrinsics and a camera-to-world transform for each numbered view. The generated `points.ply` contains the 6,500 colored points used to initialize training.

## Recreate the dataset

Run the following from `examples/splat_test_scene/` with Python, NumPy and Pillow installed. These packages are included in the Nerfstudio GPU environment used by the team.

```bash
python3 generate.py colored_blocks.zip &&
python3 -m zipfile -e colored_blocks.zip .
```

The archive contains `splat_test_scene/images/view_000.png` through `view_031.png`, `splat_test_scene/transforms.json` and `splat_test_scene/points.ply`. The original test used this generator with seed 148. Regeneration was checked against the original practice bundle for all 32 images, the camera metadata and the seed cloud.
