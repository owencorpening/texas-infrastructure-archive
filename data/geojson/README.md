# GeoJSON Data

This folder holds vector spatial data derived from historical maps and infrastructure research.

## Current Datasets

- `1839_austin_trails.geojson` - The four roads on the 1839 Sandusky map of Austin, two with a name and two without. `map_label` is the label as written on the map, `confidence` how sure the reading is, and `historical_alignment` the modern road, given only where one is fairly sure. Positions are off by about 400 m on average. Written by `scripts/trace_sandusky_roads.py`; change the traces there, not here
- `colorado_river_dams.geojson` - Colorado River dam points from Lake Buchanan to Austin. Positions from the National Inventory of Dams; `construction_year` is the year a dam was completed, and each feature links its sources
- `colorado_river_modern.geojson` - Today's Colorado River and its lakes from Lake Buchanan to Austin, from TxGIO's Texas Rivers, Streams & Waterbodies (USGS data, CC0). To fetch it again: `.venv/bin/python scripts/fetch_river.py`
- `joe_texas_locations.geojson` - Texas locations of interest from Owen's genealogy/oral-history work with Joe (family origin, extended-family, and work locations)

## Conventions

- Use GeoJSON FeatureCollection format.
- Store coordinates as WGS84 longitude/latitude.
- Keep source notes in feature properties so the data stays traceable back to the map or reference item.
