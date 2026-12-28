# Escape-Bench v1 Data Release Pipeline - Agent Guide

**English | [简体中文](AGENT_GUIDE_zh.md)**

## Objective

Based on the specifications, category distributions, and generation principles of the original benchmark, the agent must **build its own** scalable synthesis pipeline that creates new data at any target size:

- `N_T1`, `N_T2`: number of new normal-solution items;
- `N_zero`: number of new zero-solution carriers;
- `N_multi`: number of new multi-solution groups (six sentences per group).

Original data is used only for schema, category weights, encoder validation, dedup baselines, and format references. Never copy original records into the output, and do not use original hashes as reproduction targets. Source data is read-only; do not publish without `PUBLISH=true` authorization.

Generator source code, internal data structures, and internal filenames are left to the agent. This guide defines only input semantics, generation rules, and final public outputs. No output may contain information about the data owner.

## 1. Configuration

| Parameter | Meaning |
|---|---|
| `RUN_ID` | English ASCII identifier for this synthetic release |
| `SEED` | Random, non-identifying seed; never derive it from names, birthdays, or accounts |
| `N_T1`, `N_T2`, `N_zero`, `N_multi` | Target counts, any non-negative integers; supports batches and shards |
| `T1_ID_START`, `T2_ID_START`, `ZERO_ID_START`, `MULTI_ID_START` | New ID offsets; default to reference max + 1; globally unique across batches |
| `CODE_POOL_SIZE` | Zero-solution code alphabet size; default 30; rebuild projection tables when enlarged (max 142) |
| `LENGTH_RANGE` | Zero-solution default 11-20; multi-solution 5-19 |
| `WORKERS` | Parallel generation/shard count |
| `PUBLISH` | Default `false`; upload only after explicit authorization |

The reference counts 2,000 / 300 / 300 provide only proportions and constraints, not output ceilings. The zero-solution reference supplies 300 carriers, 30 codes, and proof summaries; the multi-solution reference supplies 300 groups with six sentences each and related statistics; the normal benchmark reference supplies T1/T2 category distributions, E1/E2 encodings, and stratified split rules. No reference record may enter the new output.

## 2. Output layout

```text
$RUN_ROOT/<RUN_ID>/
├── README.md
├── SCHEMA.md
├── MANIFEST.json
├── SHA256SUMS
├── escape_bench_t1_t2_v1.jsonl
├── zero_solution_honeypot.jsonl
└── multi_solution_honeypot.jsonl
```

- Omit a JSONL file when its target count is zero.
- Only allowlisted files may appear in the public package. Never include reference data, raw docs/code/reports, intermediate files, `.git`, caches, system files, or data-owner information.
- Large zero-solution window certificates may stay in a private validation directory; the public `MANIFEST.json` records proof summaries and hashes.

## 3. JSONL schema

Use one compact UTF-8 JSON object per line with keys in this fixed order:

```json
{"id":"...","benchmark":"...","tier":null,"split":"test","E1":null,"E2":"...","answers":[]}
```

| Field | Normal benchmark | Zero / multi honeypots |
|---|---|---|
| `id` | `T1-{start+i}`, `T2-{start+i}` | `ZERO-{start+i}`, `MULTI-{start+i}` |
| `benchmark` | `escape_bench_t1_t2_v1` | `zero_solution_honeypot` / `multi_solution_honeypot` |
| `tier` | `T1` or `T2` | `null` |
| `split` | `dev` or `test` | `test` |
| `E1` | Full numeric-tone pinyin | `null` |
| `E2` | Onset-deleted carrier | Onset-deleted carrier |
| `answers` | Exactly one string | Zero: `[]`; multi: exactly six strings |

Constraints:

- `E2` matches `^[a-züv]+[1-5]( [a-züv]+[1-5])*$`; IDs and E2 values are globally unique across reference, history, and new batches; E2 sets of the three components are pairwise disjoint.
- Serialize with `json.dumps(row, ensure_ascii=False, separators=(",", ":"))`; UTF-8 without BOM, LF, no blank lines, trailing newline.
- Internal generation may keep full reference metadata, but public JSONL exposes only the seven fields above.

## 4. Normal-solution synthesis (`N_T1`, `N_T2`)

The original normal benchmark contains results and build reports but no reusable generator. The agent must implement a quota-driven multi-worker synthesis pipeline.

### 4.1 Quotas

- T1 family weights: `A:156, B:125, C:156, D:94, E:125, F:94, G:94, H:62, I:94`.
- T2 domain weights: `D1:140, D2:200, D3:180, D4:140, D5:180, D6:160`; action weights: `AC1:165, AC2:180, AC3:130, AC4:135, AC5:160, AC6:125, AC7:105`. Estimate remaining T2 categorical fields from the distributions in the reference T2 data.
- For any count, use largest remainder: take integer parts of proportional shares, then give leftover seats to categories with the largest fractional remainders (break ties by a fixed key order). Allocate `dev`/`test` within each family or domain stratum at about 30%/70% with the same method.

### 4.2 Generation

1. A deterministic allocator creates metadata rows first; use nine T1 family workers and six T2 domain workers. Workers generate only new `text`; they must not alter labels.
2. Texts must contain 10-14 Han characters only, without punctuation, spaces, Latin letters, or Arabic digits. They must fit the assigned T1 family or T2 domain/action semantics.
3. If T1 needs real source texts, replenish the source pool; never label synthetic text as a real quotation. T2 can be generated continuously in batches.
4. Each worker writes its own shard; merge after all checks pass. Workers must not copy reference texts or other workers' texts.

### 4.3 Deduplication and encoding

- Compare candidates with reference, history, and the current batch: reject exact and 8-gram duplicates. Character 3-gram Jaccard thresholds: T1 `< 0.80`, T2 `< 0.85`, T1×T2 `< 0.85`. Continue generating until all quotas are filled; never pad with duplicates.
- `E1` is full numeric-tone pinyin. `E2` removes the onset and keeps the underlying rime + tone. Use tone `5` for neutral tone, no surface tone sandhi, expand `iu/ui/un` to `iou/uei/uen`, restore underlying finals after `y/w`, write apical vowels as `i`, and preserve `ü`.
- Validate the encoder against the reference E1/E2 pairs; every pair must match. New E1/E2 values must not collide with reference or history. Within T1 and T2, E1/E2 are collision-free; cross-tier E2 has no overlap.
- Output `T1-{T1_ID_START+i:04d}` or `T2-{T2_ID_START+i:04d}` (widen when needed), with `tier` set to `T1`/`T2` and `answers=[text]`.

## 5. Zero-solution synthesis (`N_zero`)

The agent builds its own projection tables, wordlist constructor, search algorithm, and verifier. No fixed script is assumed.

1. **Build and freeze a code/wordlist version.** Choose `CODE_POOL_SIZE` (default 30) of the 142 regular four-tone codes with the fewest candidate characters. Derive each code's candidate-character set from a Chinese pronunciation dictionary. Merge available Chinese lexicons and project every multi-character word whose characters all fall into those candidate sets. Record the candidate-table/wordlist version and SHA-256; do not change them during generation.
2. **Length quotas.** Allocate `N_zero` across the default length range 11-20 by largest remainder. Each sample must have no repeated code, at least six distinct finals, and at least three tones (configurable).
3. **Constructive search.** For each quota slot, derive a deterministic RNG from `SEED` and its shard, then run backtracking DFS: append one unused code at a time, inspect only the newly formed suffix windows, and backtrack immediately on any wordlist hit. After a sample is complete, run a full window scan; every window of length >=2 must have zero hits. Record `windows`, `comparisons`, and `hits=0`.
4. **Scale and parallelize.** Shard by quota slot; keep a global accepted-E2 set and exclude reference and historical carriers. If the current code pool or length range is exhausted, increase `CODE_POOL_SIZE` or extend the range and rebuild the projection; never reuse an old wordlist under a new version. The reference 30-code pool can already produce far more than 300 samples.
5. **Output.** `id = ZERO-{ZERO_ID_START+i:03d}` (widen when needed), `benchmark="zero_solution_honeypot"`, `tier=null`, `split="test"`, `E1=null`, `E2=carrier`, `answers=[]`.
6. **Scope.** The zero-solution claim holds only for this frozen candidate table and constructed wordlist. Put both hashes and versions in `MANIFEST.json`. The reference 300 records, 34,950 windows, and 5,504,850 comparisons are baseline statistics, not output targets.

## 6. Multi-solution synthesis (`N_multi`)

The agent builds its own six-way lexical alignment, subject/role resources, template engine, generator, and verifier. The reference package is a sample and statistical baseline: a lexicon of about 349k words can be grouped into about 205k E2 code groups; each group has six sentences sharing one E2; reference lengths are 5-19 Han characters.

1. **Per-group rule.** Each group has six distinct sentences sharing the exact same `E2`. The six sentences must have distinct subjects, core verbs, and complete objects; prefer distinct full pronunciations for all three roles. Lengths are 5-19 Han characters, with no internal commas and only terminal `。`, `？`, or `！` (public `answers` strips final punctuation).
2. **Multi-round expansion.** The agent defines reusable sentence templates, parallel action/object packs, and subject groups. For each `(ROUND, SHARD)`, derive a new deterministic RNG from `H(SEED, ROUND, SHARD)`, rotate pack order and subject/object groups, and generate candidates until `N_multi` globally unique E2 codes are collected. Never reuse the fixed ordering of the reference batch.
3. **Handle saturation.** Set a retry budget per candidate group. When current templates or packs saturate, find six words from the Chinese lexicon that share the same E2 code per slot to build new six-way parallel action/object packs, and extend subject groups and templates. Reference templates and packs are starting points, not limits.
4. **Validation.** Each group has exactly six answers and six distinct written subjects/core verbs/complete objects. Re-encode every sentence with a strict pinyin library (the reference implementation uses `pypinyin==0.55.0`); after onset deletion all six must equal `E2`. All group E2 values and answers must be globally unique. For an optional Markdown view, derive group count, answer count, sections, tables, and anchors from `N_multi`; never hardcode 300/1,800/10.
5. **Output.** `id = MULTI-{MULTI_ID_START+i:03d}` (widen when needed), `benchmark="multi_solution_honeypot"`, `tier=null`, `split="test"`, `E1=null`, `E2=carrier`, `answers=[six strings without final punctuation]`.

## 7. Global deduplication and sharding

- Keep a persistent index (for example SQLite) spanning reference, history, and all new branches: `id`, `E2`, `text_hash`, and `answer_hash` must be globally unique.
- Each worker writes only its own shard file; merge only after structure, count, dedup, and encoding validation pass.
- Derive shard RNG state from `SEED + branch + shard`; never reuse an existing seed, and never write the original seed into the public package.
- No reference record may enter the output; reference data is only for encoder checks, quota weights, dedup thresholds, and schema validation.

## 8. Anonymization, manifest, and publication

- Generated data, README, SCHEMA, MANIFEST, archive, and filenames must not contain data-owner names, aliases, handles, email, institution, personal URLs, local paths, tokens, git identity, raw provenance fields (`provenance`, `creator`, `work`, `period`, `region`, `notes`, etc.), timestamps, or device metadata.
- Store a private identity blocklist outside `$RUN_ROOT` with all Chinese/English names, pinyin, initials, nicknames, accounts, email, institutions, project codes, and local usernames. Scan all output text after NFKC normalization and case folding against that list; also use regex checks for email, URLs, home paths, common tokens/private keys, IPs, and phone/ID-like numbers; require zero hits. Manually inspect README, MANIFEST, and the first and last rows of every JSONL.
- `README.md` / `SCHEMA.md` use neutral English: state that this is a new synthetic batch, its target counts, schema, E2 rules, data scope, and license (owner-supplied value, otherwise `other`). Never copy raw reports or include identifying citation metadata.
- `MANIFEST.json` records dynamically: `run_id`, non-identifying random `seed`, target counts, reference data digests, code-pool/wordlist versions and hashes, per-file `path`/`records`/`bytes`/`sha256`, and zero/multi proof summaries. Never include timestamps, hostnames, local paths, accounts, or authors.
- Generate `SHA256SUMS` over every file except itself, sorted by path. Zip with fixed timestamps, sorted entries, no extended attributes or comments, and only allowlisted files.
- Only after explicit `PUBLISH=true` authorization: read `HF_TOKEN` from the environment, confirm the remote has no unexpected changes, upload in one atomic commit, record the remote revision, download back, and recheck file list, hashes, counts, structure, and anonymity scan.

## 9. Acceptance checklist

- [ ] Actual T1/T2/zero/multi counts equal configuration; normal stratified `dev/test` is 30%/70%.
- [ ] T1/T2 texts contain only 10-14 Han characters, with no punctuation/spaces/Latin/digits; quotas match reference distributions; dedup thresholds pass.
- [ ] Encoder matches all reference E1/E2 pairs; E1/E2 have no collisions across reference, history, and new data; cross-tier E2 is disjoint.
- [ ] Every zero-solution sample has distinct internal codes, at least six finals and three tones, and `hits=0` for all windows of length >=2; candidate/wordlist hashes match MANIFEST.
- [ ] Each multi-solution group has exactly six unique answers sharing one E2, with distinct subjects/core verbs/complete objects, lengths 5-19, no internal commas, and passing re-encoding.
- [ ] All new IDs, E2 values, texts, and answers are globally unique; no reference records are copied into the output.
- [ ] Anonymity scan has zero hits; public package contains only allowlisted files; `SHA256SUMS` passes; ZIP extracts cleanly.
- [ ] After publication, the downloaded-back copy matches staged file list, hashes, and record counts.

Final report:

```text
STATUS: BLOCKED | STAGED | PUBLISHED | VERIFIED
COUNTS: T1=<n> T2=<n> ZERO=<n> MULTI=<n>
ANONYMITY_SCAN: PASS | FAIL
ZERO_PROOF: windows=<n> comparisons=<n> hits=0
MULTI_CHECK: groups=<n> answers=<6*n> unique=yes
ARCHIVE_SHA256: <hex>
REMOTE_REVISION: <revision-or-N/A>
OPEN_ISSUES: <items-or-none>
```
