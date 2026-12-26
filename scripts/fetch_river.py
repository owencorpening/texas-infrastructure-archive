#!/usr/bin/env python3
"""
Fetch the Colorado River and its lakes around Austin from TxGIO, once, and save
them small as data/geojson/colorado_river_modern.geojson. The maps read that
file, so making them needs no network. Run this only to refresh it:

    .venv/bin/python scripts/fetch_river.py

Two requests, a few seconds apart. Needs shapely (it comes with geopandas).
If the service refuses or answers something else, nothing is written.
"""

import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path

from shapely.geometry import box, mapping, shape
from shapely.ops import linemerge, unary_union

OUT = Path(__file__).resolve().parent.parent / "data/geojson/colorado_river_modern.geojson"
SERVICE = "https://feature.geographic.texas.gov/arcgis/rest/services/Hydrography/Tx_Rivers_Streams_Waterbodies/MapServer"
LAYERS = {  # layer number: what to take from it
    1: ["Colorado River"],
    0: ["Lake Travis", "Lake Austin", "Lady Bird Lake"],
}
AREA = (-97.98, 30.15, -97.63, 30.46)  # a little more than the maps show
THIN = 0.0002  # degrees, about 20 m: one dot of the printed maps
WAIT = 3  # seconds between requests


def ask(layer, names):
    """One layer's features with these names, as GeoJSON features."""
    query = urllib.parse.urlencode({
        "where": "gnis_name IN (%s)" % ",".join(f"'{n}'" for n in names),
        "geometry": ",".join(map(str, AREA)), "geometryType": "esriGeometryEnvelope", "inSR": 4326,
        "outSR": 4326, "outFields": "gnis_name,fdate", "geometryPrecision": 5, "f": "geojson"})
    with urllib.request.urlopen(f"{SERVICE}/{layer}/query?{query}", timeout=60) as answer:
        data = json.loads(answer.read())
    if "error" in data or data.get("type") != "FeatureCollection":
        raise ValueError(f"the service answered: {json.dumps(data.get('error', data))[:300]}")
    if data.get("exceededTransferLimit") or data.get("properties", {}).get("exceededTransferLimit"):
        raise ValueError("the service sent only part of the features")
    return data["features"]


def rounded(value):
    return [rounded(v) for v in value] if isinstance(value, (list, tuple)) else round(value, 5)


def small(features, names, today):
    """One feature for each name: its pieces joined, cut to the area and thinned."""
    result = []
    for name in names:
        found = [f for f in features if f["properties"]["gnis_name"] == name]
        whole = unary_union([shape(f["geometry"]) for f in found])
        if whole.geom_type == "MultiLineString":
            whole = linemerge(whole)
        whole = whole.intersection(box(*AREA)).simplify(THIN)
        if whole.is_empty:
            raise ValueError(f"the service has no {name} in this area")
        surveyed = max(f["properties"]["fdate"] for f in found)
        result.append({"type": "Feature", "properties": {
            "name": name,
            "feature_type": "river" if "Line" in whole.geom_type else "lake",
            "source": "Texas Rivers, Streams & Waterbodies, Texas Geographic Information Office (TxGIO), "
                      "from the USGS National Hydrography Dataset",
            "source_url": SERVICE,
            "source_date": datetime.fromtimestamp(surveyed / 1000, timezone.utc).date().isoformat(),
            "date_fetched": today,
            "license": "CC0 1.0 (public domain)",
            "notes": "The modern course, not the river of 1839. Thinned to about 20 m for small maps.",
        }, "geometry": {**mapping(whole), "coordinates": rounded(mapping(whole)["coordinates"])}})
    return result


def main():
    features = []
    try:
        for number, (layer, names) in enumerate(LAYERS.items()):
            if number:
                time.sleep(WAIT)
            features += small(ask(layer, names), names, date.today().isoformat())
    except (urllib.error.URLError, OSError, ValueError, KeyError) as problem:
        sys.exit(f"Nothing was written: {problem}")
    # One feature a line, so a later fetch shows what changed.
    lines = ",\n".join(json.dumps(f, separators=(",", ":")) for f in features)
    OUT.write_text('{"type":"FeatureCollection","name":"colorado_river_modern","features":[\n' + lines + "\n]}\n", encoding="utf-8")
    print(f"{OUT.name}: {', '.join(f['properties']['name'] for f in features)}, {OUT.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
