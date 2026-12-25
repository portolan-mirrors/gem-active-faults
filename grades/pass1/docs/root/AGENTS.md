# Agent guide: GEM Global Active Faults Database

Every claim here is quoted from a source or measured from the data with the query beside it. The
sources are GEM's [README](https://github.com/GEMScienceTools/gem-global-active-faults/blob/master/README.md)
and [contributing guide](https://github.com/GEMScienceTools/gem-global-active-faults/blob/master/contributing.md),
and the article [Styron and Pagani (2020)](https://doi.org/10.1177/8755293020944182).

Root: `https://data.source.coop/portolan-mirrors/gem-active-faults/catalog.json`.

## Which collection

| You want | Read |
|---|---|
| One trace per fault: hazard work, maps, "which faults are near X" | [active-faults-harmonized](active-faults-harmonized/AGENTS.md) |
| Every trace of every constituent dataset, to compare datasets or recover a removed trace | [active-faults](active-faults/AGENTS.md) |

The two share one schema. The compilation holds every harmonized trace and more; the extra traces
are the ones GEM's harmonization step removed where datasets overlap. Never add the two together.

<!-- claim-check: SELECT catalog_id FROM read_parquet('https://data.source.coop/portolan-mirrors/gem-active-faults/active-faults-harmonized/active-faults-harmonized.parquet') EXCEPT SELECT catalog_id FROM read_parquet('https://data.source.coop/portolan-mirrors/gem-active-faults/active-faults/active-faults.parquet') -->

## Reading the files

Each collection is one GeoParquet file (the `data` asset) and one PMTiles file for maps. The
GeoParquet is in OGC:CRS84, longitude then latitude in degrees, as GEM publishes it. A distance or
a length needs a projection first: `ST_Distance` on these coordinates returns degrees. The
recipes in the collection guides project to UTM. Each row has a `bbox` struct column; filter on
it before any geometry function, and DuckDB reads only the row groups it needs.

```sql
-- Traces and constituent datasets in each collection
SELECT 'harmonized' AS collection, count(*) AS traces, count(DISTINCT catalog_name) AS datasets
FROM read_parquet('https://data.source.coop/portolan-mirrors/gem-active-faults/active-faults-harmonized/active-faults-harmonized.parquet')
UNION ALL
SELECT 'compilation', count(*), count(DISTINCT catalog_name)
FROM read_parquet('https://data.source.coop/portolan-mirrors/gem-active-faults/active-faults/active-faults.parquet');
```

## Join keys

`catalog_id` ("Global ID" in the README) links a trace in the compilation to the same trace in the
harmonized collection. It is not unique within either file, so join on distinct ids, or on
`catalog_id` plus `name`, and check the row count after the join. `source_index` is this
mirror's row number in the source file; it differs between the two collections and between
upstream versions, so never join on it. No other dataset in this catalog joins to these.

## Traps that give silently wrong answers

- **Units.** GEM states no unit for the slip rates or the seismogenic depths. Treat slip rates
  as mm/yr and depths as km only as an assumption; the collection guides show the values.
- **Tuples.** Eight columns are `(most-likely, min, max)` strings. Use the parsed
  `<column>_most_likely`, `_min` and `_max` DOUBLE columns, and read `unparsed_tuple_columns`
  for the few values that are not tuples.
- **Quality codes.** `activity_confidence`, `epistemic_quality` and `exposure_quality` are text,
  and GEM defines their scale two ways (see the collection guides).
- **Plate boundaries.** The `Bird 2003` dataset is a global plate-boundary model (README:
  "Global (plate boundaries)"), not mapped faults. Filter `catalog_name <> 'Bird 2003'` when
  you want mapped continental faults only.

## Licence

CC BY-SA 4.0, share-alike. Anything you derive from these files and share must carry the same
licence and credit GEM: Styron, Richard, and Marco Pagani. "The GEM Global Active Faults
Database." *Earthquake Spectra*, vol. 36, no. 1_suppl, Oct. 2020, pp. 160–180,
doi:10.1177/8755293020944182.

## Structure

Two collections under the root, each with its `collection.json`, `README.md`, this kind of guide,
three styles in `styles/` and a thumbnail. Assets resolve relative to the object that lists them;
the root and each collection carry an absolute `self` link. Earlier versions of a data file, if
the upstream file ever changes, appear as `version-<date>` assets with the role `archive`.
