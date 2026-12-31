#!/usr/bin/env python3
"""
Fetch the designated route of El Camino Real de los Tejas National Historic Trail from the
National Park Service, once, and save it as data/geojson/el_camino_real_de_los_tejas.geojson.
The maps read that file, so making them needs no network. Run this only to refresh it:

    .venv/bin/python scripts/fetch_camino_real.py

One request. Needs geopandas. The whole trail is kept, one feature for each county, thinned to
about 20 m. If the service refuses or answers something else, nothing is written.
"""

import hashlib
import io
import json
import sys
import tempfile
import urllib.error
import urllib.request
import zipfile
from datetime import date
from pathlib import Path

import geopandas as gpd
from shapely.geometry import mapping
from shapely.ops import linemerge, unary_union

OUT = Path(__file__).resolve().parent.parent / "data/geojson/el_camino_real_de_los_tejas.geojson"
LISTING = "https://catalog.data.gov/dataset/el-camino-real-de-los-tejas-national-historic-trail"
DOWNLOAD = "https://irma.nps.gov/DataStore/DownloadFile/603567?Reference=2238909"  # the listing's only file
TRAIL = "El Camino Real de los Tejas National Historic Trail"
STATES = {"TX": "{} County, Texas", "LA": "{} Parish, Louisiana"}
THIN = 0.0002  # degrees, 22 m at most; the source is drawn at 1:100,000, where that is 0.2 mm


def corners(shape):
    return sum(len(line.coords) for line in getattr(shape, "geoms", [shape]))


def rounded(value):
    return [rounded(v) for v in value] if isinstance(value, (list, tuple)) else round(value, 5)


def by_county(route, today):
    """One feature for each county: its pieces joined and thinned."""
    if route.crs is None or not {"STATE", "COUNTY", "TR_NAME"} <= set(route.columns):
        raise ValueError("the file isn't laid out as expected")
    if not route["TR_NAME"].str.contains("CAMINO REAL DE LOS TEJAS").all():
        raise ValueError("the file holds another trail")
    # NAD83 to WGS84: the two are a meter or two apart, less than this data can show.
    route = route.to_crs("EPSG:4326")
    result = []
    for (state, county), pieces in route.groupby(["STATE", "COUNTY"]):
        whole = unary_union(list(pieces.geometry))
        if whole.geom_type == "MultiLineString":
            whole = linemerge(whole)
        whole = whole.simplify(THIN)
        result.append({"type": "Feature", "properties": {
            "name": f"El Camino Real de los Tejas, {STATES[state].format(county)}",
            "feature_type": "national historic trail",
            "trail": TRAIL,
            "source": "National Park Service, National Trails Intermountain Region, designated route at 1:100,000",
            "source_url": LISTING,
            "download_url": DOWNLOAD,
            "source_date": "2017-03-01",
            "date_fetched": today,
            "license": "Public domain as a work of the U.S. federal government; the listing itself names no license",
            "notes": "The route as designated by Congress, drawn before it was checked on the ground: it doesn't always "
                     "follow the historic road, and isn't meant for scales closer than 1:100,000. Much of it crosses "
                     "private land. Thinned to about 20 m.",
        }, "geometry": {**mapping(whole), "coordinates": rounded(mapping(whole)["coordinates"])}})
    return result


def main():
    try:
        request = urllib.request.Request(DOWNLOAD, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(request, timeout=60) as answer:
            data = answer.read()
        if not data.startswith(b"PK"):
            raise ValueError("the service didn't answer with a zip file")
        with tempfile.TemporaryDirectory() as folder:
            with zipfile.ZipFile(io.BytesIO(data)) as packed:
                packed.extractall(folder)
            shapes = list(Path(folder).rglob("*.shp"))
            if len(shapes) != 1:
                raise ValueError(f"the zip file holds {len(shapes)} shapefiles, not one")
            route = gpd.read_file(shapes[0])
        features = by_county(route, date.today().isoformat())
    except (urllib.error.URLError, OSError, ValueError, KeyError, RuntimeError, zipfile.BadZipFile) as problem:
        sys.exit(f"Nothing was written: {problem}")
    # One feature a line, so a later fetch shows what changed.
    lines = ",\n".join(json.dumps(f, separators=(",", ":")) for f in features)
    OUT.write_text('{"type":"FeatureCollection","name":"el_camino_real_de_los_tejas","features":[\n' + lines + "\n]}\n", encoding="utf-8")
    kept = sum(corners(g) for g in gpd.read_file(OUT).geometry)
    print(f"{OUT.name}: {len(features)} counties, {sum(map(corners, route.geometry)):,} points thinned to {kept:,}, "
          f"{OUT.stat().st_size:,} bytes\nsource file sha256 {hashlib.sha256(data).hexdigest()}")


if __name__ == "__main__":
    main()
