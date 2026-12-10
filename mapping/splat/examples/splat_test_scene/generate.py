"""Rebuild the 32-view colored-block dataset used in the team's Splatfacto test."""
import argparse
import io
import json
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image


def unit(x):
    return x / np.linalg.norm(x)


def generate(buffer):
    width, height, focal = 320, 240, 252.0
    rows, columns = np.indices((height, width), dtype=np.float32)
    camera_rays = np.stack(((columns + 0.5 - width / 2) / focal,
                            -(rows + 0.5 - height / 2) / focal,
                            -np.ones_like(rows)), axis=-1)
    rng = np.random.default_rng(148)
    boxes = [
        ((-1.02, -0.08, 0), (-0.30, 0.62, 0.78), (47, 140, 209)),
        ((-0.91, 0.03, 0.78), (-0.41, 0.52, 1.20), (255, 193, 70)),
        ((0.05, 0.22, 0), (0.91, 0.79, 0.49), (234, 100, 60)),
        ((0.33, 0.32, 0.49), (0.75, 0.69, 0.86), (239, 152, 55)),
        ((-0.16, -0.87, 0), (0.44, -0.31, 0.64), (70, 179, 133)),
    ]
    frames = []
    samples, colours = [], []
    root = 'splat_test_scene/'
    
    with zipfile.ZipFile(buffer, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
        # Render each view from a known camera, and sample visible surfaces for the seed cloud.
        for i in range(32):
            angle = 2 * np.pi * i / 32
            eye = np.array([3.6*np.cos(angle), 3.6*np.sin(angle), 1.95+0.55*np.sin(2*angle)])
            back = unit(eye - [0, 0, 0.40])
            right = unit(np.cross([0, 0, 1], back))
            rotation = np.column_stack((right, np.cross(back, right), back))
            rays = camera_rays @ rotation.T
            distance = np.full((height, width), np.inf)
            rgb = np.full((height, width, 3), [47, 57, 67], dtype=np.uint8)
            t = -eye[2] / rays[:, :, 2]
            x = eye[0] + t*rays[:, :, 0]
            y = eye[1] + t*rays[:, :, 1]
            board = (t > 0) & (np.abs(x) <= 1.55) & (np.abs(y) <= 1.24)
            check = (np.floor((x[board]+1.55)*4) + np.floor((y[board]+1.24)*4)) % 2
            rgb[board] = np.array([122, 128, 125]) + check[:, None] * [25, 24, 22]
            distance[board] = t[board]
            for lower, upper, color in boxes:
                lo, hi = np.array(lower), np.array(upper)
                with np.errstate(divide='ignore', invalid='ignore'):
                    a, b = (lo - eye) / rays, (hi - eye) / rays
                near = np.minimum(a, b)
                t = near.max(axis=2)
                hit = (t > 0) & (t < distance) & (t <= np.maximum(a, b).min(axis=2))
                if not hit.any():
                    continue
                axis = near[hit].argmax(axis=1)
                positions = eye + rays[hit] * t[hit, None]
                shade = np.take([0.87, 0.74, 1.0], axis)
                tone = np.array(color)[None, :] * shade[:, None]
                height_fraction = (positions[:, 2] - lo[2]) / (hi[2] - lo[2])
                stripe = (axis != 2) & (height_fraction > 0.70) & (height_fraction < 0.83)
                tone[stripe] = 0.32*tone[stripe] + 0.68*np.array([239, 239, 217])
                rgb[hit] = tone.astype(np.uint8)
                distance[hit] = t[hit]
            rr, cc = np.where(np.isfinite(distance))
            pick = rng.choice(len(rr), 800, replace=False)
            rr, cc = rr[pick], cc[pick]
            samples.append(eye + rays[rr,cc] * distance[rr,cc,None])
            colours.append(rgb[rr,cc])
            mat = np.eye(4)
            mat[:3, :3], mat[:3,3] = rotation, eye
            name = f'images/view_{i:03d}.png'
            frames.append({'file_path':name,'transform_matrix':mat.tolist()})
            buf = io.BytesIO()
            Image.fromarray(rgb).save(buf, format='PNG')
            archive.writestr(root+name, buf.getvalue())
        # Merge near-duplicate surface samples before selecting the seed points.
        xyz, colors = np.concatenate(samples), np.concatenate(colours)
        _, indices = np.unique(np.rint(xyz / 0.018).astype(np.int32), axis=0, return_index=True)
        indices = rng.choice(indices, 6500, replace=False)
        dtype = np.dtype([('points', '<f4', (3,)), ('colors','u1',(3,))])
        vertices = np.empty(len(indices), dtype=dtype)
        vertices['points'], vertices['colors'] = xyz[indices], colors[indices]
        header = ('ply\nformat binary_little_endian 1.0\nelement vertex 6500\n'
                  'property float x\nproperty float y\nproperty float z\nproperty uchar red\n'
                  'property uchar green\nproperty uchar blue\nend_header\n')
        archive.writestr(root+'points.ply', header.encode()+vertices.tobytes())
        metadata = {'camera_model':'OPENCV','w':width,'h':height,'fl_x':focal,'fl_y':focal,
                    'cx':width/2,'cy':height/2,'k1':0.0,'k2':0.0,'p1':0.0,'p2':0.0,
                    'ply_file_path':'points.ply','frames':frames}
        archive.writestr(root+'transforms.json', json.dumps(metadata, indent=2))

    # Check the image dimensions, camera transforms and seed cloud before publishing the ZIP.
    with zipfile.ZipFile(buffer) as archive:
        assert archive.testzip() is None
        meta=json.loads(archive.read(root+'transforms.json'))
        assert len({f['file_path'] for f in meta['frames']}) == 32
        for frame in meta['frames']:
            with Image.open(io.BytesIO(archive.read(root+frame['file_path']))) as im:
                im.load()
                assert im.size == (meta['w'], meta['h']) and im.mode == 'RGB'
            m=np.asarray(frame['transform_matrix'])
            assert np.allclose(m[:3,:3].T @ m[:3,:3],np.eye(3)) and np.isclose(np.linalg.det(m[:3,:3]),1)
            view=(np.array([0,0,0.4])-m[:3,3]) @ m[:3,:3]
            assert np.allclose(view[:2], 0, atol=1e-7) and view[2] < 0
        raw=archive.read(root+meta['ply_file_path']).split(b'end_header\n',1)[1]
        assert len(raw) == 15*6500 and np.isfinite(np.frombuffer(raw,dtype=dtype)['points']).all()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New ZIP file to create")
    args = parser.parse_args()
    if args.output.exists():
        parser.exit(1, f"Choose a new output filename. {args.output} already exists.\n")
    with io.BytesIO() as buffer:
        generate(buffer)
        try:
            with args.output.open("xb") as stream:
                stream.write(buffer.getbuffer())
        except OSError as exc:
            parser.exit(1, f"Could not save the dataset: {exc}\n")
    print(f"Saved 32 RGB views, their camera poses and 6,500 seed points to {args.output}.")


if __name__ == "__main__":
    main()
