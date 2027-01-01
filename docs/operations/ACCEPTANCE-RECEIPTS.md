# Independent acceptance receipts (plan D2; owner authorization 2027-01-01)

**Purpose.** High-impact changes merge only with an independent reviewer's acceptance of the exact implementation. The
implementer cannot authorize its own change. Unrelated commits do not force re-approval.

**How it binds.**
- `operations/acceptance/scopes.json` names the high-impact scopes:
  - governance;
  - the frozen engine;
  - catalog and identity;
  - results and release;
  - release workflows;
  - commercial;
  - the scenario tests.
- A receipt approves one scope at one reviewed state. Its `scope_digest` is the sha256 of the sorted (path, Git blob ID)
  pairs of that scope's files at the reviewed SHA (`python scripts/acceptance.py digest <sha> <scope>`).
  - **An automated data commit, or a change in another scope:** the digest is unchanged, so the receipt stays valid.
    There is no reapproval cycle.
  - **Any change to a file in the scope:** the digest changes, so the receipt is invalid and the change needs review
    again.
- **Receipts never live on the reviewed branch.** They are stored on the separate `acceptance-receipts` branch, at
  `receipts/<scope>/<digest>.json`. Recording one does not change the reviewed revision.
- **Receipts are signed with Ed25519** by a key listed in `operations/acceptance/allowed_signers.json`. The implementer
  never holds a matching private key. The check reads the scopes and signers from the pull request's **base**, so a
  change cannot widen its own exemptions or register its own key. A new signer therefore needs a receipt from an
  already registered signer.
- **The check:** `.github/workflows/acceptance-bound.yml` runs on every pull request. It fails when a touched scope has
  no valid receipt.

**Reviewer procedure (Codex):**
1. `python scripts/acceptance.py keygen reviewer.pem`, once. Keep `reviewer.pem` private and give the printed public key
   to the owner.
2. Review per `CFA-INDEPENDENT-ACCEPTANCE-PROTOCOL.md` at the PR's head SHA.
3. Write the receipt JSON: `scope`, `scope_digest` (from `digest`), `reviewed_sha`, `reviewer`, `verdict`, `procedures`,
   `accepted_at`.
4. Run `python scripts/acceptance.py sign receipt.json reviewer.pem`. It refuses a receipt whose digest doesn't match the
   reviewed SHA.
5. Commit the receipt to `acceptance-receipts` at `receipts/<scope>/<digest>.json`, then re-run the pull request's check.

**Bootstrap and current limitations (owner-controlled interim process).**
- **No signer is registered yet.** The owner registers the first reviewer key in `allowed_signers.json` with a directly
  reviewed change. Until then the check reports "no reviewer key is registered". A high-impact merge then needs the
  owner's explicit approval at the exact SHA, recorded in the pull request.
- **The check is not yet a required status check.** Making it required is a repository setting (branch protection),
  which this session does not change. Until the owner enables it, merges follow it by procedure. The implementer does
  not merge a high-impact change while the check fails.
- **This session has no channel to Codex.** Review requests are prepared in the pull request (exact SHA, scopes,
  procedures and evidence), and the owner relays them.
