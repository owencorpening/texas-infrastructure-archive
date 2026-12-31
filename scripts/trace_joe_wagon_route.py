#!/usr/bin/env python3
"""
Trace the wagon trip Joe told Owen about, along the roads on US Geological Survey maps of 1894 to 1910,
and save it as data/geojson/joe_family_wagon_route.geojson. The maps read that file, so making them needs
no network. Run this only to trace it again:

    .venv/bin/python scripts/trace_joe_wagon_route.py

Downloads five map sheets (about 40 MB) to a temporary folder. Needs rasterio, scipy, geopandas and
pdftoppm (poppler-utils), and about 2 GB of memory. The sheets carry their own coordinates. The points
in LEGS were picked by eye on the sheets; between them the line follows the printed road, by the cheapest
path over dark ink. Nothing is written if a sheet can't be read.
"""

import json
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import geopandas as gpd
import numpy as np
from PIL import Image
from rasterio.crs import CRS
from rasterio.transform import Affine, from_origin
from rasterio.warp import Resampling, reproject
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from shapely.geometry import LineString

OUT = Path(__file__).resolve().parent.parent / "data/geojson/joe_family_wagon_route.geojson"
SHEETS = "https://prd-tnm.s3.amazonaws.com/StagedProducts/Maps/HistoricalTopo/PDF/TX/125000/TX_{}_125000_geo.pdf"
# Each sheet's file, and the half-degree square it covers: west, south, east, north.
SQUARES = {
    "Flatonia_123969_1901": (-97.5, 29.5, -97, 30), "Bastrop_105763_1904": (-97.5, 30, -97, 30.5),
    "Austin_108170_1910": (-98, 30, -97.5, 30.5), "Blanco_106424_1894": (-98.5, 30, -98, 30.5),
    "Fredericksburg_123995_1894": (-99, 30, -98.5, 30.5),
}
WEST, NORTH, EAST, SOUTH = -98.96, 30.42, -97.18, 29.86  # the strip the sheets are joined in
STEP = 0.0001  # degrees a pixel, about 10 m
SHAPE = (round((NORTH - SOUTH) / STEP), round((EAST - WEST) / STEP))
THIN = 0.0002  # degrees, 22 m at most

STRAIGHT = None  # go straight to the next point: over a bridge, or along a dashed lane the ink search loses
LEGS = {
    "Rosanky to Austin": [
        (-97.2942, 29.9284), (-97.2955, 29.9489), (-97.2947, 29.9610), (-97.3016, 29.9852), (-97.3019, 29.9997),
        (-97.2979, 30.0245), (-97.2995, 30.0295), (-97.2973, 30.0332), (-97.3077, 30.0377), (-97.3200, 30.0391),
        (-97.3291, 30.0386), (-97.3341, 30.0427), (-97.3441, 30.0514), (-97.3464, 30.0555), (-97.3457, 30.0618),
        STRAIGHT, (-97.3445, 30.0670), STRAIGHT, (-97.3516, 30.0752), (-97.3500, 30.0777), (-97.3523, 30.0905),
        (-97.3573, 30.0905), (-97.3673, 30.0886), (-97.3723, 30.0927), (-97.3846, 30.0969), (-97.4015, 30.1020),
        (-97.4154, 30.1092), (-97.4323, 30.1095), (-97.4328, 30.1289), (-97.4600, 30.1338), (-97.4831, 30.1531),
        (-97.4992, 30.1618), (-97.5273, 30.1755), (-97.5373, 30.1827), (-97.5760, 30.1898), (-97.5964, 30.1858),
        (-97.6200, 30.1864), (-97.6455, 30.1855), (-97.6458, 30.1936), (-97.6582, 30.2036), (-97.6745, 30.2200),
        (-97.6887, 30.2436), (-97.6904, 30.2462), (-97.6971, 30.2492), (-97.6971, 30.2521), (-97.7133, 30.2571),
        (-97.7400, 30.2633), (-97.7442, 30.2627),
    ],
    "Austin to Oak Hill": [
        (-97.7442, 30.2627), STRAIGHT, (-97.7462, 30.2588), (-97.7638, 30.2487), (-97.7750, 30.2475),
        (-97.7892, 30.2383), (-97.7992, 30.2321), (-97.7960, 30.2318), (-97.8382, 30.2367), (-97.8555, 30.2360),
    ],
    "Oak Hill to Dripping Springs": [
        (-97.8555, 30.2360), (-97.8662, 30.2342), (-97.8727, 30.2319), (-97.8762, 30.2281), (-97.8896, 30.2250),
        (-97.9019, 30.2281), (-97.9158, 30.2327), (-97.9235, 30.2327), (-97.9412, 30.2273), (-97.9450, 30.2231),
        (-97.9515, 30.2223), (-97.9673, 30.2155), (-97.9873, 30.2055), (-97.9973, 30.1973), (-98.0007, 30.1974),
        (-98.0179, 30.1947), (-98.0495, 30.1942), (-98.0670, 30.1916), (-98.0884, 30.1919),
    ],
    "Dripping Springs to Johnson City": [
        (-98.0884, 30.1919), (-98.0968, 30.1991), (-98.1047, 30.2026), (-98.1179, 30.2065), (-98.1372, 30.2079),
        (-98.1477, 30.2067), (-98.1670, 30.1974), (-98.1819, 30.1961), (-98.1986, 30.2000), (-98.2118, 30.1933),
        (-98.2337, 30.1956), (-98.2591, 30.1933), (-98.2919, 30.1930), (-98.3182, 30.2040), (-98.3340, 30.2123),
        (-98.3832, 30.2172), (-98.3814, 30.2277), (-98.3835, 30.2400), (-98.3840, 30.2646), (-98.3875, 30.2733),
        (-98.3981, 30.2786),
    ],
    "Johnson City to Fredericksburg": [
        (-98.3981, 30.2786), (-98.4147, 30.2765), (-98.4428, 30.2716), (-98.4551, 30.2663), (-98.4691, 30.2654),
        (-98.4849, 30.2663), (-98.4998, 30.2616), (-98.5008, 30.2632), (-98.5138, 30.2613), (-98.5275, 30.2605),
        (-98.5338, 30.2488), (-98.6200, 30.2300), (-98.6400, 30.2237), (-98.6575, 30.2263), (-98.6750, 30.2188),
        (-98.7250, 30.2100), (-98.7500, 30.2100), (-98.8225, 30.2075), (-98.8425, 30.2200), (-98.8488, 30.2375),
        (-98.8625, 30.2450), (-98.8750, 30.2525),
    ],
}
MAPS = {
    "Rosanky to Austin": "Flatonia 1901, Bastrop 1904 and Austin 1910",
    "Austin to Oak Hill": "Austin 1910",
    "Oak Hill to Dripping Springs": "Austin 1910 and Blanco 1894",
    "Dripping Springs to Johnson City": "Blanco 1894",
    "Johnson City to Fredericksburg": "Blanco 1894 and Fredericksburg 1894",
}
CONFIDENCE = {
    "Rosanky to Austin": "Low for which roads they took. Joe gave the places, not the roads. This is the most direct mapped way "
                         "to the old Bastrop road, which it joins just west of Bastrop and follows through Garfield, Del Valle "
                         "and Montopolis. One stretch southwest of Bastrop is only a dashed lane on the map, and the streets "
                         "inside Austin are a guess.",
    "Austin to Oak Hill": "Medium. It is the mapped road from the Congress Avenue bridge to Oak Hill; the first streets south of the "
                          "river are a guess.",
    "Oak Hill to Dripping Springs": "Medium. It is the shortest of several mapped roads, by Cedar Valley.",
    "Dripping Springs to Johnson City": "Medium. The map shows one main road west, then the Blanco road north into Johnson City.",
    "Johnson City to Fredericksburg": "Medium. It is the mapped road along the south side of the Pedernales, by Stonewall.",
}


def sheet(name, folder):
    """One map sheet on today's coordinates, cut to its own square, and its place in the strip (rows, columns)."""
    pdf = Path(folder) / f"{name}.pdf"
    with urllib.request.urlopen(SHEETS.format(name), timeout=90) as answer:
        pdf.write_bytes(answer.read())
    subprocess.run(["pdftoppm", "-r", "300", "-singlefile", "-png", str(pdf), str(pdf.with_suffix(""))], check=True)
    data = pdf.read_bytes()
    start = data.index(b"/LGIDict[")
    about = data[start:start + 6000].decode("latin1")

    def known(key):
        return re.search(rf"/{key}\((.*?)\)", about)[1]
    if (known("Datum"), known("ProjectionType")) != ("NAS-E", "PH"):
        raise ValueError(f"{name} has another datum or projection")
    a, b, c, d, e, f = (float(n) for n in re.findall(r"\((.*?)\)", re.search(r"/CTM\[(.*?)\]", about)[1]))
    height = float(re.search(rb"/MediaBox\[0 0 [\d.]+ ([\d.]+)\]", data)[1])
    crs = CRS.from_string(f"+proj=poly +lat_0={known('OriginLatitude')} +lon_0={known('CentralMeridian')} "
                          f"+x_0={known('FalseEasting')} +y_0={known('FalseNorthing')} +datum=NAD27 +units=m")
    with Image.open(pdf.with_suffix(".png")) as picture:
        pixels = np.moveaxis(np.asarray(picture.convert("RGB")), 2, 0)
    west, south, east, north = SQUARES[name]
    rows = slice(max(0, round((NORTH - north) / STEP)), min(SHAPE[0], round((NORTH - south) / STEP)))
    columns = slice(max(0, round((west - WEST) / STEP)), min(SHAPE[1], round((east - WEST) / STEP)))
    drawn = np.full((3, rows.stop - rows.start, columns.stop - columns.start), 255, "uint8")
    reproject(pixels, drawn, src_transform=Affine(a, c, e, b, d, f) * Affine(72 / 300, 0, 0, 0, -72 / 300, height), src_crs=crs,
              dst_transform=from_origin(WEST + columns.start * STEP, NORTH - rows.start * STEP, STEP, STEP),
              dst_crs="EPSG:4326", resampling=Resampling.bilinear, init_dest_nodata=False)
    return drawn, rows, columns


def cost_of(strip):
    """What a pixel costs to cross: 1 on black ink, 41 on paper, contour lines in between, water as paper."""
    red, green, blue = strip.astype("int16")
    cost = (1 + 40 * np.clip((strip.max(0).astype("float32") - 95) / 90, 0, 1)).astype("float32")
    cost[(green - red > 6) | (blue - red > 6)] = 41
    return cost


def nearest_ink(cost, point, reach=7):
    x, y = round((point[0] - WEST) / STEP), round((NORTH - point[1]) / STEP)
    near = cost[y - reach:y + reach + 1, x - reach:x + reach + 1]
    away = np.hypot(*np.mgrid[-reach:reach + 1, -reach:reach + 1])
    j, i = np.unravel_index((near + 0.15 * away).argmin(), near.shape)
    return x - reach + int(i), y - reach + int(j)


def follow(cost, start, end, margin=90):
    """The cheapest way over the ink between two pixels."""
    left, top = min(start[0], end[0]) - margin, min(start[1], end[1]) - margin
    part = cost[top:max(start[1], end[1]) + margin, left:max(start[0], end[0]) + margin]
    height, width = part.shape
    number = np.arange(height * width).reshape(height, width)
    rows, columns, prices = [], [], []
    for dy, dx in ((0, 1), (1, 0), (1, 1), (1, -1)):
        one = number[:height - dy, max(0, -dx):width - max(0, dx)].ravel()
        other = number[dy:, max(0, dx):width - max(0, -dx)].ravel()
        rows.append(one)
        columns.append(other)
        prices.append((part.ravel()[one] + part.ravel()[other]) / 2 * np.hypot(dx, dy))
    graph = coo_matrix((np.concatenate(prices), (np.concatenate(rows), np.concatenate(columns))),
                       shape=(height * width,) * 2).tocsr()
    first, last = number[start[1] - top, start[0] - left], number[end[1] - top, end[0] - left]
    before = dijkstra(graph, directed=False, indices=first, return_predecessors=True)[1]
    way = [last]
    while way[-1] != first:
        way.append(before[way[-1]])
    return [(int(n % width) + left, int(n // width) + top) for n in reversed(way)]


def without_spurs(line, near=3, longest=260):
    """The line without out-and-back spurs: where it comes back beside itself, the part between is cut."""
    clean, at = [], {}
    for x, y in line:
        beside = ((x + i, y + j) for i in range(-near, near + 1) for j in range(-near, near + 1))
        back = min((at[p] for p in beside if p in at and at[p] < len(clean) and clean[at[p]] == p
                    and len(clean) - at[p] < longest), default=None)
        if back is not None and len(clean) - back > 12:
            clean = clean[:back + 1]
        at[(x, y)] = len(clean)
        clean.append((x, y))
    return clean


def trace(cost, points):
    line, straight = [], False
    for point in points:
        if point is STRAIGHT:
            straight = True
            continue
        here = nearest_ink(cost, point)
        line += [here] if straight or not line else follow(cost, line[-1], here)[1:]
        straight = False
    return LineString([(WEST + x * STEP, NORTH - y * STEP) for x, y in without_spurs(line)]).simplify(THIN)


def features(lines):
    miles = gpd.GeoSeries(list(lines.values()), crs="EPSG:4326").to_crs("EPSG:32614").length / 1609.344
    total = round(miles.sum())
    length = (f"About {total} miles in all (" + " + ".join(f"{m:.1f}" for m in miles) + f"). At 20 miles a day: "
              f"{total} / 20 = {total / 20:.1f} days. At 15 miles a day: {total} / 15 = {total / 15:.1f} days.")
    return [{"type": "Feature", "properties": {
        "name": f"Wagon trip to Fredericksburg: {leg}",
        "feature_type": "family wagon route",
        "story": "Joe's father's family went from the Bastrop area, near Rosanky, to Austin, then west through Oak Hill, "
                 "Dripping Springs and Johnson City to Fredericksburg, by mule-drawn wagon.",
        "miles": round(float(far), 1),
        "trip_length": length,
        "source": "Joe, oral history with Owen Corpening",
        "line_source": f"U.S. Geological Survey, 1:125,000 topographic maps: {MAPS[leg]}",
        "line_source_url": "https://ngmdb.usgs.gov/topoview/",
        "line_license": "Public domain as a work of the U.S. federal government",
        "confidence": CONFIDENCE[leg],
        "notes": "Approximate. Joe gave the places; the line between them is the most likely road on maps of the time.",
    }, "geometry": {"type": "LineString", "coordinates": [[round(x, 5), round(y, 5)] for x, y in line.coords]}}
        for (leg, line), far in zip(lines.items(), miles)]


def main():
    strip = np.full((3, *SHAPE), 255, "uint8")
    try:
        with tempfile.TemporaryDirectory() as folder, ThreadPoolExecutor(3) as pool:
            for drawn, rows, columns in pool.map(lambda name: sheet(name, folder), SQUARES):
                strip[:, rows, columns] = drawn
    except (urllib.error.URLError, OSError, ValueError, TypeError, subprocess.CalledProcessError) as problem:
        sys.exit(f"Nothing was written: {problem}")
    cost = cost_of(strip)
    made = features({leg: trace(cost, points) for leg, points in LEGS.items()})
    lines = ",\n".join(json.dumps(f, separators=(",", ":")) for f in made)
    OUT.write_text(f'{{"type":"FeatureCollection","name":"joe_family_wagon_route","features":[\n{lines}\n]}}\n', encoding="utf-8")
    print(f"{OUT.name}: {len(made)} legs. {made[0]['properties']['trip_length']}")


if __name__ == "__main__":
    main()
