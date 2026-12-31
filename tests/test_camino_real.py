"""The saved trail, and the script that fetches it. No test uses the network."""

import contextlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
import urllib.error
import zipfile
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
TRAIL = REPO / "data/geojson/el_camino_real_de_los_tejas.geojson"


class Saved(unittest.TestCase):
    def test_it_is_whole_and_says_where_it_came_from(self):
        features = json.loads(TRAIL.read_text())["features"]
        self.assertEqual(len(features), 41)  # 39 counties in Texas and 2 parishes in Louisiana
        for feature in features:
            for key in ("source", "source_url", "source_date", "date_fetched", "license", "notes"):
                self.assertTrue(feature["properties"].get(key), key)
        lines = [line for f in features for line in
                 ([f["geometry"]["coordinates"]] if f["geometry"]["type"] == "LineString" else f["geometry"]["coordinates"])]
        west, east = min(p[0] for line in lines for p in line), max(p[0] for line in lines for p in line)
        self.assertAlmostEqual(west, -100.324, places=2)
        self.assertAlmostEqual(east, -93.089, places=2)
        self.assertLess(TRAIL.stat().st_size, 300_000)


@unittest.skipIf(importlib.util.find_spec("geopandas") is None, "needs geopandas, not installed here")
class Fetch(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, str(REPO / "scripts"))
        self.addCleanup(sys.path.remove, str(REPO / "scripts"))
        import fetch_camino_real
        self.script = fetch_camino_real
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.out = self.folder / "trail.geojson"
        self.out.write_text("the last good one")

    def packed(self, trail="EL CAMINO REAL DE LOS TEJAS NATIONAL HISTORIC TRAIL"):
        """Two pieces that meet in one county, with a point too many, and one in Louisiana."""
        import geopandas as gpd
        from shapely.geometry import LineString
        made = self.folder / "made"
        made.mkdir(exist_ok=True)
        gpd.GeoDataFrame({"STATE": ["TX", "TX", "LA"], "COUNTY": ["Hays", "Hays", "Sabine"], "TR_NAME": [trail] * 3}, geometry=[
            LineString([(-98.0, 29.8), (-97.95, 29.80001), (-97.9, 29.8)]), LineString([(-97.9, 29.8), (-97.8, 29.9)]),
            LineString([(-93.6, 31.5), (-93.5, 31.6)])], crs="EPSG:4269").to_file(made / "t.shp")
        data = io.BytesIO()
        with zipfile.ZipFile(data, "w") as z:
            for file in made.iterdir():
                z.write(file, f"folder/{file.name}")
        return data.getvalue()

    def run_with(self, answer):
        def urlopen(request, timeout):
            if isinstance(answer, Exception):
                raise answer
            return contextlib.closing(io.BytesIO(answer))
        with mock.patch.object(self.script, "OUT", self.out), mock.patch("urllib.request.urlopen", urlopen), \
                contextlib.redirect_stdout(io.StringIO()):
            try:
                self.script.main()
            except SystemExit as stop:
                return str(stop.code)

    def test_one_feature_a_county(self):
        self.assertIsNone(self.run_with(self.packed()))
        features = json.loads(self.out.read_text())["features"]
        self.assertEqual({f["properties"]["name"]: f["geometry"]["coordinates"] for f in features}, {
            "El Camino Real de los Tejas, Sabine Parish, Louisiana": [[-93.6, 31.5], [-93.5, 31.6]],
            "El Camino Real de los Tejas, Hays County, Texas": [[-98.0, 29.8], [-97.9, 29.8], [-97.8, 29.9]]})

    def test_a_bad_answer_leaves_the_file_alone(self):
        for why, answer in {"refused": urllib.error.HTTPError("u", 403, "Forbidden", {}, None), "a web page": b"<html>",
                            "a broken zip": b"PK broken", "another trail": self.packed("SANTA FE NATIONAL HISTORIC TRAIL")}.items():
            with self.subTest(why):
                self.assertIn("Nothing was written", self.run_with(answer))
                self.assertEqual(self.out.read_text(), "the last good one")


if __name__ == "__main__":
    unittest.main()
