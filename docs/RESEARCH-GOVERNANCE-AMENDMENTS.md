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
  git fetch origin main && git show origin/main:operations/research-publication.json
Use its "approved_governance_commit" value for preflight:
  python3 research/autonomous/governance/cycle.py preflight --pinned <that commit>
If the file cannot be read or preflight fails, escalate as the protocol says and stop.
```

Desks cannot change `main`: their prompts forbid it and the publication workflow commits only
`web/public/research-knowledge.json`. So the pin stays under owner control, and future amendments need no visit to the
research conversations.
