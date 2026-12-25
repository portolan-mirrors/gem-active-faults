# GEM Global Active Faults Database (GEM GAF-DB)

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/gem-active-faults/catalog.json) · [Source repository](https://github.com/portolan-mirrors/gem-active-faults) · [Report a problem](https://github.com/portolan-mirrors/gem-active-faults/issues) · [Hosting repository](https://source.coop/portolan-mirrors/gem-active-faults)

Mirror of the [GEM Global Active Faults Database](https://github.com/GEMScienceTools/gem-global-active-faults) (GEM GAF-DB, Styron and Pagani 2020): the surface traces of active faults of seismogenic concern across most deforming continental regions, with slip type, dip, rake, seismogenic depths and slip rates. Two collections, the harmonized database and the full compilation before harmonization, as GeoParquet with PMTiles, converted from the GeoJSON files of record at commit [`5681650`](https://github.com/GEMScienceTools/gem-global-active-faults/commit/56816508ad92fd6846dad1163b1c8c01376a2cd1). Licensed CC BY-SA 4.0, which is share-alike: this catalog is shared under the same licence. Start with the [agent guide](AGENTS.md).

## Collections

| Collection | Traces | Docs |
|---|---|---|
| [GEM Global Active Faults, harmonized traces](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/gem-active-faults/active-faults-harmonized/collection.json) | 13,696 | [README](active-faults-harmonized/README.md) · [agent guide](active-faults-harmonized/AGENTS.md) |
| [GEM Global Active Faults, all compiled traces (before harmonization)](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/gem-active-faults/active-faults/collection.json) | 16,195 | [README](active-faults/README.md) · [agent guide](active-faults/AGENTS.md) |

Use the harmonized collection unless you are comparing the constituent datasets: in the
compilation, faults mapped by two datasets appear twice.

## The source

GEM publishes the database on GitHub, [GEMScienceTools/gem-global-active-faults](https://github.com/GEMScienceTools/gem-global-active-faults), in GeoJSON, GeoPackage,
GMT, KML and shapefile. The README names GeoJSON "the version of record as it is tracked best with
version control", so this mirror converts the two GeoJSON files. It is pinned to commit
[`5681650`](https://github.com/GEMScienceTools/gem-global-active-faults/commit/56816508ad92fd6846dad1163b1c8c01376a2cd1) of 2021-06-24; the repository has
had no push since 2021-06-24. A weekly job compares the branch head and the files'
git blobs with that commit and rebuilds when they change. GEM's [product page](https://globalquakemodel.org/product/active-faults-database)
and [web viewer](https://blogs.openquake.org/hazard/global-active-fault-viewer/) describe the database.

## License and citation

License: [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), the licence of the upstream repository (`LICENSE.txt`, the README and GitHub's licence metadata; the contributing guide names and links CC BY 4.0 instead, and this mirror follows `LICENSE.txt`). It is share-alike: the converted files, the styles, the fault layer of the thumbnails and this catalog's metadata and documentation are adapted from the database and are shared under CC BY-SA 4.0 too. Credit GEM with the citation below. The thumbnails draw the faults over the Esri World Light Gray Base basemap: Esri, HERE, Garmin, (c) OpenStreetMap contributors, and the GIS user community; that basemap is Esri's, under Esri's terms, and not covered by CC BY-SA.

Cite the database as GEM asks (upstream README, "Citation"):

> Styron, Richard, and Marco Pagani. “The GEM Global Active Faults Database.” Earthquake Spectra, vol. 36, no. 1_suppl, Oct. 2020, pp. 160–180, doi:10.1177/8755293020944182.

The publication: <https://doi.org/10.1177/8755293020944182>. The repository's GitHub releases are archived on Zenodo under the concept DOI [10.5281/zenodo.1404387](https://doi.org/10.5281/zenodo.1404387). The newest release, 2019.0 (2019-08-23), is older than the commit mirrored here, so cite the article and the commit.

## Contact

The mirror is maintained in [portolan-mirrors/gem-active-faults](https://github.com/portolan-mirrors/gem-active-faults). Report a problem
in its [issue tracker](https://github.com/portolan-mirrors/gem-active-faults/issues), or write to nissim@radiant.earth. Questions about the data itself go to
GEM (the upstream README names richard.styron at globalquakemodel.org).
