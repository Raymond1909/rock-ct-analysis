"""Preview three centre planes of a contiguous, X-fast reconstructed CT RAW."""

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw", type=Path)
    parser.add_argument("--shape", nargs=3, type=int, metavar=("NX", "NY", "NZ"), required=True)
    parser.add_argument("--dtype", choices=("u1", "i1", "u2", "i2", "u4", "i4", "f4", "f8"), required=True)
    parser.add_argument("--endian", choices=("little", "big"), required=True)
    parser.add_argument("--spacing", nargs=3, type=float, metavar=("SX", "SY", "SZ"),
                        help="X, Y, Z voxel spacing in mm, if known")
    parser.add_argument("--offset", type=int, default=0, help="header length in bytes")
    parser.add_argument("--out", type=Path, required=True, help="new directory")
    args = parser.parse_args()

    nx, ny, nz = args.shape
    if min(args.shape) < 1 or args.offset < 0:
        parser.error("shape must be positive and offset must be nonnegative")
    if args.spacing is not None and not all(np.isfinite(s) and s > 0 for s in args.spacing):
        parser.error("all spacing values must be finite and positive")
    if not args.raw.is_file():
        parser.error(f"RAW file not found: {args.raw}")
    if args.out.exists():
        parser.error(f"output directory already exists: {args.out}")

    dtype = np.dtype(args.dtype).newbyteorder("<" if args.endian == "little" else ">")
    size = args.raw.stat().st_size
    expected = args.offset + nx * ny * nz * dtype.itemsize
    if size != expected:
        parser.error(f"byte count mismatch: expected {expected}, found {size}")

    volume = np.memmap(args.raw, dtype=dtype, mode="r", offset=args.offset, shape=(nz, ny, nx))
    stride = (max(nx, ny, nz) + 1199) // 1200
    planes = {
        "XY": volume[nz // 2, ::stride, ::stride],
        "XZ": volume[::stride, ny // 2, ::stride],
        "YZ": volume[::stride, ::stride, nx // 2],
    }
    samples = np.concatenate([plane.ravel() for plane in planes.values()])
    finite = samples[np.isfinite(samples)].astype(np.float64)
    if not finite.size:
        parser.error("no finite gray values in the previews")
    low, high = map(float, np.percentile(finite, [1, 99]))
    if low == high:
        low, high = float(finite.min()), float(finite.max())
    if low == high:
        parser.error("all finite preview values are identical")

    args.out.mkdir(parents=True)
    for name, plane in planes.items():
        with np.errstate(invalid="ignore", over="ignore"):
            scaled = np.clip((plane.astype(np.float64) - low) / (high - low), 0, 1)
        pixels = np.rint(255 * np.nan_to_num(scaled, nan=0)).astype(np.uint8)
        Image.fromarray(pixels).save(args.out / f"{name}.png")

    parameters = {
        "file": args.raw.name,
        "file_bytes": size,
        "shape_xyz": args.shape,
        "dtype": args.dtype,
        "endian": args.endian,
        "offset_bytes": args.offset,
        "spacing_xyz_mm": args.spacing,
        "storage_order": "X fastest, then Y, then Z",
        "fixed_indices_zero_based": {"XY_z": nz // 2, "XZ_y": ny // 2, "YZ_x": nx // 2},
        "preview_stride": stride,
        "display_window": [low, high],
        "preview_axes": {"XY": ["+X right", "+Y down"], "XZ": ["+X right", "+Z down"],
                         "YZ": ["+Y right", "+Z down"]},
    }
    (args.out / "read_parameters.json").write_text(json.dumps(parameters, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
