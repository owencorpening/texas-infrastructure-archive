#!/usr/bin/env python3
"""
Write data/geojson/houston_historic_roads.geojson, old Houston roads with where each came from:

    .venv/bin/python scripts/make_houston_roads.py

The points in TRACED were picked by eye on U.S. Geological Survey maps of 1915 and 1922, warped with the coordinates
the maps carry. The other stretches follow today's street, downloaded from the Census Bureau. Needs shapely.
"""

import json
import urllib.parse
import urllib.request
from pathlib import Path

from shapely.geometry import LineString, MultiLineString, box, mapping, shape
from shapely.ops import linemerge, unary_union

OUT = Path(__file__).resolve().parent.parent / "data/geojson/houston_historic_roads.geojson"
CENSUS = "https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/Transportation/MapServer"
SURVEY = "https://prd-tnm.s3.amazonaws.com/StagedProducts/Maps/HistoricalTopo/PDF/TX/"
BELLAIRE = SURVEY + "24000/TX_Bellaire_123766_1915_24000_geo.pdf"
HEIGHTS = SURVEY + "24000/TX_Houston%20Heights_128179_1915_24000_geo.pdf"
PARK_PLACE = SURVEY + "24000/TX_Park%20Place_128193_1915_24000_geo.pdf"
HEIGHTS_1922 = SURVEY + "31680/TX_Houston%20Heights_128324_1922_31680_geo.pdf"

TRACED = {
    "san felipe": [(-95.46133, 29.74647), (-95.45613, 29.74653), (-95.44833, 29.74647), (-95.442, 29.74653),
                   (-95.43367, 29.74713), (-95.42567, 29.7476), (-95.42233, 29.7478), (-95.419, 29.74833),
                   (-95.413, 29.7488)],
    "san felipe jog": [(-95.413, 29.7488), (-95.4108, 29.74904), (-95.4108, 29.7548), (-95.40864, 29.7556),
                       (-95.4088, 29.7572)],
    "westheimer": [(-95.59259, 29.73628), (-95.56017, 29.73655), (-95.52569, 29.73724), (-95.50086, 29.73752),
                   (-95.482, 29.73767), (-95.47433, 29.7378), (-95.467, 29.73787), (-95.467, 29.74047),
                   (-95.46133, 29.74087), (-95.44833, 29.74147), (-95.43433, 29.74173), (-95.424, 29.74193),
                   (-95.419, 29.7422), (-95.41313, 29.74233)],
    "hempstead": [(-95.5419, 29.86), (-95.52476, 29.8481), (-95.50429, 29.83305), (-95.4919, 29.82429),
                  (-95.48095, 29.81667), (-95.47095, 29.80905), (-95.46, 29.80076), (-95.44667, 29.7919),
                  (-95.4362, 29.7838)],
    "washington": [(-95.4362, 29.7838), (-95.437, 29.7824), (-95.43, 29.77832), (-95.4294, 29.77828),
                   (-95.4264, 29.7746), (-95.422, 29.77088), (-95.4176, 29.7704), (-95.4136, 29.77036),
                   (-95.4094, 29.77032)],
    "katy": [(-95.625, 29.785), (-95.55, 29.78448), (-95.51381, 29.78429), (-95.49, 29.7841), (-95.4619, 29.7839),
             (-95.4362, 29.7838)],
    "telephone": [(-95.3216, 29.7196), (-95.3188, 29.7156), (-95.3148, 29.7108), (-95.3096, 29.7064),
                  (-95.3052, 29.70336), (-95.3004, 29.702), (-95.30184, 29.6984), (-95.2992, 29.6892),
                  (-95.29656, 29.6852)],
}

SAN_FELIPE = (
    "In 1830 Stephen F. Austin's colony built a wagon road to haul cotton by ox wagon from San Felipe to the port at "
    "Harrisburg, and after 1836 to Houston. The county archives say a rough path came before it. Today's San Felipe "
    "Street follows the old trail only in places.")
SAN_FELIPE_KNOWN = dict(
    first_year="1830", first_year_basis="The year the colony built the wagon road, from the marker text",
    source="Historical marker \"Early Settlement South of the Bayou\", Historical Marker Database",
    source_url="https://www.hmdb.org/m.asp?m=170599",
    also_read=["https://atlas.thc.texas.gov/Details/5015011707", "https://www.hmdb.org/m.asp?m=243642",
               "https://www.harriscountyarchives.com/Portals/1/Documents/Marker/Memorial%20Villages%20Heritage%20Trail%20markers%20narrative.pdf",
               "https://bnjd.substack.com/p/streets-of-houston-san-felipe-road"])
WASHINGTON_KNOWN = dict(
    first_year="1838", first_year_basis="Drawn on the Girard map of January 1838, according to the Old Sixth Ward history",
    source="Old Sixth Ward Neighborhood Association, neighborhood history",
    source_url="https://www.old6ward.org/our-history/neighborhood-history")
WESTHEIMER_KNOWN = dict(
    first_year="1870s", first_year_basis="When Westheimer began the road, from the Houston Chronicle",
    source="Houston Chronicle, \"Westheimer charts historic path\"",
    source_url="https://www.chron.com/news/article/westheimer-charts-historic-path-2073206.php",
    also_read=["https://www.heritagesociety.org/westheimer-family"])
WESTHEIMER = (
    "In the 1870s Mitchell Westheimer began building a road of about five miles from his land to near downtown. In 1895 "
    "he deeded the right-of-way to the city. The road took his name after his death.")
TELEPHONE_KNOWN = dict(
    first_year="1915", first_year_basis="The earliest map read that shows it, already named \"Telephone Road\". The road is probably older",
    source="Harris County Public Library, \"Where did Houston streets get their names?\"",
    source_url="https://hcpl.net/blogs/post/where-did-houston-streets-get-their-names/")
TELEPHONE = (
    "It began as the wagon tracks of the crews who put up the first telephone line between Houston and Galveston. The "
    "tracks became a road, named after the line beside it.")

FROM_1915 = "Traced from the 1915 map"
TODAY_ON_1922 = "Today's street, which lies on the road printed on the 1921 and 1922 maps"
TODAY = "Today's street"

# road, part, alignment, line (a TRACED key, or today's names and a box), what is drawn, map address, confidence, the rest
ROADS = [
    ("San Felipe Road", "Post Oak to the 1915 city limit", FROM_1915, "san felipe",
     "U.S. Geological Survey, Bellaire, Texas, 1915, where it is labeled \"San Felipe Road\"", BELLAIRE,
     "Good for the 1915 road. How closely that follows the wagon road of 1830 is not known", SAN_FELIPE, SAN_FELIPE_KNOWN),
    ("San Felipe Road", "jog to West Dallas Street", "Traced from the 1922 map", "san felipe jog",
     "U.S. Geological Survey, Houston Heights, Texas, 1922, and Bellaire, Texas, 1921", HEIGHTS_1922,
     "Low. It is the mapped road that joins the two stretches in 1922; the older road may have run straight across", SAN_FELIPE,
     SAN_FELIPE_KNOWN),
    ("San Felipe Road", "West Dallas Street", TODAY_ON_1922, (["W Dallas St", "W Dallas Ave"], (-95.42, 29.75, -95.36, 29.77)),
     "U.S. Census Bureau, TIGERweb; checked against U.S. Geological Survey, Houston Heights, Texas, 1922", CENSUS,
     "Good. A marker for the Old San Felipe Road stands on West Dallas Street", SAN_FELIPE, SAN_FELIPE_KNOWN),
    ("Washington Avenue", "Eureka Junction to the 1915 city limit", FROM_1915, "washington",
     "U.S. Geological Survey, Houston Heights, Texas, 1915", HEIGHTS,
     "Good for the 1915 road, which has no name on this stretch",
     "This was the road from Houston to Washington-on-the-Brazos, an important river port before the railroads. The Old Sixth "
     "Ward's history calls it one of the oldest roads in Texas.", WASHINGTON_KNOWN),
    ("Washington Avenue", "inside the 1915 city limit", TODAY_ON_1922, (["Washington Ave"], (-95.4094, 29.76, -95.355, 29.775)),
     "U.S. Census Bureau, TIGERweb; checked against U.S. Geological Survey, Houston Heights, Texas, 1922", CENSUS,
     "Good for the 1922 street. An 1853 deed names both an old and a new Washington Road here, so the first road ran a little off "
     "this line",
     "This was the road from Houston to Washington-on-the-Brazos, an important river port before the railroads. An 1853 deed names "
     "both an old and a new Washington Road; the new one is probably today's avenue.", WASHINGTON_KNOWN),
    ("Hempstead Road", "Fairbanks to Eureka Junction", FROM_1915, "hempstead",
     "U.S. Geological Survey, Houston Heights and Hillendahl, Texas, 1915, where it is labeled \"Washington Road\"", HEIGHTS,
     "Good for the 1915 road, which runs beside the railroad",
     "This is the outer part of the same Washington Road, which Spring Branch farmers used to take their produce to Houston. "
     "The Houston and Texas Central Railroad was built along it. The Hempstead name came later: the 1915 map still says "
     "Washington Road.",
     dict(first_year="1838", first_year_basis="As Washington Road, on the Girard map of January 1838, according to the Old Sixth Ward "
          "history. That map wasn't seen, so it may not reach this far out",
          source="Harris County Archives, Memorial Villages Heritage Trail narrative", source_url=SAN_FELIPE_KNOWN["also_read"][2],
          also_read=[WASHINGTON_KNOWN["source_url"]])),
    ("Westheimer Road", "west of the 1915 city limit", FROM_1915, "westheimer",
     "U.S. Geological Survey, Bellaire and Alief, Texas, 1915, where it is labeled \"Westheimer Road\"", BELLAIRE,
     "Good for the 1915 road. It turned two square corners near Post Oak that today's road cuts across. The five-mile road of the "
     "1870s was shorter than this line", WESTHEIMER, WESTHEIMER_KNOWN),
    ("Westheimer Road", "inside the 1915 city limit", TODAY_ON_1922, (["Westheimer Rd"], (-95.41313, 29.73, -95.38, 29.75)),
     "U.S. Census Bureau, TIGERweb; checked against U.S. Geological Survey, Bellaire, Texas, 1921", CENSUS,
     "Good for the 1921 street", WESTHEIMER, WESTHEIMER_KNOWN),
    ("Katy Road", "west of Eureka Junction", FROM_1915, "katy",
     "U.S. Geological Survey, Houston Heights and Hillendahl, Texas, 1915, where it is labeled \"Katy Road\"", HEIGHTS,
     "Good for the 1915 road. Its origin before that is not known",
     "By 1915 this was the road beside the Missouri, Kansas and Texas Railroad, west toward Katy. No source read says it began as "
     "a trail, so it is here only as an early road. Part of it is Old Katy Road today.",
     dict(first_year="1915", first_year_basis="The earliest map read that shows it. The road may be older",
          source="U.S. Geological Survey, Houston Heights, Texas, 1915", source_url=HEIGHTS)),
    ("Telephone Road", "south of Kensington", FROM_1915, "telephone",
     "U.S. Geological Survey, Park Place, Texas, 1915, where it is labeled \"Telephone Road\"", PARK_PLACE,
     "Good for the labeled stretch north of Brays Bayou; fair south of it, where the map gives no name", TELEPHONE, TELEPHONE_KNOWN),
    ("Telephone Road", "north of Kensington", TODAY, (["Telephone Rd"], (-95.34, 29.7196, -95.32, 29.745)),
     "U.S. Census Bureau, TIGERweb", CENSUS, "Fair. The 1915 map is blank inside the city", TELEPHONE, TELEPHONE_KNOWN),
    ("Post Oak Boulevard", "whole street", TODAY, (["Post Oak Blvd"], (-95.47, 29.73, -95.44, 29.757)),
     "U.S. Census Bureau, TIGERweb", CENSUS, "Fair. The 1915 map has an unnamed road close to the northern part",
     "It began as a farm lane on the Morse family's Pleasant Bend Plantation, according to a historical marker.",
     dict(first_year="1915", first_year_basis="The earliest map read that shows a road here. The marker gives no year for the lane, which is older",
          source=SAN_FELIPE_KNOWN["source"], source_url=SAN_FELIPE_KNOWN["source_url"])),
    ("Old Spanish Trail", "whole street", TODAY, (["Old Spanish Trl"], (-95.42, 29.68, -95.31, 29.72)),
     "U.S. Census Bureau, TIGERweb", CENSUS, "Good for today's street",
     "Despite the name, this did not grow from a Spanish trail. The Old Spanish Trail was a Florida to California car route that "
     "business leaders began promoting in 1915, and the Houston Chronicle says this street wasn't Houston's part of it.",
     dict(first_year="1955", first_year_basis="The earliest map read that shows the street. It is not on the 1915 or 1922 maps, so it was "
          "built between 1922 and 1955",
          source="Houston Chronicle, \"Long road ahead for Old Spanish Trail centennial\"",
          source_url="https://www.houstonchronicle.com/news/houston-texas/transportation/article/Group-aims-to-make-Old-Spanish-Trail-new-again-6689820.php",
          also_read=[TELEPHONE_KNOWN["source_url"], SURVEY + "24000/TX_Park%20Place_116245_1955_24000_geo.pdf"])),
]


def streets_today():
    names = sorted({name for road in ROADS if isinstance(road[3], tuple) for name in road[3][0]})
    ask = {"where": "NAME IN (" + ",".join(f"'{name}'" for name in names) + ")", "geometry": "-95.5,29.66,-95.28,29.8",
           "geometryType": "esriGeometryEnvelope", "inSR": 4326, "outSR": 4326, "outFields": "NAME", "f": "geojson"}
    found = {}
    for layer in (2, 6, 8):  # primary, secondary and local roads
        with urllib.request.urlopen(f"{CENSUS}/{layer}/query?" + urllib.parse.urlencode(ask), timeout=50) as answer:
            for feature in json.load(answer)["features"]:
                found.setdefault(feature["properties"]["NAME"], []).append(shape(feature["geometry"]))
    return found


def line_for(line, streets):
    if isinstance(line, str):
        return LineString(TRACED[line])
    names, area = line
    joined = unary_union([part for name in names for part in streets[name]]).intersection(box(*area))
    joined = linemerge(joined) if joined.geom_type != "LineString" else joined
    parts = [part.simplify(0.00005) for part in getattr(joined, "geoms", [joined])]
    parts = [part for part in parts if part.length > 0.0003]
    return parts[0] if len(parts) == 1 else MultiLineString(parts)


def main():
    streets = streets_today()
    features = []
    for road, part, alignment, line, line_source, line_url, confidence, story, known in ROADS:
        geometry = mapping(line_for(line, streets))
        features.append({"type": "Feature", "properties": {
            "name": f"{road}: {part}", "road": road, "feature_type": "road", "origin": story, **known, "alignment": alignment,
            "line_source": line_source, "line_source_url": line_url, "confidence": confidence},
            "geometry": json.loads(json.dumps(geometry), parse_float=lambda n: round(float(n), 5))})
    OUT.write_text(json.dumps({"type": "FeatureCollection", "features": features}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for feature in features:
        print(feature["properties"]["name"], feature["geometry"]["type"], round(shape(feature["geometry"]).length * 100, 1))


if __name__ == "__main__":
    main()
