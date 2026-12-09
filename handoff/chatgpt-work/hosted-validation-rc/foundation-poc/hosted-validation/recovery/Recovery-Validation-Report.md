# Recovery Validation — Timeout Resolution and Backup Scope

Packet CFA-FOUNDATION-HOSTED-PROOF-1. Controlled nonproduction work only. No production change, account creation, external backup upload, football-source request or recurring automation was performed by this experiment.

## Outcome

**The local end-to-end restore and independent HTTP reader now pass.** The prior failure is preserved unchanged in prior-failure/ and in the original continuation package. A bounded negative control reproduces the timeout; the corrected server completes under the same file/network restrictions and exact numerical acceptance.

This closes the local recovery-reader defect. It does **not** establish real Cloudflare-account, GitHub-account or independent external-backup recovery. Those dimensions remain separate.

## Actual Root Cause and Correction

The supervisor preconnected five loopback sockets in this order: manifest, facts, forecasts, research, identities. The server was a sequential HTTPServer. Canonical JSON sorts the published manifest's object routes, so the reader requested identities before research. The sequential server accepted the earlier research connection and waited for its request; the reader was waiting on the later identities connection. Neither could progress. Increasing the timeout would conceal this head-of-line deadlock.

The two-second negative control trace shows completed manifest/facts/forecast requests, then `reader requesting /identities.json` with no corresponding server handling event. It times out as expected. The exact source revision and stderr hash are retained in runs/sequential/Failure-Receipt.json.

The corrected implementation uses concurrent HTTP connection handling, retaining the deliberately mismatched connection/request order. It does not sort away the test, remove the independent reader, allow primary-file access, relax a hash comparison or increase a numerical tolerance. The corrected trace shows each requested route handled, including identities followed by research.

This is a local prototype connection-handling defect, not a diagnosed Cloudflare, GitHub or production defect.

## Measured Corrected Demonstration

| Check | Actual Result |
|---|---|
| Primary experiment component | Deleted before launching restore subprocess |
| Existing upstream source path | File-open attempt denied with EPERM after sealing |
| Deleted primary path | File-open attempt denied with EPERM |
| New IPv4/IPv6 sockets | Kernel-denied with EPERM |
| Data access | Only preopened encrypted-backup/output/readback descriptors; no reopened primary files |
| Encrypted input | 404014 bytes, AES-256-GCM, 11 original objects containing 1273086 plaintext bytes |
| Exact physical restored-object hashes | All 11 equal original manifest |
| Model check | 32 neutral/home margin/probability cases exactly equal original frozen module outputs |
| Historical statistical check | 230 team-season count/score aggregates equal independently computed baseline |
| Forecast archive | SHA-256 c4ac5f086f7c49f47566452363e4ffb541e1260d1dc99e68d551824f31a313bb unchanged |
| Independent HTTP reader | Separate OS process; manifest and four actual content routes verified by hash |
| Current fact count | 903: retained 902-game schedule plus one clearly synthetic replay event |
| Worker restore through readback | 0.589944 seconds |
| Subprocess launch through completion | 0.743134 seconds |
| Complete local preparation + restore | 0.898011 seconds |
| Worker peak RSS | 34189312 bytes |
| Source/API calls, external writes, new accounts | Zero |

The real-data scope is the existing retained public project snapshot. Player-identity and replay additions are explicitly synthetic. This is not new athlete matching or national source validation.

The original cryptographic mechanics also remain intact: ephemeral local key rotation preserves plaintext; wrong-old-key and tampered-ciphertext operations reject with InvalidTag. These local test keys are not owner keys and are not delivered or intentionally persisted. Controlled30-second facts/60-second institutional RPO examples are still synthetic timestamps, not an observed backup cadence. One uncheckpointed synthetic research finding is intentionally absent and disclosed.

The local kernel restriction is a bounded trusted-process experiment, not certification of a hostile-code sandbox. The independent reader is a separate process on the same host, not an external internet observer or separate account.

## Independence Dimensions

| Loss Scenario | Demonstrated? | Exact Boundary |
|---|---|---|
| Primary application/storage component lost | **Passed locally** | Actual primary-directory deletion, restore from prepared copy, exact bytes/calculations and separate-process HTTP verification |
| Original project repository inaccessible to recovery process | **Passed locally for the tested worker** | Kernel blocks reopening the existing upstream source path and all subsequent file-open calls; methodology is restored from backup bytes |
| Cloudflare primary unavailable | **Not externally demonstrated** | A private GitHub/Library copy would be provider-separated; no Cloudflare backup export/download/restore has occurred here |
| GitHub repository lost but GitHub account usable | **Not externally demonstrated** | Existing candidate private repository is distinct from the application repository, but no actual external retrieval has been tested |
| Entire GitHub account lost | **Not demonstrated** | A backup in another repository owned by the same GitHub account cannot by itself solve account loss. A separately accessible Library/offline copy would be needed |
| Both primary-provider and backup-provider/account access lost | **Not demonstrated** | No independent identity recovery or externally verified recovery destination exists |
| Real private-data key recovery | **Not required for the synthetic-only proof; not established for real private data** | No mandatory password-manager/offline-key workflow is imposed for this bounded proof |

An existing ChatGPT Library copy can be provider-separated from GitHub while still depending on the owner's ChatGPT account access. That is useful separation, not proof of independent identity recovery or permanent availability. No provider SLA or actual storage entitlement is invented.

## Minimal-Maintenance Synthetic-Only Backup

To avoid imposing key-management work for a small synthetic proof, the prepared **Synthetic-Only-Recovery-Pilot.zip** contains only fictional fixtures and public owner code. It contains no real athlete records, provider snapshots, production state, private keys, passphrases or service credentials. Encryption is unnecessary for this explicitly non-sensitive bundle.

The eight verified files represent facts, identities, forecasts, research, publication state, a retained public model module, verification code and explanatory README. Its ZIP is 4253 bytes, SHA-256 979de3c49cc4d5c635d382b309e9a3da87a1ff98590f1bbe09215e83d703b58d. The local preparation directory was deleted before a fresh extraction and separate-process verification; exact file hashes and the frozen formula check passed in 0.046699 seconds. Receipt: Synthetic-Only-Recovery-Receipt.json.

This bundle is suitable for the approved narrow backup pilot once the destination and allowed write/read access are verified. A copy may be saved independently in the existing Library and, within the approved private GitHub scope, compared by SHA-256. No persistent key or ongoing owner maintenance is required. The agent did not upload it externally. Actual provider-separated readback remains for the coordinating agent to demonstrate; this local ZIP is not real institutional-data disaster recovery.

No part of this synthetic-only decision authorizes unencrypted retention of restricted real data. Future private/provider data need an explicit safe retention/access decision before inclusion.

## Optional Owner-Held Public-Recipient Tool

owner_envelope.py is an **optional** future private-data mechanism, not a requirement for the synthetic-only proof. The bounded self-test passed in 0.456788 seconds using ephemeral RSA3072 keys held in memory. It uses RSA-OAEP-SHA256 to wrap a random AES256 key, distinct nonce per object, and authenticated schema/packet/recipient/object-hash metadata. Exact plaintext roundtrip, wrong-recipient and wrong-OAEP-key rejection, ciphertext/AAD tamper rejection, and encrypted-PKCS8 in-memory roundtrip passed. No test private key or passphrase was written.

If ever selected for actual private backup, key generation and private-key recovery occur only on the owner's trusted local device. The encrypt command accepts **public PEM only**. The decrypt command requires local encrypted private PEM, interactive passphrase and an independently retained expected envelope hash. Private key/passphrase must never be pasted into chat, uploaded to GitHub or placed in Cloudflare. No real persistent key has been generated, no public recipient has been requested as a prerequisite, and no private-data backup has been uploaded.

Encryption does not authenticate the producer or create append-only storage: anyone with a public recipient can encrypt a different object. Independent trusted export hashes, source validation and deletion protection remain necessary. A repository contents-write token is not a nondeleting or path-only ACL.

## Reproduction and Evidence

From foundation-poc:

    python hosted-validation/recovery/run_recovery.py --server-mode sequential --timeout 2
    python hosted-validation/recovery/run_recovery.py --server-mode concurrent --timeout 10
    python hosted-validation/recovery/prepare_synthetic_backup.py
    python hosted-validation/recovery/owner_envelope.py selftest

The sequential command intentionally exits on timeout; it is a negative control. The corrected command completes independent readback. The synthetic bundle verifier uses only the standard library; RSA/AES tools require the already observed cryptography 50.0.0 package. No external service or football-data access is involved.

Keep source, Implementation-Manifest.json, the prior-failure receipt/logs, runs/sequential compact failure evidence, runs/concurrent receipt/trace, Owner-Envelope-Receipt.json, Synthetic-Only-Recovery-Receipt.json and the small synthetic ZIP. Omit generated runtime plaintext copies and ephemeral encrypted envelopes from the delivery package. Exact implementation SHA-256 values are recorded in the receipts; no production branch was changed.

Backup pilot authorization is acknowledged. Remaining execution gates concern verified destination/access/retention and scope, not another blanket approval for the same local work. Real private-data custody, provider/account loss recovery and any continuing backup service remain unproven. None of these results authorizes production migration.
