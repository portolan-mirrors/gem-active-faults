# Agent guide: all compiled fault traces

The compilation: every trace of every constituent dataset, before GEM's harmonization removes
the traces of a dataset where a better one covers the same area. Every claim below is quoted from
GEM's [contributing guide](https://github.com/GEMScienceTools/gem-global-active-faults/blob/master/contributing.md)
or measured with the query beside it. The data file:

`https://data.source.coop/portolan-mirrors/gem-active-faults/active-faults/active-faults.parquet`

The schema, the tuple columns, the unit gap and the coded columns are the same as in the
harmonized collection; its [agent guide](../active-faults-harmonized/AGENTS.md) covers them. This
guide covers what differs: overlapping traces.

## Do not count faults here

Where two datasets map one area, both sets of traces are in this file, so a fault can appear
twice under two `catalog_name` values. Counts, densities and "nearest fault" answers belong to the
harmonized collection. Use this one to ask how the constituent datasets differ.

## Which traces the harmonization removed

How many traces each dataset lost is a comparison of per-dataset counts, as in the README's
quickstart. To find *which* traces were removed, anti-join on `catalog_id`, which carries over
unchanged. It is not unique: harmonization kept some rows of a repeated id and dropped others, and
an id join cannot tell those apart, so this lists the removed traces whose id is gone entirely
(slightly fewer than the count difference):

```sql
SELECT f.catalog_name, f.catalog_id, f.name, f.slip_type
FROM read_parquet('https://data.source.coop/portolan-mirrors/gem-active-faults/active-faults/active-faults.parquet') f
ANTI JOIN (SELECT DISTINCT catalog_id
           FROM read_parquet('https://data.source.coop/portolan-mirrors/gem-active-faults/active-faults-harmonized/active-faults-harmonized.parquet')) h
  USING (catalog_id)
ORDER BY f.catalog_name, f.catalog_id;
```

On commit `5681650` the most removed traces come from `GEM Faulted Earth`, `SHARE` and
`Bird 2003`, the global or continent-wide datasets that regional ones replace. The harmonized
file adds nothing of its own: every harmonized `catalog_id` is in this file.

<!-- claim-check: /* pinned: 5681650 */ WITH f AS (SELECT catalog_name, count(*) AS n FROM read_parquet('https://data.source.coop/portolan-mirrors/gem-active-faults/active-faults/active-faults.parquet') GROUP BY 1), h AS (SELECT catalog_name, count(*) AS n FROM read_parquet('https://data.source.coop/portolan-mirrors/gem-active-faults/active-faults-harmonized/active-faults-harmonized.parquet') GROUP BY 1), ranked AS (SELECT catalog_name, row_number() OVER (ORDER BY f.n - coalesce(h.n, 0) DESC) AS r FROM f LEFT JOIN h USING (catalog_name)) SELECT * FROM ranked WHERE r <= 3 AND catalog_name NOT IN ('GEM Faulted Earth', 'SHARE', 'Bird 2003') -->

<!-- claim-check: SELECT catalog_id FROM read_parquet('https://data.source.coop/portolan-mirrors/gem-active-faults/active-faults-harmonized/active-faults-harmonized.parquet') EXCEPT SELECT catalog_id FROM read_parquet('https://data.source.coop/portolan-mirrors/gem-active-faults/active-faults/active-faults.parquet') -->

## Two datasets over one place

The removed traces sit where a regional dataset also maps. In the Aegean and Anatolia, where the
European (`SHARE`) and Middle East (`EMME`) models meet, this lists for each removed trace's
dataset the datasets of kept traces within 10 km of it, in a metric projection (EPSG:3035).
"Removed" means the trace's `catalog_id` is gone from the harmonized file, as above:

```sql
INSTALL spatial; LOAD spatial; SET geometry_always_xy = true; SET enable_progress_bar = false;
WITH f AS (
  SELECT catalog_id, catalog_name, ST_Transform(geometry, 'OGC:CRS84', 'EPSG:3035') AS g
  FROM read_parquet('https://data.source.coop/portolan-mirrors/gem-active-faults/active-faults/active-faults.parquet')
  WHERE bbox.xmin > 20 AND bbox.xmax < 45 AND bbox.ymin > 34 AND bbox.ymax < 43),
kept AS (
  SELECT DISTINCT catalog_id
  FROM read_parquet('https://data.source.coop/portolan-mirrors/gem-active-faults/active-faults-harmonized/active-faults-harmonized.parquet'))
SELECT r.catalog_name AS removed_from, k.catalog_name AS kept_nearby, count(DISTINCT r.catalog_id) AS removed_traces
FROM f r
JOIN f k ON k.catalog_name <> r.catalog_name AND ST_DWithin(r.g, k.g, 10000)
WHERE r.catalog_id NOT IN (SELECT catalog_id FROM kept)
  AND k.catalog_id IN (SELECT catalog_id FROM kept)
GROUP BY ALL ORDER BY removed_traces DESC LIMIT 10;
```

## Traces per dataset

The trace counts per `catalog_name` are in this collection's [README](README.md), and a query
gives them for any version:

```sql
SELECT catalog_name, count(*) AS traces,
       count(net_slip_rate_most_likely) AS with_net_slip_rate,
       count(average_dip_most_likely) AS with_dip
FROM read_parquet('https://data.source.coop/portolan-mirrors/gem-active-faults/active-faults/active-faults.parquet')
GROUP BY 1 ORDER BY traces DESC;
```

`catalog_name` spellings differ from the README's "Constituent Datasets" table
(`Litchfield_NZ_2013` for "Litchfield et al., 2014", `philippines` for "Penarubia et al., 2019").
Match them by hand.

## Related

- [active-faults-harmonized](../active-faults-harmonized/AGENTS.md): one trace per fault, the
  collection to use for anything but comparing datasets.
- The PMTiles (layer `active-faults`) carry a column subset; the default style colours traces by
  `catalog_name`, which makes overlaps visible.

## Provenance

Converted from `geojson/gem_active_faults.geojson` at the commit named in `gem:source_commit` in
[collection.json](collection.json), by
[`tools/build_data.py`](https://github.com/portolan-mirrors/gem-active-faults/blob/main/tools/build_data.py).
Values are copied unchanged as text; the tuple columns are added beside them.
