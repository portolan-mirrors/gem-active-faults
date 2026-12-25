# GEM Global Active Faults, harmonized traces

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/gem-active-faults/active-faults-harmonized/collection.json) · [Source repository](https://github.com/portolan-mirrors/gem-active-faults) · [Report a problem](https://github.com/portolan-mirrors/gem-active-faults/issues) · [Hosting repository](https://source.coop/portolan-mirrors/gem-active-faults)

The GEM Global Active Faults Database after harmonization, the step in which GEM removes a dataset's faults where a more comprehensive regional dataset covers the same area ([contributing guide](https://github.com/GEMScienceTools/gem-global-active-faults/blob/master/contributing.md)); this is the version the GAF-DB article's abstract counts at "∼13,500 faults". Lines with slip type, dip, rake, seismogenic depths and slip rates, compiled from regional and global datasets by the [GEM Foundation](https://globalquakemodel.org/product/active-faults-database). GeoParquet with PMTiles, converted by this mirror from `geojson/gem_active_faults_harmonized.geojson` at commit [`5681650`](https://github.com/GEMScienceTools/gem-global-active-faults/commit/56816508ad92fd6846dad1163b1c8c01376a2cd1); every source value is kept and each `(most-likely, min, max)` tuple is also split into three numeric columns. CC BY-SA 4.0. Read the [agent guide](AGENTS.md) before you query: GEM states no unit for depths, and the quality codes have two conflicting definitions.

## What the data shows

Each line is the surface trace of a fault that GEM considers active and of seismogenic concern: a structure that can host damaging earthquakes. GEM maps each structure as one unbranched line that "represents a full rupture on that fault or fault segment", and leaves out structures too small to cause damaging earthquakes or obviously subsidiary to larger ones ([contributing guide](https://github.com/GEMScienceTools/gem-global-active-faults/blob/master/contributing.md)). The attributes say how the fault moves (slip type and rake), how it dips, how deep it releases seismic energy and how fast it slips, each as a most-likely value with a range where the source gives one. GEM assembles the database "primarily as a part of GEM's global Probabilistic Seismic Hazard Modeling efforts, although we hope that the data find wide use in research, education and general interest among many users" (upstream README).

This version has **13,696 fault traces** (`table:row_count`), from the file as it was at
commit `5681650` (last changed 2021-06-24). The upstream
repository has had no push since 2021-06-24. GEM describes coverage as "most of the
deforming continental regions on earth with the exceptions of the Malay Archipelago, Madagascar,
Canada, and a few other regions" (upstream README).

Traces per constituent dataset (`catalog_name`), measured at build time:

| Dataset | Traces |
|---|---|
| Bird 2003 | 4,083 |
| GEM Faulted Earth | 2,740 |
| HimaTibetMap | 842 |
| EMME | 778 |
| Litchfield_NZ_2013 | 635 |
| SHARE | 627 |
| EOS_SE_Asia | 532 |
| Macgregor_AfricaFaults | 462 |
| SARA | 437 |
| Active Tectonics of the Andes | 395 |
| AUS_FSD | 379 |
| UCERF3 | 350 |
| USGS Hazfaults 2014 | 294 |
| GEM_NE_Asia | 291 |
| GEM_Central_Am_Carib | 259 |
| Villegas Mexico | 228 |
| GEM_N_Africa | 136 |
| philippines | 116 |
| SMSSD | 74 |
| Shyu Taiwan | 38 |

## Quickstart

DuckDB, straight from the bucket. The five fastest-slipping mapped faults (the
`Bird 2003` plate-boundary model left out, since its segments are unnamed plate boundaries):

```sql
SELECT name, catalog_name, slip_type, net_slip_rate
FROM read_parquet('https://data.source.coop/portolan-mirrors/gem-active-faults/active-faults-harmonized/active-faults-harmonized.parquet')
WHERE net_slip_rate_most_likely IS NOT NULL AND catalog_name <> 'Bird 2003'
ORDER BY net_slip_rate_most_likely DESC
LIMIT 5;
```

More recipes, including faults within 50 km of a city, are in the [agent guide](AGENTS.md).

## Files

| Asset | File |
|---|---|
| GeoParquet | [`active-faults-harmonized.parquet`](https://data.source.coop/portolan-mirrors/gem-active-faults/active-faults-harmonized/active-faults-harmonized.parquet) |
| PMTiles | [`active-faults-harmonized.pmtiles`](https://data.source.coop/portolan-mirrors/gem-active-faults/active-faults-harmonized/active-faults-harmonized.pmtiles) |
| Source GeoJSON | [`geojson/gem_active_faults_harmonized.geojson`](https://raw.githubusercontent.com/GEMScienceTools/gem-global-active-faults/56816508ad92fd6846dad1163b1c8c01376a2cd1/geojson/gem_active_faults_harmonized.geojson) |

## Styles

| Style | What it shows |
|---|---|
| Faults by slip type (GEM colours) (default) | Slip type (`slip_type`) in GEM's own colours, from `misc/fault_colors.cpt` in the upstream repository: blue dextral, purple sinistral, red normal and spreading ridges, black reverse, thrust and subduction thrusts, yellow unspecified strike-slip, grey folds. A combined type takes the colour of its first term, as GEM's palette does. Grey also where `slip_type` is empty. |
| Faults by net slip rate | Most-likely net slip rate (`net_slip_rate_most_likely`, parsed from `net_slip_rate`) in five classes: under 0.1, 0.1 to 1, 1 to 5, 5 to 10, and 10 or more mm/yr (the unit of GEM's contributing guide); faster faults are drawn darker and wider. Grey where no net slip rate is given. |
| Faults by constituent dataset | The constituent dataset each trace comes from (`catalog_name`), one colour each. Where datasets overlap, the colours show which one GEM's harmonization kept (in the harmonized collection) or both (in the compilation). |

## The tuple columns

Eight columns hold `(most-likely, min, max)` tuples as text, as GEM writes them. Each is kept, and split into `<column>_most_likely`, `<column>_min` and `<column>_max` (DOUBLE). A part that is empty, `NA`, `nan` or `None` becomes null. A value that is not a three-part tuple (free text, a missing parenthesis, two parts) gives three nulls and is named in `unparsed_tuple_columns`. Counts at build time:

| Column | Non-empty text (placeholders such as `None` included) | Parsed with a number | Not a tuple |
|---|---|---|---|
| `average_dip` | 5,484 | 5,482 | 2 |
| `average_rake` | 2,991 | 2,978 | 0 |
| `lower_seis_depth` | 3,321 | 3,291 | 0 |
| `net_slip_rate` | 10,405 | 10,142 | 1 |
| `shortening_rate` | 4,205 | 4,150 | 4 |
| `strike_slip_rate` | 4,235 | 4,143 | 0 |
| `upper_seis_depth` | 5,502 | 5,472 | 0 |
| `vert_sep_rate` | 195 | 195 | 0 |

## Known limitations

- GEM states no unit for the seismogenic depths (slip rates are mm/yr only by its
  contributing guide's wording), and its two definitions of the quality codes conflict. The [agent guide](AGENTS.md) gives what the values show.
- `min` and `max` are not always on either side of the most-likely value, for rake, dip and
  slip rates. A range that wraps across ±180° explains only a few of the rake cases; the rest
  are errors or an undocumented convention in the source. They are copied as published (the
  [agent guide](AGENTS.md) counts them).
- The upstream schema differs from the README's attribute table: `average_dip`, `net_slip_rate`,
  `vert_sep_rate`, `fs_name`, `downthrown_side_dir` and `catalog_name` are not in it.
- `catalog_id` is not unique.

## Schema

| Column | Type | Description |
|---|---|---|
| `source_index` | int32 | Added by this mirror. The feature's 0-based position in the source GeoJSON. Unique within this version; not stable across upstream versions. |
| `average_dip` | string | Source column, tuple. Dip of the fault (the README table calls it `dip`, "Dip"), degrees from horizontal by the usual convention, so 0 to 90; a couple of source range bounds (a minimum or a maximum) exceed 90 and are copied as published. |
| `average_rake` | string | Source column, tuple. "Slip rake of fault", degrees; the README: "`Rake` is in Aki-Richards convention". |
| `catalog_id` | string | Source column. "Global ID" (README), the constituent dataset's prefix and the fault's id in it. Not unique: some ids repeat (see the agent guide). |
| `catalog_name` | string | Source column. The constituent dataset the trace comes from (the README's "Constituent Datasets" table lists them, under other spellings). |
| `dip_dir` | string | Source column. "Dip direction" (README): a compass direction (`W`, `NE`, ...), `VERTICAL`/`V`, or a number (an azimuth in degrees, not documented upstream). |
| `lower_seis_depth` | string | Source column, tuple. "Lower depth of sesmic [sic] release" (contributing guide). GEM states no unit; km is an assumption (see the agent guide). |
| `name` | string | Source column. The fault's name (the README table: "Name of fault zone"). |
| `net_slip_rate` | string | Source column, tuple. Net slip rate on the fault. Not in the README table; the README says slip rate fields other than `shortening_rate` are "magnitudes, i.e. are always positive". mm/yr: the attribute tables give no unit, but GEM's contributing guide writes slip rates in mm/yr ("an estimated 0.1 mm/yr slip rate"); see the agent guide. |
| `slip_type` | string | Source column. "Kinematic type" (README), such as `Reverse`, `Dextral` or `Sinistral-Normal`; a combined type joins two senses with a hyphen. |
| `upper_seis_depth` | string | Source column, tuple. "Upper depth of sesmic [sic] release" (contributing guide). GEM states no unit; km is an assumption (see the agent guide). |
| `reference` | string | Source column. "Paper used" (README): the publication behind the trace. |
| `epistemic_quality` | string | Source column. "Certainty that fault exists here" (README). Coded integer, stored as text as in the source. The upstream README: "`1` is most certain, `2` is moderately uncertain, and `3` is highly uncertain"; the contributing guide gives another scale, "`0` is well known, `1` less so, and `2` very poorly known". Values in this version: `0` (4), `1` (5,025), `2` (247), `3` (92), empty (8,328). See the agent guide. |
| `accuracy` | string | Source column, number as text. "Denominator of map scale": the README's example, "a fault that was mapped in GIS at a 1/40,000 (or 1:40,000) scale will have an accuracy of `40000`". |
| `activity_confidence` | string | Source column. "Certainty of neotectonic activity" (README). Coded integer, stored as text as in the source. The upstream README: "`1` is most certain, `2` is moderately uncertain, and `3` is highly uncertain"; the contributing guide gives another scale, "`0` is well known, `1` less so, and `2` very poorly known". Values in this version: `1` (7,277), `2` (160), empty (6,259). See the agent guide. |
| `fs_name` | string | Source column. Not in the README table, whose nearest attribute is `fz_name` ("Name of fault zone"). Values name a larger structure, such as `Denali fault` for the trace `Farewell section`. |
| `last_movement` | string | Source column. "Date of last earthquake" (README). Free text: a year, or a tuple-like range such as `(,15000,)` whose unit and reference year GEM does not document. Not split. |
| `downthrown_side_dir` | string | Source column. Not in the README table and undocumented upstream; a compass direction or a number. Compare `downthrown_side_id`. |
| `vert_sep_rate` | string | Source column, tuple. Vertical separation rate (the README table lists `vert_slip_rate`, "Vertial [sic] slip rate"). mm/yr: the attribute tables give no unit, but GEM's contributing guide writes slip rates in mm/yr ("an estimated 0.1 mm/yr slip rate"); see the agent guide. |
| `strike_slip_rate` | string | Source column, tuple. "Strike slip rate on fault" (README), stated upstream to be a positive magnitude, although some values are negative (see the agent guide). mm/yr: the attribute tables give no unit, but GEM's contributing guide writes slip rates in mm/yr ("an estimated 0.1 mm/yr slip rate"); see the agent guide. |
| `exposure_quality` | string | Source column. "How well exposed (visible) fault is" (README). Coded integer, stored as text as in the source. The upstream README: "`1` is most certain, `2` is moderately uncertain, and `3` is highly uncertain"; the contributing guide gives another scale, "`0` is well known, `1` less so, and `2` very poorly known". Values in this version: `0` (5), `1` (1,136), `2` (285), `3` (6), empty (12,264). See the agent guide. |
| `shortening_rate` | string | Source column, tuple. The README: "the horizontal contraction rate (heave) of a fault (such as a GPS measurement); this is not the dip slip rate. Extension across a fault is negative." mm/yr: the attribute tables give no unit, but GEM's contributing guide writes slip rates in mm/yr ("an estimated 0.1 mm/yr slip rate"); see the agent guide. |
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

- Source: [`geojson/gem_active_faults_harmonized.geojson`](https://github.com/GEMScienceTools/gem-global-active-faults/blob/56816508ad92fd6846dad1163b1c8c01376a2cd1/geojson/gem_active_faults_harmonized.geojson) in [GEMScienceTools/gem-global-active-faults](https://github.com/GEMScienceTools/gem-global-active-faults), commit [`5681650`](https://github.com/GEMScienceTools/gem-global-active-faults/commit/56816508ad92fd6846dad1163b1c8c01376a2cd1) of 2021-06-24; the file last changed in commit [`850fd05`](https://github.com/GEMScienceTools/gem-global-active-faults/commit/850fd05b48841eb806d61a37043b5567f5bb99dd) on 2021-06-24. git blob `fb164770b529695544fa864abe2cc9dd8aa5793d`, sha256 `37babb516edfac22b5ae91744495d8546b3ae4676b4d4f68cc77da8222df20e1`.
- Conversion: [`tools/build_data.py`](https://github.com/portolan-mirrors/gem-active-faults/blob/main/tools/build_data.py). Values copied unchanged as text; each tuple also split into three DOUBLE columns by [`tools/gaf.py`](https://github.com/portolan-mirrors/gem-active-faults/blob/main/tools/gaf.py) `parse_tuple`; geometry unchanged; PMTiles by tippecanoe.
- Metadata last regenerated from GitHub's state: 2026-12-25T03:25:51Z. The weekly sync probe records nothing when upstream is unchanged, and rebuilds when the file's blob changes ([`tools/sync.py`](https://github.com/portolan-mirrors/gem-active-faults/blob/main/tools/sync.py)).

## License and citation

CC BY-SA 4.0, share-alike, like the whole catalog: see the root README's
[license and citation](../README.md#license-and-citation) for the terms and GEM's citation.
