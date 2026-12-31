# Outputs

This folder is for generated files from georeferencing, digitizing, and spatial processing.

## Suggested Subfolders

- `georeferenced/` - warped rasters and exported GeoTIFFs
- `gcp/` - saved ground control point references and notes

`scripts/georeference_sandusky.py` writes both for the 1839 Sandusky map. Its `_gcp.json` lists every control point with its error.

Keep generated artifacts here so they remain separate from source maps and curated data.
