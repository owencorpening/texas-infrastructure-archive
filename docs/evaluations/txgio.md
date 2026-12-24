# TxGIO (formerly TNRIS) as a source of maps and imagery

Checked 2026-12-24, for issue #2.

## What it does

The Texas Geographic Information Office, part of the Texas Water Development Board, publishes the state's map data through its [DataHub](https://data.geographic.texas.gov/) and keeps an archive of over a million historical aerial photos, [dating back to 1927](https://geographic.texas.gov/research-distribution-center/index.html).

The catalogue has an open API that needs no key: <https://api.tnris.org/api/v1/>. On this date it listed 2,348 collections:

- **Historical aerials:** 2,107 collections, every one marked `Order_Only`. The API gives the date, county and agency, not the pictures.
- **Imagery, lidar elevation, water, basemap and land cover layers:** the other 241, nearly all downloadable or linked. Formats are mainly JP2 and TIFF for imagery, LAZ and IMG for elevation, and SHP and GDB for vector layers.

Some layers are also live map services that return a picture or features for any area you ask for: rivers and lakes, watershed boundaries, contours, low water crossings. I found no collection of historic trails, and no list of dams as points.

## Licence

Every collection but one is marked CC0 (public domain) in the catalogue, the historical aerials included, so no credit line is required. TxGIO's [copyright policy](https://geographic.texas.gov/site-policies.html) adds: "The Texas Water Development Board freely grants permission to copy and distribute its materials. The agency would appreciate acknowledgment."

The exception is the [Texas Imagery Service](https://geographic.texas.gov/texas-imagery-service.html): recent 6-inch imagery, licensed from Hexagon, for government agencies only. Don't use it.

Suggested credits (my wording, not TxGIO's):

- Aerial photo: `Photo: [agency], [date]. Texas Geographic Information Office. Public domain (CC0).`
- Data or map: `Data: Texas Geographic Information Office and [source, e.g. USGS]. Public domain (CC0).`

## Cost

Downloads and the API are free. Historical photos carry [copying fees](https://geographic.texas.gov/research-distribution-center/historical-imagery-archive.html), with no refunds and 3 to 10 business days' wait:

| Item | Price |
|---|---|
| Search, one site and one year | $30 |
| Search, several years or sites | $60 |
| Search, when you name the frames | $15 |
| Each scanned frame | $10 (georeferenced: $20) |
| Download delivery, up to 10 GB | $7 |

One georeferenced frame of one site in one year therefore comes to about $57.

## Fit for this repo

Good for dams and rivers, weak for trails. The archive's maps run from 1835 to the 1890s; TxGIO starts in the 1920s, so it covers what came after them. The best finds:

| Source | Date | Get it | Use |
|---|---|---|---|
| [Travis County, USDA aerials](https://api.tnris.org/api/v1/collections_catalog/?collection_id=40346430-5222-4463-9764-071a883200c0) | 1940-09-12 | Order | Earliest Travis County set listed. Mansfield Dam was still being built (this archive dates the work 1937–1941), so it may show the valley as Lake Travis began to fill |
| [Travis County, USDA aerials](https://api.tnris.org/api/v1/collections_catalog/?collection_id=910b7bd9-6c93-4d3c-9b31-bd8fcad29387) | 1951-01-18 | Order | The "after" picture |
| [Lower Colorado River Authority lidar](https://api.tnris.org/api/v1/collections_catalog/?collection_id=ab743202-206c-4c37-99b1-9a46db93bd4c) | 2007 | Free | Terrain along the upper Highland Lakes, including the Lake Buchanan and Marble Falls sheets. No Mansfield Dam sheet |
| [TCEQ Dam Safety Sites lidar](https://api.tnris.org/api/v1/collections_catalog/?collection_id=fda08eb6-8daa-4daf-bfec-0fb0891cb732) | 2012 | Free | Eleven small dam sites in Central and East Texas |
| [Texas Rivers, Streams & Waterbodies](https://feature.geographic.texas.gov/arcgis/rest/services/Hydrography/Tx_Rivers_Streams_Waterbodies/MapServer) | 2025 | Free, live | River and lake base for any Texas map |

The catalogue dates are for whole collections. Whether a 1940 frame covers a particular spot is only known after TxGIO searches.

**What I ran:** the full catalogue download, and one sample from the rivers service (a 65 KB picture of the Lake Travis area, not kept). **What I couldn't try:** the DataHub site and its download files refuse scripted requests (HTTP 403), so I tested no file download and didn't check whether ordering needs an account. Open them in a browser. Files are big: elevation sheets run about 28 to 42 MB, point clouds over 200 MB, and the statewide rivers file 1.8 GB. **What I only read:** the prices, policies and archive pages.

## Recommendation

**Adopt**, as a free source for water, terrain and modern base layers. The rights are the clearest of any source here, and nothing has to be installed.

Treat the historical aerials as a separate small purchase, only when an article needs one. The first worth buying is the September 1940 Travis County set at Mansfield Dam: ask TxGIO which frames cover the dam before paying for a scan.
