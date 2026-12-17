# Data

Source: [Building Data Genome Project 2](https://github.com/buds-lab/building-data-genome-project-2). See [source verification](../DATA_SOURCES.md) for attribution and the unresolved license discrepancy. Do not redistribute raw or processed data.

## Local acquisition

P02-B acquired the four pinned files into data/raw/ on 2026-12-17. Revision: 9b97ccbe90096aff42ed4fd6493bf7ae692d7118. All byte counts and SHA-256 values matched the manifest.

| File | Actual bytes | Actual SHA-256 | Verification |
|---|---:|---|---|
| electricity.csv | 174239039 | 039d909d8981e2d69eaeb366144e6ab7e84fa5e7e216aee42bddd95384a66418 | Size and hash matched |
| chilledwater.csv | 78842043 | 6a225cc78fb778f5b4bf0d4ebd34e3b544e20900776be2241c425dae07d0c119 | Size and hash matched |
| metadata.csv | 272024 | 992d0b29f24f96ad4332bc4dbb534b7bdd7dd2689aad093f94e93068ecddca02 | Size and hash matched |
| weather.csv | 19457782 | a8189f1c6acdf3b9933a9e6354b8e7c1278cd56a7075929623a17565d44f04bd | Size and hash matched |

Total verified payload: 272,810,888 bytes. Git ignores data/raw/ including .part files. Raw files are immutable. No exploratory analysis or cleaning was performed.

## Reproduction

From the repository root, run `python -B scripts/download_data.py` after authorization. The script downloads sequentially to .part files, verifies size and SHA-256 before renaming, and verifies existing final files without overwriting them. Network operations use a 30-second socket timeout and a 600-second elapsed-time limit checked between chunk reads, with at most one retry. Existing partial files require review before rerunning.
