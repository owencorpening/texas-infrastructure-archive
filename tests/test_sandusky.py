"""The 1839 map on today's coordinates: the fit, its errors, and the roads traced from it. Needs only Python."""

import json
import math
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
import georeference_sandusky as sheet  # noqa: E402
import trace_sandusky_roads as roads  # noqa: E402


class Fitting(unittest.TestCase):
    def test_it_finds_a_known_scale_and_turn(self):
        turn, scale = math.radians(30), 6.5

        def real(x, y):
            east = scale * (x * math.cos(turn) - y * math.sin(turn))
            north = scale * (-x * math.sin(turn) - y * math.cos(turn))
            return sheet.LON0 + east / sheet.M_LON, sheet.LAT0 + north / sheet.M_LAT
        points = [(x, y, *real(x, y)) for x, y in ((0, 0), (900, 100), (300, 800), (1000, 1000))]
        fit = sheet.Fit(points)
        self.assertAlmostEqual(fit.meters_per_pixel, 6.5, places=6)
        self.assertAlmostEqual(abs(fit.up_bearing), 30, places=6)
        for point in points:
            self.assertLess(math.hypot(*fit.error(point)), 0.001)

    def test_it_agrees_with_what_the_sheet_says_of_itself(self):
        """Neither is used in the fit: 666 varas to the inch, and boundary lines "North 30 East" drawn upright."""
        fit = sheet.fit_sheet()
        self.assertAlmostEqual(fit.meters_per_pixel, 666 * 0.8467 / 85, delta=0.35)
        self.assertAlmostEqual(fit.up_bearing, 30, delta=3)

    def test_the_saved_errors_are_those_of_the_fit(self):
        saved = json.loads(sheet.GCP_DEFAULT.read_text())
        bounds = saved.pop("overlay_bounds")
        self.assertEqual(json.dumps(saved["points"]), json.dumps(sheet.report()["points"]))
        (south, west), (north, east) = bounds
        for x, y in sheet.SHEET:
            lon, lat = sheet.fit_sheet().lonlat(x, y)
            self.assertTrue(west - 1e-3 < lon < east + 1e-3 and south - 1e-3 < lat < north + 1e-3)


class Roads(unittest.TestCase):
    def setUp(self):
        self.saved = json.loads(roads.OUT.read_text())
        self.lines = {f["properties"]["name"]: f["geometry"]["coordinates"] for f in self.saved["features"]}

    def test_the_saved_roads_are_the_traced_ones(self):
        self.assertEqual(self.saved, roads.collection())

    def test_each_goes_the_way_it_says(self):
        def bearing(name):
            (x1, y1), (x2, y2) = self.lines[name][0], self.lines[name][-1]
            return math.degrees(math.atan2((x2 - x1) * 0.864, y2 - y1)) % 360
        for name, way in {"Road to Pilot Knob": 0, "Road to Nashville": 45, "Unlabeled road east": 90,
                          "Unlabeled road southwest": 270}.items():
            with self.subTest(name):
                off = abs((bearing(name) - way + 180) % 360 - 180)
                self.assertLess(off, 45)

    def test_one_ends_near_barton_springs(self):
        """Barton's house was not used in the fit."""
        lon, lat = self.lines["Unlabeled road southwest"][-1]
        self.assertLess(math.hypot((lon + 97.7713) * 96_100, (lat - 30.2640) * 110_860), 500)


if __name__ == "__main__":
    unittest.main()
