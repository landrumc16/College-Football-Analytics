# Application Retrieval Guide

## Purpose and Ownership

The application keeps **Home, Rankings, Teams, Playoffs and Research**. These pages are readers of a shared football knowledge system, not five independent research engines. They do not acquire provider data, reconcile identities, decide whether a claim is verified, infer transfer motives or create new prediction methods.

The prototype interface is a local Catalog: query(filters, text, audience, as_of), resolve(record_id, version, audience, as_of) and bundle(page, school, season, audience). A physical database/file path is not a record identity. A record can relocate between SQLite and an immutable content-addressed object without changing its identifier, version, links or retrieval meaning. JSON/Parquet are adapters or materializations, not additional owners of the fact.

A future HTTP adapter may expose the same contracts; no hosted endpoint is required or authorized merely by this design. Public application calls must explicitly use audience='public'. The prototype's internal default must never be accidentally forwarded into a public reader.

## Fifteen Logical Cabinets

One initial SQLite catalog plus immutable objects can implement these logical responsibilities. They are not fifteen services or fifteen databases.

| Code | Canonical Responsibility | Main References |
|---|---|---|
| ID | People, organizations, canonical/provider identities and aliases | All domain cabinets reference stable IDs; ambiguous matches remain unresolved |
| SE | Football seasons, competitions, membership, rules and phase manifests | GE, RA, ST and AN name the correct season/rule version |
| GE | Games/events, schedule/status/result revisions and actual-event clocks | ID participants, SE competition, EV source evidence |
| ST | Defined player/team performance observations and statistical materializations | GE/PL/SE identity and context; AN consumes but does not overwrite observations |
| RA | Official ranking/selection releases, honors and award definitions | Whole release identity, ID participants and EV authority |
| PL | Player career/roster episodes, eligibility/role assertions and continuity | ID person, SE season, RE movement and ST contribution |
| RE | Recruiting and transfer transactions, commitments and documented departure assertions | PL/ID entities; commitment is distinct from actual enrollment |
| CO | Staff assignments, coaching roles, philosophies and documented coaching relationships | ID person/organization, effective dates and EV evidence |
| PR | Professional career/draft outcomes relevant to college development | PL career links; ST metrics; RA awards; explicit observation cutoff |
| HI | Football history, chronology, rule/tactical evolution | SE/CO/SC and cited EV evidence; no duplicate ownership of game results |
| SC | Scheme/tactical concepts, role definitions and supported observations | ME observation links, ST style measures and CO context |
| ME | Film/media/resource metadata, references, permission states and authorized observations | GE event, SC concept, EV rights; link permission is not download permission |
| AN | Analytical/model definitions, forecasts, simulations, explanations and evaluation revisions | Frozen input versions from source cabinets; protected methodology; immutable issues |
| RS | Study registration, execution, findings, contradiction/review and research agenda | Cross-cabinet inputs and EV source/method receipts |
| EV | Sources, evidence provenance, rights, grants, clocks, audits and governance | Every accepted record's admission and retrieval controls |

A school profile is a query over these records, not another master copy. A study result belongs in RS; its supporting game/statistic stays in GE/ST. An analytical prediction belongs in AN; it is never stored as a factual GE score. Exact source bytes, when permitted, belong in immutable objects referenced by EV. No browser receives raw private-object paths or provider credentials.

## Predetermined Page Requests

The request meanings below are architectural contracts. The prototype's bundle function proves a bounded set of local selections; it does not establish every finished mobile page or every nationwide data domain.

| Page / Request | Supplied Context | Required Read Model and Main Cabinets | Missing/Stale Behavior |
|---|---|---|---|
| Home / bundle('Home',...) | Canonical primary favorite when available; explicit football season | Favorite briefing, supported current facts, official ranking, live/next known game and current analytical outlook: ID, SE, GE, RA, AN, EV; optional reviewed RS changes | A new result remains visible if analytics/research fail. Old analytics say Update Pending with their input revision; unknown domains remain unknown |
| Rankings / bundle('Rankings',...) | Publisher/model choice, season, release/as-of selection; favorite as highlight/default detail | Atomic official RA release plus separately labeled AN model rankings, historical movement and EV provenance | Do not blend incomplete/new release rows with an old release. Preserve accepted previous release with visible age or return unavailable |
| Teams / bundle('Teams',...) | Primary favorite or explicit school; distinct comparison school; season | One evolving evidence-backed profile joining ID/SE/GE/ST/RA/PL/RE/CO/PR/HI/SC/AN/RS/EV; ME references only when appropriate | Domain coverage is visible. No inferred starter, transfer motive or scheme. Facts, old analytics and unresolved claims remain distinguishable |
| Playoffs / bundle('Playoffs',...) | Season/rules version; favorite as selected team; explicit scenario choice | Official selections/seed facts RA/GE/SE, protected simulations and scenarios AN, source/rules evidence EV | Official result does not wait for simulation. Forecast assumptions and input revision stay attached. Unknown/new-season priors block forecasts, not facts |
| Research / bundle('Research',...) | Team/person/topic/department/verdict/season/date filters; favorite defaults team-oriented view while national studies remain discoverable | RS registry/findings/reviews, EV evidence/rights, relevant ST/HI/SC/ME/AN references | Null, contradictory, superseded and unresolved results remain searchable; private/revoked evidence is withheld; no unsupported synthesis |

Sorting, filtering, title formatting and layout are presentation work. Statistical adjustment, causal interpretation, factual reconciliation, source selection and prediction calculations are institutional work. Existing approved scenario engines may be retained behind the AN contract without changing their mathematics; the application must not improvise a second interpretation or prediction formula.

### Favorite and Matchup Selection

Use one shared precedence: explicit valid user selection, then the saved primary favorite, then an explicit supported fallback. Use canonical school IDs; verify aliases rather than silently merging names. Existing favorite storage, explicit choices and distinct comparison teams are preservation requirements.

The shared selection policy must:

1. Prefer a verified in-progress favorite game when the requested view is current/live.
2. Otherwise select the earliest verified known future kickoff from authorized schedule facts, respecting canceled/postponed/suspended statuses and game identity.
3. Permit a future football-season game when the current season has ended and the page's contract permits cross-season upcoming context. Return that game's actual season/rule ID; never silently reuse prior-season prediction priors.
4. Keep scheduled games with **unknown kickoff** as separate unscheduled candidates. Unknown is not midnight, an old game or an invented date. If such candidates could precede the selected timed game, label it **Next Known Game** rather than claiming the unqualified next game.
5. Return an explicit unavailable/unknown result when ordering cannot be established. Do not guess from week number, upload date, calendar year or provider array order. An explicitly authority-backed season schedule_order is a separate valid ordering basis; if it selects an undated game, label Time TBD and retain the ordering source. A generic observation/revision sequence is not a schedule ordinal.
6. Keep a comparison pair distinct after aliases resolve to the same canonical school.

January bowls/CFP games remain associated with the football season declared by SE/GE, not the browser's calendar year. Context selectors across all five pages use the same policy; individual components cannot invent their own favorite/next-game defaults.

### Snapshot Envelope and Freshness

A read model should identify its schema/version, context IDs, selected record versions, source/rights status, coverage and missingness. It must also expose facts revision, analytics revision, analytics input-facts revision, research revision, methodology references and known/generated/publication times where those values actually exist.

The consumer must never present an analytical result based on older facts as recomputed current analysis merely because a newer result or ranking arrived. It may display the newer facts and the previous analysis with **Update Pending**, its as-of/input revision and explicit limitation. A failed optional study cannot make valid scores disappear.

Record actual event time, source availability, detection, validation, publication and independent readback separately. Missing actual event time remains unknown; detection-to-publication duration cannot stand in for the permanent five-minute actual-event objective.

For an open tab, a future reader adapter polls a small consistent manifest and refreshes on foreground. It accepts compatible monotonic revisions, verifies referenced object hashes and swaps the displayed snapshot atomically. Cached older responses and out-of-order network arrivals cannot overwrite newer accepted facts. The existing PWA, offline shell and favorite persistence still require integration acceptance; a catalog test does not prove them.

### Retrieval, Rights and As-Of Semantics

- Source grants are scope/action specific. Query/resolve/bundle enforce the audience and current applicable rights before returning content; filtering after raw private data reaches the browser is inadequate.
- A historical as_of request must select only records the institution knew by that cutoff. A backdated observation/effective/event time must not create knowledge that did not exist then.
- A future-announced assignment can be known now while becoming effective later. Current-role summaries must distinguish announced from effective; a single generic timestamp is insufficient.
- Revocation/expiry is a live retrieval policy. An old pinned version or historical query must not bypass a current rights restriction. Permitted derived findings and immutable forecast bytes require their own display/retention policy, not blanket deletion or blanket publication.
- A linked evidence record is pinned by identifier/version. Revisions, contradictions and current policy remain visible; a relocation changes physical storage, not the claim or source authority.
- Unresolved source identity, ambiguous player names and unsafe media rights are quarantined/withheld rather than becoming zero-valued or verified records.

## Seven Required End-to-End Scenarios

These are acceptance recipes and data-flow demonstrations, not claims of live nationwide capability. A matching execution receipt is needed before a recipe is called demonstrated. Synthetic cases must remain labeled.

| Scenario | Admission and Canonical Records | Shared Consumers and Research Effect | Required Acceptance |
|---|---|---|---|
| S1 Newly Announced Game | EV records source, action grants and separate event/observed/known clocks; ID resolves both participants; SE supplies football season/competition; GE creates a schedule revision, preserving unknown kickoff and prior schedule history | Same Home/Teams schedule and favorite policy; Playoffs sees legitimate schedule change; AN can queue recalculation but cannot invent priors or block facts | Reject ambiguous identity/unauthorized source; unknown kickoff not silently sorted as a date; cross-season references correct; one current GE version and immutable earlier version |
| S2 Completed Game | EV source evidence plus independent event timestamp when available; GE provisional/verified/corrected revision; ID/SE preserved; approved record/statistical updates in ST | Home/Teams/Rankings factual context updates; AN accountability/recalculation consumes the new facts asynchronously; RS may queue a bounded anomaly study | Duplicate/stale/conflicting input handled explicitly; valid newer facts publish despite failed research/prediction; old analytical packet labeled stale; original issued forecast bytes unchanged |
| S3 Official Ranking Release | EV verifies authorized publisher/release authority and clocks; RA atomically stores the full ordered release; ID team mapping and SE season explicit | Same release on Home, Rankings, Teams and relevant Playoffs context; AN may separately refresh derived analysis; RS may study movement | Partial or mixed releases rejected; stale release cannot replace newer one; official ranking versus model rank clearly distinguished; publication timing does not fabricate release time |
| S4 Coaching Change | EV attributed announcement; ID coach/school; CO role assignment with known/effective interval; SE context; HI chronology links | Teams and Home briefing show documented change; RS coaching department can register a study; SC stays unchanged unless there is actual tactical evidence | Future appointment not presented as current role early; interim/shared roles supported; no automatic coaching-effect adjustment or assumed scheme; historical staff versions retrievable within rights |
| S5 Player Transfer | EV statement/source grants; ID resolves person or leaves ambiguity; RE distinguishes entry/withdrawal/commitment/enrollment; PL records a new episode only when justified; SE membership context | Teams roster/retention view; RS recruiting/development study; optional PR career linkage by verified IDs | No names-only merge; commitment not enrollment; motive remains unknown without attributed evidence; old-school episode preserved; no automatic model change |
| S6 Historical Study | RS frozen question/protocol/input hashes/method and cutoffs; authorized ST/RA/HI/GE/PL records; EV source rights and reproducibility receipts; AN comparison only if registered | Research publishes findings/limits/nulls; Teams can reference a reviewed result without overwriting facts; follow-up enters shared bounded queue | Same inputs reproduce; independent validation type disclosed; reused holdout never called fresh confirmation; negative/contradictory results retained; no automatic promotion |
| S7 Film Finding | EV checks linking/metadata/processing/retention separately; ME catalogs official source URL and permitted metadata; SC contains only supported tactical observation; GE/ST context links; RS finding/review | Research and Teams can show a permission-aware reference/observation; AN receives no unapproved feature | Unknown download/processing rights block acquisition; no transcript/video bytes merely from link permission; observed versus inferred tactic labeled; contradiction/uncertainty retained; statistics linked without invented causation |

The same seven flows test the institution/application boundary: changing a page cannot change the underlying accepted football knowledge. They introduce no new Official prediction methodology and do not authorize additional hosted resources.
