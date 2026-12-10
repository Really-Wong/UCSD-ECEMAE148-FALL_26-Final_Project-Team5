#!/usr/bin/env python3
"""List image topics in a ROS 2 bag or extract one camera topic into numbered JPEGs."""

import argparse
import csv
import io
import tempfile
from pathlib import Path

from PIL import Image


RAW = "sensor_msgs/msg/Image"
COMPRESSED = "sensor_msgs/msg/CompressedImage"


def write_jpeg(message, message_type, destination):
    data = bytes(message.data)
    if message_type == COMPRESSED:
        if "compresseddepth" in message.format.lower():
            raise ValueError("This is a depth stream. Choose the color camera topic.")
        if data.startswith(b"\xff\xd8\xff"):
            destination.write_bytes(data)
            return
        with Image.open(io.BytesIO(data)) as image:
            image.convert("RGB").save(destination, quality=95)
        return

    # ROS step is the byte length of one row and can include end padding.
    modes = {
        "rgb8": ("RGB", "RGB"),
        "bgr8": ("RGB", "BGR"),
        "rgba8": ("RGBA", "RGBA"),
        "bgra8": ("RGBA", "BGRA"),
        "mono8": ("L", "L"),
    }
    encoding = message.encoding.lower()
    if encoding not in modes:
        raise ValueError(f"Unsupported raw encoding {message.encoding!r}. Choose an RGB camera stream.")
    mode, layout = modes[encoding]
    image = Image.frombytes(mode, (message.width, message.height), data, "raw", layout, message.step, 1)
    image.convert("RGB").save(destination, quality=95)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bag", type=Path, help="ROS 2 bag directory containing metadata.yaml and its MCAP segments")
    parser.add_argument("--topic", help="Exact image topic name from the list")
    parser.add_argument("--output", type=Path, help="New directory to receive images/ and frames.csv")
    parser.add_argument("--stride", type=int, default=1, help="Keep every Nth message from this camera (default 1)")
    args = parser.parse_args()
    if args.stride < 1 or bool(args.topic) != bool(args.output):
        parser.error("Use a positive stride and supply --topic and --output together.")
    if not (args.bag / "metadata.yaml").is_file():
        parser.error("Choose the bag directory containing metadata.yaml and the MCAP file(s).")
    if args.output and args.output.exists():
        parser.error(f"Choose a new output directory. {args.output} already exists.")

    from rosbags.highlevel import AnyReader
    from rosbags.typesys import Stores, get_typestore

    with AnyReader([args.bag], default_typestore=get_typestore(Stores.ROS2_JAZZY)) as reader:
        cameras = [c for c in reader.connections if c.msgtype in (RAW, COMPRESSED)]
        if not cameras:
            available = ", ".join(f"{c.topic} ({c.msgtype})" for c in reader.connections)
            parser.error(f"No standard ROS Image or CompressedImage topics. Bag contains: {available}")
        if args.topic is None:
            for c in cameras:
                print(f"{c.topic}  {c.msgtype}  {c.msgcount} messages")
            return
        sources = [c for c in cameras if c.topic == args.topic]
        if not sources:
            parser.error("Unknown image topic. Run the command with only the bag directory to list topics.")

        args.output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=args.output.parent) as staging:
            root = Path(staging) / "result"
            images = root / "images"
            images.mkdir(parents=True)
            count = 0
            with (root / "frames.csv").open("w", newline="") as manifest:
                rows = csv.writer(manifest)
                rows.writerow(["file_name", "source_message_index", "bag_time_ns", "header_time_ns"])
                for index, (conn, bag_time, raw) in enumerate(reader.messages(connections=sources)):
                    if index % args.stride:
                        continue
                    msg = reader.deserialize(raw, conn.msgtype)
                    name = f"frame_{count + 1:06d}.jpg"
                    write_jpeg(msg, conn.msgtype, images / name)
                    stamp = msg.header.stamp
                    rows.writerow([name, index, bag_time, stamp.sec * 1_000_000_000 + stamp.nanosec])
                    count += 1
            if not count:
                parser.error(f"No images on {args.topic}.")
            if args.output.exists():
                parser.error(f"Output appeared during extraction: {args.output}")
            root.rename(args.output)
            print(f"Saved {count} JPEGs to {args.output / 'images'}")


if __name__ == "__main__":
    main()
