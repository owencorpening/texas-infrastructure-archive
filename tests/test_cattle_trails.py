"""The saved cattle trails, and the script that fetches them. No test uses the network."""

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
FILES = ("chisholm_trail", "great_western_trail", "shawnee_trail", "goodnight_loving_trail")


class Saved(unittest.TestCase):
    def test_each_trail_is_whole_and_says_how_exact_it_is(self):
        # South and north ends, in degrees of latitude: at least this far.
        reach = {"chisholm_trail": (29.4, 38.8), "great_western_trail": (29.4, 41.0),
                 "shawnee_trail": (30.0, 38.7), "goodnight_loving_trail": (31.6, 41.1)}
        for file in FILES:
            with self.subTest(file):
                path = REPO / f"data/geojson/{file}.geojson"
                features = json.loads(path.read_text())["features"]
                for feature in features:
                    for key in ("source", "source_url", "source_date", "date_fetched", "source_scale", "traced_from", "license"):
                        self.assertTrue(feature["properties"].get(key), key)
                    self.assertTrue(feature["properties"]["notes"].startswith("Approximate"))
                points = [p for f in features for line in
                          ([f["geometry"]["coordinates"]] if f["geometry"]["type"] == "LineString" else f["geometry"]["coordinates"])
                          for p in line]
                self.assertLess(min(lat for _, lat in points), reach[file][0])
                self.assertGreater(max(lat for _, lat in points), reach[file][1])
                self.assertLess(path.stat().st_size, 150_000)

    def test_the_chisholm_trail_has_the_texas_counties(self):
        names = " ".join(f["properties"]["name"] for f in
                         json.loads((REPO / "data/geojson/chisholm_trail.geojson").read_text())["features"])
        for county in ("Bexar", "Comal", "Hays", "Travis", "Williamson", "Bell", "McLennan", "Tarrant", "Montague"):
            self.assertIn(f"{county} County, Texas", names)


@unittest.skipIf(importlib.util.find_spec("shapely") is None, "needs shapely, not installed here")
class Fetch(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, str(REPO / "scripts"))
        self.addCleanup(sys.path.remove, str(REPO / "scripts"))
        import fetch_cattle_trails
        self.script = fetch_cattle_trails
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        for file in FILES:
            (self.folder / f"{file}.geojson").write_text("the last good one")

    @staticmethod
    def piece(coordinates, trail="Chisholm Trail", other="None", county="Hays County", state="TX", source="Map A"):
        return {"type": "Feature", "properties": {"TRNAME": trail, "TRALTNAME": other, "COUNTY": county, "STATE": state,
                                                  "MAPSOURCE": source},
                "geometry": {"type": "LineString", "coordinates": coordinates}}

    @staticmethod
    def answer(*features):
        return {"type": "FeatureCollection", "features": list(features)}

    def good(self):
        def line(points):
            return {"type": "Feature", "properties": {}, "geometry": {
                "type": "LineString", "coordinates": [[-97, 30 + n / 1000] for n in range(points)]}}
        return [self.answer(self.piece([[-98.0, 29.8], [-97.9, 29.8]])),
                self.answer(self.piece([[-100.0, 37.8], [-100.0, 37.9]], trail="Western Trail", county="Ford County", state="KS")),
                self.answer(line(676), line(2), line(2425)), self.answer(line(42))]

    def run_with(self, answers):
        answers = iter(answers)

        def urlopen(url, timeout):
            answer = next(answers)
            if isinstance(answer, Exception):
                raise answer
            return contextlib.closing(io.BytesIO(answer if isinstance(answer, bytes) else json.dumps(answer).encode()))
        with mock.patch.object(self.script, "FOLDER", self.folder), mock.patch("urllib.request.urlopen", urlopen), \
                contextlib.redirect_stdout(io.StringIO()):
            try:
                self.script.main()
            except SystemExit as stop:
                return str(stop.code)

    def saved(self, file):
        return {f["properties"]["name"]: f for f in json.loads((self.folder / f"{file}.geojson").read_text())["features"]}

    def test_one_feature_a_county_and_branch(self):
        answers = self.good()
        answers[0] = self.answer(
            self.piece([[-98.0, 29.8], [-97.95, 29.80001], [-97.9, 29.8]]),
            self.piece([[-97.9, 29.8], [-97.8, 29.9]], source="Map B"),
            self.piece([[-97.7, 33.7], [-97.6, 33.8]], other="Fort Arbuckle Trail", county="Cooke County"),
            self.piece([[-98.4, 28.0], [-98.4, 28.1]], trail="Chisholm Trail & Western Trail", county="Bee County"),
            self.piece([[-98.2, 38.1], [-98.2, 38.2]], trail="Chisholm Trail - Ellsworth Trail", county="Rice County", state="KS",
                       source=None))
        self.assertIsNone(self.run_with(answers))
        features = self.saved("chisholm_trail")
        self.assertEqual(list(features), ["Chisholm Trail (Ellsworth Trail), Rice County, Kansas",
                                          "Chisholm Trail (shared with the Western Trail), Bee County, Texas",
                                          "Chisholm Trail (Fort Arbuckle Trail), Cooke County, Texas",
                                          "Chisholm Trail, Hays County, Texas"])
        hays = features["Chisholm Trail, Hays County, Texas"]
        self.assertEqual(hays["geometry"]["coordinates"], [[-98.0, 29.8], [-97.9, 29.8], [-97.8, 29.9]])
        self.assertEqual(hays["properties"]["traced_from"], "Map A; Map B")
        self.assertEqual(list(self.saved("great_western_trail")), ["Great Western Trail, Ford County, Kansas"])
        self.assertEqual(len(self.saved("shawnee_trail")), 3)
        self.assertEqual(len(self.saved("goodnight_loving_trail")), 1)

    def test_a_bad_answer_leaves_every_file_alone(self):
        good = self.good()
        for why, place, answer in (
            ("refused", 0, urllib.error.HTTPError("u", 403, "Forbidden", {}, None)),
            ("a web page", 1, b"<html>"),
            ("an error in the answer", 2, {"error": {"code": 400}}),
            ("no trail", 3, self.answer()),
            ("only part was sent", 0, {**good[0], "exceededTransferLimit": True}),
            ("another trail", 0, self.answer(self.piece([[-98, 29], [-97, 29]], trail="Other"))),
            ("another state", 1, self.answer(self.piece([[-98, 29], [-97, 29]], trail="Western Trail", state="ZZ"))),
            ("a county line changed", 3, good[1]),
        ):
            with self.subTest(why):
                self.assertIn("Nothing was written", self.run_with([*good[:place], answer, *good[place + 1:]]))
                for file in FILES:
                    self.assertEqual((self.folder / f"{file}.geojson").read_text(), "the last good one")


if __name__ == "__main__":
    unittest.main()
