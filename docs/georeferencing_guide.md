# Georeferencing Guide: Sandusky Austin Map

This guide outlines a practical QGIS workflow for georeferencing `assets/maps/18390000_austin_sandusky_city-and-vicinity.jpg` against modern basemaps.

**Done on 2026-12-30 by `scripts/georeference_sandusky.py`, without QGIS.** The steps below still work for doing it
by hand. What to know first:

- The top of the sheet is about 30 degrees east of north: see its arrow, and "North 30 East" on its boundary lines.
- The street grid is drawn about 16 degrees off from the rest of the sheet, so no fit suits both the grid and the river.
- "To Pilot Knob" runs **north** off the sheet. The Pilot Knob southeast of Austin is no control point for it.
- Barton Creek is called Spring Creek.

| Point | Error | Error when left out of the fit |
|---|---|---|
| Shoal Creek mouth | 260 m | 301 m |
| Waller Creek mouth | 783 m | 891 m |
| Barton Creek mouth | 538 m | 753 m |
| Old Country Club Creek mouth | 356 m | 882 m |
| Hemphill Creek joins Waller Creek | 125 m | 165 m |
| South end of the river bend below Waller Creek | 71 m | 88 m |
| Capitol Square, center | 166 m | 190 m |
| Town grid, northwest corner | 223 m | 267 m |
| Town grid, northeast corner | 283 m | 331 m |

Root mean square 376 m, at 6.397 m per pixel. Two checks that the fit didn't use: the sheet's own scale bar comes to
about 6.6 m per pixel, and Barton's house lands about 250 m from Barton Springs.

## Goal

Align the 1839 Sandusky map of Austin and vicinity to a modern coordinate system so you can digitize trails, river features, and infrastructure with confidence.

## Recommended Base Layers

- OpenStreetMap Standard via XYZ Tiles
- USGS Imagery or a USGS topo/imagery basemap
- Optional: a modern Austin street layer for checking street-memory alignments

## Suggested CRS

- Use `EPSG:4326` for control points and output vectors
- In the QGIS canvas, Web Mercator (`EPSG:3857`) is fine for background tiles

## GCP Targets

The nine points, with pixel and longitude/latitude, are in `outputs/gcp/18390000_austin_sandusky_city-and-vicinity_gcp.json`.
Until 2026-12-30 this guide gave other coordinates for the mouths of Shoal Creek and Waller Creek, which were
800 to 900 m from the real ones, and Pilot Knob as a check point.

## Step-by-Step in QGIS

1. Open QGIS and load an XYZ basemap.
2. Open the `Georeferencer` tool from the `Raster` menu.
3. Load `assets/maps/18390000_austin_sandusky_city-and-vicinity.jpg`.
4. Set the target CRS to `EPSG:4326`.
5. Add the points from the file above.
6. Use `Helmert`. `Thin Plate Spline` bends the sheet through every point, so each error reads zero and tells nothing.
7. Set resampling to `Cubic` for a smoother output image.
8. Inspect the residuals. Revisit any point with a large error.
9. Save the transformed raster as a GeoTIFF.
10. Add the output GeoTIFF back into QGIS and compare it against the basemap.
11. Once the fit looks stable, digitize trails and landmarks into a GeoPackage or GeoJSON layer.

## Practical Tips

- Start with the downtown river confluences because they are the strongest anchors.
- The old river channel and modern lake edges may not line up perfectly, so use the street grid as a secondary sanity check.
- If one point is clearly off, check that it is the right place. If it is, leave it: the error is the 1839 map's own.
- Keep the raw JPG untouched so the georeferenced output remains reproducible.

## Suggested Output Files

- `outputs/georeferenced/18390000_austin_sandusky_city-and-vicinity_georef.tif`
- `outputs/gcp/18390000_austin_sandusky_city-and-vicinity_gcp.json`
- `data/geojson/1839_austin_trails.geojson`

## Next Layer to Digitize

The four roads on the sheet are traced, in `scripts/trace_sandusky_roads.py`. Still to do:
- Colorado River edge and crossings
- key civic landmarks around the Capitol Square and springs
