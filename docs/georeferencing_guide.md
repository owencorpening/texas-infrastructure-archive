# Georeferencing Guide: Sandusky Austin Map

This guide outlines a practical QGIS workflow for georeferencing `assets/maps/18390000_austin_sandusky_city-and-vicinity.jpg` against modern basemaps.

## Goal

Align the 1839 Sandusky map of Austin and vicinity to a modern coordinate system so you can digitize trails, river features, and infrastructure with confidence.

## Recommended Base Layers

- OpenStreetMap Standard via XYZ Tiles
- USGS Imagery or a USGS topo/imagery basemap
- Optional: a modern Austin street layer for checking street-memory alignments

## Suggested CRS

- Use `EPSG:4326` for control points and output vectors
- In the QGIS canvas, Web Mercator (`EPSG:3857`) is fine for background tiles

## High-Confidence GCP Targets

Use the following ground control points first. The coordinates below are the target map coordinates in longitude/latitude.

1. Confluence of Shoal Creek and Colorado River
   - Target coordinate: `[-97.7558, 30.2695]`
   - Why it helps: anchors the west side of the downtown river edge.

2. Confluence of Waller Creek and Colorado River
   - Target coordinate: `[-97.7375, 30.2658]`
   - Why it helps: anchors the east side of the downtown river edge.

3. Barton Springs / Barton's House landmark location
   - Target coordinate: `[-97.7721, 30.2642]`
   - Why it helps: locks the southwest side of the Austin townsite.

4. Capitol Square site center
   - Target coordinate: `[-97.7398, 30.2756]`
   - Why it helps: central downtown control point tied to the street grid.

5. Optional check point: Pilot Knob corridor
   - Target coordinate: `[-97.6800, 30.1600]`
   - Why it helps: tests the southeast trail projection and catches skew.

## Step-by-Step in QGIS

1. Open QGIS and load an XYZ basemap.
2. Open the `Georeferencer` tool from the `Raster` menu.
3. Load `assets/maps/18390000_austin_sandusky_city-and-vicinity.jpg`.
4. Set the target CRS to `EPSG:4326`.
5. Add the four high-confidence GCPs above in this order:
   - Shoal Creek / Colorado River
   - Waller Creek / Colorado River
   - Barton Springs / Barton's House
   - Capitol Square
6. Add the optional Pilot Knob point if the fit needs a southeast constraint.
7. Use `Helmert` or `Polynomial 1` for a first pass. If the sheet bends unevenly, try `Thin Plate Spline`.
8. Set resampling to `Cubic` for a smoother output image.
9. Inspect the residuals. Revisit any point with a large error.
10. Save the transformed raster as a GeoTIFF.
11. Add the output GeoTIFF back into QGIS and compare it against the basemap.
12. Once the fit looks stable, digitize trails and landmarks into a GeoPackage or GeoJSON layer.

## Practical Tips

- Start with the downtown river confluences because they are the strongest anchors.
- The old river channel and modern lake edges may not line up perfectly, so use the street grid as a secondary sanity check.
- If one point is clearly off, move it before you add more complexity to the transform.
- Keep the raw JPG untouched so the georeferenced output remains reproducible.

## Suggested Output Files

- `outputs/georeferenced/18390000_austin_sandusky_city-and-vicinity_georef.tif`
- `outputs/gcp/18390000_austin_sandusky_city-and-vicinity_gcp.json`
- `data/geojson/1839_austin_trails.geojson`

## Next Layer to Digitize

After the image is georeferenced, trace:
- `Road to Pilot Knob`
- `Road to Nashville`
- Colorado River edge and crossings
- key civic landmarks around the Capitol Square and springs
