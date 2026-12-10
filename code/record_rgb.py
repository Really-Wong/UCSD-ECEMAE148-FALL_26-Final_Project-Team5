#!/usr/bin/env python3
"""Record OAK-D RGB through DepthAI v3, with H.264 encoding on the camera.

This program does not send motor or steering commands. Each recording gets a
new directory containing video.h264, frames.csv, and summary.json.
Hardware validation on the team's Pi and OAK-D is still required.
"""

import argparse
import csv
import json
import shutil
import statistics
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path


def positive_number(value):
    result = float(value)
    if not 0 < result < float("inf"):
        raise argparse.ArgumentTypeError("Use a finite number greater than zero.")
    return result


def stream_statistics(device_times, sequences):
    deltas = [b - a for a, b in zip(device_times, device_times[1:])]
    ordered = bool(deltas) and all(delta > 0 for delta in deltas)
    skipped = sum(max(0, b - a - 1) for a, b in zip(sequences, sequences[1:]))
    return {
        "encoded_packets_saved": len(device_times),
        "device_timestamps_strictly_increasing": ordered if deltas else None,
        "observed_fps_from_device_timestamps": (
            (len(device_times) - 1) / (device_times[-1] - device_times[0])
            if ordered else None
        ),
        "median_device_gap_s": statistics.median(deltas) if ordered else None,
        "largest_device_gap_s": max(deltas) if ordered else None,
        "sequence_numbers_skipped": skipped,
    }


def save_mp4(directory, fps):
    output = directory / "video.mp4"
    temporary = directory / "video.partial.mp4"
    try:
        subprocess.run([
            "ffmpeg", "-nostdin", "-n", "-loglevel", "error", "-framerate", str(fps),
            "-i", str(directory / "video.h264"), "-c:v", "copy",
            "-movflags", "+faststart", str(temporary),
        ], check=True)
        temporary.replace(output)
    finally:
        temporary.unlink(missing_ok=True)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True,
                        help="A NEW session directory; existing paths are refused.")
    duration = parser.add_mutually_exclusive_group()
    duration.add_argument("--seconds", type=positive_number, default=30.0)
    duration.add_argument("--until-stopped", action="store_true",
                          help="Record until Ctrl+C or a SIGINT.")
    parser.add_argument("--mp4", action="store_true",
                        help="Wrap the encoded stream in MP4 after recording.")
    parser.add_argument("--fps", type=positive_number, default=15.0)
    parser.add_argument("--bitrate-kbps", type=int, default=8000)
    args = parser.parse_args()
    if args.bitrate_kbps < 1:
        parser.error("--bitrate-kbps must be positive")
    if args.mp4 and shutil.which("ffmpeg") is None:
        parser.error("--mp4 requires ffmpeg on PATH")
    if args.output.exists():
        parser.error("Output already exists. Choose a different session name.")

    # Delay importing the hardware SDK so --help works without a camera or SDK.
    try:
        import depthai as dai
    except ImportError:
        parser.exit(1, 'Activate the camera environment and install "depthai>=3,<4".\n')

    if not str(dai.__version__).startswith("3."):
        parser.exit(1, "This recorder requires DepthAI v3 in its own environment.\n")

    args.output.mkdir(parents=True, exist_ok=False)
    summary = {
        "started_utc": datetime.now(timezone.utc).isoformat(),
        "depthai_version": dai.__version__,
        "requested_seconds": None if args.until_stopped else args.seconds,
        "requested_fps": args.fps,
        "resolution": [1280, 720],
        "codec": "H264_MAIN",
        "bitrate_kbps": args.bitrate_kbps,
        "status": "starting",
        "interpretation": (
            "Counts refer to encoded packets. Verify decoded frame count with ffprobe. "
            "Use frames.csv device timestamps to assess gaps; remuxed MP4 timing "
            "may be synthesized from the requested FPS."
        ),
    }
    device_times, sequences = [], []
    failure = None
    try:
        with (args.output / "video.h264").open("xb") as video_file, \
                (args.output / "frames.csv").open("x", newline="") as csv_file:
            writer = csv.writer(csv_file)
            writer.writerow(["packet_index", "sequence_number", "device_timestamp_s",
                             "host_receive_monotonic_s", "encoded_bytes"])
            with dai.Pipeline() as pipeline:
                camera = pipeline.create(dai.node.Camera).build(dai.CameraBoardSocket.CAM_A)
                rgb = camera.requestOutput((1280, 720), type=dai.ImgFrame.Type.NV12,
                                           fps=args.fps)
                encoder = pipeline.create(dai.node.VideoEncoder)
                encoder.setDefaultProfilePreset(args.fps,
                                                dai.VideoEncoderProperties.Profile.H264_MAIN)
                encoder.setBitrateKbps(args.bitrate_kbps)
                encoder.setNumBFrames(0)
                encoder.setKeyframeFrequency(max(1, round(args.fps)))
                rgb.link(encoder.input)
                # bitstream carries ImgFrame metadata alongside the encoded bytes.
                queue = encoder.bitstream.createOutputQueue(maxSize=60, blocking=True)
                print("Starting camera. The recorder does not move the car.", flush=True)
                pipeline.start()
                deadline = None if args.until_stopped else time.monotonic() + args.seconds
                last_report = time.monotonic()
                print(f"Recording to {args.output}. Ctrl+C stops early.", flush=True)
                while pipeline.isRunning() and (deadline is None or time.monotonic() < deadline):
                    packet = queue.tryGet()
                    if packet is None:
                        time.sleep(0.005)
                        continue
                    received = time.monotonic()
                    payload = packet.getData()
                    timestamp = packet.getTimestampDevice().total_seconds()
                    sequence = int(packet.getSequenceNum())
                    video_file.write(payload.tobytes())
                    device_times.append(timestamp)
                    sequences.append(sequence)
                    writer.writerow([len(device_times) - 1, sequence,
                                     f"{timestamp:.9f}", f"{received:.9f}", len(payload)])
                    if received - last_report >= 2.0:
                        print(f"Saved {len(device_times)} encoded packets", flush=True)
                        video_file.flush()
                        csv_file.flush()
                        last_report = received
                stopped_unexpectedly = (
                    not pipeline.isRunning() and (deadline is None or time.monotonic() < deadline)
                )
                pipeline.stop()
                pipeline.wait()
                if stopped_unexpectedly:
                    raise RuntimeError("The camera pipeline stopped before the recording ended.")
        summary["status"] = "complete"
    except KeyboardInterrupt:
        summary["status"] = "stopped_by_user"
    except Exception as error:
        summary["status"] = "error"
        failure = str(error)
        summary["error"] = failure
    finally:
        summary.update(stream_statistics(device_times, sequences))
        if not device_times and failure is None:
            failure = "No encoded packets were received. Check camera access, power, and USB."
            summary["status"] = "error"
            summary["error"] = failure
        (args.output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")

    print(json.dumps(summary, indent=2))
    if failure:
        print(f"Recording failed: {failure}", file=sys.stderr)
        return 1
    print("Keep video.h264, frames.csv, and summary.json together.")
    if args.mp4:
        try:
            print(f"Saved MP4: {save_mp4(args.output, args.fps)}")
        except (OSError, subprocess.CalledProcessError) as error:
            print(f"MP4 export failed: {error}. The H.264 recording is still available.",
                  file=sys.stderr)
            return 1
    else:
        print("Next: remux video.h264 with FFmpeg, then verify the decoded frame count.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

