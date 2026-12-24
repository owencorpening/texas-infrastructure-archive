# QGIS for mapping dams, trails and corridors

Checked 2026-12-24, for issue #1.

## What it does

QGIS is a desktop mapping program. The parts that matter here:

- **Georeferencing old maps.** You click a point on the scan, click the same place on a modern map, and [the georeferencer](https://docs.qgis.org/3.44/en/docs/user_manual/managing_data_source/georeferencer.html) shows how far off each point is (its residual), can save the points to a file, and writes a PDF report.
- **Drawing.** Trails, dams and corridors are [traced on screen](https://docs.qgis.org/3.44/en/docs/training_manual/create_vector_data/create_new_vector.html) over the old map or a modern one. It reads and writes GeoJSON.
- **Finished maps.** A [print layout](https://docs.qgis.org/3.44/en/docs/training_manual/map_composer/map_composer.html) adds title, legend, scale bar and credits, and exports to PNG, SVG or PDF.

## Licence

[GNU GPL version 2](https://qgis.org/license/). It covers the program, not the maps you make with it. Base maps loaded into it keep their own credit lines: OpenStreetMap needs one.

## Cost

Free, with no account. The temporary install took 3.1 GB of disk, shared runtime included.

**Install on this machine** (Ubuntu 26.04):

    flatpak install flathub org.qgis.qgis//stable

It may ask for your password. This is the version I ran, 4.4.0, listed in the [installation guide](https://qgis.org/resources/installation-guide/) and maintained by the Flathub community. Don't pick the `lts` branch: it dates from August 2023, on a runtime that is no longer supported.

`sudo apt install qgis` fails here today, because packages from an older QGIS 3.44 install are still present and conflict (simulated, not run). To use apt, remove them first:

    sudo apt remove qgis-common qgis-providers-common qgis-plugin-grass-common libqgis-native3.44.7
    sudo apt install qgis

That gives Ubuntu's older 3.40.

## Fit for this repo

**The gap it fills is georeferencing.** I ran `scripts/georeference_sandusky.py` unchanged inside QGIS, using QGIS's own copy of GDAL, then loaded the result with `data/geojson/1839_austin_trails.geojson` and exported a picture. QGIS worked. The map didn't: the script's five starter points pull the 1839 sheet into a long diamond and tear it open along the river. Against a simple straight fit, those points are between about 360 and 1,600 metres off.

The script itself says its pixel positions are approximate and should be refined in QGIS, and `docs/georeferencing_guide.md` is already written as a QGIS workflow. `outputs/georeferenced/` is still empty. Finding better points means looking at both maps side by side, which a script can't do.

| Task | Scripts and GeoJSON | QGIS |
|---|---|---|
| Georeference an old map | Points guessed in code, no view of the error | Points clicked, error shown for each |
| Draw a trail or corridor | Coordinates typed by hand; the trails have four or so points each | Traced over the map |
| Remake a published map after a data change | Better: one command, same result every time | Manual, unless scripted |
| Web map for a page | Already done (`generate_output_maps.py`) | Not needed |

So QGIS doesn't replace the scripts. Use it to place points and trace lines, save GeoJSON into `data/geojson/`, and let the scripts draw the published maps.

**Time to a first useful map.** The docs give no figure for this. Their only measure is the [training manual](https://docs.qgis.org/3.44/en/docs/training_manual/foreword/foreword.html), written for a 5-day course that also covers databases and analysis. This job needs only its modules on basic maps, layouts and creating vector data, plus the georeferencer page. My guess is one or two days, following the guide already in this repo.

**What I ran:** QGIS 4.4.0 without its window, from a temporary folder since deleted. The picture took 2 seconds. **What I only read:** the georeferencer, drawing and layout screens, so I can't say how they feel to use.

## Recommendation

**Adopt**, for georeferencing and tracing only. The archive's own guide depends on it, it's free, and the test shows the 1839 map can't be placed properly without it. Keep the Python scripts for the published maps.

First job: redo the Sandusky points in the georeferencer, then retrace the two 1839 trails over the result. The present lines were drawn without a georeferenced map under them.
