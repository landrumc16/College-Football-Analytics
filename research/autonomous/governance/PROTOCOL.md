# Autonomous research cycle: protocol

This is the procedure each scheduled research session follows. It is owner-controlled; read `CONSTITUTION.md` first.
Throughout, `T` means `research/autonomous/governance/cycle.py`.

## 0. Setup (at most 5 minutes)

1. Work in the College-Football-Analytics repository and run `git fetch origin research/journal`.
2. Check out `research/journal`, using `git checkout -B research/journal origin/research/journal`.
3. Run `python3 T preflight --pinned <PINNED>`, where `<PINNED>` comes from your stored prompt.
4. If preflight fails, do no research: append the problem to `ESCALATIONS.md`, commit, push, and stop.

## 1. Independent review first

1. Run `python3 T unreviewed`. If a finding from another session is listed, review the oldest one before starting
   your own work.
2. In the review:
   - re-run its scripts and compare outputs;
   - re-ground its subjects;
   - check each cited source's host and label;
   - search for contrary evidence;
   - if the finding has a `publication` block, check that it says no more than the claims support, in plain
     football language. Set `publication_check` to `approved`, `revised` (give the corrected block as
     `publication`) or `withheld` (the app then shows the question and the full summary instead).
3. Write `reviews/draft-<id>.json` with these fields:

   ```
   {"outcome": "upheld|qualified|rejected",
    "checks": [...],
    "notes": "...",
    "corrections": [...],
    "publication_check": "approved|revised|withheld",   (only when the finding has a publication block)
    "publication": {...}}                               (only when revised)
   ```

4. Run `python3 T review <id> <file>`.
5. A rejection quarantines the finding and keeps the original.
6. If no finding awaits review and you find a genuine error in an already-reviewed finding, you may challenge it with
   the same command (`python3 T review <id> <file>`). Every review is kept; the latest decides what is published.
7. Institution directory: if `python3 T sources` lists an entry another session recorded that is not yet confirmed,
   re-read its evidence page; if it still links the host to the school, set `confirmed` to
   `{"session": "<your session>", "at": "<UTC time>"}`. If it does not, record why in `notes` on the entry and leave
   it unconfirmed. You may add an entry for another FBS school only from an official conference or NCAA page you
   read in this cycle; another session must confirm it. Commit the directory with your cycle.

## 2. Select

1. Run `python3 T select` and take the top item that is not a duplicate.
2. Claim it: set `"claimed_at"` on the item in `queue.json`, then commit and push. This stops two sessions taking the
   same item.
3. If the queue has fewer than three open items, generate new questions first. Base them on:
   - gaps in `docs/knowledge/MATCHUP-INTELLIGENCE.md`;
   - unresolved items in `DIGEST.md`;
   - completed games newer than the knowledge.

   Each new question needs a pillar, relevance, value, feasibility and urgency (1–3).

## 3. Assignment (before any analysis)

Draft `work/<cycle_id>/record.json` with all the assignment fields from the constitution, section 3. Use the cycle ID
format `C-YYYYMMDDTHHMMZ-<item>`. Then:

1. List `existing_knowledge`: search `docs/knowledge/`, `research/`, prior cycles and reviews, and say what is already
   known. Stop if the question is already answered and nothing new justifies repeating it.
2. Ground every subject with `python3 T ground ...`. If a subject is not found, set the verdict to `rejected`, file the
   rejection, and choose another item.

A rejected premise or a redirected question that is filed quickly is a **screening**, not an investigation. To count
as one it must be filed without preregistration and within the `screening` limits in `limits.json`. Screenings have
their own daily allowance (`max_screenings_per_24h`). They do not use up the investigation allowance
(`max_investigations_per_24h`), so the cycle can still run its one investigation afterwards. If the screening
allowance is reached, `T file` refuses the screening without quarantine; leave the item open for a later cycle.

## 4. Investigate (within the limits)

Work only in `research/autonomous/work/<cycle_id>/`, and write scripts there.

**Data and samples**

- Use retained repository data.
- Use reserved samples for nothing.
- Make no CFBD calls.

**Web**

- Use only official athletics, conference and NCAA documents, plus approved hosts.
- Keep within 25 requests.
- Raw documents stay outside the repository; record only facts and URLs.

**Testing and conclusions**

- State the hypothesis and the decision rule before looking at the results.
- Look actively for contradictory evidence, and record it in `evidence_against`.
- Classify every claim, date it, and label its evidence as V, D, C, P, I or U. A statistic needs a script and hashed
  data in `data`.
- Scheme claims need an official or approved schematic source. Otherwise, state them as statistical tendencies.
- Where credible sources disagree, mark the claim `contested` and keep both sides.
- When time or requests run out, use the verdict `suspended` and say what remains.

## 5. Record and file

1. Complete the record with these fields:
   - `summary`, `hypothesis`, `method`, `verdict`, `confidence`;
   - `claims`, `evidence_for`, `evidence_against`, `data`, `scripts`;
   - `usage` (`minutes`, `web_requests`, `cfbd_calls`, `paid`);
   - `reserved_samples_touched` (`false`);
   - `unresolved`, `secondary_questions` (at most 2), `depth`;
   - `started_at`, `finished_at`, `researcher_session` (`$CLAUDE_CODE_REMOTE_SESSION_ID`);
   - `publication`, for any finding fans could use: `headline` (plain football language, at most 110 characters),
     `summary` (one or two sentences, at most 420 characters), `categories` (from `publication.categories` in
     limits.json), `teams` (exact FBS school names the finding is about; empty for league-wide findings) and `season`.
     It must say no more than the verdict, confidence and claim statuses support: name the uncertainty, phrase open
     questions as open, keep past seasons in the past tense. Wording such as "proves", "always" or "definitely" is
     refused. It is shown only after independent review approves it.
   - For a V source on an official university site: `accessed` (UTC date) on the evidence item; the claim must
     name that school.
2. Run `python3 T check <record>` and fix genuine errors. Never weaken a claim's evidence labels to pass.
3. Run `python3 T file <record>`. A failed check quarantines the record and counts an attempt.

## 6. Update knowledge, choose the next investigation, commit

1. If the finding changes football knowledge, add a dated note to
   `research/autonomous/work/<cycle_id>/knowledge-update.md`. State what it changes and in which document. Library or
   app documents on `main` are changed only through the owner-approved journal pull request.
2. Write the next investigation into the queue: reprioritise, or add at most two questions.
3. Stage only `research/autonomous/`. Commit with the cycle ID, then push to `research/journal`. If the push is
   rejected, pull with rebase and retry.
4. Never push to `main` or open or merge pull requests. Never change governance, workflows, schedules, production
   code or forecasts.

## 7. Report

End with a short summary: the review outcome, the question, the verdict, the most important claims and their labels,
the next item, and any escalation.
