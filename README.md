# GEM Global Active Faults Database: Portolan mirror

A [Portolan](https://www.portolan-sdi.org/) catalog of the
[GEM Global Active Faults Database](https://github.com/GEMScienceTools/gem-global-active-faults)
(GEM GAF-DB, Styron and Pagani 2020): the surface traces of active faults of seismogenic concern
across most deforming continental regions, with slip type, dip, rake, seismogenic depths and slip
rates, as GeoParquet with PMTiles, STAC metadata, styles, thumbnails and agent guides.

- Catalog: <https://data.source.coop/portolan-mirrors/gem-active-faults/catalog.json>
- Hosting page: <https://source.coop/portolan-mirrors/gem-active-faults>
- Data browser: <https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/gem-active-faults/catalog.json>
- Request: [portolan-data#150](https://github.com/portolan-sdi/portolan-data/issues/150)
- Contact: nissim@radiant.earth

| Collection | What it holds |
|---|---|
| `active-faults-harmonized` | one trace per fault, after GEM's harmonization (`geojson/gem_active_faults_harmonized.geojson`) |
| `active-faults` | every trace of every constituent dataset, before harmonization (`geojson/gem_active_faults.geojson`) |

## What the conversion does

- Source: the two GeoJSON files, which the upstream README names "the version of record", pinned
  to the commit in [`tools/upstream.json`](tools/upstream.json). Each download must have the git
  blob SHA-1 that GitHub lists for that commit.
- GeoParquet: every source value copied unchanged (all are strings), the geometry unchanged in
  OGC:CRS84, a `bbox` covering column, rows in Hilbert order, plus `source_index`.
- Tuples: each of the eight `(most-likely, min, max)` columns (`average_dip`, `average_rake`,
  `upper_seis_depth`, `lower_seis_depth`, `net_slip_rate`, `strike_slip_rate`,
  `shortening_rate`, `vert_sep_rate`) is kept and split into `<column>_most_likely`,
  `<column>_min` and `<column>_max` (DOUBLE). `NA`, `nan`, `None` and empty parts become null.
  A value that is not a three-part tuple gives three nulls and is listed in
  `unparsed_tuple_columns`. The parser is `parse_tuple` in [`tools/gaf.py`](tools/gaf.py), and
  [`tests/test_build.py`](tests/test_build.py) pins its behaviour on every form the files use.
- PMTiles: zoom 0 to 10 with a column subset. No trace is dropped to fit a tile; traces shorter
  than about 600 m vanish at the lowest zooms, and traces north of Web Mercator's 85.05° limit
  are not in the tiles.
- Styles: slip type in GEM's own palette (`misc/fault_colors.cpt` upstream), net slip rate, and
  constituent dataset. The harmonized collection defaults to slip type, the compilation to
  constituent dataset.

## License

The database is licensed [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
(the upstream `LICENSE.txt`, and the README: "a Creative Commons attribution sharealike
license"). CC BY-SA is share-alike: the converted GeoParquet and PMTiles, the styles, the
fault layer of the thumbnails and this catalog's metadata and documentation are adapted from the
database and are shared under CC BY-SA 4.0, and anything you build from them must be too. The
thumbnails draw the faults over the Esri World Light Gray Base basemap (Esri, HERE, Garmin,
(c) OpenStreetMap contributors, and the GIS user community), which is Esri's, under Esri's terms,
and not covered by CC BY-SA. (The upstream
`contributing.md` links CC BY 4.0 under "Data licensing"; the licence file and the README say
CC BY-SA 4.0, and so does GEM's [product page](https://globalquakemodel.org/product/active-faults-database).)

Cite the database as GEM asks in its README:

> Styron, Richard, and Marco Pagani. “The GEM Global Active Faults Database.”
> *Earthquake Spectra*, vol. 36, no. 1_suppl, Oct. 2020, pp. 160–180,
> doi:10.1177/8755293020944182.

The code in `tools/` and `tests/` is under the Apache License 2.0 in [LICENSE](LICENSE).

## How this mirror stays current

The upstream repository has had no push since June 2021, so the
[Sync workflow](.github/workflows/sync.yml) runs weekly, every Monday, with no person or agent
involved:

1. **Probe** (4 GitHub API requests): the head of `master`, the recursive tree at that commit
   (the git blob SHA-1 of every file), the repository (its licence) and the releases. Compare
   with [`tools/upstream.json`](tools/upstream.json). A blob SHA-1 is exact, so nothing is
   downloaded to find out whether the data changed. Almost every week the run stops here.
2. **New commit or release, same blobs**: record the new head, regenerate the metadata and
   publish it.
3. **A GeoJSON blob changed**: download both files at the new head, check their blobs, and
   rebuild both collections. The guards stop the run on a new property (it needs a researched
   description), a new kind of slip type (it needs a colour) or a non-line geometry. If the rows
   and the source blobs hash the same, nothing is republished. Otherwise every outgoing
   GeoParquet and PMTiles is checked against its `file:checksum` and archived under
   `<collection>/versions/<date>/`, written create-only, before the new data and then the
   metadata are uploaded with the portolan-mirrors org OIDC role. A separate job commits the
   new metadata.
4. **A changed licence, or GeoJSON files added or removed**: the run fails and opens an issue
   for a person to review.

The schedule re-enables itself through the API, so GitHub's 60-day inactivity rule does not
switch it off. A [Docs check](.github/workflows/docs-check.yml) runs every documented query and
claim check against the bucket each week, runs rashid on the published catalog, checks that the
bucket matches `main`, and opens an issue when any of them fails.

## Working on it

See [AGENTS.md](AGENTS.md) for the generators, the rebuild commands and the publish path, and
[docs/conformance.md](docs/conformance.md) for the validator gate.
