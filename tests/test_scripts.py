"""The scripts read data/, write to outputs/ and touch nothing else.

Each runs on a temporary copy that holds only the scripts and a small made-up
data file, so it can't lean on anything else in the repo.
"""

import base64
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
MISSING = [p for p in ("geopandas", "matplotlib", "folium") if importlib.util.find_spec(p) is None]

# Runs a script and notes every file that Python opens for writing, moves or
# deletes. Also notes the texts in each picture it saves: an outlined text is
# stored in the file as shapes, so it can't be searched for there.
WATCH = """
import json, os, runpy, sys
try:
    from matplotlib.figure import Figure
    from matplotlib.text import Text
except ImportError:
    pass
else:
    save = Figure.savefig
    def savefig(fig, path, **options):
        save(fig, path, **options)
        fig.canvas.draw()
        texts = [t.get_text() for t in fig.findobj(Text) if t.get_text() and t.get_visible()
                 and t.get_window_extent().overlaps(fig.bbox)]
        with open(os.path.join(os.environ['HOME'], os.path.basename(path) + '.json'), 'w') as f:
            json.dump(texts, f)
    Figure.savefig = savefig
log = open(sys.argv[1], 'w')
def note(event, args):
    if event == 'socket.connect':
        log.write('the network\\n'); log.flush()
    if event == 'open' and isinstance(args[0], (str, bytes)):
        mode, flags = args[1], args[2] or 0
        if (mode and set(mode) & set('wax+')) or flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT):
            log.write(os.path.abspath(os.fsdecode(args[0])) + chr(10))
    elif event in ('os.remove', 'os.rename', 'os.mkdir', 'os.rmdir', 'os.truncate', 'shutil.rmtree'):
        log.write(os.path.abspath(os.fsdecode(args[0])) + chr(10))
    log.flush()
sys.addaudithook(note)
sys.argv = sys.argv[2:]
runpy.run_path(sys.argv[0], run_name='__main__')
"""

def snapshot(folder):
    return {p.relative_to(folder).as_posix(): p.read_bytes()
            for p in folder.rglob("*") if p.is_file() and "__pycache__" not in p.parts}


def collection(*features):
    return json.dumps({"type": "FeatureCollection", "features": [
        {"type": "Feature", "properties": props, "geometry": {"type": kind, "coordinates": coordinates}}
        for props, kind, coordinates in features]})


def background_problems(page):
    """Why the background of an interactive map would fail when the file is opened from disk (issue #10)."""
    layers = re.findall(r"L\.tileLayer\(\s*(\"[^\"]*\")", page)
    problems = [] if layers else ["no background"]
    for address in map(json.loads, layers):
        # Only addresses tried from disk, without a Referer. OpenStreetMap's own tiles refuse that.
        if not address.startswith("https://basemap.nationalmap.gov/"):
            problems.append(f"not known to work from disk: {address}")
    if "U.S. Geological Survey, National Geospatial Program" not in page:
        problems.append("the credit that the USGS asks for is missing")
    return problems


class Background(unittest.TestCase):
    """Needs no map packages, so it also runs on pull requests."""

    def test_the_maps_in_the_repo_work_from_disk(self):
        pages = sorted((REPO / "outputs/maps").glob("*.html"))
        self.assertTrue(pages)
        for page in pages:
            with self.subTest(page.name):
                self.assertEqual(background_problems(page.read_text(encoding="utf-8")), [])

    def test_openstreetmaps_own_tiles_are_refused(self):
        page = 'L.tileLayer(\n "https://tile.openstreetmap.org/{z}/{x}/{y}.png", {})'
        self.assertIn("not known to work from disk: https://tile.openstreetmap.org/{z}/{x}/{y}.png",
                      background_problems(page))


class Copy(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.top = Path(folder.name).resolve()
        self.copy = self.top / "archive"
        self.home = self.top / "home"
        self.home.mkdir()
        shutil.copytree(REPO / "scripts", self.copy / "scripts", ignore=shutil.ignore_patterns("__pycache__"))

    def write(self, name, text):
        path = self.copy / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def run_script(self, name, *path):
        """Run it, check where it wrote, and return the files it made."""
        before = snapshot(self.copy)
        env = {**os.environ, "HOME": str(self.home), "TMPDIR": str(self.home), "MPLCONFIGDIR": str(self.home / "mpl"),
               "XDG_CACHE_HOME": str(self.home / "cache"), "MPLBACKEND": "Agg", "PYTHONDONTWRITEBYTECODE": "1",
               "PYTHONPATH": os.pathsep.join(map(str, path)), "TEST_COPY": str(self.copy)}
        done = subprocess.run([sys.executable, "-c", WATCH, str(self.top / "log"), str(self.copy / "scripts" / name)],
                              cwd=self.home, env=env, capture_output=True, text=True, timeout=300)
        after = snapshot(self.copy)
        self.assertEqual({k: v for k, v in after.items() if k in before}, before, "it changed a file it should only read")
        allowed = (str(self.copy / "outputs"), str(self.home), os.devnull)
        elsewhere = [line for line in (self.top / "log").read_text().splitlines() if not line.startswith(allowed)]
        self.assertEqual(elsewhere, [], "it wrote outside outputs/, or used the network")
        new = {k: v for k, v in after.items() if k not in before}
        self.assertTrue(all(k.startswith("outputs/") for k in new), sorted(new))
        return done, new


SHEET = "18390000_austin_sandusky_city-and-vicinity"
NO_RASTER = [p for p in ("rasterio", "PIL") if importlib.util.find_spec(p) is None]


@unittest.skipIf(NO_RASTER, f"needs {', '.join(NO_RASTER)}, not installed here")
class Georeference(Copy):
    def test_it_stays_in_its_own_copy(self):
        from PIL import Image
        (self.copy / "assets/maps").mkdir(parents=True)
        Image.new("L", (1500, 1692), 200).save(self.copy / f"assets/maps/{SHEET}.jpg")
        done, new = self.run_script("georeference_sandusky.py")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(sorted(new), [f"outputs/gcp/{SHEET}_gcp.json", f"outputs/georeferenced/{SHEET}_georef.tif",
                                       f"outputs/georeferenced/{SHEET}_overlay.webp"])


@unittest.skipIf(MISSING, f"needs {', '.join(MISSING)}, not installed here")
class Drawing(Copy):
    def holds(self, new, name, features):
        for kind in ("png", "svg", "html"):
            self.assertIn(f"outputs/maps/{name}.{kind}", new)
        self.assertTrue(new[f"outputs/maps/{name}.png"].startswith(b"\x89PNG"))
        self.assertIn(b"</svg>", new[f"outputs/maps/{name}.svg"])
        page = new[f"outputs/maps/{name}.html"].decode()
        self.assertEqual(background_problems(page), [])
        drawn = "\n".join(json.loads((self.home / f"{name}.svg.json").read_text()))
        for title, (lon, lat) in features.items():
            self.assertIn(title, drawn)
            self.assertIn(f"<b>{title}</b>", page)
            self.assertIn(f"[{lat}, {lon}]", page)
        return drawn

    def test_trails_and_dams(self):
        self.write(f"outputs/gcp/{SHEET}_gcp.json", json.dumps({"overlay_bounds": [[30.21, -97.81], [30.36, -97.64]]}))
        picture = self.copy / f"outputs/georeferenced/{SHEET}_overlay.webp"
        picture.parent.mkdir(parents=True)
        picture.write_bytes(b"made-up picture")
        self.write("data/geojson/1839_austin_trails.geojson", collection(
            ({"name": "Made-up Road", "era": "Republic of Texas"}, "LineString",
             [[-97.71, 30.21], [-97.69, 30.25], [-97.66, 30.27]])))
        self.write("data/geojson/colorado_river_dams.geojson", collection(
            ({"name": "First Made-up Dam", "construction_year": 1901}, "Point", [-97.81, 30.31]),
            ({"name": "Second Made-up Dam", "construction_year": 1910, "collapse_year": 1915}, "Point", [-97.91, 30.37])))
        self.write("data/geojson/colorado_river_modern.geojson", collection(
            ({"name": "Made-up River"}, "MultiLineString", [[[-97.9, 30.4], [-97.8, 30.3]], [[-97.8, 30.3], [-97.7, 30.25]]]),
            ({"name": "Made-up Lake"}, "Polygon", [[[-97.9, 30.4], [-97.88, 30.4], [-97.88, 30.42], [-97.9, 30.4]]])))
        self.write("data/geojson/el_camino_real_de_los_tejas.geojson", collection(
            ({"name": "Made-up Trail, One County", "trail": "Made-up Trail"}, "LineString", [[-97.75, 30.16], [-97.7, 30.2]]),
            ({"name": "Made-up Trail, Far County"}, "MultiLineString", [[[-99.1, 28.1], [-99.0, 28.2]], [[-99.0, 28.2], [-98.9, 28.2]]])))
        self.write("data/geojson/cattle_drive_markers.geojson", collection(
            ({"name": "Made-up Marker", "inscription": ["Made-up wording"], "source": "Made-up Database"}, "Point", [-97.9, 29.8])))
        self.write("data/geojson/chisholm_trail.geojson", collection(
            ({"name": "Made-up Cattle Trail", "source": "Made-up Study", "notes": "Made-up warning"}, "LineString",
             [[-97.8, 30.16], [-97.75, 30.3]])))
        for number, trail in enumerate(("great_western", "shawnee", "goodnight_loving")):
            self.write(f"data/geojson/{trail}_trail.geojson", collection(
                ({"name": f"Made-up {trail}", "source": f"Made-up {trail} source", "notes": f"Made-up {trail} warning"}, "LineString",
                 [[-100.5 + number, 31.5], [-100.5 + number, 40.5]])))
        self.write("data/geojson/joe_family_wagon_route.geojson", collection(
            ({"name": "Made-up Trip", "trip_length": "Made-up math", "source": "Made-up story", "line_source": "Made-up Sheet"},
             "LineString", [[-97.9, 30.21], [-97.8, 30.22]])))
        done, new = self.run_script("generate_output_maps.py")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(len(new), 11)
        road = {"Made-up Road": (-97.71, 30.21)}
        dams = {"First Made-up Dam": (-97.81, 30.31), "Second Made-up Dam": (-97.91, 30.37)}
        self.holds(new, "1839_austin_trails_overlay", road)
        with self.subTest("the failure is on the timeline, whichever dam it was"):
            self.assertIn("1915 failure", self.holds(new, "colorado_river_dams_timeline", dams))
        with self.subTest("the overview has both legends"):
            drawn = self.holds(new, "austin_infrastructure_overview", {**road, **dams})
            self.assertIn("Dam year", drawn)
            self.assertIn("1839 trail alignment", drawn)
            self.assertIn("El Camino Real de los Tejas", drawn)
            self.assertIn("Chisholm Trail (approximate", drawn)
        with self.subTest("the 1839 map is in the overview alone, and off at first"):
            pages = {k: v.decode() for k, v in new.items() if k.endswith(".html")}
            stored = "data:image/webp;base64," + base64.b64encode(b"made-up picture").decode()
            self.assertEqual([k for k, page in pages.items() if stored in page],
                             ["outputs/maps/austin_infrastructure_overview.html"])
            page = pages["outputs/maps/austin_infrastructure_overview.html"]
            layer = re.search(r"var (image_overlay_\w+) = L\.imageOverlay", page)[1]
            self.assertIn(f'"1839 Sandusky map (see-through)" : {layer}', page)
            self.assertNotIn(f"{layer}.addTo(", page)
        with self.subTest("both trails are whole and on at first; on their own map the other layers are off"):
            shown = {}
            for name in ("austin_infrastructure_overview", "el_camino_real_central_texas"):
                page = pages[f"outputs/maps/{name}.html"]
                self.assertEqual(background_problems(page), [])
                for text in ("Made-up Trail, One County", "Made-up Trail, Far County", "[28.1, -99.1]",
                             "Made-up Cattle Trail", "Made-up Study", "Made-up warning", "[30.16, -97.8]",
                             "Made-up Marker", "Made-up wording", "Made-up Database", "[29.8, -97.9]",
                             "Made-up Road", "First Made-up Dam"):
                    self.assertIn(text, page)
                layers = dict(re.findall(r'"([^"]+)" : (feature_group_\w+)', page))
                shown[name] = [label for label, layer in layers.items() if f"{layer}.addTo(" in page]
            trails = ["El Camino Real de los Tejas (National Park Service route)",
                      "Chisholm Trail (approximate, National Park Service study)", "Cattle-drive markers"]
            self.assertEqual(shown["el_camino_real_central_texas"], trails)
            for text in ("Made-up Trip", "Made-up math", "Made-up story", "Made-up Sheet", "[30.21, -97.9]",
                         '"Wagon trip to Fredericksburg (approximate)" :'):
                self.assertIn(text, pages["outputs/maps/el_camino_real_central_texas.html"])
                self.assertNotIn(text, pages["outputs/maps/austin_infrastructure_overview.html"])
            self.assertEqual(shown["austin_infrastructure_overview"],
                             [*trails, "1839 trail alignments (Republic era)", "Colorado River dams"])
        with self.subTest("the four cattle trails are on at first, each in its own color, and El Camino Real is off"):
            page = pages["outputs/maps/texas_cattle_trails.html"]
            self.assertEqual(background_problems(page), [])
            layers = dict(re.findall(r'"([^"]+)" : (feature_group_\w+)', page))
            self.assertEqual([label for label, layer in layers.items() if f"{layer}.addTo(" in page],
                             ["Goodnight-Loving Trail", "Great Western Trail", "Chisholm Trail", "Shawnee Trail"])
            self.assertIn("El Camino Real de los Tejas (National Park Service route)", layers)
            self.assertEqual(len(set(re.findall(r'"color": "(#\w+)"', page))), 5)
            legend = page[page.index('id="legend"'):]
            for text in ("from 1866", "from 1874", "about 1867 to 1884", "mid-1850s", "Fort Sumner", "Ogallala", "Abilene", "Sedalia"):
                self.assertIn(text, legend)
            for text in ("Made-up Cattle Trail", "Made-up Study", *(f"Made-up {trail}{end}" for end in (" source", " warning")
                         for trail in ("great_western", "shawnee", "goodnight_loving"))):
                self.assertIn(text, page)
        for name in ("1839_austin_trails_overlay", "austin_infrastructure_overview"):
            with self.subTest("the map says that the river is today's", name=name):
                drawn = " ".join(json.loads((self.home / f"{name}.svg.json").read_text()))
                self.assertIn("lakes today (modern course)", drawn)
                self.assertIn("river of 1839 ran differently", drawn)
                self.assertIn("approximate, not surveyed", drawn)

    def test_joes_locations(self):
        places = {"Made-up Farm": ("origin", [-97.6, 30.2]), "Made-up Town": ("extended-family", [-99.1, 31.5]),
                  "Made-up Yard": ("work", [-97.1, 32.7]), "Made-up Stop": ("trip", [-97.9, 30.2])}
        self.write("data/geojson/joe_texas_locations.geojson", collection(
            *(({"name": name, "category": category}, "Point", at) for name, (category, at) in places.items())))
        self.write("data/geojson/joe_family_wagon_route.geojson", collection(
            ({"name": "Made-up Trip", "trip_length": "Made-up math", "source": "Made-up story", "line_source": "Made-up Sheet"},
             "LineString", [[-97.9, 30.21], [-97.8, 30.22]])))
        done, new = self.run_script("generate_joe_locations_map.py")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(len(new), 3)
        self.holds(new, "joe_texas_locations", {name: at for name, (_, at) in places.items()})
        page = new["outputs/maps/joe_texas_locations.html"].decode()
        for text in ("Made-up Trip", "Made-up math", "Made-up story", "Made-up Sheet", "[30.21, -97.9]"):
            self.assertIn(text, page)

    def test_a_location_in_no_known_category_is_refused_not_left_off(self):
        self.write("data/geojson/joe_texas_locations.geojson", collection(
            ({"name": "Made-up School", "category": "school"}, "Point", [-97.6, 30.2])))
        self.write("data/geojson/joe_family_wagon_route.geojson", collection(
            ({"name": "Made-up Trip", "trip_length": "Made-up math", "source": "Made-up story", "line_source": "Made-up Sheet"},
             "LineString", [[-97.9, 30.21], [-97.8, 30.22]])))
        done, new = self.run_script("generate_joe_locations_map.py")
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("Made-up School", done.stderr)
        self.assertEqual(new, {})


if __name__ == "__main__":
    unittest.main()
