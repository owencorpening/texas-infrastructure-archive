#!/usr/bin/env python3
"""Georeference the 1839 Sandusky Austin map with starter GCPs.

This script applies a simple GDAL GCP workflow:
1. Attach ground control points to the source raster.
2. Warp the raster into a georeferenced GeoTIFF.

The pixel coordinates below are starter placements derived from the known
layout of the sheet. Refine them in QGIS if you need tighter alignment.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from osgeo import gdal


SOURCE_DEFAULT = Path("/home/owen/dev/texas-infrastructure-archive/assets/maps/18390000_austin_sandusky_city-and-vicinity.jpg")
OUTPUT_DEFAULT = Path("/home/owen/dev/texas-infrastructure-archive/outputs/georeferenced/18390000_austin_sandusky_city-and-vicinity_georef.tif")


def build_gcps() -> list[gdal.GCP]:
    """Build starter GCPs for the Sandusky sheet.

    The pixel coordinates are approximate image-space anchors for the major
    downtown control points. Use QGIS to refine them before final publishing.
    """

    gcp_specs = [
        # Shoal Creek / Colorado River
        (430.0, 1180.0, -97.7558, 30.2695),
        # Waller Creek / Colorado River
        (650.0, 1195.0, -97.7375, 30.2658),
        # Barton Springs / Barton's House
        (380.0, 1420.0, -97.7721, 30.2642),
        # Capitol Square
        (840.0, 830.0, -97.7398, 30.2756),
        # Pilot Knob corridor check point
        (1125.0, 1540.0, -97.6800, 30.1600),
    ]

    gcps: list[gdal.GCP] = []
    for pixel_x, pixel_y, lon, lat in gcp_specs:
        gcps.append(gdal.GCP(lon, lat, 0.0, pixel_x, pixel_y))
    return gcps


def georeference(source: Path, output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)

    src_ds = gdal.Open(str(source))
    if src_ds is None:
        raise RuntimeError(f"Unable to open source raster: {source}")

    gcps = build_gcps()

    # Attach the GCPs in a VRT so the warp step can transform them.
    vrt_path = "/vsimem/sandusky_gcps.vrt"
    vrt_ds = gdal.Translate(
        vrt_path,
        src_ds,
        GCPs=gcps,
        outputSRS="EPSG:4326",
    )
    if vrt_ds is None:
        raise RuntimeError("GDAL Translate failed while attaching GCPs.")

    warp_options = gdal.WarpOptions(
        dstSRS="EPSG:4326",
        format="GTiff",
        resampleAlg="cubic",
        tps=True,
        multithread=True,
    )
    warped = gdal.Warp(str(output), vrt_ds, options=warp_options)
    if warped is None:
        raise RuntimeError("GDAL Warp failed while writing the georeferenced raster.")

    warped = None
    vrt_ds = None
    src_ds = None
    gdal.Unlink(vrt_path)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Georeference the Sandusky Austin map using GDAL.")
    parser.add_argument("--source", type=Path, default=SOURCE_DEFAULT, help="Path to the source JPG")
    parser.add_argument("--output", type=Path, default=OUTPUT_DEFAULT, help="Path for the georeferenced GeoTIFF")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    georeference(args.source, args.output)


if __name__ == "__main__":
    main()
