# Data Sources

## P02-A — Source verification

Verified on 2026-12-17 using repository metadata, Git LFS pointers, HTTP HEAD requests and Zenodo record metadata. No CSV contents or archive were downloaded.

## Official sources and version

- [BDG2 repository](https://github.com/buds-lab/building-data-genome-project-2) identifies hourly non-residential building meter data for 2016–2017 and links the publication.
- [Scientific Data publication](https://doi.org/10.1038/s41597-020-00712-x) is linked by the repository. The DOI resolved to Nature, but the full article returned a client challenge in this environment. Article-specific details could not be independently checked from its full text.
- [Zenodo record 3887306](https://zenodo.org/records/3887306) API metadata identifies version v1.0. Its archive was not fetched.
- Proposed reproducible repository revision: 9b97ccbe90096aff42ed4fd6493bf7ae692d7118. The GitHub master commit resolved to this SHA during verification. Equivalence to the Zenodo v1.0 archive was not established. Use the pinned revision for the manifest below.

## License and attribution

Zenodo record metadata specifies CC BY 4.0. The repository LICENSE at the pinned revision has the heading “Attribution-ShareAlike 4.0 Unported” and ShareAlike terms. These statements differ, and the repository heading combines a version and jurisdiction wording that should be clarified. Do not assume the Zenodo license automatically resolves the repository discrepancy.

Before redistributing repository files or adaptations, confirm the applicable terms with the rights holder. Retain attribution, license notices and links, identify modifications, and apply applicable ShareAlike terms to adaptations if that license governs. Keep raw and processed datasets out of the public project until the discrepancy and redistribution rights are resolved. Review any third-party notices separately.

Suggested attribution

Miller, C., Kathirgamanathan, A., Picchetti, B., Arjunan, P., Park, J. Y., Nagy, Z., Raftery, P., Hobson, B. W., Shi, Z., and Meggers, F. (2020). The Building Data Genome Project 2, energy meter data from the ASHRAE Great Energy Predictor III competition. Scientific Data 7, 368. https://doi.org/10.1038/s41597-020-00712-x. Dataset record https://zenodo.org/records/3887306. Record the actual revision and transformations when used.

## Proposed download manifest

Each URL is pinned to the repository commit. GitHub contents metadata and LFS pointer sizes agreed with HTTP HEAD Content-Length (HTTP 200). SHA-256 values below are advertised LFS object IDs and have not been verified against downloaded content.

| Path | Bytes | LFS SHA-256 |
|---|---:|---|
| data/meters/raw/electricity.csv | 174239039 | 039d909d8981e2d69eaeb366144e6ab7e84fa5e7e216aee42bddd95384a66418 |
| data/meters/raw/chilledwater.csv | 78842043 | 6a225cc78fb778f5b4bf0d4ebd34e3b544e20900776be2241c425dae07d0c119 |
| data/metadata/metadata.csv | 272024 | 992d0b29f24f96ad4332bc4dbb534b7bdd7dd2689aad093f94e93068ecddca02 |
| data/weather/weather.csv | 19457782 | a8189f1c6acdf3b9933a9e6354b8e7c1278cd56a7075929623a17565d44f04bd |

- [data/meters/raw/electricity.csv](https://media.githubusercontent.com/media/buds-lab/building-data-genome-project-2/9b97ccbe90096aff42ed4fd6493bf7ae692d7118/data/meters/raw/electricity.csv)
- [data/meters/raw/chilledwater.csv](https://media.githubusercontent.com/media/buds-lab/building-data-genome-project-2/9b97ccbe90096aff42ed4fd6493bf7ae692d7118/data/meters/raw/chilledwater.csv)
- [data/metadata/metadata.csv](https://media.githubusercontent.com/media/buds-lab/building-data-genome-project-2/9b97ccbe90096aff42ed4fd6493bf7ae692d7118/data/metadata/metadata.csv)
- [data/weather/weather.csv](https://media.githubusercontent.com/media/buds-lab/building-data-genome-project-2/9b97ccbe90096aff42ed4fd6493bf7ae692d7118/data/weather/weather.csv)

Total advertised payload is 272,810,888 bytes (272.81 MB, approximately 260.17 MiB), excluding protocol overhead and retries. Download requires separate authorization. Verify SHA-256 after any authorized download.

## Meter conventions and preprocessing

The repository's [meter features documentation](https://github.com/buds-lab/building-data-genome-project-2/wiki/Meters-data-features) describes raw energy meters in kWh, with hourly readings, a local-time timestamp formatted YYYY-MM-DD hh:mm:ss and one column per building. Volume meters use litres. Electricity and chilled-water thermal energy must remain separate. Confirm actual interval boundaries, site time zones, daylight-saving handling and meter coverage before analysis. Local timestamps alone may be ambiguous.

Raw files contain the meter series after initial normalization, cleaning and unit conversion by the dataset authors. The cleaned version replaces detected seasonal hybrid ESD outliers, runs of zero readings longer than 24 hours, and electricity zeros with NaN according to the documentation. These rules can remove genuine shutdowns or unusual consumption. Neither cleaned values nor raw values establish confirmed faults. The Kaggle subset differs in scope and units and is not the proposed source.

The [screening documentation](https://github.com/buds-lab/building-data-genome-project-2/wiki/Meters-data-screening) describes missing values, outliers and zeros as quality concerns. No project data quality checks have yet been performed. Audit missingness, duplicates, nonpositive readings, joins and coverage locally after authorized acquisition. Do not treat missing values as zero. Preserve raw data and record all cleaning decisions.

## Verification limits

No CSV schema, actual values, checksums of downloaded payloads or cohort suitability were tested. Source metadata does not establish availability of complete comparable buildings. The full publication text remains inaccessible here, and the license discrepancy requires clarification before redistribution.

## Reviewer verification

The Scientific Data publication was reviewed independently.
It confirms initial unit normalization, duplicate removal,
negative-value handling, extreme-outlier filtering and
rounding to four decimal places. Hourly meter values
represent energy summed over the hour.

The license discrepancy remains unresolved for redistribution.
Local analysis is permitted under the project policy.
Downloaded payloads must be verified against the pinned manifest.
