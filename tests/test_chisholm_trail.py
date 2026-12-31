"""The saved Chisholm Trail, and the script that fetches it. No test uses the network."""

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
TRAIL = REPO / "data/geojson/chisholm_trail.geojson"


class Saved(unittest.TestCase):
    def test_it_reaches_from_san_antonio_to_the_red_river_and_says_how_exact_it_is(self):
        features = json.loads(TRAIL.read_text())["features"]
        for feature in features:
            for key in ("source", "source_url", "source_date", "date_fetched", "source_scale", "traced_from", "license"):
                self.assertTrue(feature["properties"].get(key), key)
            self.assertTrue(feature["properties"]["notes"].startswith("Approximate."))
        names = " ".join(f["properties"]["name"] for f in features)
        for county in ("Bexar", "Comal", "Hays", "Travis", "Williamson", "Bell", "McLennan", "Tarrant", "Montague"):
            self.assertIn(f"{county} County", names)
        points = [p for f in features for line in
                  ([f["geometry"]["coordinates"]] if f["geometry"]["type"] == "LineString" else f["geometry"]["coordinates"])
                  for p in line]
        self.assertLess(min(lat for _, lat in points), 29.4)
        self.assertGreater(max(lat for _, lat in points), 33.8)
        self.assertLess(TRAIL.stat().st_size, 100_000)


@unittest.skipIf(importlib.util.find_spec("shapely") is None, "needs shapely, not installed here")
class Fetch(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, str(REPO / "scripts"))
        self.addCleanup(sys.path.remove, str(REPO / "scripts"))
        import fetch_chisholm_trail
        self.script = fetch_chisholm_trail
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.out = Path(folder.name) / "trail.geojson"
        self.out.write_text("the last good one")

    @staticmethod
    def piece(coordinates, trail="Chisholm Trail", other="None", county="Hays County", source="Map A"):
        return {"type": "Feature", "properties": {"TRNAME": trail, "TRALTNAME": other, "COUNTY": county, "MAPSOURCE": source},
                "geometry": {"type": "LineString", "coordinates": coordinates}}

    def run_with(self, answer):
        def urlopen(url, timeout):
            if isinstance(answer, Exception):
                raise answer
            return contextlib.closing(io.BytesIO(answer if isinstance(answer, bytes) else json.dumps(answer).encode()))
        with mock.patch.object(self.script, "OUT", self.out), mock.patch("urllib.request.urlopen", urlopen), \
                contextlib.redirect_stdout(io.StringIO()):
            try:
                self.script.main()
            except SystemExit as stop:
                return str(stop.code)

    def test_one_feature_a_county_and_branch(self):
        self.assertIsNone(self.run_with({"type": "FeatureCollection", "features": [
            self.piece([[-98.0, 29.8], [-97.95, 29.80001], [-97.9, 29.8]]),
            self.piece([[-97.9, 29.8], [-97.8, 29.9]], source="Map B"),
            self.piece([[-97.7, 33.7], [-97.6, 33.8]], other="Fort Arbuckle Trail", county="Cooke County"),
            self.piece([[-98.4, 28.0], [-98.4, 28.1]], trail="Chisholm Trail & Western Trail", county="Bee County")]}))
        features = {f["properties"]["name"]: f for f in json.loads(self.out.read_text())["features"]}
        self.assertEqual(list(features), ["Chisholm Trail (shared with the Western Trail), Bee County, Texas",
                                          "Chisholm Trail (Fort Arbuckle Trail), Cooke County, Texas",
                                          "Chisholm Trail, Hays County, Texas"])
        hays = features["Chisholm Trail, Hays County, Texas"]
        self.assertEqual(hays["geometry"]["coordinates"], [[-98.0, 29.8], [-97.9, 29.8], [-97.8, 29.9]])
        self.assertEqual(hays["properties"]["traced_from"], "Map A; Map B")

    def test_a_bad_answer_leaves_the_file_alone(self):
        good = self.piece([[-98.0, 29.8], [-97.9, 29.8]])
        for why, answer in {
            "refused": urllib.error.HTTPError("u", 403, "Forbidden", {}, None),
            "a web page": b"<html>",
            "an error in the answer": {"error": {"code": 400}},
            "no trail": {"type": "FeatureCollection", "features": []},
            "only part was sent": {"type": "FeatureCollection", "features": [good], "exceededTransferLimit": True},
            "another trail": {"type": "FeatureCollection", "features": [self.piece([[-98, 29], [-97, 29]], trail="Other")]},
        }.items():
            with self.subTest(why):
                self.assertIn("Nothing was written", self.run_with(answer))
                self.assertEqual(self.out.read_text(), "the last good one")


if __name__ == "__main__":
    unittest.main()
