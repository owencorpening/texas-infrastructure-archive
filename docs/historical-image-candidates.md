# Candidate Historical Images — Texas Infrastructure

Research pass for expanding the archive with public-domain / open-license historical images,
prioritizing infrastructure (dams, rail, roads, bridges, water systems, ports) and pre-1923 or
otherwise clearly public-domain material. **Nothing here has been downloaded** — this is a
review list only. Rights status marked "Ambiguous" needs a human check of the individual item
page before anything is pulled into `assets/`, per the repo's own practice of recording *why*
something is public domain rather than trusting an aggregator's badge (see
`docs/maps/18390000_austin_sandusky_city-and-vicinity/license.txt`, which cites the 1839
creation date and Republic of Texas GLO authorship rather than just linking Portal to Texas
History).

Sources were checked in the requested priority order. Two research notes up front:

- I could not verify individual item pages by direct fetch in this environment (LOC, Portal to
  Texas History, and GLO all return 403 / robots-disallowed to automated fetches here), so
  rights/date/description below come from search-result snippets and each institution's
  documented default policy, not a page-by-page read. Confirm each item's own rights statement
  before use.
- `docs/infrastructure/` doesn't exist yet in this repo checkout (see the note in
  `outputs/maps/index.md`), so there's no existing provenance-note convention for
  non-map infrastructure items to follow yet — the "Repo slot" column below proposes one,
  modeled on how `docs/maps/<slug>/{provenance.json,license.txt,url.txt}` already works for maps.

## 1. Library of Congress — Prints & Photographs / HAER / HABS

HAER and HABS records are federally produced (National Park Service) and LOC publishes them
with **"no known restrictions on publication"** as standard policy — the most reliably
public-domain category on this list.

| Source URL | Rights/license | Date | Description | Repo slot |
|---|---|---|---|---|
| [Medina Dam, Mico, Medina County, TX](https://www.loc.gov/pictures/item/tx1161/) | Public domain — HAER federal documentation | Dam built 1911–1913; HAER photos likely 1930s–1960s survey | One of the earliest large irrigation dams in Texas (Medina River); measured drawings + photos | `assets/photos/dams/` (new) |
| [Southern Pacific Railroad Bridge, Rio Grande, El Paso (HAER TX-77)](https://www.loc.gov/item/tx0945/) | Public domain — HAER | Bridge era ~1880s–1900s; HAER survey photos later | Rail bridge spanning the Rio Grande at El Paso | `assets/photos/rail/` (new) |
| [Southern Pacific RR, Pecos River Bridge, Langtry (HAER TX-75)](https://www.loc.gov/resource/hhh.tx0894.photos?st=gallery) | Public domain — HAER | Bridge built 1892 | Famous high trestle over the Pecos River canyon | `assets/photos/rail/` (new) |
| [Galveston, Harrisburg & San Antonio Railway Bridge, Clear Creek, Seabrook (HAER)](https://www.loc.gov/pictures/item/tx0856/) | Public domain — HAER | 19th–early 20th c. rail corridor | Rail bridge, Harris County | `assets/photos/rail/` (new) |
| [El Paso Brick Company Bridge, Rio Grande (HAER)](https://www.loc.gov/pictures/item/tx1363/) | Public domain — HAER | Early 20th c. | Rio Grande crossing, El Paso/Sunland Park | `assets/photos/bridges/` (new) |
| [Seawall and beach, Galveston, Texas](https://www.loc.gov/item/2016810317/) | Public domain — pre-1923, Detroit Publishing Co. (LOC: no known restrictions) | c. 1900s–1910s | Galveston Seawall, built after the 1900 hurricane | `assets/photos/ports/` (new) |
| [Man standing on portion of seawall built after the hurricane and flood of 1900, Galveston](https://www.loc.gov/item/2004680402) | Public domain — pre-1923 | c. 1900–1904 | Early seawall construction/inspection view | `assets/photos/ports/` (new) |
| [Galveston, Texas, after the hurricane and flood of Sept. 8–9, 1900](https://www.loc.gov/item/2004667190/) | Public domain — pre-1923 | 1900 | Storm damage documenting the disaster that prompted the seawall | `assets/photos/ports/` (new) |

## 2. Portal to Texas History (texashistory.unt.edu)

Rights are labeled per item by the contributing institution. Several strong candidates here
come from the **Austin History Center, Austin Public Library**, which in my experience often
asserts "all rights reserved" or requires permission-for-use language on its contributed items
*even when the underlying photograph is old enough to be public domain* — this is an
institutional-use restriction layered on top of an otherwise-expired copyright, exactly the
ambiguity the task called out. **Flag all of these for a manual per-item rights check** before
anything is pulled in.

| Source URL | Rights/license | Date | Description | Repo slot |
|---|---|---|---|---|
| [Austin Dam broken in Colorado River flood](https://texashistory.unt.edu/ark:/67531/metapth124260/) | **Ambiguous** — verify item rights statement | 1900 | Direct photographic documentation of the 1893–1900 Austin Dam failure already in `data/geojson/colorado_river_dams.geojson` | `assets/photos/dams/` (new) |
| [Austin Dam Flood Scene](https://texashistory.unt.edu/ark:/67531/metapth125341/) | **Ambiguous** — verify | 1900 | Flood aftermath scene | `assets/photos/dams/` (new) |
| [Hollow Reinforced-Concrete Structure Replaces Dam at Austin, Texas, Which Failed Fifteen Years Ago](https://texashistory.unt.edu/ark:/67531/metapth38119/) | **Ambiguous** — likely a trade-journal clipping; if pre-1923 and no renewed copyright, public domain, but verify | c. 1915 | Contemporary engineering-press account of the dam's replacement | `docs/infrastructure/` (new, as source text) |
| [Mansfield Dam under construction](https://texashistory.unt.edu/ark:/67531/metapth125352/) | **Ambiguous** — verify; may carry LCRA-asserted rights | 1937–1941 | Construction of the dam already in the dams dataset | `assets/photos/dams/` (new) |
| [Mansfield-Marshall Ford Dam Construction](https://texashistory.unt.edu/ark:/67531/metapth125353/) | **Ambiguous** — verify | 1937–1941 | Companion construction view | `assets/photos/dams/` (new) |
| [Buchanan Dam](https://texashistory.unt.edu/ark:/67531/metapth703965/) | **Ambiguous** — verify | 1930s–1940s | Upstream Highland Lakes dam, same LCRA system as Mansfield/Tom Miller | `assets/photos/dams/` (new) |
| [Congress Avenue Bridge](https://texashistory.unt.edu/ark:/67531/metapth125193/) | **Ambiguous** — verify | Early 20th c. | Bridge crossing the Colorado River at the same site as the historic dam/river crossing | `assets/photos/bridges/` (new) |
| [Green Water Treatment Plant](https://texashistory.unt.edu/ark:/67531/metapth123924/) | **Ambiguous** — verify | Early-mid 20th c. | Austin water-system infrastructure | `assets/photos/water-systems/` (new) |
| [White Rock Pumping Station](https://texashistory.unt.edu/ark:/67531/metapth139672/) | **Ambiguous** — verify | Early 20th c. | Water pumping infrastructure (Dallas area, useful comparison item) | `assets/photos/water-systems/` (new) |

## 3. Texas General Land Office Archives (glo.texas.gov / historictexasmaps.com)

The GLO is the same institutional source type as the repo's existing 1839 Sandusky map (that
item's own `url.txt` actually points to its Portal to Texas History mirror, not GLO directly —
worth noting GLO material often reaches this repo *through* the Portal). One strong,
directly-relevant candidate surfaced:

| Source URL | Rights/license | Date | Description | Repo slot |
|---|---|---|---|---|
| ["A New Seat of Government — the Original Survey of the City of Austin"](https://medium.com/save-texas-history/a-new-seat-of-government-the-original-survey-of-the-city-of-austin-f9b6993c5d02) (GLO "Save Texas History" blog; **locate the primary GLO archive item page/scan before use** — this URL is GLO's own secondary write-up, not the archival item itself) | Likely public domain — Republic of Texas government survey record, same era/authorship class as the existing Sandusky map | 1839 | The original townsite survey underlying the Sandusky map already in this archive; a natural companion item | `assets/maps/` (existing convention) |

## 4. USGS Historical Topographic Map Collection (ngmdb.usgs.gov/topoview)

Federal work product — reliably public domain. Useful for the "1900-baseline" comparison work
the sourcing note called out.

| Source URL | Rights/license | Date | Description | Repo slot |
|---|---|---|---|---|
| Austin, TX topographic quadrangle, via [topoView](https://ngmdb.usgs.gov/topoview/viewer/) (search "Austin, TX") | Public domain — USGS federal publication | 1896 (earliest Austin sheet; also available for 1904/1915 revisions) | Earliest USGS topo coverage of Austin — direct baseline for measuring change against the 1839 trail alignments | `data/geojson/` reference layer + `assets/maps/` scan |

## 5. David Rumsey Map Collection (davidrumsey.com)

**Not automatically public domain** — most Rumsey items are licensed **CC BY-NC-SA** (Creative
Commons Attribution-NonCommercial-ShareAlike), not PD. That NonCommercial term matters directly
here since these maps are being considered for a Substack post — flag for a licensing read
before any use in a monetized or promotional context.

| Source URL | Rights/license | Date | Description | Repo slot |
|---|---|---|---|---|
| [Railroad and County Map of Texas](https://www.davidrumsey.com/luna/servlet/detail/RUMSEY~8~1~205278~3002350:Railroad-and-County-Map-Of-Texas) | **Ambiguous / likely CC BY-NC-SA** — check the item's own license tab; NonCommercial term may conflict with Substack use | Late 19th–early 20th c. (verify exact year on item page) | Statewide railroad network map — good context piece for rail infrastructure, not Austin-specific | `assets/maps/` (existing convention) |

## 6. Wikimedia Commons

No strong pre-1923 infrastructure matches surfaced for the Austin/Colorado River corridor
specifically in this pass — the Commons categories found (`Category:Road bridges in Texas`,
`Category:Railway bridges in Texas`, `Category:Tom Miller Dam`) are dominated by modern
photography rather than historical material, which doesn't fit the pre-1923 / clearly-PD
priority. Recommend a follow-up pass specifically through
`Category:Historic American Engineering Record in Texas` on Commons (which mirrors the same LOC
HAER material listed in section 1 under a clear PD-US-HAER tag) rather than the general Texas
infrastructure categories.

## 7. National Archives (NARA, catalog.archives.gov)

Marshall Ford Dam (renamed Mansfield Dam) had direct federal involvement — Bureau of
Reclamation and PWA funding — before its 1941 handover to LCRA, so NARA is a plausible home for
federal-record construction photography, but I could not pin a specific `catalog.archives.gov`
item ID in this pass; the leads below need direct catalog searches.

| Source URL | Rights/license | Date | Description | Repo slot |
|---|---|---|---|---|
| [Marshall Ford Dam Construction (DPLA-aggregated record)](https://dp.la/item/fa682887bb073c65263849db86c684bd) | **Locate underlying institution/rights via the DPLA record** — DPLA aggregates from multiple archives, not itself the rights-holder | 1937–1941 | Construction-era photo of the dam now called Mansfield Dam | `assets/photos/dams/` (new) |
| Records of the Bureau of Reclamation, [Record Group 115](https://www.archives.gov/research/guide-fed-records/groups/115.html) | Public domain — federal work product (once a specific item is identified) | Varies | General finding aid; needs a `catalog.archives.gov` search for a specific Marshall Ford / Colorado River, TX item before this becomes an actual candidate rather than a pointer | N/A — follow-up search needed |

## Summary / flags for review

- **Cleanest public-domain tier**: all of section 1 (LOC HAER/HABS + pre-1923 Detroit
  Publishing Co. Galveston photos) and section 4 (USGS topoView). Safe to move toward
  `assets/photos/` review without further rights research.
- **Needs a manual per-item check before use**: every Portal to Texas History item in section 2
  (Austin History Center institutional-rights pattern), the GLO blog pointer in section 3
  (need the primary archive scan, not the secondary write-up), the Rumsey map in section 5
  (NonCommercial license term), and both NARA/DPLA leads in section 7 (need a resolved item ID
  and rights holder).
- **New folder proposal**: none of these are maps, so `assets/maps/` (per the repo's current
  layout) isn't the right home for most of them — this list assumes `assets/photos/` gets
  created (already named in the repo's top-level `README.md` layout description, but not yet
  present on disk) with subfolders by infrastructure type (`dams/`, `rail/`, `bridges/`,
  `ports/`, `water-systems/`), mirroring how `docs/maps/<slug>/` already carries
  `provenance.json` / `license.txt` / `url.txt` per item.
