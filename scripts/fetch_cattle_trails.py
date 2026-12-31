#!/usr/bin/env python3
"""
Fetch the four Texas cattle trails, once, and save each in data/geojson/. The maps read those files,
so making them needs no network. Run this only to refresh them:

    .venv/bin/python scripts/fetch_cattle_trails.py

- chisholm_trail.geojson and great_western_trail.geojson: the National Park Service's feasibility study
  routes, one feature for each county and branch
- shawnee_trail.geojson and goodnight_loving_trail.geojson: Bexar County's GIS layers, much rougher,
  one feature for each line they have

Four requests. Needs shapely (it comes with geopandas). Lines are thinned to about 20 m. If any answer
is refused or isn't what is expected, nothing is written.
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

FOLDER = Path(__file__).resolve().parent.parent / "data/geojson"
THIN = 0.0002  # degrees, 22 m at most; every source here is far rougher than that

STUDY = ("https://services1.arcgis.com/fBc8EJBxQRMcHlei/arcgis/rest/services/"
         "NTIR_OTHER_ChisholmGreatWesternNHTFSEA_ln/FeatureServer/0")
STATES = {"TX": "Texas", "OK": "Oklahoma", "KS": "Kansas", "NE": "Nebraska"}
# For each file: the trail's name and years, and what the study calls its pieces, with what goes after the name.
STUDY_TRAILS = {
    "chisholm_trail": ("Chisholm Trail", "cattle drives of about 1867 to 1884", {
        "Chisholm Trail": "", "Chisholm Trail & Western Trail": " (shared with the Western Trail)",
        "Chisholm Trail - Ellsworth Trail": " (Ellsworth Trail)"}),
    "great_western_trail": ("Great Western Trail", "cattle drives from 1874", {
        "Western Trail": "", "Chisholm Trail & Western Trail": " (shared with the Chisholm Trail)"}),
}

COUNTY = "https://services1.arcgis.com/8onVmslF2KXErTHT/arcgis/rest/services/"
ITEM = "https://www.arcgis.com/home/item.html?id="
ROUGH = ("Approximate, and rougher than the Park Service's Chisholm and Great Western lines. {} It shows the general "
         "direction of the trail, not where it ran on the ground.")
# For each file: the layer, what it says about itself, and each line's number of points there, name and note.
COUNTY_TRAILS = {
    "shawnee_trail": {
        "layer": COUNTY + "CattleTrails/FeatureServer/0", "where": "Name LIKE '%Shawnee%'",
        "item": ITEM + "ff3423a753944606aae15c8ffeeb2d67", "source_date": "2020-12-10",
        "trail": "Shawnee Trail, used from the mid-1850s; the drives resumed in 1865 to 1866",
        "traced_from": "Cattle trail map by the National Park Service's Harpers Ferry Center (named by the layer; map not dated there)",
        "license": "The layer calls it public domain as a U.S. government work, and says it is designed for educational use only",
        "lines": {
            2425: ("Shawnee Trail, from the lower Rio Grande to Sedalia, Missouri",
                   "Checked against today's towns, it passes about 2 km from Waco, 36 km from Dallas and 3 km from Sedalia."),
            676: ("Shawnee Trail, branch to St. Louis, Missouri", "This branch is close to a straight line."),
            2: ("Shawnee Trail, branch to Kansas City, Missouri", "This branch is one straight line between two points."),
        }},
    "goodnight_loving_trail": {
        "layer": COUNTY + "GoodnightLovingTrail2_8555598858a844a795f5065c5406fcdb/FeatureServer/0", "where": "1=1",
        "item": ITEM + "c5d7da55eb3a4152ad04428f6beb4f93", "source_date": "2020-11-19",
        "trail": "Goodnight-Loving Trail, cattle drives from 1866",
        "traced_from": "Not stated by the layer",
        "license": "None named; the layer says it was created for educational purposes only",
        "lines": {
            42: ("Goodnight-Loving Trail, from Fort Belknap, Texas, through New Mexico and Colorado to Wyoming",
                 "It has only 42 points for about 1,800 km. Checked against known places, it passes 3 to 8 km from Fort Belknap, "
                 "Fort Sumner, Pueblo, Denver and Cheyenne, but about 29 km from Horsehead Crossing on the Pecos."),
        }},
}


def ask(layer, where, fields):
    """A layer's lines, as GeoJSON features."""
    query = urllib.parse.urlencode({"where": where, "outSR": 4326, "outFields": fields, "f": "geojson"})
    with urllib.request.urlopen(f"{layer}/query?{query}", timeout=60) as answer:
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


def feature(properties, line):
    drawn = mapping(line.simplify(THIN))
    return {"type": "Feature", "properties": properties, "geometry": {**drawn, "coordinates": rounded(drawn["coordinates"])}}


def by_county(pieces, today, name, years, kinds):
    """One feature for each county and branch: its pieces joined and thinned."""
    groups = {}
    for piece in pieces:
        known = piece["properties"]
        if known["TRNAME"] not in kinds:
            raise ValueError(f"unknown trail {known['TRNAME']!r}")
        branch = known["TRALTNAME"] if known["TRALTNAME"] not in (None, "", "None") else ""
        groups.setdefault((STATES[known["STATE"]], known["COUNTY"], known["TRNAME"], branch), []).append(piece)
    result = []
    for (state, county, kind, branch), found in sorted(groups.items()):
        whole = unary_union([shape(p["geometry"]) for p in found])
        if whole.geom_type == "MultiLineString":
            whole = linemerge(whole)
        result.append(feature({
            "name": f"{name}{kinds[kind]}{f' ({branch})' if branch else ''}, {county}, {state}",
            "feature_type": "cattle trail",
            "trail": f"{name}, {years}",
            "source": "National Park Service, National Trails, Chisholm and Great Western National Historic Trail "
                      "Feasibility Study routes",
            "source_url": "https://catalog.data.gov/dataset/chisholm-and-western-national-historic-trail-feasibility-study-routes",
            "download_url": STUDY,
            "source_date": "2019-06-17",
            "date_fetched": today,
            "source_scale": "1:975,744",
            "traced_from": "; ".join(sorted({p["properties"]["MAPSOURCE"] or "Not stated" for p in found})),
            "license": "Public domain as a work of the U.S. federal government; the listing itself names no license",
            "notes": "Approximate. The Park Service drew it at about 1:975,744, where 1 mm on the map is about 1 km on the "
                     "ground, before anyone checked it on site, and tested no positions. Herds also spread out and "
                     "changed course. It shows which way the trail went, not which road or field it crossed.",
        }, whole))
    return result


def by_line(pieces, today, about):
    """One feature for each line of a county layer. A line that changed there needs a new look first."""
    found = {corners(shape(p["geometry"])): shape(p["geometry"]) for p in pieces}
    if sorted(found) != sorted(about["lines"]) or len(pieces) != len(found):
        raise ValueError(f"{about['layer']} has changed; check its lines and update COUNTY_TRAILS")
    return [feature({
        "name": name,
        "feature_type": "cattle trail",
        "trail": about["trail"],
        "source": "Bexar County, Texas, GIS (public ArcGIS layer)",
        "source_url": about["item"],
        "download_url": about["layer"],
        "source_date": about["source_date"],
        "date_fetched": today,
        "source_scale": "Not stated by the layer",
        "traced_from": about["traced_from"],
        "license": about["license"],
        "notes": ROUGH.format(note),
    }, found[points]) for points, (name, note) in about["lines"].items()]


def main():
    today = date.today().isoformat()
    made = {}
    try:
        for file, (name, years, kinds) in STUDY_TRAILS.items():
            pieces = ask(STUDY, " OR ".join(f"TRNAME='{kind}'" for kind in kinds), "TRNAME,TRALTNAME,COUNTY,STATE,MAPSOURCE")
            made[file] = pieces, by_county(pieces, today, name, years, kinds)
        for file, about in COUNTY_TRAILS.items():
            pieces = ask(about["layer"], about["where"], "*")
            made[file] = pieces, by_line(pieces, today, about)
    except (urllib.error.URLError, OSError, ValueError, KeyError) as problem:
        sys.exit(f"Nothing was written: {problem}")
    for file, (pieces, features) in made.items():
        out = FOLDER / f"{file}.geojson"
        # One feature a line, so a later fetch shows what changed.
        lines = ",\n".join(json.dumps(f, separators=(",", ":")) for f in features)
        out.write_text(f'{{"type":"FeatureCollection","name":"{file}","features":[\n{lines}\n]}}\n', encoding="utf-8")
        before, after = (sum(corners(shape(f["geometry"])) for f in group) for group in (pieces, features))
        print(f"{out.name}: {len(features)} features from {len(pieces)} pieces, {before:,} points thinned to {after:,}, "
              f"{out.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
