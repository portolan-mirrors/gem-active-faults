# Agent guide: harmonized active fault traces

One row per fault trace, after GEM's harmonization. Every claim below is quoted from GEM's
[README](https://github.com/GEMScienceTools/gem-global-active-faults/blob/master/README.md) or
[contributing guide](https://github.com/GEMScienceTools/gem-global-active-faults/blob/master/contributing.md),
or measured with the query beside it. The data file:

`https://data.source.coop/portolan-mirrors/gem-active-faults/active-faults-harmonized/active-faults-harmonized.parquet`

## Faults within 50 km of a city, with their slip rates

Istanbul (28.98° E, 41.01° N), the North Anatolian Fault region. The `bbox` filter reads only
nearby row groups; the distance is computed in UTM zone 35N (EPSG:32635), in metres. Pick the UTM
zone of your city (zone = floor((longitude + 180) / 6) + 1, EPSG 326xx north, 327xx south).

```sql
INSTALL spatial; LOAD spatial; SET geometry_always_xy = true;
SELECT catalog_id, catalog_name, slip_type, net_slip_rate,
       net_slip_rate_most_likely, net_slip_rate_min, net_slip_rate_max,
       round(ST_Distance(ST_Transform(geometry, 'OGC:CRS84', 'EPSG:32635'),
                         ST_Transform(ST_Point(28.98, 41.01), 'OGC:CRS84', 'EPSG:32635')) / 1000, 1) AS km
FROM read_parquet('https://data.source.coop/portolan-mirrors/gem-active-faults/active-faults-harmonized/active-faults-harmonized.parquet')
WHERE bbox.xmax > 28.98 - 0.7 AND bbox.xmin < 28.98 + 0.7
  AND bbox.ymax > 41.01 - 0.5 AND bbox.ymin < 41.01 + 0.5
  AND ST_DWithin(ST_Transform(geometry, 'OGC:CRS84', 'EPSG:32635'),
                 ST_Transform(ST_Point(28.98, 41.01), 'OGC:CRS84', 'EPSG:32635'), 50000)
ORDER BY km;
```

Run on 2026-12-25 against commit `5681650`, it returned five traces. The nearest, 17.8 km away, is
a dextral trace with `net_slip_rate` `(21.4,15.0,27.9)`:

| catalog_id | catalog_name | slip_type | net_slip_rate | km |
|---|---|---|---|---|
| ME_TRCS013 | EMME | Dextral | (21.4,15.0,27.9) | 17.8 |
| ME_TRCS418 | EMME | Dextral | (0.5,0.0001,1.0) | 28.3 |
| ME_TRCS014 | EMME | Dextral-Normal | (0.8,0.7,1.0) | 34.8 |
| ME_TRCS015 | EMME | Dextral-Normal | (0.8,0.7,1.0) | 40.8 |
| ME_TRCS012 | EMME | Dextral-Normal | (10.7,1.4195,20.0489) | 43.1 |

<!-- claim-check: /* pinned: 5681650 */ LOAD spatial; SET geometry_always_xy = true; WITH got AS (SELECT catalog_id, catalog_name, slip_type, net_slip_rate, round(ST_Distance(ST_Transform(geometry, 'OGC:CRS84', 'EPSG:32635'), ST_Transform(ST_Point(28.98, 41.01), 'OGC:CRS84', 'EPSG:32635')) / 1000, 1) AS km FROM read_parquet('https://data.source.coop/portolan-mirrors/gem-active-faults/active-faults-harmonized/active-faults-harmonized.parquet') WHERE bbox.xmax > 28.28 AND bbox.xmin < 29.68 AND bbox.ymax > 40.51 AND bbox.ymin < 41.51 AND ST_DWithin(ST_Transform(geometry, 'OGC:CRS84', 'EPSG:32635'), ST_Transform(ST_Point(28.98, 41.01), 'OGC:CRS84', 'EPSG:32635'), 50000)), stated(catalog_id, catalog_name, slip_type, net_slip_rate, km) AS (VALUES ('ME_TRCS013', 'EMME', 'Dextral', '(21.4,15.0,27.9)', 17.8), ('ME_TRCS418', 'EMME', 'Dextral', '(0.5,0.0001,1.0)', 28.3), ('ME_TRCS014', 'EMME', 'Dextral-Normal', '(0.8,0.7,1.0)', 34.8), ('ME_TRCS015', 'EMME', 'Dextral-Normal', '(0.8,0.7,1.0)', 40.8), ('ME_TRCS012', 'EMME', 'Dextral-Normal', '(10.7,1.4195,20.0489)', 43.1)) (SELECT * FROM got EXCEPT SELECT * FROM stated) UNION ALL (SELECT * FROM stated EXCEPT SELECT * FROM got) -->

The bbox margins (0.7° of longitude, 0.5° of latitude) are wider than 50 km at that latitude;
widen them toward the poles. A trace is one row however long it is, so a long fault counts once.

## Units: mm/yr by GEM's wording, depths not stated

The README's attribute tables give no unit for the slip rates or the seismogenic depths. The
contributing guide uses mm/yr for slip rate: "a 6 km long normal fault with an estimated 0.1
mm/yr slip rate may not be included", and the values agree (the UCERF3 San Andreas traces carry
most-likely rates up to about 30). Read slip rates as mm/yr. No source gives a unit for `upper_seis_depth` and `lower_seis_depth`; the values look like
km, so treat km as an assumption and say so in any result you report.

```sql
SELECT CASE WHEN name LIKE 'San Andreas%' THEN 'San Andreas (UCERF3)' ELSE catalog_name END AS what,
       count(*) AS traces, max(net_slip_rate_most_likely) AS fastest,
       median(net_slip_rate_most_likely) AS median
FROM read_parquet('https://data.source.coop/portolan-mirrors/gem-active-faults/active-faults-harmonized/active-faults-harmonized.parquet')
WHERE name LIKE 'San Andreas%' OR catalog_name = 'Bird 2003'
GROUP BY 1 ORDER BY 1;
```

<!-- claim-check: /* pinned: 5681650 */ SELECT max(net_slip_rate_most_likely) AS fastest FROM read_parquet('https://data.source.coop/portolan-mirrors/gem-active-faults/active-faults-harmonized/active-faults-harmonized.parquet') WHERE name LIKE 'San Andreas%' HAVING max(net_slip_rate_most_likely) NOT BETWEEN 29 AND 31.5 -->

## The tuples

The README: "The tuple has the format `(most-likely, min, max)`. In some instances where there is
no estimated uncertainty in the parameter of interest, the tuple may be simply given as
`(most-likely,,)`". The mirror keeps each string and adds three DOUBLE columns. What to expect:

- Placeholders: `NA`, `nan`, `None` and empty parts become null. The bare text `None` or an
  empty string is no value.
- A handful of values are not tuples (free text in `shortening_rate`, `(90,)`, `50,70,40)`).
  Their numeric columns are null and `unparsed_tuple_columns` names them:

```sql
SELECT catalog_id, unparsed_tuple_columns, average_dip, shortening_rate, net_slip_rate
FROM read_parquet('https://data.source.coop/portolan-mirrors/gem-active-faults/active-faults-harmonized/active-faults-harmonized.parquet')
WHERE unparsed_tuple_columns IS NOT NULL;
```

- `min` and `max` do not always bracket the most-likely value. Rake is an angle from −180° to
  180°, so a range can wrap, but on commit `5681650` a wrap (`min` > `max` with the most-likely
  value past either end) explains only 3 of the 88 rake cases. The rest, such as
  `(-90,-80,-70)` (27 `Litchfield_NZ_2013` rows) and `(0,170,-170)`, are errors or a convention
  GEM does not document, as are the dip and slip-rate cases. They are copied as published:

```sql
SELECT count(*) FILTER (WHERE average_rake_min > average_rake_most_likely
                           OR average_rake_max < average_rake_most_likely) AS rake,
       count(*) FILTER (WHERE average_dip_min > average_dip_most_likely
                           OR average_dip_max < average_dip_most_likely) AS dip,
       count(*) FILTER (WHERE net_slip_rate_min > net_slip_rate_most_likely
                           OR net_slip_rate_max < net_slip_rate_most_likely) AS net_slip_rate
FROM read_parquet('https://data.source.coop/portolan-mirrors/gem-active-faults/active-faults-harmonized/active-faults-harmonized.parquet');
```

<!-- claim-check: /* pinned: 5681650 */ SELECT count(*) FILTER (WHERE average_rake_min > average_rake_max AND (average_rake_most_likely >= average_rake_min OR average_rake_most_likely <= average_rake_max)) AS wraps, count(*) AS rake_cases, count(*) FILTER (WHERE average_rake = '(-90,-80,-70)' AND catalog_name = 'Litchfield_NZ_2013') AS litchfield FROM read_parquet('https://data.source.coop/portolan-mirrors/gem-active-faults/active-faults-harmonized/active-faults-harmonized.parquet') WHERE average_rake_min > average_rake_most_likely OR average_rake_max < average_rake_most_likely HAVING NOT (count(*) FILTER (WHERE average_rake_min > average_rake_max AND (average_rake_most_likely >= average_rake_min OR average_rake_most_likely <= average_rake_max)) = 3 AND count(*) = 88 AND count(*) FILTER (WHERE average_rake = '(-90,-80,-70)' AND catalog_name = 'Litchfield_NZ_2013') = 27) -->

- Signs. The README says all slip rate fields except `shortening_rate` "are in magnitudes, i.e.
  are always positive". `net_slip_rate` is. `strike_slip_rate` is negative on many traces, all
  of them in `Bird 2003`, where every `Sinistral_Transform` is negative and every
  `Dextral_Transform` positive: that dataset signs the rate by sense of slip, which GEM does not
  document. Use `abs()` for a magnitude.

<!-- claim-check: SELECT catalog_id FROM read_parquet('https://data.source.coop/portolan-mirrors/gem-active-faults/active-faults-harmonized/active-faults-harmonized.parquet') WHERE (strike_slip_rate_most_likely < 0 AND catalog_name <> 'Bird 2003') OR net_slip_rate_most_likely < 0 OR (slip_type = 'Sinistral_Transform' AND strike_slip_rate_most_likely > 0) OR (slip_type = 'Dextral_Transform' AND strike_slip_rate_most_likely < 0) -->

- `last_movement` ("Date of last earthquake") is free text, sometimes tuple-shaped like
  `(,15000,)`, with no documented unit or reference year. It is not split.

## Coded columns

`activity_confidence`, `epistemic_quality` and `exposure_quality` are integers stored as text.
The README: "`1` is most certain, `2` is moderately uncertain, and `3` is highly uncertain". The
contributing guide: "`0` is well known, `1` less so, and `2` very poorly
known". On commit `5681650`, `epistemic_quality` and `exposure_quality` hold `0`, `1`, `2` and `3`, so neither scale
covers every value; `activity_confidence` holds only `1` and `2`. Rank lower as more certain under
both; do not map a code to a fixed word. The values per column are in each column's
`table:columns` description.

<!-- claim-check: /* pinned: 5681650 */ WITH got AS (SELECT DISTINCT 'epistemic_quality' AS col, epistemic_quality AS v FROM read_parquet('https://data.source.coop/portolan-mirrors/gem-active-faults/active-faults-harmonized/active-faults-harmonized.parquet') WHERE epistemic_quality IS NOT NULL UNION SELECT DISTINCT 'activity_confidence', activity_confidence FROM read_parquet('https://data.source.coop/portolan-mirrors/gem-active-faults/active-faults-harmonized/active-faults-harmonized.parquet') WHERE activity_confidence IS NOT NULL UNION SELECT DISTINCT 'exposure_quality', exposure_quality FROM read_parquet('https://data.source.coop/portolan-mirrors/gem-active-faults/active-faults-harmonized/active-faults-harmonized.parquet') WHERE exposure_quality IS NOT NULL), stated(col, v) AS (VALUES ('epistemic_quality', '0'), ('epistemic_quality', '1'), ('epistemic_quality', '2'), ('epistemic_quality', '3'), ('exposure_quality', '0'), ('exposure_quality', '1'), ('exposure_quality', '2'), ('exposure_quality', '3'), ('activity_confidence', '1'), ('activity_confidence', '2')) (SELECT * FROM got EXCEPT SELECT * FROM stated) UNION ALL (SELECT * FROM stated EXCEPT SELECT * FROM got) -->

```sql
SELECT epistemic_quality, activity_confidence, exposure_quality, count(*) AS traces
FROM read_parquet('https://data.source.coop/portolan-mirrors/gem-active-faults/active-faults-harmonized/active-faults-harmonized.parquet')
GROUP BY ALL ORDER BY traces DESC;
```

`accuracy` is the denominator of the mapping scale (README: "mapped in GIS at a 1/40,000 (or
1:40,000) scale will have an accuracy of `40000`"), as text. Cast it with `TRY_CAST(accuracy AS
INTEGER)`; most rows leave it empty. `dip_dir` mixes compass letters, `VERTICAL` and azimuth
numbers.

## Other quirks

- `catalog_id` repeats on some rows (`MX_nan` in `Villegas Mexico`, for one), so it is not a
  primary key. Count the repeats:

```sql
SELECT catalog_id, catalog_name, count(*) AS rows
FROM read_parquet('https://data.source.coop/portolan-mirrors/gem-active-faults/active-faults-harmonized/active-faults-harmonized.parquet')
GROUP BY ALL HAVING count(*) > 1 ORDER BY rows DESC LIMIT 10;
```

- Some traces have a third coordinate; it is always 0.
  <!-- claim-check: SELECT catalog_id FROM read_parquet('https://data.source.coop/portolan-mirrors/gem-active-faults/active-faults-harmonized/active-faults-harmonized.parquet') WHERE ST_HasZ(geometry) AND (ST_ZMax(geometry) <> 0 OR ST_ZMin(geometry) <> 0) -->
- The schema in the files differs from the README's attribute table: the files carry
  `average_dip` (README `dip`), `net_slip_rate` (not in the README, which lists `dip_slip_rate`),
  `vert_sep_rate` (README `vert_slip_rate`), `fs_name` (README `fz_name`), and the undocumented
  `downthrown_side_dir` and `catalog_name`. `ogc_fid` in the README is not in the GeoJSON.
- Traces are split at the antimeridian: they end at 180 or start at −180 rather than wrap, so
  the collection bbox spans −180 to 180 while no row's `bbox` wraps.
  <!-- claim-check: SELECT catalog_id FROM read_parquet('https://data.source.coop/portolan-mirrors/gem-active-faults/active-faults-harmonized/active-faults-harmonized.parquet') WHERE bbox.xmax - bbox.xmin > 180 -->

## Uses, and what not to use it for

GEM assembles the database "primarily as a part of GEM's global Probabilistic Seismic Hazard
Modeling efforts" (README), as fault sources for regional and global hazard models. Do not use it:

- to decide that a site is free of active faults. GEM: the dataset "covers most of the deforming
  continental regions on earth with the exceptions of the Malay Archipelago, Madagascar, Canada,
  and a few other regions", and its mapping style leaves out small and subsidiary structures.
- for site-scale fault rupture or setback work. The mapping scales (`accuracy`) run to
  1:1,000,000; most traces have none recorded.
  <!-- claim-check: SELECT catalog_id FROM read_parquet('https://data.source.coop/portolan-mirrors/gem-active-faults/active-faults-harmonized/active-faults-harmonized.parquet') WHERE TRY_CAST(accuracy AS INTEGER) > 1000000 --> Check `accuracy` and `reference`, and go to the
  constituent dataset or the cited paper.
- as one consistent dataset. Each `catalog_name` is a different source with its own methods;
  `Bird 2003` is a plate-boundary model.

```sql
SELECT TRY_CAST(accuracy AS INTEGER) AS scale_denominator, count(*) AS traces
FROM read_parquet('https://data.source.coop/portolan-mirrors/gem-active-faults/active-faults-harmonized/active-faults-harmonized.parquet')
GROUP BY 1 ORDER BY traces DESC LIMIT 8;
```

## Related

- [active-faults](../active-faults/AGENTS.md): the compilation before harmonization, joined to
  this collection on `catalog_id`.
- The PMTiles (layer `active-faults-harmonized`) carry a column subset for maps; query the
  GeoParquet for analysis.

## Provenance

Converted from `geojson/gem_active_faults_harmonized.geojson` at the commit named in
`gem:source_commit` in [collection.json](collection.json), by
[`tools/build_data.py`](https://github.com/portolan-mirrors/gem-active-faults/blob/main/tools/build_data.py).
Values are copied unchanged as text; the tuple columns are added beside them.
