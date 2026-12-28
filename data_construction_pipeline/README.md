# Data Construction Pipeline

A concise guide for building a scalable data-synthesis pipeline from the specifications and reference distributions of Escape-Bench v1.

This is a construction guide, not a reproduction script: target counts are configurable, reference records must never be copied into synthesized outputs, and the implementing agent chooses its own internal code and data structures.

## Guides

- [Agent Guide (English)](AGENT_GUIDE.md)
- [Agent Guide (Chinese)](AGENT_GUIDE_zh.md)
- [中文说明](README_zh.md)

## Scope

- **Normal-solution synthesis:** quota allocation across T1 families and T2 domains, parallel text generation, deduplication, E1/E2 encoding, and stratified `dev`/`test` assignment.
- **Zero-solution synthesis:** candidate-character table and lexicon projection, constrained search, and full sliding-window zero-hit verification.
- **Multi-solution synthesis:** six-way aligned sentences, multi-round template/pack expansion, and re-encoding checks.
- **Release checks:** global deduplication, sharding, anonymity scanning, manifests, checksums, and optional publication checks.

## Output contract

Synthesized releases use the seven-field JSONL schema defined in the guide. Target counts (`N_T1`, `N_T2`, `N_zero`, `N_multi`) are arbitrary, and every public file must be free of owner-identifying information.
