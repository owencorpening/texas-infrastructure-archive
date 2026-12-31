# GeoJSON Data

This folder holds vector spatial data derived from historical maps and infrastructure research.

## Current Datasets

- `1839_austin_trails.geojson` - The four roads on the 1839 Sandusky map of Austin, two with a name and two without. `map_label` is the label as written on the map, `confidence` how sure the reading is, and `historical_alignment` the modern road, given only where one is fairly sure. Positions are off by about 400 m on average. Written by `scripts/trace_sandusky_roads.py`; change the traces there, not here
- `cattle_drive_markers.geojson` - The Cattle Drives marker in San Marcos, with its wording, from [HMdb.org](https://www.hmdb.org/m.asp?m=69113). It is about the San Antonio to Austin cattle drives but doesn't name the Chisholm Trail. **HMdb.org doesn't allow commercial use without permission**; otherwise credit it. Written by hand
- `chisholm_trail.geojson` - The Texas part of the Chisholm Trail, from the Kingsville area through San Antonio, Austin and Fort Worth to the Red River, **approximate**, one feature for each county and branch. See the note below. To fetch it again: `.venv/bin/python scripts/fetch_chisholm_trail.py`
- `colorado_river_dams.geojson` - Colorado River dam points from Lake Buchanan to Austin. Positions from the National Inventory of Dams; `construction_year` is the year a dam was completed, and each feature links its sources
- `colorado_river_modern.geojson` - Today's Colorado River and its lakes from Lake Buchanan to Austin, from TxGIO's Texas Rivers, Streams & Waterbodies (USGS data, CC0). To fetch it again: `.venv/bin/python scripts/fetch_river.py`
- `el_camino_real_de_los_tejas.geojson` - The whole designated route of El Camino Real de los Tejas National Historic Trail, from the Rio Grande to Natchitoches, Louisiana, one feature for each county or parish. See the note below. To fetch it again: `.venv/bin/python scripts/fetch_camino_real.py`
- `joe_texas_locations.geojson` - Texas locations of interest from Owen's genealogy/oral-history work with Joe (family origin, extended-family, and work locations)

## Provenance: El Camino Real de los Tejas

- **Source:** National Park Service, National Trails Intermountain Region, from its [data.gov listing](https://catalog.data.gov/dataset/el-camino-real-de-los-tejas-national-historic-trail) ([NPS DataStore 2238909](https://irma.nps.gov/DataStore/Reference/Profile/2238909)), shapefile `elte_nht_100k_line.zip`
- **Date:** published 2017-03-01, fetched 2026-12-30. SHA-256 of the zip file: `e6b11a214e5fe9bf7607ae5cbc0629fa45714be7963c39ee665852e1c0a7cc78`
- **License:** the listing's license field is empty. It is a work of the U.S. federal government, so public domain in the United States. The metadata asks that it not be shown at scales closer than 1:100,000 or used as a legal survey
- **Accuracy:** digitized at 1:100,000 from the trail's management plan, before anyone checked it on the ground. The Park Service says it does not always follow the historic road, and that much of it crosses private land
- **Changes:** converted from NAD83 to WGS84, the 364 pieces joined by county, and thinned to within about 20 m: 6,074 points became 4,142. The length stays the same to 0.01% (about 4,046 km, counting every parallel branch)
- **Left out:** a marker in Buda. On 2026-12-30 neither the Texas Historical Commission's Atlas nor the Historical Marker Database listed an El Camino Real marker there, so it has no point

## Provenance: Chisholm Trail

- **Source:** National Park Service, National Trails, "Chisholm and Western National Historic Trail Feasibility Study Routes": [data.gov listing](https://catalog.data.gov/dataset/chisholm-and-western-national-historic-trail-feasibility-study-routes), [NPS DataStore 2263679](https://irma.nps.gov/DataStore/Reference/Profile/2263679), and its [map service](https://services1.arcgis.com/fBc8EJBxQRMcHlei/arcgis/rest/services/NTIR_OTHER_ChisholmGreatWesternNHTFSEA_ln/FeatureServer). The routes are those of the [final study of May 2019](https://parkplanning.nps.gov/document.cfm?parkID=456&projectID=30803&documentID=96115)
- **Date:** published 2019-06-17, service data from 2021-10-15, fetched 2026-12-30
- **License:** the listing's license field is empty. It is a work of the U.S. federal government, so public domain in the United States. The metadata says it is not a survey product
- **Scale:** drawn at 1:975,744 or larger, and not meant for use at closer scales than that, where 1 mm is about 1 km. That is about ten times coarser than El Camino Real above
- **Accuracy:** the Park Service tested no positions, and drew the route before checking it on the ground, so it may not match the historic trace. The study says that from San Antonio to Austin the trail ran close to today's Interstate 35, and that the branch from the south came by Cuero, Gonzales and Lockhart
- **What the Park Service traced from:** mostly lines plotted on the DeLorme Texas Atlas and Gazetteer, a commercial atlas, and a map named `East_Texas_Cattle_Trails.tif`; near the Red River, Army maps of 1872 and 1875. `traced_from` has it for each feature. Nothing was traced for this archive
- **Changes:** only the pieces in Texas named Chisholm Trail, joined by county and branch, and thinned to within about 20 m: 2,586 points became 694
- **Left out:** markers. On 2026-12-30 neither the Texas Historical Commission's Atlas nor the Historical Marker Database listed a Chisholm Trail marker in Austin, San Marcos, Kyle or Buda, or anywhere in Hays or Travis County. The Cattle Drives marker in San Marcos is about the same drives and has its own file, `cattle_drive_markers.geojson`

## Conventions

- Use GeoJSON FeatureCollection format.
- Store coordinates as WGS84 longitude/latitude.
- Keep source notes in feature properties so the data stays traceable back to the map or reference item.
