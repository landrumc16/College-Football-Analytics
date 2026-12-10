# Program and coaching intelligence: five evidence classes

Tenth pass, 2026-12-10. Code: `src/cfa_knowledge/coaching_intelligence.py`. Every program file now carries an `evidence_classes` dossier. The Teams page shows it as "What we know, and how we know it".

## The five classes

| Class | What it holds | Today | Catalog status |
|---|---|---|---|
| Established public facts | Conference membership and moves, FBS record, final AP appearances, coaching continuity (tenure count, coach not named) | Filled for every FBS program | fact / verified |
| Documented coaching statements | What a coach said publicly, with source, date, speaker role and setting. It records the statement, not its truth | None filed; intake rules built | fact / provisional |
| Statistical indicators | Team-season measures ranked against FBS (top or bottom fifth) | Filled | derived statistic |
| Direct tactical observations | What a reviewer saw on authorized film or charting | **None held** | fact / provisional (when it exists) |
| Interpretations and hypotheses | Registered research findings applied to the program, and untested hypotheses with their tests | Filled | hypothesis / registered |

## Rules (`check_claim`)

- A scheme or tactic may not be inferred from statistical indicators alone. An indicator claim states the measure and its rank only. A sentence pairing a doing-verb with a scheme noun, such as "runs a quarters defense", is refused.
- A tactical observation needs an authorization record, a footage or charting reference and a reviewer.
- A coaching statement needs an https source, a date, the speaker's role and a recognized setting. It is summarized; long quotations are not reproduced.
- Person-level evaluations (grades, ratings, judgments of players or recruits) are refused.
- An interpretation names the study it applies or the test that would check it.

## Permitted resources investigated (through search summaries; terms not yet read)

| Resource | What it offers | Status |
|---|---|---|
| Conference media-day and press-conference transcripts (for example the ASAP Sports transcript archive, which news outlets link to) | Attributable coaching statements with date and setting | Candidate. Terms of the transcript service unread; citation and summary only |
| Official athletics media and information guides (school-hosted PDFs with coaching-staff sections) | Staff history, official program facts | Candidate. Per-site terms; facts only, no photos or biographies of players |
| University library media-guide collections (e.g. Notre Dame's Joyce Sports Research Collection, Utah digital collections, Illinois archives) | Historical guides | Candidate for history (DR-7 path); citation only |
| NCAA football coaching-records PDF | Career records of head coaches | Candidate. NCAA.org terms unread |
| Coaching-association articles and clinic talks (AFCA, USA Football) | Coaching philosophy statements | Candidate. Free public pages only |
| Team and conference video channels | Footage | **Not used.** Film needs authorization (G-01, DR-5); never downloaded |

Nothing is acquired from these sources until the owner approves them. If approved, they come in through the approved discovery workflow (DR-11) or manual intake, each with its terms recorded. Restricted player records and film are not acquired.

## How the classes connect to research

The coaching-tenure study (`coaching-tenure-dose`) measures how rating change relates to the dominant coach's tenure. Each program file applies the national result for its tenure group as an interpretation. It is labelled "a national association, not a judgment of this coach".
