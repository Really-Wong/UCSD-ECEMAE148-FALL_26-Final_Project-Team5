"""Process a ROS 2 LaserScan bag from one upright, level 2D lidar."""
import argparse
import math
import shutil
import subprocess
import tempfile
from pathlib import Path

import rosbag2_py as bag
from ament_index_python.packages import get_package_prefix, get_package_share_directory
from PIL import Image
from rclpy.serialization import deserialize_message, serialize_message
from sensor_msgs.msg import LaserScan

TYPE = "sensor_msgs/msg/LaserScan"
ROOT = Path("/work")

def writer(path, storage, topic):
    w = bag.SequentialWriter()
    w.open(bag.StorageOptions(uri=str(path), storage_id=storage), bag.ConverterOptions("", ""))
    w.create_topic(bag.TopicMetadata(id=0, name=topic, type=TYPE, serialization_format="cdr"))
    return w

def make_demo(path):
    # A 7 x 5 m rectangular room and one 1 x 1 m square pillar.
    def rectangle(x0, y0, x1, y1):
        return [(x0,y0,x0,y1), (x1,y0,x1,y1), (x0,y0,x1,y0), (x0,y1,x1,y1)]
    walls = rectangle(0, 0, 7, 5) + rectangle(4, 2.5, 5, 3.5)
    def distance(x, y, a):
        dx, dy = math.cos(a), math.sin(a)
        hits = []
        for x0, y0, x1, y1 in walls:
            if x0 == x1 and abs(dx) > 1e-9:
                t = (x0 - x) / dx
                if t > 0 and y0 <= y + t*dy <= y1:
                    hits.append(t)
            if y0 == y1 and abs(dy) > 1e-9:
                t = (y0 - y) / dy
                if t > 0 and x0 <= x + t*dx <= x1:
                    hits.append(t)
        return min(hits, default=math.inf)
    path.parent.mkdir(exist_ok=True, parents=True)
    w = writer(path, "mcap", "/scan")
    for i in range(301):
        a = math.tau*i/300
        x, y = 2.5 + 1.25*math.cos(a), 2.3 + 0.85*math.sin(a)
        yaw = math.atan2(0.85*math.cos(a), -1.25*math.sin(a))
        stamp = 1_700_000_000_000_000_000 + i*100_000_000
        m = LaserScan()
        m.header.frame_id = "base_laser"
        m.header.stamp.sec, m.header.stamp.nanosec = divmod(stamp, 10**9)
        m.angle_min, m.angle_increment = -math.pi, math.tau/360
        m.angle_max = m.angle_min + 359*m.angle_increment
        m.scan_time, m.range_min, m.range_max = 0.1, 0.03, 12.0
        m.ranges = [distance(x, y, yaw + m.angle_min + j*m.angle_increment) for j in range(360)]
        w.write("/scan", serialize_message(m), stamp)
    del w

def scan_data(path, requested, copy_to=None):
    if not path.exists():
        raise SystemExit(f"Cannot find {path}. Put the recording under bags/ first.")
    reader = bag.SequentialReader()
    fmt = "mcap" if path.suffix.lower() == ".mcap" and path.is_file() else ""
    reader.open(bag.StorageOptions(uri=str(path), storage_id=fmt), bag.ConverterOptions("", ""))
    topics = reader.get_all_topics_and_types()
    choices = [t.name for t in topics if t.type == TYPE]
    if requested is None and len(choices) == 1:
        requested = choices[0]
    if requested not in choices:
        for t in topics:
            print(f"  {t.name}  {t.type}")
        raise SystemExit("Select one LaserScan topic with --topic /name." if choices else
                         "No ROS 2 LaserScan messages listed. Keep the file and identify its recorded schema.")
    reader.set_filter(bag.StorageFilter(topics=[requested]))
    out = writer(copy_to, "sqlite3", "/scan") if copy_to else None
    count = good = total = duplicates = 0
    first = last = frame = None
    while reader.has_next():
        _, raw, _ = reader.read_next()
        m = deserialize_message(raw, LaserScan)
        stamp = m.header.stamp.sec*10**9 + m.header.stamp.nanosec
        if last is not None and stamp < last:
            raise SystemExit("Scan timestamps went backwards. Check the bag clock or split the run.")
        if last == stamp:
            duplicates += 1
            continue
        if frame is None:
            frame, first = m.header.frame_id, stamp
        if frame != m.header.frame_id or not frame:
            raise SystemExit("Selected scan stream needs one consistent, nonempty sensor frame.")
        if len(m.ranges) < 2 or not math.isfinite(m.angle_increment) or m.angle_increment == 0:
            raise SystemExit("Invalid LaserScan angle increment or too few beams.")
        if len(m.intensities) not in (0, len(m.ranges)) or not (0 <= m.range_min < m.range_max):
            raise SystemExit("Inconsistent LaserScan range limits or intensity length.")
        count += 1
        total += len(m.ranges)
        good += sum(math.isfinite(d) and d > 0 and m.range_min <= d <= m.range_max for d in m.ranges)
        last = stamp
        if out:
            # Use the lidar as the tracking origin, so no car-to-sensor TF is required.
            m.header.frame_id = "offline_laser"
            out.write("/scan", serialize_message(m), stamp)
    del out
    duration = (last - first)/1e9 if count else 0
    print(f"Topic {requested} | original frame {frame} | {count} scans | {duration:.1f} s", flush=True)
    if duration:
        print(f"Average {(count-1)/duration:.2f} scans/s | in-range returns {good}/{total} | duplicate timestamps skipped {duplicates}", flush=True)
    if count < 2 or not good:
        raise SystemExit("This recording needs multiple timestamped scans with usable distances.")

def mapping(source, topic, label):
    prefix = Path(get_package_prefix("cartographer_ros"))/"lib/cartographer_ros"
    config = Path(get_package_share_directory("cartographer_ros"))/"configuration_files"
    outdir = ROOT/"outputs"
    outdir.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="team05-") as temp:
        scratch = Path(temp)
        scanbag = scratch/"scans"
        scan_data(source, topic, scanbag)
        # Keep the packaged Lua defaults matched to the installed Cartographer version.
        base = (config/"backpack_2d.lua").read_text()
        head, marker, tail = base.rpartition("return options")
        if not marker:
            raise SystemExit("The installed backpack_2d.lua has an unexpected layout.")
        overrides = """
options.map_frame = "map"
options.tracking_frame = "offline_laser"
options.published_frame = "offline_laser"
options.provide_odom_frame = false
options.use_odometry = false
options.use_nav_sat = false
options.use_landmarks = false
options.num_laser_scans = 1
options.num_subdivisions_per_laser_scan = 1
options.num_multi_echo_laser_scans = 0
options.num_point_clouds = 0
MAP_BUILDER.use_trajectory_builder_2d = true
TRAJECTORY_BUILDER_2D.use_imu_data = false
TRAJECTORY_BUILDER_2D.num_accumulated_range_data = 1
TRAJECTORY_BUILDER_2D.use_online_correlative_scan_matching = true
TRAJECTORY_BUILDER_2D.min_range = 0.03
TRAJECTORY_BUILDER_2D.max_range = 12.0
"""
        (scratch/"team05.lua").write_text(head + overrides + "\nreturn options" + tail)
        state = scratch/"map.pbstream"
        offline = prefix/"cartographer_offline_node"
        subprocess.run([str(offline), f"-configuration_directory={scratch}", "-configuration_basenames=team05.lua",
                        f"-bag_filenames={scanbag}", f"-save_state_filename={state}", "-keep_running=false"], check=True)
        if not state.is_file():
            raise SystemExit("Cartographer finished without writing a pose graph.")
        subprocess.run([str(prefix/"cartographer_pbstream_to_ros_map"), f"-pbstream_filename={state}",
                        "-map_filestem=map", "-resolution=0.05"], cwd=scratch, check=True)
        with Image.open(scratch/"map.pgm") as grid:
            grid.save(scratch/"map.png")
        dest = Path(tempfile.mkdtemp(prefix=label+"-", dir=outdir))
        for name in ("map.png", "map.pgm", "map.yaml", "map.pbstream"):
            shutil.copy2(scratch/name, dest/name)
        print(f"Saved {dest.relative_to(ROOT)}/map.png and the ROS map files.", flush=True)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("demo", help="generate a simulated ROS 2 MCAP and map it")
    for name in ("inspect", "map"):
        p = sub.add_parser(name)
        p.add_argument("bag", type=Path, help="file.mcap or rosbag2 folder with metadata.yaml")
        p.add_argument("--topic", help="if there is more than one LaserScan topic")
    args = parser.parse_args()
    if args.cmd == "demo":
        (ROOT/"bags").mkdir(exist_ok=True)
        parent = Path(tempfile.mkdtemp(prefix="simulated-", dir=ROOT/"bags"))
        path = parent/"room"
        make_demo(path)
        print(f"Generated 301 simulated scans at {path.relative_to(ROOT)}", flush=True)
        mapping(path, "/scan", "demo")
    elif args.cmd == "inspect":
        scan_data(args.bag.resolve(), args.topic)
    else:
        mapping(args.bag.resolve(), args.topic, "car")

if __name__ == "__main__":
    main()
