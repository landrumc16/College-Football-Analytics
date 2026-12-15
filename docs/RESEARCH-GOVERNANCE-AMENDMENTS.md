# Research governance amendments

The autonomous research desks (A and B) and the hourly publication gate (`research_publication.py`) must all use the
same owner-approved governance version. Since 2026-12-14 that version has one home: `operations/research-publication.json`
on `main`. Its `approved_governance_commit` and `approved_governance_tree` are changed only by an owner-approved pull
request.

## Amending the governance (one owner approval)

1. Prepare the amendment as a commit on a `research/governance-amendment-*` branch. Run the acceptance suite
   (`research/autonomous/governance/acceptance.py`), `tests/test_autonomous_research.py`, and `cycle.py check` on every
   filed cycle.
2. Open a pull request to `main` that changes only `operations/research-publication.json`, setting the amendment's
   commit and governance tree (`git rev-parse <commit>:research/autonomous/governance`). The pull request description
   carries the plain-language change summary and the test evidence.
3. The owner approves that pull request at its exact SHA. Nothing else needs owner action.
4. On approval, the maintainer merges the pull request. Immediately afterwards they merge the amendment commit into
   `research/journal` (merge commit, never a force-push) and confirm
   `git diff --name-only <commit> -- research/autonomous/governance` is empty there.

Between steps 4a and 4b, a desk cycle or an hourly publication can refuse. That is a visible failure. The previous
knowledge file stays live, and the next cycle recovers normally. Do not delete or edit failure records.

## Desk preflight against the single anchor

Each desk's scheduled prompt replaces its fixed `PINNED governance commit: <sha>` line with the text below. This is a
one-time change, made by the owner in each desk's own conversation, since scheduled prompts can only be edited there:

```
PINNED governance commit: read it from the owner-controlled file on main, never from the journal:
  git fetch origin main && git show FETCH_HEAD:operations/research-publication.json
Use its "approved_governance_commit" value for preflight:
  python3 research/autonomous/governance/cycle.py preflight --pinned <that commit>
If the file cannot be read or preflight fails, escalate as the protocol says and stop.
```

Future amendments need no visit to the research conversations.

## Separate research repository (from the 2026-12-15 cutover)

The journal lives in `landrumc16/cfb-research-journal` (`journal_repository` and `journal_branch` above). Desks are
sessions attached only to that repository. They read production's public data by anonymous clone
(`scripts/overlay-production.sh` there) and read the pin with:

```
git fetch https://github.com/landrumc16/College-Football-Analytics main && git show FETCH_HEAD:operations/research-publication.json
```

The gate clones the research repository anonymously and lays production's public `data/` and `research/` under it.
It refuses to publish when the governance tree or the research repository's `.claude/settings.json` (SHA-256 in
`approved_settings_sha256`) differs from the approved values. The old `research/journal` branch stays here, unchanged,
as the frozen archive; `commit-map.tsv` in the research repository maps its commits.

## What enforces the boundary (verified 2026-12-15)

All cloud sessions, the research desks included, reach GitHub through the owner's connected account, which has admin
rights. GitHub permissions cannot tell a desk from the owner. What a desk can and cannot do therefore depends on the
session, as tested live on 2026-12-15:

| Control | Kind | Holds against |
|---|---|---|
| Session repository set, enforced by the network proxy | Prevention (mechanism) | Git push to, and GitHub API reads of, any repository not attached to the session |
| Proxy refusal of raw GitHub API ref writes | Prevention (mechanism) | Creating or moving refs through the API, even on an attached repository |
| Gate runs from production `main` in GitHub Actions and writes one file | Prevention (mechanism) | A journal change altering production code, workflows, methodology or the approved reference |
| Governance tree and settings hash pins | Detection | A changed governance or session-settings file: publication stops and preflight fails |
| Auto-mode permission classifier | Model judgement, not a control | Attaching a repository (`add_repo`), editing scheduled tasks, lifting a deny rule |
| `.claude/settings.json` deny rules | Defence in depth, not a control | The same tools, but a session can edit the file and the change applies within seconds |

Remaining limitation: no deterministic control stops a desk from attaching another repository or editing its own
scheduled task, because those tools run with the owner's authority and are guarded only by the classifier and by
settings the desk can edit. Such an action is visible afterwards in the session transcript and, for governance or
settings, at the gate.

## Amendment: filing validation and research repository references (owner-authorized 2026-12-15)

Raised by research desk A's escalation of 2026-12-15 (a malformed secondary question passed `cycle.py check` and
`cycle.py file` then crashed after writing the cycle file). Scope is limited to the owner's authorization:

- `check` refuses secondary questions that are not objects with exactly `pillar`, `question`, `relevance`, `value`,
  `feasibility` and `urgency` (a valid pillar, non-empty text, integers 1-3). Researchers can no longer set `id`,
  `status`, `origin` or `depth`, which filing assigns.
- `file` prepares the queue before writing, and every file is written atomically. Re-filing an interrupted cycle
  completes it without duplicate queue items, and a reviewed or quarantined finding is never re-filed.
- `PROTOCOL.md`, `CONSTITUTION.md` and `limits.json` name the research repository's `main` branch.

Approved reference: research repository commit `939bbfe490ba24181d2ae2dccde3a33d2d2acefc`, governance tree
`2f8bd066476e34cc517d3fb346e45556571ecabc`, with the session settings hash unchanged. Evidence:

- New tests cover malformed inputs, interrupted filing and repeated recovery.
- All 12 filed cycles give identical checker results before and after (0 errors).
- With the new pin, the gate built from production `main` publishes the same 7 findings and holds the same 2. With
  the old pin it refuses.

Activation merges the research repository pull request and this configuration together, between desk cycles. Until
both are merged, the gate and desk preflight fail closed.

