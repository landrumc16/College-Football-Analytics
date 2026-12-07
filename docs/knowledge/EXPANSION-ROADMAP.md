# Records Room expansion roadmap

Current coverage: 6,897 records in 11 of 15 cabinets; 28 of 162 registered record types hold data
(`CABINET-COVERAGE.md`). Each step below files through the same FilingService, publishes through the same generation
contract, and needs no page changes beyond reading the new fields. Every step is zero-cost and uses permitted sources
already in use, or waits for a source the owner approves. Nothing here is authorized yet.

| Order | Step | Cabinets | Source (permitted today?) | Acceptance |
|---|---|---|---|---|
| 1 | **Production migration of essential facts** (games, rankings, official field, next games) | GE, RA, SE | Existing (yes) | Owner approval; knowledge-path five-width/PWA acceptance; parity re-run at the tested SHA |
| 2 | File refresh runs directly (watcher and poll refresh call `Lifecycle` instead of rewriting JSON) | GE, RA, EV | Existing (yes) | Actual-event latency ledger samples; no regression in the fast lane |
| 3 | Prior seasons 2014–2025: games, memberships, final polls | GE, SE, RA | Research archive already in the repo (yes) | Counts reconcile with the archive; deterministic rebuild |
| 4 | Per-game team statistics and the v8 metrics as derived records pinned to game versions | ST | Existing v8 pipeline (yes) | Same-input equality with the published v8 files |
| 5 | Dual/explanation publishers read catalog-rebuilt inputs (extend `parity.py`) | AN | Existing (yes) | Byte parity of every published model file |
| 6 | Research Lab studies, contradictions and replications as RS records; claim ↔ evidence links | RS, EV | First-party (yes) | Null results and contradictions retained; search finds them |
| 7 | Venues and conference membership history as identities/episodes | ID, SE | CFBD (yes) | Alias collisions refused; history reconciles |
| 8 | Named head coaches and staff episodes | CO, ID | Needs a source that names coaches (not yet) | Person identity review; no name-only merges |
| 9 | Rosters, transfers, recruiting individuals | PL, RE, ID | Needs an owner-approved permitted source (no) | Person identity accuracy; rights review |
| 10 | Professional outcomes | PR | Needs an authorized source (no) | Censoring and identity review |
| 11 | Schemes and tactics | SC | Needs expert-reviewed annotation (no) | Inter-reviewer agreement; no proxy labeled as an established scheme |
| 12 | Film and media references (metadata only) | ME | Needs owner-approved grants (no) | Per-action permission tests; no footage processing |

Steps 1–7 need only engineering time. Steps 8–12 are blocked on sources the owner has not approved; until then their
cabinets stay empty and the app says so.
