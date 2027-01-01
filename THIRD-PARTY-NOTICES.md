# Third-party notices

This repository contains an offline **metadata index** (SQLite + FTS5), an original CLI, an Agent skill and a rebuild script for the six Sandflow `sand3d` datasets. It does **not** contain any 3D model files, renders or program source.

## Original work — MITNC-1.0

The original contents — `skill/scripts/sand3d_index.py`, `tools/build_index.py`, `skill/SKILL.md`, `README.md`, `stats.json` and the index schema — are licensed under **MITNC-1.0** (MIT + NO CLAUDE; SPDX `LicenseRef-MITNC-1.0`), see `LICENSE`. Copyright (c) 2026 lemonhall.

The third-party metadata, documents and image described below keep their own licenses and are **not** relicensed under MITNC-1.0.

## sand3d library — Apache-2.0

- **Work:** sand3d 1.8.0, “3D modeling in Python, built for LLMs”, <https://github.com/Sandflow-ai/sand3d>
- **Snapshot:** commit `b9d392fac95fc0f327190f7f816c79458b9aefff` (2026-12-18, release 1.8.0).
- **Authors:** Thibault Neveu and Andréa Loy (see the repository `CITATION.cff`).
- **License:** Apache License 2.0; full text in `licenses/Apache-2.0.txt`.
- **Image:** `docs/sand3d-washer.png` is copied unchanged from the repository's `docs/readme/washer.png` (a washing machine written in sand3d) and is used here only to illustrate what the models look like. It stays under its original license; credit Sandflow.

## Sand3D datasets — CC BY 4.0

- **Datasets on Hugging Face** (organisation `Sandflow`): `sand3d-objaverse`, `sand3d-cad`, `sand3d-articraft`, `sand3d-simready`, `sand3d-automate`, `sand3d-nature`.
- **License of the datasets:** CC BY 4.0 (<https://creativecommons.org/licenses/by/4.0/>); copy in `licenses/CC-BY-4.0.txt`. The datasets' programs, renders and OpenUSD files are released under CC BY 4.0. Credit **Sandflow** when reusing them.
- **What this repository contains:** metadata derived from the datasets — object ids, source labels, family/entry/domain/subject/style labels, nature prompts and scores, joint counts, USD paths and sizes, SHA-256 digests, license fields and the per-object attribution strings. It does not contain the programs, renders or USD files; `get` and `program` fetch an individual item on demand from the Hugging Face dataset or datasets-server.
- **Per-object upstream licenses:** every row in the datasets carries `source_license` and `attribution`; those values are copied verbatim into `sand3d.db` (and printed by `show`). Upstream sources and their licenses:

| Upstream source | Objects in the source dataset | Upstream license | What reuse must keep |
|---|---:|---|---|
| [Objaverse](https://objaverse.allenai.org) | 66,887 | CC-BY-4.0 (66,275), CC0-1.0 (612), per object | per-object attribution (title, author, Sketchfab URL, license) and the note that it was modified; Objaverse as a whole is under ODC-By |
| [Zero-To-CAD (ADSKAILab)](https://huggingface.co/datasets/ADSKAILab/Zero-To-CAD-1m) | 16,766 | Apache-2.0 | the upstream Apache-2.0 notice and the statement of changes |
| [CADFS](https://huggingface.co/datasets/VladPyatov/CADFS) | 7,729 | CC-BY-4.0 | attribution to CADFS and the note that it was modified |
| [Articraft](https://arxiv.org/abs/2605.15187) | 9,209 | CC-BY-4.0 | “Articraft Data, Matt Zhou et al.” and the note that it was modified |
| [NVIDIA SimReady](https://huggingface.co/datasets/nvidia/simready-assets) | 2,334 | CC-BY-4.0 | attribution to NVIDIA and the note that it was modified |
| [AutoMate](https://doi.org/10.5061/dryad.2547d7wvw) (Jones et al., 2021) | 3,169 | CC0-1.0 | nothing required; cite the source and note modifications |
| Nature | 10,057 | CC-BY-4.0 | credit Sandflow; the assets start from text prompts, with no third-party source |

Source counts are the upstream datasets' own published tables. The index itself contains 116,151 object rows (106,094 from the five datasets released 2026-11-05 plus 10,057 from Nature, released 2026-11-24).

For CADFS and AutoMate, the original dataset cards note that designs come from public Onshape documents and that a design's own author may hold rights the source licence does not cover; each object is cited on its row, and the upstream dataset's removal-request process applies.

## Notes on metadata

The index contains factual catalog metadata (ids, categories, sizes, scores, licence fields, attribution strings) collected for retrieval. Nothing in this repository grants rights to any model beyond the licenses above. If you reuse an object, keep the `attribution` and licence information for that object.
