# Independent Recovery — Concrete Approval Proposal and Continuation Evidence

Packet: **CFA-FOUNDATION-HOSTED-PROOF-1**. This is a bounded nonproduction proposal, not an account creation, external write, recurring automation, production migration or paid-service approval.

## Findings and Decision

The existing private repository **[landrumc16/cfb-analytics-private-data](https://github.com/landrumc16/cfb-analytics-private-data)** is a concrete candidate independent of a proposed Cloudflare primary. Read-only connector metadata confirmed repository ID1460344960, private visibility, unarchived state, main default branch and reported size155614KB. The current connection has admin/read/write permission. That connection should **not** be treated as the least-privilege backup identity. Metadata does not establish remaining storage/billing allowance, backup ACLs, backup branch protection, rights for every future dataset, or independent administrator/key custody. No private file contents were read for this destination check, and nothing was written there.

A GitHub destination is independent of Cloudflare provider/runtime credentials. It is **not fully independent of Andy's identity/account recovery**, and existing GitHub code and backups share an owner/provider. A Cloudflare incident can be addressed by such a copy; simultaneous GitHub/owner compromise still requires a separately controlled copy and key. No Google Drive folder availability or access has been assumed.

**Recommendation:** approve a one-time encrypted backup-and-restore pilot into the existing private repository, isolated under a newly approved proof-only branch/prefix, as part of the finite hosting packet. Do not call the recovery requirement complete until an actual read-only restore from that destination and independent content verification succeed. No such approval or external write has occurred.

## Exact Proposed Scope

| Item | Proposed Bounded Action |
|---|---|
| Owner/destination | Andy's existing private landrumc16/cfb-analytics-private-data repository; retain main and all current operational/licensing records unchanged |
| Isolation | Dedicated proposed branch reconstruction-proof-backups and prefix CFA-FOUNDATION-HOSTED-PROOF-1/; neither is presumed to exist or protected |
| Primary being backed up | Only the separately approved nonproduction Workers/D1 proof, D1 cfa-proof-v1 binding PROOF_DB; no production application or production source credentials |
| Export | Consistent SQL snapshot plus normalized JSON, source/method/schema/forecast hashes, publication pointer, accepted fact versions and bounded replay journal; private inputs separately classified |
| Size cap | Hard **100MB total newly uploaded proof artifacts**, maximum two snapshots of ≤50MB each including encryption/manifests/journals; split into ≤8MiB files if necessary; refuse export/upload beyond cap |
| Frequency | One manually authorized export and one recovery rehearsal initially. No persistent scheduled backup job. Any integration with the finite14-day hosted observation needs explicit approval and written stop/retention procedure |
| Retention | Retain the two proof snapshots until owner reviews restore evidence; propose30days after review before owner-authorized removal of proof-only files. No automatic deletion of existing records; Git history means branch/file deletion is not proof of physical erasure |
| Encryption | Authenticated AES-256-GCM or an independently reviewed equivalent; random nonce per encrypted object, key ID and AAD bound to schema/manifest; no raw key in GitHub, Cloudflare, receipt, logs, ZIP or command-line argument |
| Key custody | Andy is proposed recovery-key custodian. Establish one owner-controlled offline/password-manager copy and a separately accessible recovery copy before uploading anything requiring secrecy. Destination location/access and recovery custodian must be confirmed; none assumed |
| Write identity | Dedicated fine-grained repository-only contents-write credential or explicitly authorized one-time owner upload; no account/admin/delete-repository scope, no deployment or Cloudflare credentials; avoid reusing production acquisition/automation credentials |
| Restore identity | Separate read-only repository credential/session; no primary Cloudflare token during restore; recovery key supplied interactively/secure input, never hard-coded |
| Deletion protection | GitHub contents-write can commit deletions and is not an append-only ACL. Dedicated branch rules/review and independent owner-retained encrypted copy are needed; application promises alone cannot prevent backup loss |
| Cost control | Existing private-repository capacity/billing must be checked before upload; no paid plan/extra storage/Actions usage/new accounts. No workflow added. A stated zero-dollar pilot is conditional on those existing allowances |

The single export should be small: the local representative11-object envelope is **404014bytes** encrypted, containing1273086 original object bytes. This does not predict a complete future D1 export size. The hosting proof's25MB hot-store cap must still be measured after SQL+JSON+history duplication, compression and encryption.

## Loss-of-Primary Rehearsal After Approval

1. Freeze a proof-only facts revision, research/method versions, original forecast hashes and bounded journal cutoff. Export consistently without reading new football sources or consuming production quota.
2. Deep-validate the export and identity references; refuse missing required objects, mismatched hashes, unsupported schema and unauthorized retention. Encrypt, cap bytes and upload only to the approved proof branch/prefix.
3. Verify the destination's private visibility, encrypted bytes and manifest independently; download with the separate restore reader and prove the owner can supply the recovery key.
4. Remove primary access from the recovery process. Simulate loss of the proof component without touching production. Use a fresh local target first; no new cloud account or alternate paid service is implied.
5. Restore facts, historical statistics, team/player identity representation, forecast archive, research, methodology and publication state. Replay bounded accepted journal events idempotently; disclose uncheckpointed losses. Do not fabricate missing records or mutate issued predictions.
6. Compare original and restored hashes and analytical outputs, then verify actual served content through a separate process. Measure RTO from declared failure until independently verified content; derive RPO from real durable checkpoints. Simulated timestamps cannot establish an observed backup SLO.
7. Record every failed stage and remedy; confirm proof-only credentials/finite trigger shutdown and snapshot/key retention. Present results before any reconstruction or migration approval.

Approval must name the branch/prefix, operator, allowed writer/reader permissions, key custodian/recovery location, actual existing storage allowance, export/retention scope and whether the rehearsal may create a temporary proof-only restore endpoint. It must not grant broad use of an admin connection, paid resources, production restoration writes or indefinite backup automation.

## Actual Continuation Work Performed

Original Pass B/P7 evidence is preserved. The continuation adds reproducible code in run_recovery.py and restore_worker.py, source hashes in Recovery-Receipt.json and a separate reversible migration test. No external destination, credentials or service account were created or modified.

### Encryption and stronger local process boundary

The local preparation uses installed cryptography50.0.0 with authenticated AES-256-GCM. It creates two ephemeral256-bit keys in memory, checks that key rotation preserves the plaintext, and rejects an old key against rotated ciphertext and tampered ciphertext through InvalidTag. These checks execute before the restore subprocess is launched. Keys are supplied through a pipe and are not intentionally persisted; this is **not established owner key custody**. A rerun generates fresh local experiment keys rather than relying on a delivered private key.

The encrypted export includes retained facts, compressed statistics, actual team IDs, actual immutable forecast bytes, R9 research, the original model module, publication contracts/state, hot-facts SQLite and a controlled journal. The player identity representation and added journal event are explicitly synthetic. No real athlete linkage is invented.

The primary experiment directory is actually deleted before restore. The child keeps only preopened encrypted-backup/output/readback descriptors and preconnected loopback descriptors, closes unrelated descriptors, and installs x86_64 seccomp restrictions denying file-open calls and new IP socket creation. It tests denied opens both for the deleted primary and for an existing upstream source path. It then decrypts, physically restores11objects, reads the actual output descriptors, compares every original hash, reproduces32 neutral/home model margin/probability cases and independently checks230 retained-statistics aggregate groups. The stderr phase markers reach **analytics restored**, which is emitted only after these assertions complete.

**The stronger end-to-end exercise did not pass.** The separate HTTP reader did not finish after server-ready, and the subprocess timed out at10seconds. Recovery-Receipt.json and restore-stderr.txt preserve that failure. Complete RTO is therefore **unknown**, not10seconds or a successful subsecond result. The independently served-content gate remains Failed for this stronger sandbox run. No claim of complete disaster recovery, safe hostile-code sandboxing or hosted operation is made.

The environment also rejected bwrap network namespace creation, Landlock creation and AF_UNIX socket creation. The implementation switched to preconnected loopback descriptors but still hit the reader timeout. No further security framework or broad testing was attempted. The prior local recovery remained partial; this continuation does not silently upgrade it because individual cryptographic/restore stages worked.

The old synthetic30-second facts/60-second institution RPO examples remain labeled controlled scenarios. They are not measurements of a recurring backup service. One deliberately uncheckpointed synthetic research finding is omitted and disclosed.

### Bounded schema migration — Passed

A narrow new-contract test was justified because the proposed hosted export adds season references, provenance receipts and explicit unknown observation time; the original P3 compared formats but did not exercise schema version rollback.

Using only the prior **17266** retained rows, schema_migration.py demonstrated:

- Transactional rollback of an interrupted schema transition, with no partial table or advanced version left behind.
- Upgrade from the initial payload schema to season foreign keys, source-export hash, nullable observed_at and JSON validity constraints.
- Rejection of duplicate keys, unknown season and invalid JSON.
- Exact canonical original-field hash after both upgrade and downgrade: 728787b539e4ddecc944f3c130115a5e1fc4d09b5bd8c15cb6d0596ab70b05ef.
- All unavailable observed_at values remain NULL; no retrospective knowledge timestamp is invented.
- SQLite integrity_check=ok and no foreign-key violations.

Measured local wall time **2.263362seconds**, peak RSS **145170432bytes**; generated database **41975808bytes**, including retained source, upgraded and downgraded representations. This redundant exercise database is not a production storage estimate. The explicit downgrade preserves original fields but drops added metadata; real downgrade/export must preserve that metadata separately. No D1 migration, source acquisition, full four-format benchmark rerun or new identity matching occurred.

## Reproduction and Package Boundary

From foundation-poc, with the already installed compatible cryptography package:

    python continuation/recovery/run_recovery.py
    python continuation/recovery/schema_migration.py

The first command is currently a **known failing end-to-end HTTP-reader experiment**; it is retained for correction/review, not advertised as a successful recovery command. The second command is the measured bounded migration demonstration. Neither contacts a football provider or uploads a backup.

Retain scripts, Recovery-Receipt.json, Schema-Migration-Receipt.json, Existing-Destination-Metadata.json and failure stdout/stderr. Exclude generated runtime plaintext copies, encrypted temporary envelopes without persistent experiment keys and schema-migration.sqlite from the delivery ZIP. Existing retained source inputs and hashes are already part of the main reproducible package.

## Owner Decisions Still Required

Approve or reject the exact private backup destination/branch/prefix and cap; identify the actual recovery-key custody and operator; authorize narrowly scoped external write/read for the proof; verify existing free capacity; and authorize the finite hosted proof independently. Until then, provider-independent restore remains **Blocked**, stronger local served-content verification remains **Failed**, and only the proven component mechanics/schema migration are demonstrated. No experimental success authorizes production reconstruction or migration.
