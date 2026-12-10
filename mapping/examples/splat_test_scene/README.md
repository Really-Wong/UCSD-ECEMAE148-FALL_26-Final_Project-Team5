# Colored-block practice scene

Use this 32-view synthetic scene to test Splatfacto training. Each RGB image is 320 × 240. The tracked `transforms.json` contains the camera intrinsics and a camera-to-world transform for each numbered view. The generated `points.ply` contains the 6,500 colored points used to initialize training.

## Recreate the dataset

Run the following from this directory with Python, NumPy and Pillow installed. These packages are included in the Nerfstudio GPU environment used by the team.

```bash
python3 generate.py colored_blocks.zip &&
python3 -m zipfile -e colored_blocks.zip .
```

The archive contains `splat_test_scene/images/view_000.png` through `view_031.png`, `splat_test_scene/transforms.json` and `splat_test_scene/points.ply`. The original test used this generator with seed 148. Regeneration was checked against the original practice bundle for all 32 images, the camera metadata and the seed cloud.

For the full GPU training command and how to view an exported Gaussian PLY, see the [mapping guide](../../README.md).
