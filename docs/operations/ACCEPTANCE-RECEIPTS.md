# Independent acceptance receipts (plan D2)

This is the corrected design, after the independent acceptance review of `bd28ff26` and the corrective directive of
2027-01-01.

**Purpose.** High-impact changes merge only with an independent reviewer's signed acceptance of the exact integrated
change. The implementer cannot accept its own work, the candidate cannot control the verifier, and unrelated commits
do not force reapproval.

## Trust model
| Requirement | How it is met |
|---|---|
| The candidate doesn't control the verifier | `.github/workflows/acceptance-bound.yml` runs on `pull_request_target`, so the workflow definition is the base branch's. The job checks out the base only. The candidate's integrated merge tree (`refs/pull/N/merge`) and its head are fetched as Git objects, and none of the candidate's code runs. The token is read-only, no secret is used, and credentials are not persisted. |
| Fail closed | Missing or invalid `scopes.json` or `trust.json` at the base, an invalid ref, a missing receipt store, an unavailable merge tree (conflict) or an unreadable receipt all refuse acceptance. The verifier has **no bootstrap path**. |
| Owner-controlled initialization | The change that introduces the verifier is reviewed by the owner directly. No workflow exists on the base yet, so the check cannot run for it. The first reviewer key is registered by the owner merging that change at its exact SHA, recorded in the pull request. After that, every governance change, including `trust.json`, needs a receipt from a registered reviewer. |
| Validates the reviewed and integrated revisions | A receipt's `scope_digest` must equal the digest of the **integrated** tree. The verifier recomputes the digest at the receipt's `reviewed_sha` itself and requires it to match. A receipt also binds the repository and the policy digest, the Git IDs of the base's `scopes.json` and `trust.json`. |
| Base-change invalidation | An unrelated commit on the base (a data publication) leaves the scope digest unchanged, so the receipt stays valid. A change on the base to any entry of the scope changes the integrated digest, so the receipt is invalid. |
| Rename, deletion, mode and type | Touched scopes come from `git diff --raw --no-renames` (both sides of every change). The digest covers mode, object type, object ID and path. |
| Complete receipt validation | Signed fields: `repository`, `scope`, `scope_digest`, `reviewed_sha`, `policy_digest`, `reviewer`, `verdict` (only `accepted`), `procedures` (non-empty), `evidence` (non-empty), `conditions` (each `closed` with evidence), `accepted_at` (valid time). |
| Reviewer identity, trust and revocation | Only a key in `trust.json` with role `reviewer`, not revoked, whose name and holder are not listed as implementers. Trust is read from the base, so a candidate cannot register its own key. Revocation sets `revoked_at`, and the key is never valid again. |
| Coverage | Seven scopes: governance, frozen engine, catalog and identity, results and release, release workflows, commercial, and verification tests. Patterns for files that open PRs add are listed in `pending_paths`. A test requires every pattern to match a tracked file (or be pending) and a critical-path inventory to be covered. |
| Governance tests execute | `cryptography` and `pyyaml` are dev dependencies, so `tests/test_acceptance_receipts.py` (21 tests) runs in the ordinary pytest job and cannot skip. |

## Technical merge enforcement: not available against the implementer
These are measured facts as of 2027-01-01:
- `main` is not protected: `GET /branches/main/protection` returns 404 "Branch not protected".
- Pull requests here are opened with the **owner's own GitHub account**: `user.login` is `landrumc16`,
  `author_association` is `OWNER`, with `admin: true`.

Branch protection is free, and the owner could make `acceptance-bound` a required check. But the credential the
implementer uses holds admin rights, so it could bypass or change that protection, and a GitHub approval from that
account cannot tell the owner apart from the implementer. **Enforcement against the implementer is therefore
procedural, not technical.**

What is technical:
- **Signatures.** The implementer never holds a reviewer's private key, so it cannot produce a valid receipt.
- **The trusted verifier.** It reports the true state of acceptance; a failing check is visible on the pull request.

To make enforcement technical, the implementer would need a separate credential without admin rights (a
repository-scoped token or a GitHub App installation). That is a permission change, which needs the owner's decision.

## Procedures
**Reviewer (Codex):**
1. `python scripts/acceptance.py keygen reviewer.pem`, once. Keep the key private and give the printed public key to
   the owner.
2. Review the integrated candidate. Record the procedures and evidence.
3. Write the receipt JSON with every signed field. `scope_digest` comes from
   `python scripts/acceptance.py digest <reviewed_sha> <scope> <base_sha>`, and `policy_digest` from
   `python scripts/acceptance.py policy-digest <base_sha>`.
4. Run `python scripts/acceptance.py sign receipt.json reviewer.pem`. It refuses an incomplete receipt or a digest that
   doesn't match.
5. Commit the receipt to the `acceptance-receipts` branch at `receipts/<scope>/<scope_digest>.json`.

**Merge procedure (implementer):**
1. Re-run `acceptance-bound` with `workflow_dispatch pr=<N>` immediately before the merge, because GitHub does not
   re-run it when the base moves.
2. Merge only if it passes at the current base **and** the owner has approved the exact SHA.
3. Until a reviewer key is registered, the check fails for every high-impact change. The owner-controlled interim
   process then applies: the owner's explicit approval at the exact SHA, after an independent review report, recorded
   in the pull request.

An emergency owner recovery is never blocked silently: the check states what it refuses, and the owner keeps merge
authority.
