#!/usr/bin/env python3
"""Georeference the 1839 Sandusky Austin map.

    .venv/bin/python scripts/georeference_sandusky.py

Fits the sheet to today's coordinates with control points that still exist, and writes
  outputs/gcp/..._gcp.json                  the points, and how far off each one is
  outputs/georeferenced/..._georef.tif      the warped sheet, for GIS programs
  outputs/georeferenced/..._overlay.webp    the same, small, for the interactive overview

The fit is a similarity: one scale, one turn, one shift, by least squares. The sheet is not
bent to go through every point. That would make each error zero and hide how the map is drawn.
The fit and its errors need only Python; the pictures need rasterio and pillow.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
NAME = "18390000_austin_sandusky_city-and-vicinity"
SOURCE_DEFAULT = REPO / f"assets/maps/{NAME}.jpg"
GCP_DEFAULT = REPO / f"outputs/gcp/{NAME}_gcp.json"
OUTPUT_DEFAULT = REPO / f"outputs/georeferenced/{NAME}_georef.tif"
OVERLAY_DEFAULT = REPO / f"outputs/georeferenced/{NAME}_overlay.webp"

OSM = "OpenStreetMap, 2026-12-30"
RIVER = "data/geojson/colorado_river_modern.geojson"

# (name, pixel x, pixel y, longitude, latitude, where today's position is from, note)
GCPS = [
    ("Shoal Creek mouth", 591.3, 1198.8, -97.7497, 30.2634, OSM, ""),
    ("Waller Creek mouth", 766.0, 1134.0, -97.7424, 30.2588, OSM,
     "The sheet has the mouth near the southeast corner of the town; it is several blocks farther west."),
    ("Barton Creek mouth", 305.0, 1272.5, -97.7606, 30.2674, OSM, "Called Spring Creek on the sheet."),
    ("Old Country Club Creek mouth", 1415.0, 1105.0, -97.6922, 30.2453, OSM,
     "No name on the sheet; matched by its place and course. OpenStreetMap's line ends near the river, not in it."),
    ("Hemphill Creek joins Waller Creek", 570.0, 714.0, -97.7343, 30.2881, OSM,
     "No name on the sheet; the only large branch from the west."),
    ("South end of the river bend below Waller Creek", 831.7, 1316.0, -97.7360, 30.2505, RIVER,
     "Middle of the river. The bend is broad, so the point could sit some way along it."),
    ("Capitol Square, center", 596.0, 992.0, -97.7404, 30.2747, OSM,
     "The sheet draws the square larger than it was laid out."),
    ("Town grid, northwest corner", 459.5, 986.8, -97.7473, 30.2791, OSM, "West Avenue at 15th Street."),
    ("Town grid, northeast corner", 668.8, 875.5, -97.7314, 30.2747, OSM, "East Avenue, now I-35, at 15th Street."),
]

# The sheet inside its border, clockwise from the top left. The rest is left out of the pictures.
SHEET = [(54, 64), (1445, 54), (1448, 1518), (65, 1514)]

# Meters on a flat plane around the town. Over the 11 km of the sheet the error is a few meters.
LON0, LAT0 = -97.74, 30.27
M_LON, M_LAT = 111_320 * math.cos(math.radians(LAT0)), 110_860


def to_meters(lon, lat):
    return (lon - LON0) * M_LON, (lat - LAT0) * M_LAT


class Fit:
    """East = a*x + b*y + e, north = b*x - a*y + n: pixel y runs down the sheet."""

    def __init__(self, points):
        """Each point is pixel x, pixel y, longitude, latitude."""
        count = len(points)
        xs, ys = [p[0] for p in points], [p[1] for p in points]
        east, north = zip(*(to_meters(p[2], p[3]) for p in points))
        mx, my, me, mn = (sum(v) / count for v in (xs, ys, east, north))
        size = sum((x - mx) ** 2 + (y - my) ** 2 for x, y in zip(xs, ys))
        rows = [(x - mx, y - my, e - me, n - mn) for x, y, e, n in zip(xs, ys, east, north)]
        self.a = sum(x * e - y * n for x, y, e, n in rows) / size
        self.b = sum(y * e + x * n for x, y, e, n in rows) / size
        self.e = me - self.a * mx - self.b * my
        self.n = mn - self.b * mx + self.a * my

    def meters(self, x, y):
        return self.a * x + self.b * y + self.e, self.b * x - self.a * y + self.n

    def lonlat(self, x, y):
        east, north = self.meters(x, y)
        return LON0 + east / M_LON, LAT0 + north / M_LAT

    def error(self, point):
        """Meters east and north from where the point is to where the fit puts it."""
        east, north = self.meters(point[0], point[1])
        real_east, real_north = to_meters(point[2], point[3])
        return east - real_east, north - real_north

    @property
    def meters_per_pixel(self):
        return math.hypot(self.a, self.b)

    @property
    def up_bearing(self):
        """What the top of the sheet points to, in degrees east of north."""
        return math.degrees(math.atan2(-self.b, self.a))


def fit_sheet() -> Fit:
    return Fit([g[1:5] for g in GCPS])


def report() -> dict:
    points = [g[1:5] for g in GCPS]
    fit = Fit(points)
    rows = []
    for i, (name, x, y, lon, lat, source, note) in enumerate(GCPS):
        east, north = fit.error(points[i])
        without = Fit(points[:i] + points[i + 1:]).error(points[i])
        row = {"name": name, "pixel": [x, y], "lonlat": [lon, lat], "error_m": round(math.hypot(east, north)),
               "error_east_m": round(east), "error_north_m": round(north),
               "error_when_left_out_m": round(math.hypot(*without)), "source": source}
        if note:
            row["note"] = note
        rows.append(row)
    left, upper = fit.lonlat(0, 0)
    across, down = fit.lonlat(1, 0), fit.lonlat(0, 1)
    return {
        "map": f"assets/maps/{NAME}.jpg",
        "crs": "EPSG:4326",
        "method": "similarity (one scale, one turn, one shift), least squares",
        "meters_per_pixel": round(fit.meters_per_pixel, 3),
        "top_of_sheet_degrees_east_of_north": round(fit.up_bearing, 2),
        "rms_error_m": round(math.sqrt(sum(math.hypot(*fit.error(p)) ** 2 for p in points) / len(points))),
        "error_note": "error_m: from the point's real place to where the fit puts it. error_when_left_out_m: the same "
                      "when the fit doesn't use that point, a fairer idea of the error elsewhere on the sheet.",
        "pixel_to_lonlat": {"lon": [across[0] - left, down[0] - left, left],
                            "lat": [across[1] - upper, down[1] - upper, upper]},
        "points": rows,
    }


def warp(source: Path, output: Path, overlay: Path) -> list:
    """Write both pictures. Returns the overlay's corners as [[south, west], [north, east]]."""
    import numpy as np
    import rasterio
    from PIL import Image, ImageDraw
    from rasterio.enums import ColorInterp
    from rasterio.transform import Affine, array_bounds
    from rasterio.warp import Resampling, reproject, transform, transform_bounds

    with Image.open(source) as image:
        gray = image.convert("L")
    mask = Image.new("L", gray.size, 0)
    ImageDraw.Draw(mask).polygon(SHEET, fill=255)
    fit = fit_sheet()
    left, upper = fit.lonlat(0, 0)
    across, down = fit.lonlat(1, 0), fit.lonlat(0, 1)
    place = Affine(across[0] - left, down[0] - left, left, across[1] - upper, down[1] - upper, upper)

    def turned(crs):
        """The sheet and its mask, north up, about as sharp as the scan."""
        xs, ys = transform("EPSG:4326", crs, *zip(*(fit.lonlat(x, y) for x, y in SHEET)))
        west, east, south, north = min(xs), max(xs), min(ys), max(ys)
        step = max(east - west, north - south) / 1900
        grid = Affine(step, 0, west, 0, -step, north)
        shape = math.ceil((north - south) / step), math.ceil((east - west) / step)
        bands = []
        for band, how in ((gray, Resampling.cubic), (mask, Resampling.nearest)):
            out = np.zeros(shape, "uint8")
            reproject(np.asarray(band), out, src_transform=place, src_crs="EPSG:4326",
                      dst_transform=grid, dst_crs=crs, resampling=how)
            bands.append(out)
        return grid, bands

    output.parent.mkdir(parents=True, exist_ok=True)
    overlay.parent.mkdir(parents=True, exist_ok=True)
    grid, bands = turned("EPSG:32614")  # meters, so a pixel is square on the ground
    height, width = bands[0].shape
    with rasterio.open(output, "w", driver="GTiff", width=width, height=height, count=2, dtype="uint8",
                       crs="EPSG:32614", transform=grid, compress="deflate", predictor=2, tiled=True) as tif:
        tif.write(np.stack(bands))
        tif.colorinterp = [ColorInterp.gray, ColorInterp.alpha]

    grid, (picture, seen) = turned("EPSG:3857")  # what web maps are drawn in
    Image.merge("LA", [Image.fromarray(picture), Image.fromarray(seen)]).convert("RGBA").save(overlay, quality=50, method=6)
    west, south, east, north = transform_bounds("EPSG:3857", "EPSG:4326", *array_bounds(*picture.shape, grid))
    return [[south, west], [north, east]]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Georeference the 1839 Sandusky Austin map.")
    parser.add_argument("--source", type=Path, default=SOURCE_DEFAULT, help="Path to the source JPG")
    parser.add_argument("--output", type=Path, default=OUTPUT_DEFAULT, help="Path for the georeferenced GeoTIFF")
    parser.add_argument("--overlay", type=Path, default=OVERLAY_DEFAULT, help="Path for the small WebP")
    parser.add_argument("--gcp", type=Path, default=GCP_DEFAULT, help="Path for the points and their errors")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    data = report()
    data["overlay_bounds"] = warp(args.source, args.output, args.overlay)
    args.gcp.parent.mkdir(parents=True, exist_ok=True)
    args.gcp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    for row in data["points"]:
        print(f"{row['error_m']:5d} m  ({row['error_when_left_out_m']:4d} m left out)  {row['name']}")
    print(f"{data['rms_error_m']:5d} m  root mean square; {data['meters_per_pixel']} m per pixel, "
          f"top of the sheet {data['top_of_sheet_degrees_east_of_north']} degrees east of north")


if __name__ == "__main__":
    main()
