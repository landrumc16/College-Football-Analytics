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

## What enforces the boundary (verified 2026-12-15)

All cloud sessions, the research desks included, reach GitHub through the owner's connected account. That account
has admin rights, and `main` and `research/journal` have no branch protection or rulesets. GitHub permissions
therefore cannot tell a desk from the owner, and they do not by themselves stop a desk from changing `main`. The
controls that hold are these:

- **Desk instructions.** The scheduled prompts allow pushes only to `research/journal` and forbid edits to
  governance, workflows and production code.
- **The fail-closed gate.** The gate runs from `main` in GitHub Actions. A desk that writes only to the journal cannot
  change what is approved. Any governance change on the journal stops publication and fails the other desk's
  preflight visibly.
- **Committed history.** Every change to the reference file is a commit on `main` with its author and pull request.

A permission-level boundary needs a decision by the owner, which is recorded in the operations report.
