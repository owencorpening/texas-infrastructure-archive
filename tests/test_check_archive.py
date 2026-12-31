"""The check finds what it should: a small made-up archive is broken in one way at a time."""

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
import check_archive  # noqa: E402

A, B = "18410000_map-of-somewhere", "18900000_somewhere-1890s"
PAGE = "".join(f"- [{label}]({{docs}}{name}/) - [jpg]({{scans}}{name}.jpg)\n"
               for label, name in (("Map of Somewhere, 1841 (J. Doe)", A), ("Somewhere, 1890s", B)))
GALLERY = "| " + " | ".join(f'<a href="{name}.jpg"><img src="{name}.jpg" alt="x"><br>{label}</a>'
                            for label, name in (("Map of Somewhere", A), ("Somewhere", B))) + " |\n"


def feature(name="Mill", kind="Point", coordinates=(-97.7, 30.3), **props):
    return {"type": "Feature", "properties": {"name": name, "source": "made up", **props},
            "geometry": {"type": kind, "coordinates": json.loads(json.dumps(coordinates))}}


class Made(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        for number, (name, when) in enumerate(((A, {"year": 1841}), (B, {"year_range": "1890s"}))):
            url = f"https://example.org/item/{number}/"
            self.write(f"docs/maps/{name}/url.txt", url + "\n")
            self.write(f"docs/maps/{name}/license.txt", "Public domain\n")
            self.record(name, title="Map of Somewhere" if number == 0 else "Somewhere.", cartographer="Jane Doe",
                        source_url=url, image_file=f"assets/maps/{name}.jpg", **when)
            path = self.root / f"assets/maps/{name}.jpg"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"\xff\xd8\xff made up \xff\xd9")
        for page in ("index", "gallery"):
            self.write(f"docs/maps/{page}.md", PAGE.format(docs="", scans="../../assets/maps/"))
        self.write("assets/maps/index.md", GALLERY)
        self.write("data/geojson/README.md", "- `made.geojson`\n")
        self.data(feature())

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def record(self, name, **changes):
        path = self.root / f"docs/maps/{name}/provenance.json"
        old = json.loads(path.read_text()) if path.exists() else {}
        self.write(path.relative_to(self.root), json.dumps({k: v for k, v in {**old, **changes}.items() if v is not None}))

    def data(self, *features, **more):
        self.write("data/geojson/made.geojson", json.dumps({"type": "FeatureCollection", "features": features, **more}))

    def replace(self, name, old, new):
        text = (self.root / name).read_text()
        self.assertIn(old, text)
        self.write(name, text.replace(old, new, 1))

    def problems(self):
        return check_archive.Archive(self.root).run().problems

    def finds(self, *parts):
        """There are problems, and one of them says all this."""
        found = self.problems()
        self.assertTrue(any(all(p in line for p in parts) for line in found), f"{parts} not in {found}")


class Maps(Made):
    def test_a_good_archive_has_no_problems(self):
        self.assertEqual(self.problems(), [])

    def test_missing_or_empty_files(self):
        for name in ("provenance.json", "url.txt", "license.txt"):
            with self.subTest(name):
                path = self.root / f"docs/maps/{A}/{name}"
                text = path.read_text()
                path.unlink()
                self.finds(f"{A}/{name}: missing")
                path.write_text(" \n")
                self.finds(f"{A}/{name}: empty")
                path.write_text(text)
        self.assertEqual(self.problems(), [])

    def test_a_scan_without_a_folder_and_a_folder_without_a_scan(self):
        (self.root / "assets/maps/18500000_new.jpg").write_bytes(b"\xff\xd8\xff..\xff\xd9")
        (self.root / f"assets/maps/{B}.jpg").unlink()
        self.finds("18500000_new.jpg: has no folder")
        self.finds(f"docs/maps/{B}: has no scan")
        self.finds("index.md: lists 18500000_new 0 times")
        self.finds(f"{B}/provenance.json: image_file", "doesn't exist")

    def test_broken_json(self):
        self.write(f"docs/maps/{A}/provenance.json", '{"title": "Map",}')
        self.finds("not valid JSON")

    def test_the_address(self):
        self.record(A, source_url="https://example.org/item/9/")
        self.finds("source_url is 'https://example.org/item/9/'")
        self.write(f"docs/maps/{A}/url.txt", "look it up")
        self.finds("should be one web address")
        self.write(f"docs/maps/{A}/url.txt", "http://www.example.org/item/1")
        self.finds(f"the same address as {A}")

    def test_the_year(self):
        for changes, text in (({"year": 1842}, "the name says 1841, year says 1842"),
                              ({"year": "1841"}, "should be a number"),
                              ({"year": None}, "either year or year_range"),
                              ({"year_range": "1840s"}, "either year or year_range"),
                              ({"year": None, "year_range": "1850s"}, "the name says 1841, year_range says 1850s"),
                              ({"year": None, "year_range": "about 1841"}, "should look like 1890s")):
            with self.subTest(changes):
                self.record(A, **{"year": 1841, "year_range": None, **changes})
                self.finds(text)
        self.record(A, year=1841, year_range=None)
        self.write(f"docs/maps/{A}/license.txt", "Public domain (made in 1859)")
        self.finds("names the year 1859, the record says 1841")

    def test_the_title(self):
        self.record(A, title="Chart of the Coast")
        for page in ("docs/maps/index.md", "docs/maps/gallery.md", "assets/maps/index.md"):
            self.finds(page, "the record says 'Chart of the Coast'")
        self.record(A, title=None)
        self.finds("no title")

    def test_the_picture(self):
        self.record(A, image_file=f"assets/maps/{B}.jpg")
        self.finds("not this map's own scan")
        self.record(A, image_file=f"assets/maps/{A}.jpg")
        (self.root / f"assets/maps/{A}.jpg").write_bytes(b"\xff\xd8\xff cut off")
        self.finds("not a whole JPEG file")

    def test_index_pages(self):
        for page in ("docs/maps/index.md", "assets/maps/index.md"):
            with self.subTest(page):
                good = (self.root / page).read_text()
                self.write(page, good + good)
                self.finds(page, f"lists {A} 2 times")
                self.write(page, good.replace(A, "18410000_other"))
                self.finds(page, f"lists {A} 0 times")
                self.finds(page, "18410000_other, which isn't in the archive")
                self.finds(page, "doesn't open")
                self.write(page, good)
        self.replace("docs/maps/index.md", "1841 (J", "1851 (J")
        self.finds("the year 1851, the record says 1841")
        self.replace("docs/maps/index.md", f"[jpg](../../assets/maps/{A}.jpg)", "")
        self.finds(f"no link to the scan of {A}")

    def test_links_on_any_page(self):
        self.write("docs/other.md", "[a](maps/) [b](https://example.org/x) [c](#top) `[d](no.md)`\n<img src=\"gone.png\">")
        self.assertEqual(self.problems(), ["docs/other.md: the link gone.png doesn't open"])

    def test_rights_never_confirmed_are_listed_but_do_not_fail(self):
        self.write(f"docs/maps/{A}/license.txt", "Public Domain (verify item-level rights)")
        archive = check_archive.Archive(self.root).run()
        self.assertEqual(archive.problems, [])
        self.assertEqual(len(archive.look_up), 1)


class Data(Made):
    def test_shapes(self):
        ring = [[-97, 30], [-97, 31], [-98, 31], [-97, 30]]
        self.data(feature("a", "LineString", ring[:2]), feature("b", "Polygon", [ring]),
                  feature("c", "MultiPolygon", [[ring], [ring]]), feature("d", "MultiPoint", ring))
        self.assertEqual(self.problems(), [])
        for kind, coordinates, text in (
                ("Polygon", [ring[:3] + [[-97, 30.1]]], "isn't closed"),
                ("Polygon", [ring[:3]], "four points"),
                ("MultiPolygon", [[ring], [ring[:3] + [[-98, 30]]]], "isn't closed"),
                ("LineString", ring[:1], "two points"),
                ("Point", [], "no coordinates"),
                ("Circle", [1, 2], "unknown shape"),
                ("Point", [30.3, -97.7], "swapped"),
                ("Point", [-90.1, 29.9], "outside Texas"),
                ("LineString", [[-97, 30], [30, -97]], "swapped"),
                ("Point", ["-97.7", "30.3"], "not a longitude"),
                ("Point", [-97.7], "not a longitude"),
                ("Polygon", ring, "not a longitude")):
            with self.subTest(kind=kind, coordinates=coordinates):
                self.data(feature("a", kind, coordinates))
                self.finds("feature 1 (a)", text)
        self.write("data/geojson/made.geojson", json.dumps(
            {"type": "FeatureCollection", "features": [feature()]}).replace("30.3", "NaN"))
        self.finds("not a longitude")

    def test_only_a_listed_file_may_leave_texas_and_only_in_its_box(self):
        line = [[-94.0, 31.5], [-93.1, 31.7]]
        self.data(feature("a", "LineString", line))
        self.finds("outside Texas")
        with mock.patch.dict(check_archive.BEYOND_TEXAS, {"made.geojson": (-94.1, 31.2, -93.0, 32.0)}):
            self.assertEqual(self.problems(), [])
            self.data(feature("a", "LineString", line + [[-92.5, 31.7]]))
            self.finds("outside Texas")

    def test_names_sources_and_the_list(self):
        self.data(feature("Mill"), feature(" mill "))
        self.finds("used twice")
        self.data(feature(""))
        self.finds("no name")
        self.data(feature(source=None))
        self.finds("no source")
        self.data(feature(source=None, map_source="Map of Somewhere (1841)"))
        self.assertEqual(self.problems(), [])
        self.data(feature(source=None, map_source="Map of Somewhere (1842)"))
        self.finds("isn't a map in docs/maps/")
        self.data()
        self.finds("FeatureCollection with features")
        self.data(feature(), crs={"properties": {"name": "EPSG:32614"}})
        self.finds("WGS84")
        self.write("data/geojson/README.md", "- `old.geojson`")
        self.finds("doesn't list made.geojson")
        self.finds("lists old.geojson, which isn't there")

    def test_a_known_gap_is_listed_and_a_filled_one_must_leave_the_list(self):
        dams = "data/geojson/colorado_river_dams.geojson"
        (self.root / "data/geojson/made.geojson").rename(self.root / dams)
        self.write("data/geojson/README.md", "- `colorado_river_dams.geojson`")
        with mock.patch.object(check_archive, "SOURCE_UNKNOWN", {"colorado_river_dams.geojson"}):
            self.finds("take it out of SOURCE_UNKNOWN")
            self.replace(dams, '"source": "made up"', '"x": 1')
            archive = check_archive.Archive(self.root).run()
            self.assertEqual((archive.problems, len(archive.look_up)), ([], 1))

    def test_around_texas(self):
        for name, lon, lat in (("El Paso", -106.49, 31.76), ("Brownsville", -97.5, 25.9), ("Texline", -103.02, 36.37),
                               ("Orange", -93.74, 30.09), ("Texarkana", -94.05, 33.43), ("Galveston", -94.8, 29.3),
                               ("Presidio", -104.37, 29.56), ("Del Rio", -100.9, 29.36), ("Laredo", -99.5, 27.51),
                               ("Wichita Falls", -98.49, 33.91), ("Big Bend", -103.25, 29.1)):
            self.assertTrue(check_archive.inside(lon, lat), name)
        for name, lon, lat in (("Oklahoma City", -97.5, 35.5), ("Monterrey", -100.3, 25.7), ("Santa Fe", -105.9, 35.7),
                               ("New Orleans", -90.1, 30), ("Chihuahua", -106.1, 28.6), ("the Gulf", -94, 27),
                               ("no place", 0, 0)):
            self.assertFalse(check_archive.inside(lon, lat), name)


class ThisArchive(unittest.TestCase):
    def test_it_passes(self):
        archive = check_archive.Archive().run()
        self.assertEqual(archive.problems, [])
        self.assertGreater(len(archive.records), 0)

    def test_the_drawn_maps_hold_every_feature_of_the_data(self):
        # Read, not redrawn: the pages in outputs/ still match data/geojson/.
        for data, pages in (("1839_austin_trails", ("1839_austin_trails_overlay", "austin_infrastructure_overview")),
                            ("colorado_river_dams", ("colorado_river_dams_timeline", "austin_infrastructure_overview")),
                            ("joe_texas_locations", ("joe_texas_locations",))):
            features = json.loads((REPO / f"data/geojson/{data}.geojson").read_text(encoding="utf-8"))["features"]
            for page in pages:
                text = (REPO / f"outputs/maps/{page}.html").read_text(encoding="utf-8")
                for f in features:
                    point = f["geometry"]["coordinates"]
                    lon, lat = point if f["geometry"]["type"] == "Point" else point[0]
                    with self.subTest(page=page, feature=f["properties"]["name"]):
                        self.assertIn(f"<b>{f['properties']['name']}</b>", text)
                        self.assertIn(f"[{lat}, {lon}]", text)


if __name__ == "__main__":
    unittest.main()
