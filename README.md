# Texas Infrastructure Archive

This repository preserves historical Texas civil infrastructure materials, with an initial focus on maps, trails, and dam systems.

## Layout

- `assets/maps/` - scanned maps and map imagery
- `assets/photos/` - supporting photographs and related imagery
- `data/geojson/` - extracted geospatial data and derived boundaries
- `docs/maps/` - source notes, provenance, and documentation for individual maps
- `docs/infrastructure/` - reference notes for roads, waterways, dams, and related systems
- `scripts/` - helper scripts for processing, validation, and exports

`assets/photos/` and `docs/infrastructure/` are planned; nothing is in them yet.

## Current Items

17 maps from 1835 to 1893, starting with `assets/maps/18390000_austin_sandusky_city-and-vicinity.jpg`, the 1839 map of City of Austin and Vicinity attributed to W. H. Sandusky.

## Browse

- [Map JPG Gallery](assets/maps/index.md)
- [Map metadata index](docs/maps/index.md)
- [GeoJSON data README](data/geojson/README.md)
- [Outputs README](outputs/README.md)

## Checks

```bash
python3 scripts/check_archive.py       # every map's record, the index pages, the map data
python3 -m unittest discover -s tests  # the check itself, and the scripts that draw maps
```

Both need only Python 3.10 or newer and no network. They run on every pull request.

The check fails when a scan has no `provenance.json`, `url.txt` or `license.txt`, when those disagree, when an index page misses a map or a link doesn't open, or when a feature in `data/geojson/` is misshapen, outside Texas (a file that rightly goes further is listed in the script), listed twice or without a source. What only a person can settle, such as a license never confirmed at the source, it lists as "to look up" without failing.

The tests that draw maps are skipped unless `geopandas`, `matplotlib` and `folium` are installed, and the one that warps the 1839 map unless `rasterio` and `pillow` are. Run them after changing a script:

```bash
python3 -m venv .venv && .venv/bin/pip install geopandas matplotlib folium rasterio pillow
.venv/bin/python -m unittest discover -s tests
```

## Purpose

The archive is organized to keep source media, metadata, and derived data together so future research can trace every asset back to its provenance.
