"""The saved Houston roads, their map and the 1967 sheets. No test uses the network."""

import json
import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


class Saved(unittest.TestCase):
    def setUp(self):
        self.features = json.loads((REPO / "data/geojson/houston_historic_roads.geojson").read_text(encoding="utf-8"))["features"]

    def test_every_road_says_where_it_and_its_line_come_from(self):
        for feature in self.features:
            known = feature["properties"]
            for key in ("origin", "source", "source_url", "first_year", "first_year_basis", "alignment", "line_source", "confidence"):
                self.assertTrue(known[key], f"{known['name']}: {key}")
            self.assertRegex(known["first_year"], r"^1[89]\d\d(s)?$")
            self.assertRegex(known["alignment"], r"^(Traced from the 19(15|22) map|Today's street)")
            self.assertNotIn("tshaonline", json.dumps(known))  # it couldn't be read, so it can't be cited
            self.assertIn(len(re.findall(r"[.](?= |$)", known["origin"].replace("F. ", "F "))), (1, 2, 3))

    def test_the_roads_are_in_houston(self):
        for feature in self.features:
            shape = feature["geometry"]
            for line in [shape["coordinates"]] if shape["type"] == "LineString" else shape["coordinates"]:
                for lon, lat in line:
                    self.assertTrue(-95.63 < lon < -95.28 and 29.68 < lat < 29.87, feature["properties"]["name"])

    def test_the_map_has_every_road_and_the_old_sheets(self):
        page = (REPO / "outputs/maps/houston_historic_roads.html").read_text(encoding="utf-8")
        self.assertIn("1967 survey map (see-through)", page)
        self.assertIn("data:image/webp;base64,", page)
        for road in {feature["properties"]["road"] for feature in self.features}:
            self.assertIn(f'"{road}"', page)

    def test_the_sheets_keep_their_corners(self):
        for name in ("19670000_houston-heights-quadrangle", "19670001_settegast-quadrangle"):
            corners = json.loads((REPO / f"outputs/gcp/{name}_gcp.json").read_text())["points"]
            self.assertEqual(len(corners), 4)
            for corner in corners:
                for printed, today in zip(corner["printed_nad27"], corner["wgs84"]):
                    self.assertLess(abs(printed - today), 0.0005)


if __name__ == "__main__":
    unittest.main()
