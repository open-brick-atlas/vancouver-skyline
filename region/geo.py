"""Reproduce the 400 m Vancouver grid from the four original, checksum-pinned GeoTIFFs."""

import argparse
import hashlib
import json
import shutil
import tempfile
import urllib.request
from math import ceil, floor
from pathlib import Path

import numpy as np
import rasterio
from rasterio import windows
from rasterio.features import shapes
from rasterio.merge import merge
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject, transform_bounds
from shapely import LineString, box, get_parts

OUT = Path(__file__).parent / "daten" / "geo.json"
CRS = "EPSG:32610"
X, Y, N, STEP, PIXEL = 475200, 5476000, 80, 400, 10
K = STEP // PIXEL
DEM = {
    124: "792d723aa1af11eab8d8738b2e73ed0285de4d8c62bbc7d462e0cf112811d83c",
    123: "bf958587e4ea18408e64e4b5eab00c55557666d6a6d3842d61c0dc4d9752b410",
}
COVER = {
    126: "bb40cf48726615b29703c4f4bfaafdd73c8ab743e19809a20379838dbf58aa20",
    123: "b3e12f393b1b8c4450d3f21ed677b1b1402d51dc5d3879b05e1eef4fdf919a2a",
}


def source(cache, url, sha256, sources):
    path = cache / url.rsplit("/", 1)[1]
    if not path.exists():
        print(f"Downloading {path.name}", flush=True)
        with urllib.request.urlopen(url, timeout=180) as src, path.open("wb") as target:
            shutil.copyfileobj(src, target)
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != sha256:
            raise ValueError(f"Check source version or remove incomplete download: {path}")
    sources[path.name] = {"url": url, "sha256": sha256}
    return path


def grid(paths, method, dtype, missing):
    # Align to the original pixel boundaries, with a margin for interpolation.
    # Joining first avoids a seam along the 123rd meridian.
    with rasterio.open(paths[0]) as src:
        bounds = transform_bounds(CRS, src.crs, X, Y - STEP*N, X + STEP*N, Y)
        w = windows.from_bounds(*bounds, transform=src.transform)
        window = windows.Window(floor(w.col_off)-2, floor(w.row_off)-2,
                                ceil(w.width)+5, ceil(w.height)+5)
        area = windows.bounds(window, src.transform)
        source_crs = src.crs
    mosaic, transform = merge(paths, bounds=area, indexes=[1])
    target = np.empty((N*K, N*K), dtype=dtype)
    reproject(
        mosaic[0], target,
        src_transform=transform, src_crs=source_crs,
        dst_transform=from_origin(X, Y, PIXEL, PIXEL), dst_crs=CRS,
        dst_nodata=missing, resampling=method,
    )
    if not np.isfinite(target).all() or np.any(target == missing):
        raise ValueError("Incomplete raster coverage")
    return target


def shore(water):
    # Draw only actual boundaries, never the outer edges of this map cutout.
    edge = box(0, 0, N*K, N*K).boundary
    lines = []
    for polygon, _ in shapes(water.astype("uint8"), mask=water):
        for ring in polygon["coordinates"]:
            line = LineString(ring)
            if line.length < 20:
                continue
            for part in get_parts(line.difference(edge)):
                if part.length >= 20:
                    lines.append([[x/K, y/K] for x, y in part.simplify(2).coords])
    return lines


def prepare(cache):
    sources = {}
    heights, classes = [], []
    for w, sha in DEM.items():
        key = f"Copernicus_DSM_COG_10_N49_00_W{w}_00_DEM"
        url = f"https://copernicus-dem-30m.s3.amazonaws.com/{key}/{key}.tif"
        heights.append(source(cache, url, sha, sources))
    for w, sha in COVER.items():
        url = ("https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/"
               f"ESA_WorldCover_10m_2021_v200_N48W{w}_Map.tif")
        classes.append(source(cache, url, sha, sources))
    h = grid(heights, Resampling.bilinear, "float32", -9999)
    c = grid(classes, Resampling.nearest, "uint8", 0)
    water = c == 80
    # Ground/water class and 400 m block heights are determined separately.
    counts = (~water).reshape(N, K, N, K).sum(axis=(1, 3))
    dry = counts >= K*K // 2
    land = dry.copy()
    dm = np.zeros_like(counts)
    colours = np.full((N, N), "M")
    palette = {10: "D", 20: "O", 30: "G", 40: "F", 50: "A", 60: "T",
               70: "W", 90: "O", 95: "D", 100: "O"}
    for y, x in np.ndindex(N, N):
        cell = np.s_[y*K:(y+1)*K, x*K:(x+1)*K]
        if dry[y, x]:
            valid = ~water[cell]
            z = h[cell][valid].mean(dtype="float64")
            klass = np.bincount(c[cell][valid]).argmax()
            colour = palette[klass]
            if klass == 60 and z > 500:
                colour = "H"
        else:
            # Retain mountain reservoirs rather than cutting a pit to sea level.
            z = np.median(h[cell][water[cell]])
            if z < 16:
                continue
            land[y, x], colour = True, "S"
        dm[y, x] = max(0, round(float(z)*10))
        colours[y, x] = colour
    intersection = int(counts[dry].sum())
    union = int(dry.sum()*K*K + counts[~dry].sum())
    meta = {
        "crs": CRS, "x0": X, "y0": Y, "breite": N, "tiefe": N, "meter": STEP,
        "pixel_m": PIXEL, "quellen": sources, "iou": intersection / union,
        "schnitt_m2": intersection * PIXEL**2, "vereinigung_m2": union * PIXEL**2,
        "land_m2": int(counts.sum()) * PIXEL**2, "landzellen": int(dry.sum()),
        "seezellen": int((land & ~dry).sum()),
    }
    return {
        "meta": meta, "land": land.astype(int).tolist(), "dm": dm.tolist(),
        "farbe": ["".join(row) for row in colours], "kueste": shore(water),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, help="Local directory for the four GeoTIFFs")
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--check", action="store_true", help="Compare without overwriting")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        cache = args.cache or Path(tmp)
        cache.mkdir(parents=True, exist_ok=True)
        data = prepare(cache)
    result = (json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n").encode()
    if args.check:
        if args.out.read_bytes() != result:
            raise ValueError(f"Geodata diverge from {args.out}")
    else:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_bytes(result)
    print(f"{args.out}  {len(result)} bytes  SHA256 {hashlib.sha256(result).hexdigest()}")


if __name__ == "__main__":
    main()
