# GEM Global Active Faults, all compiled traces (before harmonization)

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/gem-active-faults/active-faults/collection.json) · [Source repository](https://github.com/portolan-mirrors/gem-active-faults) · [Report a problem](https://github.com/portolan-mirrors/gem-active-faults/issues) · [Hosting repository](https://source.coop/portolan-mirrors/gem-active-faults)

Every fault trace of the regional and global datasets that make up the GEM Global Active Faults Database, before harmonization: where two datasets map the same area, both sets of traces are here, so faults can appear twice. Use the [harmonized collection](../active-faults-harmonized/collection.json) for one trace per fault, and this one to compare the constituent datasets. The database is compiled by the [GEM Foundation](https://globalquakemodel.org/product/active-faults-database); this mirror converted it to GeoParquet with PMTiles from `geojson/gem_active_faults.geojson` at commit [`5681650`](https://github.com/GEMScienceTools/gem-global-active-faults/commit/56816508ad92fd6846dad1163b1c8c01376a2cd1). Every source value is kept and each `(most-likely, min, max)` tuple is also split into three numeric columns. CC BY-SA 4.0. Read the [agent guide](AGENTS.md) before you query.

## What the data shows

The same kind of lines as the harmonized collection, the surface traces of active faults of seismogenic concern, but as the constituent datasets map them, before GEM chooses one dataset per area. GEM's [contributing guide](https://github.com/GEMScienceTools/gem-global-active-faults/blob/master/contributing.md) explains the choice: a comprehensive regional dataset that covers an area better is incorporated, and GEM will "basically remove the existing faults from the region during the data harmonization step". This collection keeps those removed traces, so it shows where datasets overlap and how they differ.

This version has **16,195 fault traces** (`table:row_count`), from the file as it was at
commit `5681650` (last changed 2021-06-24). The upstream
repository has had no push since 2021-06-24. GEM describes coverage as "most of the
deforming continental regions on earth with the exceptions of the Malay Archipelago, Madagascar,
Canada, and a few other regions" (upstream README).

What GEM's harmonization kept of each constituent dataset (`catalog_name`): its traces here, and its traces in the harmonized collection, measured at build time:

| Dataset | Traces | Kept | Removed |
|---|---|---|---|
| GEM Faulted Earth | 4,069 | 2,740 | 1,329 |
| SHARE | 1,128 | 627 | 501 |
| Bird 2003 | 4,492 | 4,083 | 409 |
| Active Tectonics of the Andes | 519 | 395 | 124 |
| HimaTibetMap | 940 | 842 | 98 |
| Macgregor_AfricaFaults | 484 | 462 | 22 |
| EOS_SE_Asia | 545 | 532 | 13 |
| USGS Hazfaults 2014 | 297 | 294 | 3 |
| AUS_FSD | 379 | 379 | 0 |
| EMME | 778 | 778 | 0 |
| GEM_Central_Am_Carib | 259 | 259 | 0 |
| GEM_NE_Asia | 291 | 291 | 0 |
| GEM_N_Africa | 136 | 136 | 0 |
| Litchfield_NZ_2013 | 635 | 635 | 0 |
| SARA | 437 | 437 | 0 |
| SMSSD | 74 | 74 | 0 |
| Shyu Taiwan | 38 | 38 | 0 |
| UCERF3 | 350 | 350 | 0 |
| Villegas Mexico | 228 | 228 | 0 |
| philippines | 116 | 116 | 0 |

## Quickstart

DuckDB, straight from the bucket. How many traces harmonization removed from each
dataset (the table above):

```sql
WITH f AS (SELECT catalog_name, count(*) AS n FROM read_parquet('https://data.source.coop/portolan-mirrors/gem-active-faults/active-faults/active-faults.parquet') GROUP BY 1),
     h AS (SELECT catalog_name, count(*) AS n FROM read_parquet('https://data.source.coop/portolan-mirrors/gem-active-faults/active-faults-harmonized/active-faults-harmonized.parquet') GROUP BY 1)
SELECT catalog_name, f.n AS traces, coalesce(h.n, 0) AS kept, f.n - coalesce(h.n, 0) AS removed
FROM f LEFT JOIN h USING (catalog_name)
ORDER BY removed DESC, catalog_name;
```

The [agent guide](AGENTS.md) has the recipes for overlaps and for the traces harmonization removed. For distances to a place, use the harmonized collection's [agent guide](../active-faults-harmonized/AGENTS.md).

## Files

| Asset | File |
|---|---|
| GeoParquet | [`active-faults.parquet`](https://data.source.coop/portolan-mirrors/gem-active-faults/active-faults/active-faults.parquet) |
| PMTiles | [`active-faults.pmtiles`](https://data.source.coop/portolan-mirrors/gem-active-faults/active-faults/active-faults.pmtiles) |
| Source GeoJSON | [`geojson/gem_active_faults.geojson`](https://raw.githubusercontent.com/GEMScienceTools/gem-global-active-faults/56816508ad92fd6846dad1163b1c8c01376a2cd1/geojson/gem_active_faults.geojson) |

## Styles

| Style | What it shows |
|---|---|
| Faults by slip type (GEM colours) | Slip type (`slip_type`) in GEM's own colours, from `misc/fault_colors.cpt` in the upstream repository: blue dextral, purple sinistral, red normal and spreading ridges, black reverse, thrust and subduction thrusts, yellow unspecified strike-slip, grey folds. A combined type takes the colour of its first term, as GEM's palette does. Grey also where `slip_type` is empty. |
| Faults by net slip rate | Most-likely net slip rate (`net_slip_rate_most_likely`, parsed from `net_slip_rate`) in five classes: under 0.1, 0.1 to 1, 1 to 5, 5 to 10, and 10 or more, in GEM's unstated unit (see the agent guide); faster faults are drawn darker and wider. Grey where no net slip rate is given. |
| Faults by constituent dataset (default) | The constituent dataset each trace comes from (`catalog_name`), one colour each. Where datasets overlap, the colours show which one GEM's harmonization kept (in the harmonized collection) or both (in the compilation). |

## The tuple columns

Split as in the harmonized collection ([how](../active-faults-harmonized/README.md#the-tuple-columns)). The removed traces add values the harmonized file lacks; counts at build time:

| Column | Non-empty values | Parsed with a number | Not a tuple |
|---|---|---|---|
| `average_dip` | 6,356 | 6,354 | 2 |
| `average_rake` | 3,505 | 3,492 | 0 |
| `lower_seis_depth` | 3,835 | 3,805 | 0 |
| `net_slip_rate` | 11,716 | 11,414 | 1 |
| `shortening_rate` | 4,615 | 4,560 | 4 |
| `strike_slip_rate` | 4,648 | 4,554 | 0 |
| `upper_seis_depth` | 7,345 | 7,315 | 0 |
| `vert_sep_rate` | 195 | 195 | 0 |

## Known limitations

- Where datasets overlap, a fault is here two or more times, once per dataset, so counts,
  lengths and nearest-fault answers overstate. Use the harmonized collection for those.
- GEM documents the harmonization only as a principle (the contributing guide); which traces
  it removed is measurable here, the reason for each is not.
- `catalog_id` is not unique, so an id join cannot say which of a repeated id's rows
  harmonization kept.
- The units, tuple and schema caveats of the harmonized collection apply
  ([its limitations](../active-faults-harmonized/README.md#known-limitations)).

## Schema

The same 51 columns as the harmonized collection, with the same meanings: see [its schema](../active-faults-harmonized/README.md#schema). This collection's `collection.json` lists them under `table:columns`.

## Provenance

- Source: [`geojson/gem_active_faults.geojson`](https://github.com/GEMScienceTools/gem-global-active-faults/blob/56816508ad92fd6846dad1163b1c8c01376a2cd1/geojson/gem_active_faults.geojson) in [GEMScienceTools/gem-global-active-faults](https://github.com/GEMScienceTools/gem-global-active-faults), commit [`5681650`](https://github.com/GEMScienceTools/gem-global-active-faults/commit/56816508ad92fd6846dad1163b1c8c01376a2cd1) of 2021-06-24; the file last changed in commit [`850fd05`](https://github.com/GEMScienceTools/gem-global-active-faults/commit/850fd05b48841eb806d61a37043b5567f5bb99dd) on 2021-06-24. git blob `f7a62707792e2b6d99412108bf1496d45bad51f7`, sha256 `603513086b4693de6008e3444959995c34683b30dac291856340522a76d8505e`.
- Conversion: [`tools/build_data.py`](https://github.com/portolan-mirrors/gem-active-faults/blob/main/tools/build_data.py). Values copied unchanged as text; each tuple also split into three DOUBLE columns by [`tools/gaf.py`](https://github.com/portolan-mirrors/gem-active-faults/blob/main/tools/gaf.py) `parse_tuple`; geometry unchanged; PMTiles by tippecanoe.
- Metadata last regenerated from GitHub's state: 2026-12-25T03:25:51Z. The weekly sync probe records nothing when upstream is unchanged, and rebuilds when the file's blob changes ([`tools/sync.py`](https://github.com/portolan-mirrors/gem-active-faults/blob/main/tools/sync.py)).

## License and citation

License: [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), the licence of the upstream repository. It is share-alike: the converted files, the styles, the thumbnails and this catalog's metadata and documentation are adapted from the database and are shared under CC BY-SA 4.0 too. Credit GEM with the citation below.

Cite the database as GEM asks (upstream README, "Citation"):

> Styron, Richard, and Marco Pagani. “The GEM Global Active Faults Database.” Earthquake Spectra, vol. 36, no. 1_suppl, Oct. 2020, pp. 160–180, doi:10.1177/8755293020944182.

The publication: <https://doi.org/10.1177/8755293020944182>. The repository's GitHub releases are archived on Zenodo under the concept DOI [10.5281/zenodo.1404387](https://doi.org/10.5281/zenodo.1404387). The newest release, 2019.0 (2019-08-23), is older than the commit mirrored here, so cite the article and the commit.
