"""The river the maps draw, and the script that fetches it. No test uses the network."""

import contextlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
RIVER = REPO / "data/geojson/colorado_river_modern.geojson"
NAMES = ["Colorado River", "Lake Travis", "Lake Austin", "Lady Bird Lake"]


class Saved(unittest.TestCase):
    def test_it_says_where_it_came_from_and_is_small(self):
        features = json.loads(RIVER.read_text())["features"]
        self.assertEqual([f["properties"]["name"] for f in features], NAMES)
        for feature in features:
            for key in ("source", "source_url", "source_date", "date_fetched", "license"):
                self.assertTrue(feature["properties"].get(key), key)
        self.assertLess(RIVER.stat().st_size, 60_000)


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
