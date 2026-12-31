#!/usr/bin/env python3
"""
Put two 1967 U.S. Geological Survey sheets of Houston in the archive and on today's coordinates:

    .venv/bin/python scripts/make_houston_sheets.py

Downloads them (about 40 MB) and writes, for each, the scan in assets/maps/, a GeoTIFF in outputs/georeferenced/ and
the corners in outputs/gcp/; and both joined as one see-through picture for the web map. The sheets carry their own
coordinates, so no control points are picked by hand. Needs rasterio, Pillow and pdftoppm (poppler-utils).
"""

import json
import re
import subprocess
import tempfile
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import rasterio
from PIL import Image
from rasterio.crs import CRS
from rasterio.transform import Affine, from_origin
from rasterio.warp import Resampling, reproject

REPO = Path(__file__).resolve().parent.parent
SITE = "https://prd-tnm.s3.amazonaws.com/StagedProducts/Maps/HistoricalTopo/PDF/TX/24000/"
# Each sheet's file, and its west and south edge. Both are an eighth of a degree wide and high.
SHEETS = {
    "19670000_houston-heights-quadrangle": ("TX_Houston%20Heights_110847_1967_24000_geo.pdf", -95.5, 29.75),
    "19670001_settegast-quadrangle": ("TX_Settegast_121316_1967_24000_geo.pdf", -95.375, 29.75),
}
SIDE = 0.125
STEP = 0.00004  # degrees a pixel, about 4 m
OVERLAY = REPO / "outputs/georeferenced/19670000_houston-1967_overlay.webp"
OVERLAY_WIDTH = 4600


def fit(pdf):
    """The sheet's own coordinates: its projection, and page points to meters."""
    start = pdf.index(b"/LGIDict[")
    about = pdf[start:start + 6000].decode("latin1")

    def known(key):
        return re.search(rf"/{key}\((.*?)\)", about)[1]
    if (known("Datum"), known("ProjectionType")) != ("NAS-E", "PH"):
        raise SystemExit("a sheet has another datum or projection")
    a, b, c, d, e, f = (float(n) for n in re.findall(r"\((.*?)\)", re.search(r"/CTM\[(.*?)\]", about)[1]))
    height = float(re.search(rb"/MediaBox\[0 0 [\d.]+ ([\d.]+)\]", pdf)[1])
    crs = CRS.from_string(f"+proj=poly +lat_0={known('OriginLatitude')} +lon_0={known('CentralMeridian')} "
                          f"+x_0={known('FalseEasting')} +y_0={known('FalseNorthing')} +datum=NAD27 +units=m")
    return crs, Affine(a, c, e, b, d, f), height


def sheet(name):
    file, west, south = SHEETS[name]
    with urllib.request.urlopen(SITE + file, timeout=90) as answer:
        pdf = answer.read()
    crs, to_meters, height = fit(pdf)
    with tempfile.TemporaryDirectory() as folder:
        saved = Path(folder) / "sheet.pdf"
        saved.write_bytes(pdf)
        subprocess.run(["pdftoppm", "-r", "250", "-singlefile", "-png", str(saved), str(saved.with_suffix(""))], check=True)
        with Image.open(saved.with_suffix(".png")) as picture:
            whole = picture.convert("RGB")
    small = whole.resize((3600, round(3600 * whole.height / whole.width)), Image.LANCZOS)
    small.save(REPO / f"assets/maps/{name}.jpg", quality=82, optimize=True)

    size = round(SIDE / STEP)
    place = from_origin(west, south + SIDE, STEP, STEP)
    warped = np.full((3, size, size), 255, "uint8")
    per_pixel = 72 / 250
    from_page = to_meters * Affine(per_pixel, 0, 0, 0, -per_pixel, height)
    reproject(np.moveaxis(np.asarray(whole), 2, 0), warped, src_transform=from_page, src_crs=crs, dst_transform=place,
              dst_crs="EPSG:4326", resampling=Resampling.bilinear, init_dest_nodata=False)
    with rasterio.open(REPO / f"outputs/georeferenced/{name}_georef.tif", "w", driver="GTiff", width=size, height=size, count=3,
                       dtype="uint8", crs="EPSG:4326", transform=place, compress="JPEG", photometric="YCBCR", tiled=True,
                       JPEG_QUALITY=75) as out:
        out.write(warped)

    shrink = small.width / whole.width
    corners = []
    for label, lon, lat in (("southwest", west, south), ("southeast", west + SIDE, south),
                            ("northeast", west + SIDE, south + SIDE), ("northwest", west, south + SIDE)):
        # The sheet's printed corners are in the 1927 datum.
        x, y = rasterio.warp.transform("EPSG:4267", crs, [lon], [lat])
        column, row = ~from_page * (x[0], y[0])
        today = rasterio.warp.transform("EPSG:4267", "EPSG:4326", [lon], [lat])
        corners.append({"name": f"{label} corner", "pixel": [round(column * shrink, 1), round(row * shrink, 1)],
                        "printed_nad27": [lon, lat], "wgs84": [round(today[0][0], 6), round(today[1][0], 6)]})
    (REPO / f"outputs/gcp/{name}_gcp.json").write_text(json.dumps({
        "map": f"assets/maps/{name}.jpg", "method": "The coordinates the U.S. Geological Survey stored in the PDF; polyconic, NAD27",
        "points": corners}, indent=2) + "\n")
    return name, warped


def main():
    size = round(SIDE / STEP)
    with ThreadPoolExecutor(2) as pool:
        done = dict(pool.map(sheet, SHEETS))
    both = Image.fromarray(np.moveaxis(np.concatenate([done[name] for name in SHEETS], axis=2), 0, 2))
    both.resize((OVERLAY_WIDTH, round(OVERLAY_WIDTH * size / (2 * size))), Image.LANCZOS).save(OVERLAY, quality=50, method=4)
    print(f"{OVERLAY.name}: {OVERLAY.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
