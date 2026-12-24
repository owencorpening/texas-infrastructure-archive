# The Portal to Texas History as a source

Checked 2026-12-24, for issue #3.

## What it does

[The Portal](https://texashistory.unt.edu/) is the University of North Texas Libraries' free archive of Texas newspapers, photos, maps, books and county records, lent by hundreds of partner institutions. For Buda it has the *Austin Statesman*, the *Kyle News*, the *San Marcos Free Press* and the later Buda *Free Press*.

**Searching inside newspapers:** the normal search reads the machine-scanned text of every page. That text is rough (one 1911 "Buda" was read as "RUDA"), so try several spellings and check the page image.

**For scripts**, its [documented APIs](https://texashistory.unt.edu/api/) need no key:

- [OpenSearch](https://texashistory.unt.edu/search/opensearch/): full-text search. It returns whole issues, not pages.
- IIIF: add `manifest/` to an item's link for its credit, rights label, page images and page text.
- OAI-PMH: catalogue records in bulk.

**Limits on automated use:** [robots.txt](https://texashistory.unt.edu/robots.txt) asks for one request every 3 seconds, and bars several AI companies' crawlers, ClaudeBot included. The normal search and text pages also put scripts through a bot check. I didn't try to get past it: I used only the documented APIs, for these searches, at one request every 4 seconds. Don't harvest pages in bulk with an AI tool. UNT gives a contact on the API page for such questions.

## Licence

Set per item, not for the whole site. The [terms](https://texashistory.unt.edu/about/portal/policies/) offer the contents for "research, teaching, and private study", and leave it to the user to work out copyright. Each item has a rights label: every newspaper from 1890 to 1928 used below is marked public domain, and the 1950s and 1990s ones copyright. A partner may add its own conditions.

**Credit:** the Portal asks for the item, the link with the date you saw it, and the owning institution. For example: *Austin Statesman*, September 6, 1911, p. 5; The Portal to Texas History, texashistory.unt.edu/ark:/67531/metapth1533627/, accessed December 24, 2026; crediting UNT Libraries.

## Cost

Free, no account.

## Fit for this repo

Very good. The 1839 Sandusky map already came from here, as do nine leads in `docs/historical-image-candidates.md`, and the per-item rights label answers part of that file's open rights question.

### Test: what powered the Buda gin?

**Not found.** No source I read says what drove the Buda Mill & Grain gin. The nearest evidence points to steam:

| Source | What it says |
|---|---|
| [*Kyle News*, April 20, 1928, p. 21](https://texashistory.unt.edu/ark:/67531/metapth614332/m1/21/) | The community's first gin, David Young's, "was run by horsepower." It calls the later Barton and Barber gin "large up-to-date" but names no engine |
| [*San Marcos Free Press*, February 20, 1890, p. 3](https://texashistory.unt.edu/ark:/67531/metapth295801/m1/3/) | The Alliance "has secured a piece of ground for their gin at Buda" |
| [*Austin Statesman*, September 4, 1911, p. 5](https://texashistory.unt.edu/ark:/67531/metapth1533625/m1/5/) | Fire "reduced to ashes the recently completed gin of Barber & Barton", which "had run less than thirty days" |
| [*Austin Statesman*, September 6, 1911, p. 5](https://texashistory.unt.edu/ark:/67531/metapth1533627/m1/5/) | W. S. Birdwell's gin, a mile from town, also caught fire, "but ample steam and water and cool heads saved it" |

The *San Antonio Express* ran the [same Birdwell story](https://texashistory.unt.edu/ark:/67531/metapth431691/m1/13/) on September 6. I checked the *Statesman* and *Kyle News* quotes against the page images; the 1890 one is from the scanned text, with its spelling corrected. Page numbers are the Portal's image numbers.

**What I infer:** Birdwell's gin had a steam boiler in 1911, so steam was in use at Buda. The Barber & Barton gin, its neighbour and brand new that year, may well have been the same, but nobody says so. I found nothing on diesel or electric power at any Buda gin.

**A date to fix:** these reports put the Barber & Barton fire at the start of September 1911. A [1993 local history](https://texashistory.unt.edu/ark:/67531/metapth1882162/) gives 1914, and [another from 1995](https://texashistory.unt.edu/ark:/67531/metapth1953301/) gives 1911. The replacement was the brick gin.

**Searches tried** (OpenSearch): "Buda gin", "gin at Buda", "Buda Gin Company", "Buda Gin Co", "Buda Milling Company", "Barton gin" with Buda, "Buda Mill and Grain", "Barber & Barton" gin, Birdwell, Tips, "Alliance Gin", and Buda gin with steam gin, boiler, oil engine and electric power. I read 15 issues in full and one page of another, out of the several thousand those matched.

**Where to look next:** the 140 issues matching "Buda Milling Company", mostly 1950s *Kyle News*, for the feed mill's machinery; and by hand, Hays County deed and lien records, where a boiler or engine bought on credit may be listed.

## Recommendation

**Adopt** as the first stop for Texas newspapers and photos. It's free, the links are permanent, and rights are labelled item by item. In one session it turned up the 1911 fire reports and the horse-powered first gin.

For the article: don't state how the Buda gin was powered. You can say a neighbouring gin had steam in 1911, with the source above.
