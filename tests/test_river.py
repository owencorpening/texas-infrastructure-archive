"""The river the maps draw, and the script that fetches it. No test uses the network."""

import contextlib
import importlib.util
import io
import json
import math
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
RIVER = REPO / "data/geojson/colorado_river_modern.geojson"
DAMS = REPO / "data/geojson/colorado_river_dams.geojson"
NAMES = ["Colorado River", "Lake Buchanan", "Inks Lake", "Lake Lyndon B Johnson", "Lake Marble Falls",
         "Lake Travis", "Lake Austin", "Lady Bird Lake"]


class Saved(unittest.TestCase):
    def test_it_says_where_it_came_from_and_is_small(self):
        features = json.loads(RIVER.read_text())["features"]
        self.assertEqual([f["properties"]["name"] for f in features], NAMES)
        for feature in features:
            for key in ("source", "source_url", "source_date", "date_fetched", "license"):
                self.assertTrue(feature["properties"].get(key), key)
        self.assertLess(RIVER.stat().st_size, 200_000)


def meters_apart(a, b):
    """Between two (longitude, latitude) points a few km apart at most."""
    return math.hypot((a[0] - b[0]) * math.cos(math.radians(a[1])), a[1] - b[1]) * 111_195


def meters_to_line(point, line):
    """To the nearest place on a line, not only to its corners."""
    best = math.inf
    for (x1, y1), (x2, y2) in zip(line, line[1:]):
        narrow = math.cos(math.radians(point[1]))
        dx, dy = (x2 - x1) * narrow, y2 - y1
        along = ((point[0] - x1) * narrow * dx + (point[1] - y1) * dy) / ((dx * dx + dy * dy) or 1)
        along = min(1, max(0, along))
        best = min(best, meters_apart(point, (x1 + along * (x2 - x1), y1 + along * (y2 - y1))))
    return best


class Dams(unittest.TestCase):
    def test_each_dam_is_on_the_river(self):
        """Within 30 m: the river line is thinned to about 20 m."""
        river = next(f for f in json.loads(RIVER.read_text())["features"] if f["properties"]["name"] == "Colorado River")
        shape = river["geometry"]
        lines = [shape["coordinates"]] if shape["type"] == "LineString" else shape["coordinates"]
        dams = json.loads(DAMS.read_text())["features"]
        self.assertEqual(len(dams), 8)
        for dam in dams:
            with self.subTest(dam["properties"]["name"]):
                self.assertLess(min(meters_to_line(dam["geometry"]["coordinates"], line) for line in lines), 30)

    def test_the_distance(self):
        line = [[-97.8, 30.0], [-97.8, 30.2]]
        self.assertAlmostEqual(meters_to_line((-97.8, 30.1), line), 0, places=3)
        self.assertAlmostEqual(meters_to_line((-97.79, 30.1), line), 962, delta=2)
        self.assertAlmostEqual(meters_to_line((-97.8, 30.21), line), 1112, delta=2)


@unittest.skipIf(importlib.util.find_spec("shapely") is None, "needs shapely, not installed here")
class Fetch(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, str(REPO / "scripts"))
        self.addCleanup(sys.path.remove, str(REPO / "scripts"))
        import fetch_river
        self.script = fetch_river
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.out = Path(folder.name) / "river.geojson"
        self.out.write_text("the last good one")

    @staticmethod
    def feature(name, kind, coordinates):
        return {"type": "Feature", "properties": {"gnis_name": name, "fdate": 1326033409000},
                "geometry": {"type": kind, "coordinates": coordinates}}

    def river(self):
        """Two pieces that meet, with a point too many, and an end outside the area."""
        return {"type": "FeatureCollection", "features": [
            self.feature("Colorado River", "LineString", [[-97.9, 30.3], [-97.85, 30.30001], [-97.8, 30.3]]),
            self.feature("Colorado River", "LineString", [[-97.8, 30.3], [-97.0, 30.3]])]}

    def lakes(self, names=NAMES[1:]):
        ring = [[-97.8, 30.3], [-97.79, 30.3], [-97.79, 30.31], [-97.8, 30.3]]
        return {"type": "FeatureCollection", "features": [self.feature(n, "Polygon", [ring]) for n in names]}

    def run_with(self, *answers):
        """Returns what it asked for and how it ended."""
        asked = []

        def urlopen(url, timeout):
            asked.append(url)
            answer = answers[len(asked) - 1]
            if isinstance(answer, Exception):
                raise answer
            return contextlib.closing(io.BytesIO(answer if isinstance(answer, bytes) else json.dumps(answer).encode()))
        with mock.patch.object(self.script, "OUT", self.out), mock.patch("urllib.request.urlopen", urlopen), \
                mock.patch("time.sleep") as sleep, contextlib.redirect_stdout(io.StringIO()):
            try:
                self.script.main()
                end = None
            except SystemExit as stop:
                end = str(stop.code)
        return asked, sleep.call_count, end

    def test_two_requests_one_file(self):
        asked, waits, end = self.run_with(self.river(), self.lakes())
        self.assertEqual((len(asked), waits, end), (2, 1, None))
        features = json.loads(self.out.read_text())["features"]
        self.assertEqual([f["properties"]["name"] for f in features], NAMES)
        self.assertEqual(features[0]["geometry"], {"type": "LineString", "coordinates": [[-97.9, 30.3], [-97.63, 30.3]]})
        self.assertEqual(features[0]["properties"]["source_date"], "2012-01-08")

    def test_inks_lake_has_no_name_in_the_source(self):
        lakes = self.lakes()
        inks = next(f for f in lakes["features"] if f["properties"]["gnis_name"] == "Inks Lake")
        inks["properties"].update(gnis_name=None, permanent_identifier="69727741")
        asked, _, end = self.run_with(self.river(), lakes)
        self.assertIsNone(end)
        self.assertEqual([f["properties"]["name"] for f in json.loads(self.out.read_text())["features"]], NAMES)
        self.assertNotIn("permanent_identifier", asked[0])  # the river layer refuses it
        self.assertIn("69727741", asked[1])

    def test_a_bad_answer_leaves_the_file_alone(self):
        half = {**self.lakes(), "properties": {"exceededTransferLimit": True}}
        for why, answers in {
            "refused": [urllib.error.HTTPError("u", 403, "Forbidden", {}, None)],
            "a web page": [b"<html>Sign in</html>"],
            "an error in the answer": [{"error": {"code": 400, "message": "made up"}}],
            "a lake is missing": [self.river(), self.lakes(NAMES[1:3])],
            "only part was sent": [self.river(), half],
            "the connection drops on the second": [self.river(), TimeoutError("timed out")],
        }.items():
            with self.subTest(why):
                _, _, end = self.run_with(*answers)
                self.assertIn("Nothing was written", end)
                self.assertEqual(self.out.read_text(), "the last good one")


if __name__ == "__main__":
    unittest.main()
