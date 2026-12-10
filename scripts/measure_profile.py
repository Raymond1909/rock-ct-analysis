"""Measure apparent aperture on one sampled physical CT normal profile."""

import argparse
import csv
import json
from pathlib import Path

import numpy as np


def measure_profile(
    distance, gray, *, search, left_flank, right_flank, depth,
    min_contrast, min_ridge, min_width,
):
    """Return measured edges in the distance unit or an unresolved status.

    Input gray levels must describe a low-gray crack. Supply physical flank and
    search limits, minimum contrast and ridge height in gray units, and minimum
    resolvable aperture in the same physical unit as the distance samples.
    """
    distance = np.asarray(distance, dtype=float)
    gray = np.asarray(gray, dtype=float)
    if distance.ndim != 1 or distance.shape != gray.shape or len(distance) < 9:
        raise ValueError("expected equally sized 1D distance and gray arrays with at least nine points")
    if not np.isfinite(distance).all() or not np.isfinite(gray).all():
        raise ValueError("distance and gray must be finite")
    if not (np.diff(distance) > 0).all():
        raise ValueError("distance must be strictly increasing")
    if not np.isfinite([depth, min_contrast, min_ridge, min_width]).all():
        raise ValueError("measurement parameters must be finite")
    if not 0 < depth < 1 or min(min_contrast, min_ridge, min_width) <= 0:
        raise ValueError("require 0 < depth < 1 and positive contrast, ridge, and resolution")
    if not (
        distance[0] <= left_flank[0] < left_flank[1] < search[0] < search[1]
        < right_flank[0] < right_flank[1] <= distance[-1]
    ):
        raise ValueError("require ordered, non-overlapping left flank, search, and right flank within the profile")

    def window(bounds):
        indices = np.flatnonzero((bounds[0] <= distance) & (distance <= bounds[1]))
        if len(indices) < 3:
            raise ValueError("each flank and the valley search must contain at least three samples")
        return indices

    left = window(left_flank)
    center = window(search)
    right = window(right_flank)
    baseline_l = float(np.median(gray[left]))
    baseline_r = float(np.median(gray[right]))
    core = center[gray[center] == gray[center].min()]
    trough = core[len(core) // 2]
    floor = float(gray[trough])
    contrast = min(baseline_l, baseline_r) - floor
    result = {
        "status": "unresolved",
        "left_edge": None,
        "right_edge": None,
        "width": None,
        "left_baseline_gray": baseline_l,
        "right_baseline_gray": baseline_r,
        "trough_gray": floor,
        "contrast_gray": contrast,
        "depth": depth,
    }
    if contrast < min_contrast:
        return dict(result, status="insufficient_contrast")
    if core[0] == center[0] or core[-1] == center[-1]:
        return dict(result, status="valley_at_search_boundary")

    corridor = (distance > left_flank[1]) & (distance < right_flank[0])
    deep = gray <= min(baseline_l, baseline_r) - min_contrast
    separated = np.abs(distance - distance[trough]) >= min_width
    for candidate in np.flatnonzero(corridor & deep & separated):
        lower, upper = sorted((trough, candidate))
        if gray[lower:upper + 1].max() - max(floor, gray[candidate]) >= min_ridge:
            return dict(result, status="ambiguous_troughs")

    level_l = baseline_l - depth * (baseline_l - floor)
    level_r = baseline_r - depth * (baseline_r - floor)
    result.update(left_crossing_gray=level_l, right_crossing_gray=level_r)
    between_l = np.arange(left[-1], trough)
    between_r = np.arange(trough + 1, right[0] + 1)
    above_l = between_l[gray[between_l] >= level_l]
    above_r = between_r[gray[between_r] >= level_r]
    if not len(above_l) or not len(above_r):
        return dict(result, status="missing_crossing")

    def crossing(index, level):
        fraction = (level - gray[index]) / (gray[index + 1] - gray[index])
        return float(distance[index] + fraction * (distance[index + 1] - distance[index]))

    edge_l = crossing(above_l[-1], level_l)
    edge_r = crossing(above_r[0] - 1, level_r)
    if not left_flank[1] < edge_l < edge_r < right_flank[0]:
        return dict(result, status="crossing_in_flank")
    width = edge_r - edge_l
    if width < min_width:
        return dict(result, status="below_min_width")
    return dict(result, status="resolved", left_edge=edge_l, right_edge=edge_r, width=width)


def read_profile(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not {"distance", "gray"}.issubset(reader.fieldnames or []):
            raise ValueError("CSV requires distance and gray columns")
        distance, gray = [], []
        for row in reader:
            try:
                distance.append(float(row["distance"]))
                gray.append(float(row["gray"]))
            except (TypeError, ValueError) as error:
                raise ValueError(f"invalid distance or gray at CSV line {reader.line_num}") from error
    return distance, gray


def main():
    parser = argparse.ArgumentParser(
        description="Measure one low-gray CT crack profile. Write JSON with null width for unresolved profiles.",
    )
    parser.add_argument("profile", type=Path, help="CSV with distance and gray columns")
    parser.add_argument("--unit", choices=("mm", "um"), required=True, help="distance and result units")
    parser.add_argument("--search", type=float, nargs=2, required=True, metavar=("LO", "HI"),
                        help="physical window containing the expected trough")
    parser.add_argument("--left-flank", type=float, nargs=2, required=True, metavar=("LO", "HI"),
                        help="physical window of intact material to the left")
    parser.add_argument("--right-flank", type=float, nargs=2, required=True, metavar=("LO", "HI"),
                        help="physical window of intact material to the right")
    parser.add_argument("--depth", type=float, default=0.5,
                        help="fraction from the local flank baseline toward the trough (default: 0.5)")
    parser.add_argument("--min-contrast", type=float, required=True, help="minimum trough depth in gray units")
    parser.add_argument("--min-ridge", type=float, required=True,
                        help="minimum ridge height above both troughs in gray units")
    parser.add_argument("--min-width", type=float, required=True,
                        help="minimum resolvable aperture and trough separation in the selected physical unit")
    args = parser.parse_args()
    try:
        result = measure_profile(
            *read_profile(args.profile),
            search=args.search, left_flank=args.left_flank, right_flank=args.right_flank,
            depth=args.depth, min_contrast=args.min_contrast, min_ridge=args.min_ridge, min_width=args.min_width,
        )
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(dict(result, unit=args.unit), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
