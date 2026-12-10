# Copy recordings to your Mac

Run the downloader in a Mac Terminal while the Mac and the car are on the same network. It needs Python 3.9 or newer and uses the same SSH login as your usual `scp` command. With password authentication, enter the Pi password at the SSH prompt.

## Start the downloader

1. From the repository's `mapping/` directory, check whether the recorder writes inside the team's Docker container or directly on the Pi. The team's earlier controller recordings were inside `robocar_team5` at `/home/projects/recordings`.
2. If your teammate keeps that location for MP4s, paste this into your Mac Terminal.

   ```bash
   python3 capture/pull_videos.py --container robocar_team5 --watch
   ```

3. Finish a recording on the car. Leave the Terminal open. It checks every 30 seconds. For example, a file saved as `run_003/video.mp4` will appear at `~/Documents/RoboCar/recordings/run_003/video.mp4`. To see the downloaded runs in Finder, open a second Terminal and run:

   ```bash
   open ~/Documents/RoboCar/recordings
   ```

Press **Control-C** in the first Terminal when you're done. Omit `--watch` to copy the currently available recordings once. The Pi keeps its recordings and repeat scans skip files already copied.

## When the recordings folder changes

Add `--source` followed by the absolute folder path your teammate gives you. Keep `--container robocar_team5` for a path inside that container. Omit `--container` for a folder on the Pi host. For example, the standalone OAK-D recorder uses the following command with its default host folder of `/home/pi/robocar-splats/sessions`.

```bash
python3 capture/pull_videos.py --watch
```

Host recordings go to `~/Documents/RoboCar/sessions/`. Use `--dest` to select a different folder on the Mac. Run `python3 capture/pull_videos.py --help` for all options.

## When a file is ready

The recorder can write `video.partial.mp4`, close the file and rename it to `video.mp4` when finished. The downloader skips partial names and files modified in the last ten seconds. If FFprobe is installed on the recording system, the downloader also checks for a readable video stream. Interrupted copies can be retried on the next scan.

Once the MP4 is on the Mac, continue with **Copy the software and input to UCSD** in the [mapping guide](../README.md).
