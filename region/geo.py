"""Metro Vancouver im 400-m-Raster aus sechs GeoTIFFs und der amtlichen Grenze."""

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
from rasterio.features import geometry_mask, shapes
from rasterio.merge import merge
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject, transform_bounds
from shapely import LineString, get_parts
from shapely.affinity import affine_transform

from grenze import polygon

DATEN = Path(__file__).parent / "daten"
CRS, STEP, PIXEL = "EPSG:32610", 400, 10
K = STEP // PIXEL
DEM = {
    (49, 124): "792d723aa1af11eab8d8738b2e73ed0285de4d8c62bbc7d462e0cf112811d83c",
    (49, 123): "bf958587e4ea18408e64e4b5eab00c55557666d6a6d3842d61c0dc4d9752b410",
    (48, 124): "337d2ab656beb030e39784677c483eae1225ae3104616ec6f52121290fb57734",
    (48, 123): "23a7509523262e14f2e7b691d0b470bd614b8ce464146f658366779d45ee8d2c",
}
COVER = {
    126: "bb40cf48726615b29703c4f4bfaafdd73c8ab743e19809a20379838dbf58aa20",
    123: "b3e12f393b1b8c4450d3f21ed677b1b1402d51dc5d3879b05e1eef4fdf919a2a",
}
PALETTE = {10: "D", 20: "O", 30: "G", 40: "F", 50: "A", 60: "T",
           70: "W", 90: "O", 95: "D", 100: "O"}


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


def grid(paths, method, dtype, missing, x0, y0, width, depth):
    # Kacheln vor der Interpolation verbinden, auch an 49° N und 123° W.
    with rasterio.open(paths[0]) as src:
        bounds = transform_bounds(CRS, src.crs, x0, y0 - STEP*depth, x0 + STEP*width, y0)
        w = windows.from_bounds(*bounds, transform=src.transform)
        window = windows.Window(floor(w.col_off)-2, floor(w.row_off)-2,
                                ceil(w.width)+5, ceil(w.height)+5)
        area = windows.bounds(window, src.transform)
        source_crs = src.crs
    mosaic, transform = merge(paths, bounds=area, indexes=[1])
    target = np.empty((depth*K, width*K), dtype=dtype)
    reproject(
        mosaic[0], target,
        src_transform=transform, src_crs=source_crs,
        dst_transform=from_origin(x0, y0, PIXEL, PIXEL), dst_crs=CRS,
        dst_nodata=missing, resampling=method,
    )
    if not np.isfinite(target).all() or np.any(target == missing):
        raise ValueError("Incomplete raster coverage")
    return target


def shore(water, region, x0, y0):
    # Erst echte Wassergrenzen erkennen und vereinfachen, dann am Bezirk schneiden.
    # Sonst würden Landgrenzen fälschlich als Ufer ausgegeben.
    clip = affine_transform(region, [1/PIXEL, 0, 0, -1/PIXEL, -x0/PIXEL, y0/PIXEL])
    lines = []
    for shape, _ in shapes(water, mask=water):
        for ring in shape["coordinates"]:
            line = LineString(ring)
            if line.length < 20:
                continue
            for part in get_parts(line.simplify(2).intersection(clip)):
                if part.geom_type == "LineString" and part.length >= 20:
                    lines.append([[round(x/K, 5), round(y/K, 5)] for x, y in part.coords])
    return lines


def prepare(cache):
    sources = {}
    heights, classes = [], []
    for (n, w), sha in DEM.items():
        key = f"Copernicus_DSM_COG_10_N{n}_00_W{w}_00_DEM"
        url = f"https://copernicus-dem-30m.s3.amazonaws.com/{key}/{key}.tif"
        heights.append(source(cache, url, sha, sources))
    for w, sha in COVER.items():
        url = ("https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/"
               f"ESA_WorldCover_10m_2021_v200_N48W{w}_Map.tif")
        classes.append(source(cache, url, sha, sources))

    grenze = json.loads((DATEN / "grenze.json").read_bytes())
    region = polygon()
    g = grenze["meta"]
    if g["crs"] != CRS or g["meter"] != STEP:
        raise ValueError("Projektion und Rastermaß prüfen")
    x0, y0 = g["x0"], g["y0"]
    width, depth = g["breite"], g["tiefe"]
    extent = np.array([list(row) for row in grenze["maske"]]) == "1"
    if extent.shape != (depth, width):
        raise ValueError("Abmessungen der Gebietsmaske prüfen")
    land = np.zeros_like(extent)
    dm = np.zeros_like(extent, dtype="int32")
    colour = np.full(extent.shape, ".")
    water = np.empty((depth*K, width*K), dtype="uint8")
    n_dry = n_match = 0

    # Nur die Wassermaske für die zusammenhängenden Ufer komplett im Speicher halten.
    for start in range(0, depth, 20):
        rows = min(20, depth - start)
        ytop = y0 - STEP*start
        limits = x0, ytop, width, rows
        h = grid(heights, Resampling.bilinear, "float32", -9999, *limits)
        c = grid(classes, Resampling.nearest, "uint8", 0, *limits)
        wet = c == 80
        water[start*K:(start+rows)*K, :] = wet
        inside = geometry_mask([region], out_shape=c.shape, invert=True,
                               transform=from_origin(x0, ytop, PIXEL, PIXEL))
        ground = inside & ~wet
        n_dry += int(ground.sum())
        for j, x in np.ndindex(rows, width):
            y = j + start
            if not extent[y, x]:
                continue
            cell = np.s_[j*K:(j+1)*K, x*K:(x+1)*K]
            valid = ground[cell]
            size = int(inside[cell].sum())
            if not size:
                raise ValueError(f"Leere Grenzzelle bei {x}, {y}")
            if 2*valid.sum() >= size:
                n_match += int(valid.sum())
                z = h[cell][valid].mean(dtype="float64")
                klass = np.bincount(c[cell][valid]).argmax()
                col = "H" if klass == 60 and z > 500 else PALETTE[klass]
            else:
                z = np.median(h[cell][inside[cell] & wet[cell]])
                if z < 16:
                    colour[y, x] = "M"
                    continue
                col = "S"
            land[y, x] = True
            dm[y, x] = max(0, round(float(z)*10))
            colour[y, x] = col

    lakes = int((colour == "S").sum())
    dry = int(land.sum()) - lakes
    union = dry*K*K + n_dry - n_match
    meta = {
        "crs": CRS, "x0": x0, "y0": y0, "breite": width, "tiefe": depth, "meter": STEP,
        "pixel_m": PIXEL, "quellen": sources, "iou": n_match / union,
        "schnitt_m2": n_match * PIXEL**2, "vereinigung_m2": union * PIXEL**2,
        "land_m2": n_dry * PIXEL**2, "landzellen": dry, "seezellen": lakes,
    }
    return {
        "meta": meta, "land": land.astype(int).tolist(), "dm": dm.tolist(),
        "farbe": ["".join(row) for row in colour], "kueste": shore(water, region, x0, y0),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, help="Local directory for the six GeoTIFFs")
    parser.add_argument("--out", type=Path, default=DATEN / "geo.json")
    parser.add_argument("--check", action="store_true", help="Compare without overwriting")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp, rasterio.Env(GDAL_CACHEMAX=64*1024**2):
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
