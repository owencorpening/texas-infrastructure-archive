# GeoJSON Data

This folder holds vector spatial data derived from historical maps and infrastructure research.

## Current Datasets

- `1839_austin_trails.geojson` - The four roads on the 1839 Sandusky map of Austin, two with a name and two without. `map_label` is the label as written on the map, `confidence` how sure the reading is, and `historical_alignment` the modern road, given only where one is fairly sure. Positions are off by about 400 m on average. Written by `scripts/trace_sandusky_roads.py`; change the traces there, not here
- `cattle_drive_markers.geojson` - The Cattle Drives marker in San Marcos, with its wording, from [HMdb.org](https://www.hmdb.org/m.asp?m=69113). It is about the San Antonio to Austin cattle drives but doesn't name the Chisholm Trail. **HMdb.org doesn't allow commercial use without permission**; otherwise credit it. Written by hand
- `chisholm_trail.geojson` - The Chisholm Trail (cattle drives, about 1867 to 1884) from South Texas to Kansas, one feature for each county and branch. Approximate; see the note below. To fetch all four cattle trails again: `.venv/bin/python scripts/fetch_cattle_trails.py`
- `goodnight_loving_trail.geojson` - The Goodnight-Loving Trail (from 1866), from Fort Belknap through New Mexico and Colorado to Wyoming. Very rough; see the note below
- `great_western_trail.geojson` - The Great Western Trail (from 1874), from South Texas to Ogallala, Nebraska, one feature for each county. Approximate; see the note below
- `shawnee_trail.geojson` - The Shawnee Trail (from the mid-1850s; the drives resumed in 1865 to 1866), from the lower Rio Grande to Sedalia, with branches to St. Louis and Kansas City. Very rough; see the note below
- `colorado_river_dams.geojson` - Colorado River dam points from Lake Buchanan to Austin. Positions from the National Inventory of Dams; `construction_year` is the year a dam was completed, and each feature links its sources
- `colorado_river_modern.geojson` - Today's Colorado River and its lakes from Lake Buchanan to Austin, from TxGIO's Texas Rivers, Streams & Waterbodies (USGS data, CC0). To fetch it again: `.venv/bin/python scripts/fetch_river.py`
- `el_camino_real_de_los_tejas.geojson` - The whole designated route of El Camino Real de los Tejas National Historic Trail, from the Rio Grande to Natchitoches, Louisiana, one feature for each county or parish. See the note below. To fetch it again: `.venv/bin/python scripts/fetch_camino_real.py`
- `joe_texas_locations.geojson` - Texas locations of interest from Owen's genealogy/oral-history work with Joe (family origin, extended-family, and work locations)
- `joe_family_wagon_route.geojson` - The wagon trip of Joe's father's family from near Rosanky by Austin, Oak Hill, Dripping Springs and Johnson City to Fredericksburg, as Joe told it to Owen, one feature for each part. **Approximate**; see the note below. To trace it again: `.venv/bin/python scripts/trace_joe_wagon_route.py`
- `houston_historic_roads.geojson` - Old Houston roads (San Felipe, Washington, Hempstead, Westheimer, Katy, Telephone, Post Oak, and Old Spanish Trail for its name), each with its origin, the year it first appears and what the line rests on; see the note below. To write it again: `.venv/bin/python scripts/make_houston_roads.py`

## Provenance: Joe's family wagon route

- **Story:** Joe, oral history with Owen Corpening. Joe gave the places, not the roads, and no date
- **Line:** traced on five U.S. Geological Survey maps at 1:125,000, from [TopoView](https://ngmdb.usgs.gov/topoview/): Flatonia (1901), Bastrop (1904), Austin (1910), Blanco (1894) and Fredericksburg (1894). They are public domain as works of the U.S. federal government, and carry their own coordinates. The archive's statewide maps are too small to show single roads
- **How:** points picked by eye, with the line following the printed road between them, thinned to within about 20 m
- **Unclear parts:** which way they left Rosanky; a stretch southwest of Bastrop that is only a dashed lane on the map; and the streets inside Austin. There the line takes the most direct mapped road. `confidence` has it for each part. The maps are years apart, and not known to be from the year of the trip
- **Length:** `trip_length` adds the parts up and divides by 15 and 20 miles a day. It is a rough figure for this line, not something Joe said
- **Oak Hill** is placed at the survey's benchmark in Oak Hill on the 1910 map. Joe didn't give the exact spot

## Provenance: El Camino Real de los Tejas

- **Source:** National Park Service, National Trails Intermountain Region, from its [data.gov listing](https://catalog.data.gov/dataset/el-camino-real-de-los-tejas-national-historic-trail) ([NPS DataStore 2238909](https://irma.nps.gov/DataStore/Reference/Profile/2238909)), shapefile `elte_nht_100k_line.zip`
- **Date:** published 2017-03-01, fetched 2026-12-30. SHA-256 of the zip file: `e6b11a214e5fe9bf7607ae5cbc0629fa45714be7963c39ee665852e1c0a7cc78`
- **License:** the listing's license field is empty. It is a work of the U.S. federal government, so public domain in the United States. The metadata asks that it not be shown at scales closer than 1:100,000 or used as a legal survey
- **Accuracy:** digitized at 1:100,000 from the trail's management plan, before anyone checked it on the ground. The Park Service says it does not always follow the historic road, and that much of it crosses private land
- **Changes:** converted from NAD83 to WGS84, the 364 pieces joined by county, and thinned to within about 20 m: 6,074 points became 4,142. The length stays the same to 0.01% (about 4,046 km, counting every parallel branch)
- **Left out:** a marker in Buda. On 2026-12-30 neither the Texas Historical Commission's Atlas nor the Historical Marker Database listed an El Camino Real marker there, so it has no point

## Provenance: Chisholm Trail and Great Western Trail

- **Source:** National Park Service, National Trails, "Chisholm and Western National Historic Trail Feasibility Study Routes": [data.gov listing](https://catalog.data.gov/dataset/chisholm-and-western-national-historic-trail-feasibility-study-routes), [NPS DataStore 2263679](https://irma.nps.gov/DataStore/Reference/Profile/2263679), and its [map service](https://services1.arcgis.com/fBc8EJBxQRMcHlei/arcgis/rest/services/NTIR_OTHER_ChisholmGreatWesternNHTFSEA_ln/FeatureServer). The routes are those of the [final study of May 2019](https://parkplanning.nps.gov/document.cfm?parkID=456&projectID=30803&documentID=96115)
- **Date:** published 2019-06-17, service data from 2021-10-15, fetched 2026-12-30
- **License:** the listing's license field is empty. It is a work of the U.S. federal government, so public domain in the United States. The metadata says it is not a survey product
- **Scale:** drawn at 1:975,744 or larger, and not meant for use at closer scales than that, where 1 mm is about 1 km. That is about ten times coarser than El Camino Real above
- **Accuracy:** the Park Service tested no positions, and drew the route before checking it on the ground, so it may not match the historic trace. The study says that from San Antonio to Austin the trail ran close to today's Interstate 35, and that the branch from the south came by Cuero, Gonzales and Lockhart
- **What the Park Service traced from:** mostly lines plotted on DeLorme state atlases, which are commercial, and a map named `East_Texas_Cattle_Trails.tif`; near the Red River, Army maps of 1872 and 1875. `traced_from` has it for each feature. Nothing was traced for this archive
- **Changes:** joined by county and branch, and thinned to within about 20 m: 5,415 points became 2,324 for the Chisholm Trail and 2,348 became 1,698 for the Great Western. Where the two share a line, south of San Antonio, it is in both files. Until 2026-12-30 `chisholm_trail.geojson` had only the Texas part, which is unchanged
- **Left out:** markers. On 2026-12-30 neither the Texas Historical Commission's Atlas nor the Historical Marker Database listed a Chisholm Trail marker in Austin, San Marcos, Kyle or Buda, or anywhere in Hays or Travis County. The Cattle Drives marker in San Marcos is about the same drives and has its own file, `cattle_drive_markers.geojson`

## Provenance: Shawnee Trail and Goodnight-Loving Trail

- **Why these sources:** on 2026-12-30 neither the National Park Service, TxDOT nor TxGIO was found to publish either route as map data, and no Texas Historical Commission data turned up. Oklahoma's transportation department has a Shawnee line, but only for Oklahoma, and for "authorized reference use only". Bexar County's GIS publishes both, so nothing was traced for this archive
- **Source, Shawnee:** Bexar County, Texas, GIS, layer [CattleTrails](https://www.arcgis.com/home/item.html?id=ff3423a753944606aae15c8ffeeb2d67), last changed 2020-12-10. It says it was digitized from a cattle trail map by the National Park Service's Harpers Ferry Center
- **Source, Goodnight-Loving:** Bexar County, Texas, GIS, layer [GoodnightLovingTrail2](https://www.arcgis.com/home/item.html?id=c5d7da55eb3a4152ad04428f6beb4f93), last changed 2020-11-19. **It doesn't say what it was drawn from.** The CattleTrails layer has this trail too, but with 7 points, 80 to 90 km from Denver and Cheyenne, so it wasn't used
- **License:** the Shawnee layer calls itself public domain as a U.S. government work, but also says "designed for educational use only". The Goodnight-Loving layer names no license and says it was "created for educational purposes only". **Ask Bexar County before using that one commercially**
- **Accuracy:** neither states a scale. The same county layer's Chisholm line is typically 7 km from the Park Service's, and up to 42 km; its Western line is typically 20 km off, and up to 103 km. The Shawnee main line passes 2 km from Waco, 3 km from Sedalia and 36 km from Dallas; the branch to Kansas City is one straight line and the one to St. Louis nearly so. The Goodnight-Loving line passes 3 to 8 km from Fort Belknap, Fort Sumner, Pueblo, Denver and Cheyenne, but 29 km from Horsehead Crossing
- **Changes:** thinned to within about 20 m: 3,103 points became 387 for the Shawnee, 42 became 39 for the Goodnight-Loving

## Provenance: Houston historic roads

- **Origins:** `source` and `source_url` name the page read for each road, `also_read` any others, all on 2026-12-30. The Handbook of Texas Online refused automated reading, so it is **not** a source here; check the stories against it by hand. The Texas General Land Office's Harris County map of 1884 could only be seen as a small picture, too small to trace
- **Not seen:** the Girard map of January 1838. The year for Washington Road rests on what the Old Sixth Ward's history says about it
- **Lines:** `alignment` says how each was drawn. Most are traced by eye on U.S. Geological Survey maps of 1915 (1:24,000: Bellaire, Houston Heights, Hillendahl, Alief, Park Place) and 1922 (1:31,680: Houston Heights), from [TopoView](https://ngmdb.usgs.gov/topoview/), public domain as works of the U.S. federal government. Those of 1915 are blank inside the city, so there the line is today's street from the Census Bureau's TIGERweb. The maps of 1921 and 1922 show the same road on that line for San Felipe (West Dallas Street), Washington and Westheimer
- **Accuracy:** where a traced road still exists, it is mostly within 50 m of today's street. The lines show the roads of 1915 and 1922, not the exact wagon tracks of the 1830s
- **`first_year`:** the earliest year a source or map read gives, not proof that the road began then; `first_year_basis` says which
- **Left out of the 1967 layer:** Uptown and Westheimer. They are on the Bellaire sheet, and TopoView has no edition of it between 1921 and 1982

## Conventions

- Use GeoJSON FeatureCollection format.
- Store coordinates as WGS84 longitude/latitude.
- Keep source notes in feature properties so the data stays traceable back to the map or reference item.
