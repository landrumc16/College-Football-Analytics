# Records Room storage efficiency (fourth pass)

Why 50,728 records took about 187 MB per published generation, what was changed, and what was evaluated and not done.
All numbers were measured on the full catalog (fingerprint `3a328f470def…`) and the labelled synthetic datasets in
`index-scale.json`. No storage was purchased and no hosted service was added.

## Where the bytes were (schema 1, plain JSON)

| Partition family | Files | Raw size | Gzip size | Ratio |
|---|---:|---:|---:|---:|
| `records/` full entries | 97 | 99.4 MB | 14.6 MB | 6.8× |
| `search/` word postings with rows | 68 | 42.4 MB | 7.2 MB | 5.9× |
| `school/` school × decade with rows | 44 | 32.4 MB | 5.5 MB | 5.9× |
| `browse/` cabinet × season pages | 127 | 12.6 MB | 1.6 MB | 7.6× |
| **Total** | 336 | **186.8 MB** | **28.9 MB** | 6.5× |

Inside the record partitions:

| Field | Share | Why it is large |
|---|---:|---|
| `payload` | 40.5% | the record's own content (game statistics, measures) |
| `links` | 16.4% | each outgoing link repeats the target's title and kind so a record opens without another fetch |
| `facets` | 11.6% | school, season, source and subject lists, with full school identifiers |
| `sha256`, `id`, `title`, `known_at` | 12.3% | 64-character hashes and URNs repeated per record |
| `backlinks` and count | 3.4% | up to 25 referencing records, with titles |
| default-valued fields | ≈5% | `synthetic: false`, `stale: false`, empty lists, `null` dates on most records |

The search, school and browse partitions repeat each record's listing row (about 250 bytes) once for every word,
school-decade or season it is listed under. Field names, URN prefixes and drawer names repeat on every row.

**Conclusion:** the size came from repetition. The text was highly compressible, and the content was not wasteful.

## What changed

1. **Compressed partitions (index schema 2).**
   - Every partition is stored as deterministic gzip (fixed header, no timestamp), so rebuilds are byte-identical.
   - The client checks the stored bytes against `sha256`, decompresses with the browser's `DecompressionStream`, and checks the decoded JSON against `raw_sha256`.
   - Some hosts decode gzip in transit (`Content-Encoding`); in that case the decoded bytes must match `raw_sha256`. Either way it is one request per partition.
   - Schema 1 indexes remain readable.
2. **Shared, content-addressed partitions.**
   - Partitions are stored once at `parts/<aa>/<sha256>.json.gz` beside the index folders.
   - Each generation's index manifest names them by relative path.
   - A filing changes only the partitions it touches. For example, one AP release changed 27 of 336 partitions (3.5 of 28.9 MB). The previous generation's partitions are reused, and a deployment uploads only what changed.
   - Partitions that no retained generation names are pruned after each publish.

## Result

| Dataset | Before (raw) | After (stored) | Largest question, stored |
|---|---:|---:|---:|
| Real catalog, one generation | 186.8 MB | 28.9 MB | 0.48 MB |
| Real catalog, two retained generations | 373.6 MB | 32.4 MB (shared) | — |
| Synthetic 250,000 records | 506 MB | 32 MB | 0.21 MB |
| Synthetic 1,000,000 records | 1,823 MB | 111 MB | 0.06 MB |

- **Hosting limit:** a million-record archive with two retained generations now fits within GitHub Pages' 1 GB site limit. It needed about 3.6 GB before.
- **Download:** the bytes a visitor downloads for one question fell by the same factor.
- **What is unchanged:**
  - permanent record IDs, bucketing and partition names;
  - the plain-JSON manifest, so the archive stays discoverable;
  - per-partition verification, now applied to both stored and decoded bytes.

## Evaluated and not done

| Option | Finding | Decision |
|---|---|---|
| Compact entries (short keys, omit defaults) | Measured on 30 sample partitions: 27.3% of raw bytes but only 5.7% after gzip, because repeated keys compress away | Not done; a 5.7% stored saving does not justify changing the record contract the app and tests read |
| Shared references (rows referenced by ordinal instead of repeated) | Saves raw bytes in search and school partitions, but needs an extra fetch or a shared row table per question | Not done; compression already removes the repetition, and one fetch per question matters more |
| On-demand retrieval | Already in place: each question opens 1–10 partitions | Kept |
| Compressed historical partitions | Done for all partitions, current and historical | Done |
| Public index separate from private archive | Already separate: the index holds public current records only. The catalog database, object store and backups are never published | Kept |
| Incremental publication | Done through content-addressed shared partitions | Done |

## Verification (actually run)

- `tests/knowledge/index_acceptance.py` checks, on a real catalog:
  - stored paths in `parts/`, the 4× compression floor, and every partition decoding to its manifest hash;
  - deterministic rebuilds, and that unchanged partitions are stored once.
- `tests/knowledge/test_index.py` passed.
- `web/tests/records-index-unit.mjs` passed on the compressed, shared generation. It refuses a tampered stored partition.
- `web/tests/knowledge-propagation.mjs` passed through three new generations. Each question fetched 1–10 partitions, including from shared `parts/`.
- `mobile-smoke` and `knowledge-unit` passed with the generation staged.
- `python -m cfa_knowledge.scale` reran the real catalog plus 250,000 and 1,000,000 synthetic records. Stored sizes are in `index-scale.json`.

## Limits

- **Browser support:** `DecompressionStream` is needed (Chromium 80+, Safari 16.4+, Firefox 113+). Without it, the Records Room says it cannot open compressed partitions, and the rest of the app keeps reading its existing files.
- **Gzip variation:** output may differ between zlib versions. Determinism is guaranteed only within one build environment. Each generation is self-consistent because hashes are taken from the files actually written.
