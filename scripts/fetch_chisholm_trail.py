#!/usr/bin/env python3
"""
Fetch the Texas part of the Chisholm Trail from the National Park Service's feasibility study
routes, once, and save it as data/geojson/chisholm_trail.geojson. The maps read that file, so
making them needs no network. Run this only to refresh it:

    .venv/bin/python scripts/fetch_chisholm_trail.py

One request. Needs shapely (it comes with geopandas). One feature for each county and branch,
thinned to about 20 m. If the service refuses or answers something else, nothing is written.
"""

import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

from shapely.geometry import mapping, shape
from shapely.ops import linemerge, unary_union

OUT = Path(__file__).resolve().parent.parent / "data/geojson/chisholm_trail.geojson"
SERVICE = ("https://services1.arcgis.com/fBc8EJBxQRMcHlei/arcgis/rest/services/"
           "NTIR_OTHER_ChisholmGreatWesternNHTFSEA_ln/FeatureServer/0")
LISTING = "https://catalog.data.gov/dataset/chisholm-and-western-national-historic-trail-feasibility-study-routes"
# What the service calls each trail, and what goes after "Chisholm Trail" in the feature's name.
TRAILS = {"Chisholm Trail": "", "Chisholm Trail & Western Trail": " (shared with the Western Trail)"}
THIN = 0.0002  # degrees, 22 m at most; the source is for scales of 1:975,744 and smaller


def ask():
    """The trail's pieces in Texas, as GeoJSON features."""
    query = urllib.parse.urlencode({"where": "STATE='TX' AND TRNAME LIKE '%Chisholm%'", "outSR": 4326,
                                    "outFields": "TRNAME,TRALTNAME,COUNTY,MAPSOURCE", "f": "geojson"})
    with urllib.request.urlopen(f"{SERVICE}/query?{query}", timeout=60) as answer:
        data = json.loads(answer.read())
    if "error" in data or data.get("type") != "FeatureCollection" or not data.get("features"):
        raise ValueError(f"the service answered: {json.dumps(data.get('error', data))[:300]}")
    if data.get("exceededTransferLimit") or data.get("properties", {}).get("exceededTransferLimit"):
        raise ValueError("the service sent only part of the features")
    return data["features"]


def corners(line):
    return sum(len(part.coords) for part in getattr(line, "geoms", [line]))


def rounded(value):
    return [rounded(v) for v in value] if isinstance(value, (list, tuple)) else round(value, 5)


def by_county(pieces, today):
    """One feature for each county and branch: its pieces joined and thinned."""
    groups = {}
    for piece in pieces:
        known = piece["properties"]
        if known["TRNAME"] not in TRAILS:
            raise ValueError(f"unknown trail {known['TRNAME']!r}")
        branch = known["TRALTNAME"] if known["TRALTNAME"] not in (None, "", "None") else ""
        groups.setdefault((known["COUNTY"], known["TRNAME"], branch), []).append(piece)
    result = []
    for (county, trail, branch), found in sorted(groups.items()):
        whole = unary_union([shape(p["geometry"]) for p in found])
        if whole.geom_type == "MultiLineString":
            whole = linemerge(whole)
        whole = whole.simplify(THIN)
        result.append({"type": "Feature", "properties": {
            "name": f"Chisholm Trail{TRAILS[trail]}{f' ({branch})' if branch else ''}, {county}, Texas",
            "feature_type": "cattle trail",
            "trail": "Chisholm Trail, cattle drives of about 1867 to 1884",
            "source": "National Park Service, National Trails, Chisholm and Great Western National Historic Trail "
                      "Feasibility Study routes",
            "source_url": LISTING,
            "download_url": SERVICE,
            "source_date": "2019-06-17",
            "date_fetched": today,
            "source_scale": "1:975,744",
            "traced_from": "; ".join(sorted({p["properties"]["MAPSOURCE"] for p in found})),
            "license": "Public domain as a work of the U.S. federal government; the listing itself names no license",
            "notes": "Approximate. The Park Service drew it at about 1:975,744, where 1 mm on the map is about 1 km on the "
                     "ground, before anyone checked it on site, and tested no positions. Herds also spread out and "
                     "changed course. It shows which way the trail went, not which road or field it crossed.",
        }, "geometry": {**mapping(whole), "coordinates": rounded(mapping(whole)["coordinates"])}})
    return result


def main():
    try:
        pieces = ask()
        features = by_county(pieces, date.today().isoformat())
    except (urllib.error.URLError, OSError, ValueError, KeyError) as problem:
        sys.exit(f"Nothing was written: {problem}")
    # One feature a line, so a later fetch shows what changed.
    lines = ",\n".join(json.dumps(f, separators=(",", ":")) for f in features)
    OUT.write_text('{"type":"FeatureCollection","name":"chisholm_trail","features":[\n' + lines + "\n]}\n", encoding="utf-8")
    before, after = (sum(corners(shape(f["geometry"])) for f in group) for group in (pieces, features))
    print(f"{OUT.name}: {len(features)} features from {len(pieces)} pieces, {before:,} points thinned to {after:,}, "
          f"{OUT.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
