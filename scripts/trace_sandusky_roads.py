#!/usr/bin/env python3
"""Put the roads traced on the 1839 Sandusky map on today's coordinates.

    python3 scripts/trace_sandusky_roads.py

Writes data/geojson/1839_austin_trails.geojson. The traces are pixels on the scan, so when
the fit in georeference_sandusky.py changes, running this again moves the roads with it.
Plain Python, nothing to install.
"""

from __future__ import annotations

import json

from georeference_sandusky import REPO, fit_sheet

OUT = REPO / "data/geojson/1839_austin_trails.geojson"
MAP_SOURCE = "City of Austin and Vicinity (1839)"
PLACE = "Positions on this sheet are off by about 400 m on average, up to 800 m."

# The dotted lines on the sheet, each from the town outward.
ROADS = [
    ({
        "name": "Road to Pilot Knob",
        "map_label": "To Pilot Knob",
        "confidence": "High that the map shows it and names it. Medium for the modern road.",
        "historical_alignment": "Roughly Burnet Road north of about 45th Street",
        "notes": "Leaves the north side of town, passes College Grove and runs north off the sheet. So this is not the "
                 "Pilot Knob southeast of Austin; there is another about 54 km north, but the map doesn't say which it means. "
                 + PLACE,
    }, [(532, 946), (504, 912), (456, 874), (434, 842), (428, 812), (412, 782), (366, 740), (346, 704), (332, 666),
        (310, 628), (280, 554), (276, 539), (260, 497), (243, 453), (233, 410), (216, 362), (215, 345), (192, 300),
        (185, 275), (188, 253), (169, 198), (170, 160), (166, 117), (158, 65)]),
    ({
        "name": "Road to Nashville",
        "map_label": "To Nashville",
        "confidence": "High that the map shows it and names it. No modern road is close enough along its length to name.",
        "historical_context": "Townsite departure route heading northeast",
        "notes": "Leaves the north side of town, crosses Waller Creek and runs northeast off the sheet. " + PLACE,
    }, [(565, 927), (560, 868), (554, 816), (557, 740), (560, 694), (574, 640), (582, 560), (586, 480), (588, 437),
        (595, 360), (602, 302), (613, 268), (609, 247), (610, 230), (628, 188), (629, 167), (645, 128), (667, 92),
        (679, 63)]),
    ({
        "name": "Unlabeled road east",
        "map_label": None,
        "confidence": "High that the map shows it; it has no label. Medium for the modern road, and only for the western half.",
        "historical_alignment": "Roughly East 7th Street for the first 2.5 km; nothing certain beyond",
        "notes": "Leaves the east side of town and crosses the prairie north of the river to the edge of the sheet. " + PLACE,
    }, [(746, 1024), (758, 1018), (775, 1016), (810, 1014), (880, 1018), (940, 1007), (1025, 996), (1085, 975),
        (1130, 947), (1160, 922), (1200, 905), (1255, 885), (1290, 864), (1350, 847), (1400, 839), (1440, 834)]),
    ({
        "name": "Unlabeled road southwest",
        "map_label": None,
        "confidence": "High that the map shows it; it has no label. Its crossing of the river is drawn faintly. "
                      "No modern road is close enough along its length to name.",
        "historical_context": "Ends at the house the map labels \"Barton's\", near today's Barton Springs",
        "notes": "Leaves the southwest corner of town, follows the north bank, crosses the river at the rapids by way "
                 "of an island, and loops south of a line of hills. " + PLACE,
    }, [(552, 1167), (548, 1174), (550, 1182), (557, 1193), (557, 1203), (550, 1213), (542, 1223), (530, 1228),
        (510, 1232), (480, 1234), (471, 1237), (467, 1245), (466, 1255), (455, 1261), (444, 1263), (440, 1272),
        (440, 1285), (433, 1310), (413, 1333), (380, 1348), (355, 1353), (352, 1358), (351, 1378), (330, 1386),
        (311, 1403), (284, 1418), (265, 1420), (255, 1418), (244, 1403), (227, 1397), (224, 1387), (215, 1376),
        (218, 1362), (218, 1341)]),
]


def collection() -> dict:
    fit = fit_sheet()
    return {"type": "FeatureCollection", "name": "1839_austin_trails", "features": [
        {"type": "Feature",
         "properties": {"name": props["name"], "feature_type": "historic_trail", "era": "Republic of Texas",
                        "map_source": MAP_SOURCE, **{k: v for k, v in props.items() if k != "name"}},
         "geometry": {"type": "LineString",
                      "coordinates": [[round(v, 5) for v in fit.lonlat(x, y)] for x, y in trace]}}
        for props, trace in ROADS]}


if __name__ == "__main__":
    OUT.write_text(json.dumps(collection(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(ROADS)} roads written to {OUT}")
