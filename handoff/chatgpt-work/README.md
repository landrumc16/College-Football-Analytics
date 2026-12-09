# ChatGPT Work handoff (preserved originals)

The owner delivered ChatGPT Work's five implementation and evidence packages on 2026-12-07, as two upload parts. Everything here is the original bytes. Nothing in this folder is edited; new work lives in `src/cfa_knowledge/` and `docs/knowledge/`.

| Folder | Original package | Contents |
| --- | --- | --- |
| `master-knowledge-architecture/` | Master-Knowledge-Architecture | The approved architecture: 15 cabinets, 45 drawers, 162 record types, catalog specification, filing standards, the local catalog proof (28 tests, 18 HTTP checks) and the 104-requirement traceability |
| `foundational-reconstruction/` | Foundational-Reconstruction-Package | The Dec 6 investigation, product requirements and workflow inventory |
| `hosted-validation-rc/` | Hosted-Validation-RC | Controlled proofs P1–P8, Pass B, the continuation (portability, reader, recovery) and hosted-validation material |

`Validation-Continuation` and `Controlled-Proofs` are byte-identical subsets of `Hosted-Validation-RC`, so they are recorded in the manifest but not stored twice.

## What is not committed

The raw per-team-game rows used only as storage-benchmark inputs (`results/pass_b/storage/*-year/*.json`, 81 files across the packages, 265 MB) are not committed. This repository is public and raw source corpora stay private. Every excluded file is listed with its SHA-256 in `PRESERVATION-MANIFEST.json`, so the owner-held archives can be verified at any time.

## Verifying integrity

`PRESERVATION-MANIFEST.json` lists every file of all five packages with its SHA-256, byte size and status, plus the hashes of the two upload archives and the five package archives. To check the committed copies:

    python3 - <<'EOF'
    import hashlib, json
    m = json.load(open('handoff/chatgpt-work/PRESERVATION-MANIFEST.json'))
    bad = [f['repo_path'] for f in m['files'] if f['status'] == 'committed'
           and hashlib.sha256(open(f['repo_path'], 'rb').read()).hexdigest() != f['sha256']]
    print('mismatches:', bad)
    EOF

## Reproduction on receipt (2026-12-07, Python 3.11.18)

Run on a copy of `master-knowledge-architecture/knowledge-architecture`:

- `proof/demo.py`: 187 records, 188 versions, which matches the delivered `Proof-Receipt.json`.
- The 28 contract tests: all pass.
- `proof/verify_http.py`: 18 independent HTTP checks pass.

## Hosted material

The Cloudflare worker configurations under `hosted-validation-rc/` contain placeholders only and are not deployed. Hosted-resource creation remains paused by owner instruction.
