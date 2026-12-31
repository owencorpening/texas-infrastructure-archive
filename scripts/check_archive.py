#!/usr/bin/env python3
"""Check that every map can be traced to its source, and that the map data is sound.

    python3 scripts/check_archive.py

Plain Python, nothing to install, no network. Prints each problem and ends with
exit code 1 if there is one. Things only a person can settle are listed at the
end as "to look up"; they don't fail the check.
"""

from __future__ import annotations

import difflib
import html
import json
import math
import re
import sys
from pathlib import Path
from urllib.parse import unquote

REPO = Path(__file__).resolve().parent.parent

# Pages that must list every map once.
INDEX_PAGES = ("docs/maps/index.md", "docs/maps/gallery.md", "assets/maps/index.md")

# Data files with features that name no source, though data/geojson/README.md
# asks for one. Take a file out of this list once its sources are in.
SOURCE_UNKNOWN: set[str] = set()

# A coarse line around Texas, a little outside the real border (longitude,
# latitude). It catches a wrong place, not a point a few miles off.
AROUND_TEXAS = [
    (-103.2, 36.6), (-99.9, 36.6), (-99.9, 34.7), (-98.0, 34.3), (-96.5, 34.05),
    (-94.35, 33.8), (-93.95, 33.6), (-93.95, 32.0), (-93.4, 31.2), (-93.6, 29.5),
    (-95.0, 28.7), (-96.9, 27.6), (-97.0, 25.75), (-97.6, 25.75), (-99.2, 26.3),
    (-99.65, 27.5), (-100.4, 28.2), (-100.8, 29.1), (-101.5, 29.65), (-102.3, 29.7), (-102.7, 29.55),
    (-103.2, 28.85), (-104.6, 29.45), (-105.1, 30.5), (-106.7, 31.65), (-106.75, 32.1),
    (-103.2, 32.1),
]


# Files that rightly go past Texas, and how far: a box of west, south, east, north.
BEYOND_TEXAS = {
    "el_camino_real_de_los_tejas.geojson": (-94.1, 31.2, -93.0, 32.0),  # the trail's end near Natchitoches, Louisiana
    "chisholm_trail.geojson": (-98.8, 33.6, -97.0, 39.1),  # Oklahoma and Kansas
    "great_western_trail.geojson": (-101.9, 34.0, -98.8, 41.3),  # Oklahoma, Kansas and Nebraska
    "shawnee_trail.geojson": (-97.5, 33.6, -90.3, 39.2),  # Oklahoma, Kansas and Missouri
    "goodnight_loving_trail.geojson": (-105.1, 31.8, -103.9, 42.5),  # New Mexico, Colorado and Wyoming
}


def inside(lon: float, lat: float, ring=AROUND_TEXAS) -> bool:
    result = False
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
        if (y1 > lat) != (y2 > lat) and lon < (x2 - x1) * (lat - y1) / (y2 - y1) + x1:
            result = not result
    return result


def words(text: str) -> list[str]:
    """The words of a title, without years, "(1890s)" or the like."""
    text = re.sub(r"\b1[5-9]\d\d(s\b|\b)", " ", text.lower().replace("’", "'"))
    return re.findall(r"[a-z]+(?:'[a-z]+)?", text)


def same_title(label: str, title: str, makers: str = "") -> bool:
    """Whether a page's name for a map fits its record.

    The page may leave words out, and add the maker's name or initials. One
    letter may differ: the 1856 map's source spells "Lastest".
    """
    known = words(title) + words(makers) + [w[0] for w in words(makers)]
    return all(difflib.get_close_matches(w, known, 1, 0.85) for w in words(label)) and bool(words(label))


def years_in(text: str) -> set[str]:
    return set(re.findall(r"\b1[5-9]\d\d\b", text))


class Archive:
    def __init__(self, root: Path = REPO):
        self.root = Path(root)
        self.problems: list[str] = []
        self.look_up: list[str] = []
        self.records: dict[str, dict] = {}

    def problem(self, where, text):
        if isinstance(where, Path):
            where = where.relative_to(self.root).as_posix()
        self.problems.append(f"{where}: {text}")

    def read(self, path: Path) -> str | None:
        try:
            text = path.read_text(encoding="utf-8").strip()
        except FileNotFoundError:
            self.problem(path, "missing")
        except UnicodeDecodeError:
            self.problem(path, "not UTF-8 text")
        else:
            if text:
                return text
            self.problem(path, "empty")
        return None

    def read_json(self, path: Path):
        text = self.read(path)
        if text is None:
            return None
        try:
            # NaN and Infinity are not JSON, but Python takes them.
            data = json.loads(text, parse_constant=lambda name: float("nan"))
        except ValueError as e:
            self.problem(path, f"not valid JSON: {e}")
            return None
        if not isinstance(data, dict):
            self.problem(path, "should be a JSON object")
            return None
        return data

    # --- maps -----------------------------------------------------------

    def check_maps(self):
        scans_dir, docs_dir = self.root / "assets/maps", self.root / "docs/maps"
        scans = {p.stem: p for p in scans_dir.iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".tif", ".tiff")}
        folders = {p.name: p for p in docs_dir.iterdir() if p.is_dir()}
        for name in sorted(scans.keys() - folders.keys()):
            self.problem(scans[name], f"has no folder docs/maps/{name}/")
        for name in sorted(folders.keys() - scans.keys()):
            self.problem(folders[name], "has no scan in assets/maps/")
        addresses: dict[str, str] = {}
        for name in sorted(folders):
            self.check_record(folders[name], scans.get(name), addresses)
        for page in INDEX_PAGES:
            self.check_index(self.root / page, sorted(scans.keys() | folders.keys()))

    def check_record(self, folder: Path, scan: Path | None, addresses: dict):
        name = folder.name
        record_file = folder / "provenance.json"
        record = self.read_json(record_file)
        url = self.read(folder / "url.txt")
        license_text = self.read(folder / "license.txt")

        if license_text and re.search(r"\bverify\b", license_text, re.I):
            self.look_up.append(f"docs/maps/{name}/license.txt: the rights were never confirmed at the source")
        if url and not re.fullmatch(r"https?://[^\s/]+\.[^\s/]+/\S+", url):
            self.problem(folder / "url.txt", f"should be one web address, not {url[:80]!r}")
        if url:
            key = re.sub(r"^https?://(www\.)?", "", url).rstrip("/")
            if key in addresses:
                self.problem(folder / "url.txt", f"the same address as {addresses[key]}")
            addresses.setdefault(key, name)
        if record is None:
            return
        self.records[name] = record

        title = record.get("title")
        if not isinstance(title, str) or not title.strip():
            self.problem(record_file, "no title")
        if record.get("source_url") != url and url:
            self.problem(record_file, f"source_url is {record.get('source_url')!r}, but url.txt has {url!r}")

        # The name starts with the year and four more digits: 0000, or a number
        # that keeps two maps of one year apart.
        year, span = record.get("year"), record.get("year_range")
        m = re.match(r"(\d{4})\d{4}_", name)
        if not m:
            self.problem(folder, "the name should start with eight digits, the first four the year")
        if (year is None) == (span is None):
            self.problem(record_file, "needs either year or year_range")
        elif span is not None:
            if not re.fullmatch(r"\d{3}0s", str(span)):
                self.problem(record_file, f"year_range should look like 1890s, not {span!r}")
            elif m and m[1] != str(span)[:4]:
                self.problem(record_file, f"the name says {m[1]}, year_range says {span}")
        elif type(year) is not int:
            self.problem(record_file, f"year should be a number, not {year!r}")
        elif m and int(m[1]) != year:
            self.problem(record_file, f"the name says {m[1]}, year says {year}")
        if license_text and year is not None:
            for other in sorted(years_in(license_text) - {str(year)}):
                self.problem(folder / "license.txt", f"names the year {other}, the record says {year}")

        image = record.get("image_file")
        if not isinstance(image, str) or not (self.root / image).is_file():
            self.problem(record_file, f"image_file {image!r} doesn't exist")
        elif scan and self.root / image != scan:
            self.problem(record_file, f"image_file is {image}, not this map's own scan")
        elif scan and scan.suffix.lower() in (".jpg", ".jpeg"):
            with scan.open("rb") as f:
                start = f.read(3)
                f.seek(-2, 2) if scan.stat().st_size > 5 else None
                if start != b"\xff\xd8\xff" or f.read(2) != b"\xff\xd9":
                    self.problem(scan, "not a whole JPEG file")

    def check_index(self, page: Path, names: list[str]):
        text = self.read(page)
        if text is None:
            return
        entries = {}   # map -> (label, link) pairs, without the "jpg" links
        for label, target in links(text):
            m = re.search(r"(?:^|/)(\d{8}_[^/]+?)(?:/|\.\w+)?$", target)
            if m and label.lower() != "jpg":
                entries.setdefault(m[1], []).append(label)
        for name in names:
            found = entries.pop(name, [])
            if len(found) != 1:
                self.problem(page, f"lists {name} {len(found)} times, not once")
            record = self.records.get(name)
            if not record or not isinstance(record.get("title"), str):
                continue
            makers = record.get("cartographers") or [record.get("cartographer") or record.get("draftsman") or ""]
            for label in found:
                if not same_title(label, record["title"], " ".join(map(str, makers))):
                    self.problem(page, f"calls {name} {label!r}, the record says {record['title']!r}")
                when = str(record.get("year") or record.get("year_range") or "")[:4]
                for other in sorted(years_in(label) - years_in(record["title"]) - {when}):
                    self.problem(page, f"gives {name} the year {other}, the record says {when}")
        for name in entries:
            self.problem(page, f"lists {name}, which isn't in the archive")
        if page.parent == self.root / "docs/maps":
            for name in names:
                if f"assets/maps/{name}." not in text:
                    self.problem(page, f"has no link to the scan of {name}")

    def check_links(self):
        """Every link and picture inside the repo, on every page, opens."""
        for page in sorted(self.root.rglob("*.md")):
            if ".git" in page.parts:
                continue
            for _, target in links(page.read_text(encoding="utf-8")):
                if re.match(r"[a-z][a-z0-9+.-]*:|//|#", target, re.I):
                    continue
                path = unquote(target.split("#")[0].split("?")[0])
                if path.startswith("/") or not (page.parent / path).exists():
                    self.problem(page, f"the link {target} doesn't open")

    # --- map data ---------------------------------------------------------

    def check_data(self):
        folder = self.root / "data/geojson"
        files = sorted(folder.glob("*.*json"))
        listed = self.read(folder / "README.md") or ""
        for file in files:
            if f"`{file.name}`" not in listed:
                self.problem(folder / "README.md", f"doesn't list {file.name}")
            data = self.read_json(file)
            if data is not None:
                self.check_geojson(file, data)
        for name in re.findall(r"`([\w.-]+\.geojson)`", listed):
            if not (folder / name).is_file():
                self.problem(folder / "README.md", f"lists {name}, which isn't there")

    def check_geojson(self, file: Path, data: dict):
        features = data.get("features")
        if data.get("type") != "FeatureCollection" or not isinstance(features, list) or not features:
            self.problem(file, "should be a FeatureCollection with features")
            return
        if "crs" in data and "CRS84" not in json.dumps(data["crs"]) and "4326" not in json.dumps(data["crs"]):
            self.problem(file, "should be in WGS84 longitude and latitude")
        seen = set()
        no_source = []
        for number, feature in enumerate(features, 1):
            feature = feature if isinstance(feature, dict) else {}
            props = feature.get("properties") or {}
            name = props.get("name")
            who = f"feature {number} ({name})" if name else f"feature {number}"
            if feature.get("type") != "Feature":
                self.problem(file, f"{who}: type should be Feature")
            if not isinstance(name, str) or not name.strip():
                self.problem(file, f"{who}: no name")
            else:
                key = " ".join(name.lower().split())
                if key in seen:
                    self.problem(file, f"{who}: the name is used twice")
                seen.add(key)
            self.check_source(file, who, props, no_source)
            shape = feature.get("geometry")
            for text in shape_problems(shape, BEYOND_TEXAS.get(file.name)):
                self.problem(file, f"{who}: {text}")
        if file.name in SOURCE_UNKNOWN:
            if no_source:
                self.look_up.append(f"data/geojson/{file.name}: no source for {', '.join(no_source)}")
            else:
                self.problem("scripts/check_archive.py", f"{file.name} has its sources now; take it out of SOURCE_UNKNOWN")
        else:
            for who in no_source:
                self.problem(file, f"{who}: no source or map_source")

    def check_source(self, file: Path, who: str, props: dict, no_source: list):
        map_source, source = props.get("map_source"), props.get("source")
        if not (map_source or source):
            no_source.append(props.get("name") or who)
        if map_source:
            # "City of Austin and Vicinity (1839)" must be a map in the archive.
            fits = [r for r in self.records.values() if isinstance(r.get("title"), str)
                    and same_title(map_source, r["title"]) and years_in(map_source) <= {str(r.get("year"))}]
            if not fits:
                self.problem(file, f"{who}: map_source {map_source!r} isn't a map in docs/maps/")

    def run(self):
        self.check_maps()
        self.check_links()
        self.check_data()
        return self


def links(text: str) -> list[tuple[str, str]]:
    """(label, target) of every link and picture, in Markdown and in HTML."""
    text = re.sub(r"```.*?```|`[^`\n]*`", " ", text, flags=re.S)
    found = [(m[1], m[2]) for m in re.finditer(r"\[([^\]]*)\]\(<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\)", text)]
    for m in re.finditer(r"<a\b[^>]*?href=\"([^\"]+)\"[^>]*>(.*?)</a>", text, re.S | re.I):
        found.append((" ".join(re.sub(r"<[^>]+>", " ", m[2]).split()), m[1]))
    found = [(html.unescape(label), html.unescape(target)) for label, target in found]
    # A picture counts for "does it open", not as an entry: no map name label.
    found += [("jpg", html.unescape(m[1])) for m in re.finditer(r"<img\b[^>]*?src=\"([^\"]+)\"", text, re.I)]
    return found


def shape_problems(shape, beyond=None) -> list[str]:
    """What is wrong with one GeoJSON geometry. It may also lie in the box beyond Texas, if there is one."""
    if not isinstance(shape, dict):
        return ["no geometry"]
    kind, coords = shape.get("type"), shape.get("coordinates")
    depth = {"Point": 0, "MultiPoint": 1, "LineString": 1, "MultiLineString": 2, "Polygon": 2, "MultiPolygon": 3}.get(kind)
    if depth is None:
        return [f"unknown shape {kind!r}"]
    if not isinstance(coords, list) or not coords:
        return ["no coordinates"]
    found: list[str] = []

    def point(p):
        if not (isinstance(p, list) and 2 <= len(p) <= 3 and all(type(n) in (int, float) and math.isfinite(n) for n in p)):
            found.append(f"{p!r} is not a longitude and a latitude")
        elif beyond and beyond[0] <= p[0] <= beyond[2] and beyond[1] <= p[1] <= beyond[3]:
            pass
        elif not inside(p[0], p[1]):
            swapped = inside(p[1], p[0])
            found.append(f"{p[:2]} is outside Texas" + ("; latitude and longitude are swapped" if swapped else ""))

    def line(points):
        if not isinstance(points, list):
            found.append(f"{points!r} is not a list of points")
            return
        for p in points:
            point(p)
        if kind.endswith("LineString") and len(points) < 2:
            found.append("a line needs two points")
        if kind.endswith("Polygon"):
            if len(points) < 4:
                found.append("an area needs four points, the last the same as the first")
            elif points[0] != points[-1]:
                found.append("the area isn't closed: the last point should be the same as the first")

    def walk(part, level):
        if level == 0:
            point(part)
        elif level == 1:
            line(part)
        elif not isinstance(part, list) or not part:
            found.append("an empty part")
        else:
            for p in part:
                walk(p, level - 1)

    walk(coords, depth)
    return found


def main() -> int:
    archive = Archive().run()
    for text in archive.problems:
        print(f"problem: {text}")
    if archive.look_up:
        print("to look up (these don't fail the check):")
        for text in archive.look_up:
            print(f"  {text}")
    print(f"{len(archive.records)} maps, {len(archive.problems)} problem(s), {len(archive.look_up)} to look up")
    return 1 if archive.problems else 0


if __name__ == "__main__":
    sys.exit(main())
