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

Eight columns hold `(most-likely, min, max)` tuples as text, as GEM writes them. Each is kept, and
split into `<column>_most_likely`, `<column>_min` and `<column>_max` (DOUBLE). A part that is
empty, `NA`, `nan` or `None` becomes null. A value that is not a three-part tuple (free text, a
missing parenthesis, two parts) gives three nulls and is named in `unparsed_tuple_columns`.
Counts at build time:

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

- GEM states no unit for slip rates or seismogenic depths, and its two definitions of the
  quality codes conflict. The [agent guide](AGENTS.md) gives what the values show.
- `min` and `max` are not always on either side of the most-likely value (rake wraps around
  ±180°, and a few dips are out of order). They are copied as published.
- The upstream schema differs from the README's attribute table: `average_dip`, `net_slip_rate`,
  `vert_sep_rate`, `fs_name`, `downthrown_side_dir` and `catalog_name` are not in it.
- `catalog_id` is not unique.

## Schema

| Column | Type | Description |
|---|---|---|
| `source_index` | int32 | Added by this mirror. The feature's 0-based position in the source GeoJSON. Unique within this version; not stable across upstream versions. |
| `average_dip` | string | Source column, tuple. Dip of the fault (the README table calls it `dip`, "Dip"); values run from 0 to 90, degrees from horizontal by the usual convention. |
| `average_rake` | string | Source column, tuple. "Slip rake of fault", degrees; the README: "`Rake` is in Aki-Richards convention". |
| `catalog_id` | string | Source column. "Global ID" (README), the constituent dataset's prefix and the fault's id in it. Not unique: some ids repeat (see the agent guide). |
| `catalog_name` | string | Source column. The constituent dataset the trace comes from (the README's "Constituent Datasets" table lists them, under other spellings). |
| `dip_dir` | string | Source column. "Dip direction" (README): a compass direction (`W`, `NE`, ...), `VERTICAL`/`V`, or a number (an azimuth in degrees, not documented upstream). |
| `lower_seis_depth` | string | Source column, tuple. "Lower depth of seismic release" (contributing guide). GEM states no unit (see the agent guide). |
| `name` | string | Source column. The fault's name (the README table: "Name of fault zone"). |
| `net_slip_rate` | string | Source column, tuple. Net slip rate on the fault. Not in the README table; the README says slip rate fields other than `shortening_rate` are "magnitudes, i.e. are always positive". GEM states no unit (see the agent guide). |
| `slip_type` | string | Source column. "Kinematic type" (README), such as `Reverse`, `Dextral` or `Sinistral-Normal`; a combined type joins two senses with a hyphen. |
| `upper_seis_depth` | string | Source column, tuple. "Upper depth of seismic release" (contributing guide). GEM states no unit (see the agent guide). |
| `reference` | string | Source column. "Paper used" (README): the publication behind the trace. |
| `epistemic_quality` | string | Source column. "Certainty that fault exists here" (README). Coded integer, stored as text as in the source. The upstream README: "`1` is most certain, `2` is moderately uncertain, and `3` is highly uncertain"; the contributing guide gives another scale, "`0` is well known, `1` less so, and `2` very poorly known". The data holds 0 to 3. See the agent guide. |
| `accuracy` | string | Source column, number as text. "Denominator of map scale": the README's example, "a fault that was mapped in GIS at a 1/40,000 (or 1:40,000) scale will have an accuracy of `40000`". |
| `activity_confidence` | string | Source column. "Certainty of neotectonic activity" (README). Coded integer, stored as text as in the source. The upstream README: "`1` is most certain, `2` is moderately uncertain, and `3` is highly uncertain"; the contributing guide gives another scale, "`0` is well known, `1` less so, and `2` very poorly known". The data holds 0 to 3. See the agent guide. |
| `fs_name` | string | Source column. Not in the README table, whose nearest attribute is `fz_name` ("Name of fault zone"). Values name a larger structure, such as `Denali fault` for the trace `Farewell section`. |
| `last_movement` | string | Source column. "Date of last earthquake" (README). Free text: a year, or a tuple-like range such as `(,15000,)` whose unit and reference year GEM does not document. Not split. |
| `downthrown_side_dir` | string | Source column. Not in the README table and undocumented upstream; a compass direction or a number. Compare `downthrown_side_id`. |
| `vert_sep_rate` | string | Source column, tuple. Vertical separation rate (the README table lists `vert_slip_rate`, "Vertical slip rate"). GEM states no unit (see the agent guide). |
| `strike_slip_rate` | string | Source column, tuple. "Strike slip rate on fault" (README), stated upstream to be a positive magnitude, although some values are negative (see the agent guide). GEM states no unit (see the agent guide). |
| `exposure_quality` | string | Source column. "How well exposed (visible) fault is" (README). Coded integer, stored as text as in the source. The upstream README: "`1` is most certain, `2` is moderately uncertain, and `3` is highly uncertain"; the contributing guide gives another scale, "`0` is well known, `1` less so, and `2` very poorly known". The data holds 0 to 3. See the agent guide. |
| `shortening_rate` | string | Source column, tuple. The README: "the horizontal contraction rate (heave) of a fault (such as a GPS measurement); this is not the dip slip rate. Extension across a fault is negative." GEM states no unit (see the agent guide). |
| `notes` | string | Source column. "Any relevant info" (README). |
| `downthrown_side_id` | string | Source column. "direction of downthrown side" (README). Many rows hold the text `None`. |
| `average_dip_most_likely` | float64 | Added by this mirror. The most-likely value of `average_dip`, parsed from the tuple; null where that part is empty, NA, nan or None, or the value did not parse (`unparsed_tuple_columns`). |
| `average_dip_min` | float64 | Added by this mirror. The minimum of `average_dip`, parsed from the tuple; null where that part is empty, NA, nan or None, or the value did not parse (`unparsed_tuple_columns`). |
| `average_dip_max` | float64 | Added by this mirror. The maximum of `average_dip`, parsed from the tuple; null where that part is empty, NA, nan or None, or the value did not parse (`unparsed_tuple_columns`). |
| `average_rake_most_likely` | float64 | Added by this mirror. The most-likely value of `average_rake`, parsed from the tuple; null where that part is empty, NA, nan or None, or the value did not parse (`unparsed_tuple_columns`). |
| `average_rake_min` | float64 | Added by this mirror. The minimum of `average_rake`, parsed from the tuple; null where that part is empty, NA, nan or None, or the value did not parse (`unparsed_tuple_columns`). |
| `average_rake_max` | float64 | Added by this mirror. The maximum of `average_rake`, parsed from the tuple; null where that part is empty, NA, nan or None, or the value did not parse (`unparsed_tuple_columns`). |
| `upper_seis_depth_most_likely` | float64 | Added by this mirror. The most-likely value of `upper_seis_depth`, parsed from the tuple; null where that part is empty, NA, nan or None, or the value did not parse (`unparsed_tuple_columns`). |
| `upper_seis_depth_min` | float64 | Added by this mirror. The minimum of `upper_seis_depth`, parsed from the tuple; null where that part is empty, NA, nan or None, or the value did not parse (`unparsed_tuple_columns`). |
| `upper_seis_depth_max` | float64 | Added by this mirror. The maximum of `upper_seis_depth`, parsed from the tuple; null where that part is empty, NA, nan or None, or the value did not parse (`unparsed_tuple_columns`). |
| `lower_seis_depth_most_likely` | float64 | Added by this mirror. The most-likely value of `lower_seis_depth`, parsed from the tuple; null where that part is empty, NA, nan or None, or the value did not parse (`unparsed_tuple_columns`). |
| `lower_seis_depth_min` | float64 | Added by this mirror. The minimum of `lower_seis_depth`, parsed from the tuple; null where that part is empty, NA, nan or None, or the value did not parse (`unparsed_tuple_columns`). |
| `lower_seis_depth_max` | float64 | Added by this mirror. The maximum of `lower_seis_depth`, parsed from the tuple; null where that part is empty, NA, nan or None, or the value did not parse (`unparsed_tuple_columns`). |
| `net_slip_rate_most_likely` | float64 | Added by this mirror. The most-likely value of `net_slip_rate`, parsed from the tuple; null where that part is empty, NA, nan or None, or the value did not parse (`unparsed_tuple_columns`). |
| `net_slip_rate_min` | float64 | Added by this mirror. The minimum of `net_slip_rate`, parsed from the tuple; null where that part is empty, NA, nan or None, or the value did not parse (`unparsed_tuple_columns`). |
| `net_slip_rate_max` | float64 | Added by this mirror. The maximum of `net_slip_rate`, parsed from the tuple; null where that part is empty, NA, nan or None, or the value did not parse (`unparsed_tuple_columns`). |
| `strike_slip_rate_most_likely` | float64 | Added by this mirror. The most-likely value of `strike_slip_rate`, parsed from the tuple; null where that part is empty, NA, nan or None, or the value did not parse (`unparsed_tuple_columns`). |
| `strike_slip_rate_min` | float64 | Added by this mirror. The minimum of `strike_slip_rate`, parsed from the tuple; null where that part is empty, NA, nan or None, or the value did not parse (`unparsed_tuple_columns`). |
| `strike_slip_rate_max` | float64 | Added by this mirror. The maximum of `strike_slip_rate`, parsed from the tuple; null where that part is empty, NA, nan or None, or the value did not parse (`unparsed_tuple_columns`). |
| `shortening_rate_most_likely` | float64 | Added by this mirror. The most-likely value of `shortening_rate`, parsed from the tuple; null where that part is empty, NA, nan or None, or the value did not parse (`unparsed_tuple_columns`). |
| `shortening_rate_min` | float64 | Added by this mirror. The minimum of `shortening_rate`, parsed from the tuple; null where that part is empty, NA, nan or None, or the value did not parse (`unparsed_tuple_columns`). |
| `shortening_rate_max` | float64 | Added by this mirror. The maximum of `shortening_rate`, parsed from the tuple; null where that part is empty, NA, nan or None, or the value did not parse (`unparsed_tuple_columns`). |
| `vert_sep_rate_most_likely` | float64 | Added by this mirror. The most-likely value of `vert_sep_rate`, parsed from the tuple; null where that part is empty, NA, nan or None, or the value did not parse (`unparsed_tuple_columns`). |
| `vert_sep_rate_min` | float64 | Added by this mirror. The minimum of `vert_sep_rate`, parsed from the tuple; null where that part is empty, NA, nan or None, or the value did not parse (`unparsed_tuple_columns`). |
| `vert_sep_rate_max` | float64 | Added by this mirror. The maximum of `vert_sep_rate`, parsed from the tuple; null where that part is empty, NA, nan or None, or the value did not parse (`unparsed_tuple_columns`). |
| `unparsed_tuple_columns` | list<string> | Added by this mirror. The tuple columns of this row whose value is not a `(most-likely, min, max)` tuple (for example free text, or a missing parenthesis); their three numeric columns are null. Null when every tuple parsed. |
| `geometry` | binary | The fault trace, a LineString in OGC:CRS84 (longitude, latitude) as the source has it. 240 traces carry a third coordinate, kept as published. |
| `bbox` | struct | Added by this mirror. The trace's bounding box (GeoParquet 1.1 covering), for fast spatial filters. |

## Provenance

- Source: [`geojson/gem_active_faults.geojson`](https://github.com/GEMScienceTools/gem-global-active-faults/blob/56816508ad92fd6846dad1163b1c8c01376a2cd1/geojson/gem_active_faults.geojson) in [GEMScienceTools/gem-global-active-faults](https://github.com/GEMScienceTools/gem-global-active-faults), commit [`5681650`](https://github.com/GEMScienceTools/gem-global-active-faults/commit/56816508ad92fd6846dad1163b1c8c01376a2cd1) of 2021-06-24; the file last changed in commit [`850fd05`](https://github.com/GEMScienceTools/gem-global-active-faults/commit/850fd05b48841eb806d61a37043b5567f5bb99dd) on 2021-06-24. git blob `f7a62707792e2b6d99412108bf1496d45bad51f7`, sha256 `603513086b4693de6008e3444959995c34683b30dac291856340522a76d8505e`.
- Conversion: [`tools/build_data.py`](https://github.com/portolan-mirrors/gem-active-faults/blob/main/tools/build_data.py). Values copied unchanged as text; each tuple also split into three DOUBLE columns by [`tools/gaf.py`](https://github.com/portolan-mirrors/gem-active-faults/blob/main/tools/gaf.py) `parse_tuple`; geometry unchanged; PMTiles by tippecanoe.
- Metadata last regenerated from GitHub's state: 2026-12-25T03:25:51Z. The weekly sync probe records nothing when upstream is unchanged, and rebuilds when the file's blob changes ([`tools/sync.py`](https://github.com/portolan-mirrors/gem-active-faults/blob/main/tools/sync.py)).

## License and citation

License: [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), the licence of the upstream repository. It is share-alike: the converted files, the styles, the thumbnails and this catalog's metadata and documentation are adapted from the database and are shared under CC BY-SA 4.0 too. Credit GEM with the citation below.

Cite the database as GEM asks (upstream README, "Citation"):

> Styron, Richard, and Marco Pagani. “The GEM Global Active Faults Database.” Earthquake Spectra, vol. 36, no. 1_suppl, Oct. 2020, pp. 160–180, doi:10.1177/8755293020944182.

The publication: <https://doi.org/10.1177/8755293020944182>. The repository's GitHub releases are archived on Zenodo under the concept DOI [10.5281/zenodo.1404387](https://doi.org/10.5281/zenodo.1404387). The newest release, 2019.0 (2019-08-23), is older than the commit mirrored here, so cite the article and the commit.
