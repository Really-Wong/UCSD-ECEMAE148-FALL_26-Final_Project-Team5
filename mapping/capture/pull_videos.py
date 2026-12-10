#!/usr/bin/env python3
"""Pull completed RoboCar MP4s to a Mac once, or keep watching the Pi over SSH."""

import argparse
import filecmp
import json
import os
from pathlib import Path, PurePosixPath
import shlex
import subprocess
import sys
import tempfile
import time


# These two snippets run with the Pi's Python. Only the requested recordings
# directory and, optionally, the specified Docker container are read.
LIST_VIDEOS = """
import json, os, sys, time
from pathlib import Path
root = Path(sys.argv[1])
if not root.is_dir():
    sys.exit(f"Missing recordings directory: {root}")
cutoff = time.time() - 10
files = []
for folder, _, names in os.walk(root):
    for name in sorted(names):
        lower = name.lower()
        if not lower.endswith('.mp4') or lower.endswith(('.partial.mp4', '.part.mp4', '.tmp.mp4')):
            continue
        path = Path(folder, name)
        try:
            if path.is_symlink() or not path.is_file():
                continue
            stat = path.stat()
        except FileNotFoundError:
            continue
        if stat.st_size and stat.st_mtime <= cutoff:
            files.append((str(path.relative_to(root)), stat.st_size, stat.st_mtime_ns))
print(json.dumps(files))
"""

COPY_VIDEO = """
import os, shutil, subprocess, sys
name, size, mtime = sys.argv[1:]
expected = int(size), int(mtime)
def identity(stat):
    return stat.st_size, stat.st_mtime_ns
with open(name, 'rb') as stream:
    if identity(os.fstat(stream.fileno())) != expected:
        sys.exit('Recording changed before transfer.')
    if shutil.which('ffprobe'):
        result = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0',
            '-show_entries', 'stream=codec_type', '-of', 'csv=p=0', name],
            capture_output=True, text=True)
        if result.returncode or result.stdout.strip() != 'video':
            sys.exit('MP4 is not readable as a finished video yet.')
    shutil.copyfileobj(stream, sys.stdout.buffer, 1024 * 1024)
    sys.stdout.buffer.flush()
    if identity(os.fstat(stream.fileno())) != expected or identity(os.stat(name)) != expected:
        sys.exit('Recording changed during transfer.')
"""


def matching_stat(path, size, mtime):
    if not path.is_symlink() and path.is_file():
        stat = path.stat()
        return (stat.st_size, stat.st_mtime_ns) == (size, mtime)
    return False


def pull_once(ssh, remote, source, dest):
    def command(script, *arguments):
        return ssh + [shlex.join(remote + ["python3", "-c", script, *map(str, arguments)])]

    listing = subprocess.check_output(command(LIST_VIDEOS, source), text=True)
    copied = 0
    deferred = 0
    for relname, size, mtime in json.loads(listing):
        rel = PurePosixPath(relname)
        if rel.is_absolute() or ".." in rel.parts or rel.suffix.lower() != ".mp4":
            raise ValueError(f"Unexpected recording path: {relname}")
        target = dest / relname
        if not target.resolve().is_relative_to(dest):
            raise ValueError(f"Recording path leaves the destination: {target}")
        target.parent.mkdir(parents=True, exist_ok=True)
        conflict = target.with_name(f"{target.stem}.pi-{mtime}-{size}{target.suffix}")
        if matching_stat(target, size, mtime) or matching_stat(conflict, size, mtime):
            continue

        with tempfile.NamedTemporaryFile(dir=target.parent, prefix=".robocar-transfer-") as temp:
            transfer = subprocess.run(command(COPY_VIDEO, PurePosixPath(source) / rel, size, mtime), stdout=temp)
            temp.flush()
            if transfer.returncode or os.fstat(temp.fileno()).st_size != size:
                print(f"Deferred {rel}. A later scan can retry it.", file=sys.stderr)
                deferred += 1
                continue
            os.utime(temp.name, ns=(mtime, mtime))
            for output in (target, conflict):
                try:
                    # Publish only complete files. A simultaneous transfer cannot overwrite them.
                    os.link(temp.name, output)
                except FileExistsError:
                    if output.is_file() and not output.is_symlink() and filecmp.cmp(temp.name, output, shallow=False):
                        os.utime(output, ns=(mtime, mtime))
                        break
                    continue
                print(f"Saved {output}", flush=True)
                copied += 1
                break
            else:
                raise FileExistsError(f"Both destination names already hold different files for {rel}.")
    return copied, deferred


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="pi@ucsdrobocar-148-05.local")
    parser.add_argument("--container", help="Read MP4s from a running Docker container on the Pi")
    parser.add_argument("--source", help="Absolute recordings directory on the Pi or inside the container")
    parser.add_argument("--dest", type=Path, help="Local Mac destination")
    parser.add_argument("--watch", action="store_true", help="Check again every 30 seconds until Ctrl+C")
    args = parser.parse_args()
    if args.host.startswith("-") or (args.container and args.container.startswith("-")):
        parser.error("Invalid host or container name.")
    source = args.source or ("/home/projects/recordings" if args.container else "/home/pi/robocar-splats/sessions")
    if not PurePosixPath(source).is_absolute():
        parser.error("Use an absolute path for --source.")
    default = Path.home() / "Documents/RoboCar" / ("recordings" if args.container else "sessions")
    dest = (args.dest or default).expanduser().resolve()
    dest.mkdir(parents=True, exist_ok=True)
    remote = ["docker", "exec", args.container] if args.container else []
    print(f"Looking for MP4s in {source}. Saving to {dest}.", flush=True)
    if args.watch:
        print("Watching every 30 seconds. Press Ctrl+C to stop.", flush=True)
    # A short socket path also works on macOS. Reuse one login for the scan and copies.
    with tempfile.TemporaryDirectory(prefix="robocar-ssh-", dir="/tmp") as tmp:
        socket = str(Path(tmp) / "s")
        ssh = ["ssh", "-T", "-o", "ConnectTimeout=8", "-o", "ControlMaster=auto",
               "-o", "ControlPersist=90", "-S", socket, args.host]
        try:
            while True:
                try:
                    copied, deferred = pull_once(ssh, remote, source, dest)
                    if not args.watch:
                        print(f"Copied {copied} new video(s), deferred {deferred}.")
                        return 1 if deferred else 0
                except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
                    print(exc, file=sys.stderr)
                    if not args.watch:
                        return 1
                time.sleep(30)
        except KeyboardInterrupt:
            return 0
        finally:
            if os.path.exists(socket):
                subprocess.run(["ssh", "-S", socket, "-O", "exit", args.host],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


if __name__ == "__main__":
    sys.exit(main())
