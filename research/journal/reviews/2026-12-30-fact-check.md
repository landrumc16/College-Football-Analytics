# Independent fact and citation check — second collection (2026-12-30)

**Reviewer:** an independent agent that did not write the articles. It read each article, its research records
(`research/journal/research/*.json`) and the cached NCAA News 1999 article. It verified claims through web-search
extracts, aiming for sources other than those the records cite. It did not use espn.com, cbssports.com or
sports-reference.com. It edited nothing.

**First-pass verdicts:**
- nine articles: PASS WITH CORRECTIONS;
- one article: PASS (*The Margin Nobody Needed*).

**Errors found:**
- one sentence was false;
- five errors materially misstated the record;
- the rest were attribution and wording problems.

Every finding below was acted on, both in the research records and in the articles. The catalog keeps each first
draft as version 1 (commit `25ae1fc0`) and the revision as version 2.

## Findings and dispositions

| Article | Finding | Disposition |
|---|---|---|
| The Rider Before the Rider | "No newspaper report" overclaimed. Texas Tech's Southwest Collection dates Tate's ride to the TCU game of 26 Sept 1936, on a palomino named Tony, and Tate credited Arch Lamb in 1984. Treating the ride as folklore was too strong. | The ride is now established on the archive's record (`ghost-rider-1936`), and the Lamb credit is corroborated. The article opens with the 1936 ride. The open question is now only the missing contemporary newspaper report. |
| The Rider Before the Rider | The horse name "Silver" had no source except an AI encyclopedia. | Dropped and recorded under set_aside. Only the barn variants remain disputed. |
| The Rider Before the Rider | No page was found giving 1937 for the ride. | The 1936/1937 claim was removed. |
| Before They Were Red Raiders | The spelling was inverted. His own 1937 byline reads Collier **Parris**, and the athletics history spells it Parrish. | Corrected in the claim and the article, with the 1937 byline added as a source. |
| Before They Were Red Raiders | A second recorded origin was missing: a Los Angeles writer's "red raiding team" after the 26 Oct 1934 win over Loyola. | Added as the disputed claim `origin`, with both variants in the article. |
| Before They Were Red Raiders | "An institution adopting what its newspaper was already writing" asserted an unrecorded formal adoption, and the Avalanche-Journal was not Tech's paper. | Removed. The article now ends on the documented order: in print by 1932, on red satin by 1934, before either date given for the change. |
| Twelve Points Down in Pasadena | The Gillis–Brown pass is 59 yards in later accounts and 60 in the Birmingham News game report. | Recorded as the disputed claim `pass-length`; the article gives both. |
| Twelve Points Down in Pasadena | "The standard later Alabama teams were measured against" was unsupported. | Cut. |
| The Pass Was Already Legal | **Material:** "What changed was use, not law" ignored the 1912 rules: no 20-yard limit, 10-yard end zones, six-point touchdowns. | Added `rules-1912`, corroborated by the Harvard Crimson (1912) and American Heritage. The article's tactical argument is rebuilt on those rules. |
| The Pass Was Already Legal | The primacy claim was stated in the author's voice; Saint Louis under Cochems passed from 1906. | Attributed to historians as interpretation. The Cochems precedent was added as unresolved (single tertiary source). |
| The Pass Was Already Legal | Notre Dame's archives give 13 of 17 for 243 yards; other accounts give 14 of 17. | `passing-line` is now disputed, with both variants. |
| The Pass Was Already Legal | A footnote was attached to a sentence the article called unsourced. | The paragraph was rewritten. |
| Forty-Nine to Nothing | **Material:** "501-0 versus 555-0" misframed the record. 501-0 is the regular season and 550-0 the full season including the Rose Bowl; 555-0 is an unreconciled exhibit figure. | Split into `pam-totals` (established, corroborated) and `pam-555` (unresolved). |
| Forty-Nine to Nothing | The crowd is 8,000 in Michigan's records and 8,500 by Stanford. | `crowd` is now disputed, with both figures. |
| Forty-Nine to Nothing | The blind review found the joke that the blowout caused the hiatus unsourced. | Sourced: Michigan's athletics history (Bentley) gives the Tournament's reason (`why-dropped`). |
| Seventy-One Thousand, Give or Take | **False:** "The first winner was the visitor." Ohio State won the first game, 5-0 over Ohio Wesleyan. | Corrected and sourced (`first-game`: Ohio State Athletics, Land-Grant Holy Land, Wikipedia). The piece was rewritten around the dedication. |
| Seventy-One Thousand, Give or Take | "The university says no one is sure" was doubtful. The University Libraries record 71,385, and 72,000 was announced. | `crowd` now cites the Libraries; the attribution was removed. |
| The Brand Came Second | **Material:** "it may well have happened to the hide" contradicted Nicar, who says the brand was never altered and the half-hide sent to A&M still read 13-0. | Added `no-rebrand` (KVUE, KUT); the article states it. |
| The Brand Came Second | Nicar's "no smoking gun" remark was about why the name was chosen, not the chronology. | Moved to `why-bevo`. |
| Six to Nothing | **Material:** the Ganfield timing. He announced his move to Carroll College weeks *before* the game and left on 1 Dec 1921. | Corrected and separated from the game. |
| Six to Nothing | "A molecule no laboratory could make" was an embellishment. | Replaced with "Not even a hydrocarbon." |
| Six to Nothing | The AP "Game of the Century" billing rests on Centre's record alone. | Now attributed in the prose to Centre's records. |
| The Crisis, Counted | **Material:** 33 deaths in 1909 is single-source; other tallies run from 26 to 32. | `deaths-1909` is now disputed, and the article gives both. |
| The Crisis, Counted | "The deaths agree" held only for two sources; 1905 tallies ran from 19 to 25. | Added to `toll-variants`. |
| The Margin Nobody Needed | The forfeit is "reportedly" $3,000. | Now reads "a reported $3,000 forfeit". |

## Questions the reviewer could not settle

These are carried as research requests in the article headers.
- A contemporary 1936 report of the Ghost Rider.
- The original 1932 Parris story.
- A contemporary AP use of "Game of the Century".
- The 1913 box score: 13 or 14 completions.
- The authoritative 1905 and 1909 death counts.
- Whether Georgia Tech and Cumberland ever met again.
- The 1902 crowd and concession from a newspaper of the time.

## Second pass

The revised articles were re-checked by a separate independent agent. The results are below.

**Reviewer:** a separate independent agent. It compared each revision with its first draft and with the research
records, and checked new facts through search extracts.

**Verdicts:**
- PASS: *Twelve Points Down in Pasadena*, *Seventy-One Thousand*, *The Brand Came Second*, *The Crisis, Counted*.
- PASS WITH CORRECTIONS: the other six.

All 23 first-pass findings were confirmed as reflected in the article text. The second-pass findings were all
applied, and the catalog records them as version 3 of the affected articles.

| Article | Finding | Disposition |
|---|---|---|
| The Rider Before the Rider | "The prank had acquired a costume" is contradicted by the archive record: Tate rode in 1936 in boots, a mask and a scarlet cape. | `ghost-rider-1936` now records the costume, and the article says the borrowed boots and cape became an approved costume. |
| The Rider Before the Rider | The program history itself gives "Tony or Silver". | Added as the disputed claim `horse-name`, and the set-aside note was corrected. "Dare" became "prank", matching the sources. |
| Before They Were Red Raiders | **Error:** Tech *lost* the 26 Oct 1934 game at Loyola, 12-7, by its own records. The Wikipedia variant said it won. | Added `loyola-1934` (Texas Tech game record and media guide). The article gives the loss, and the variant notes the discrepancy. |
| Before They Were Red Raiders | "On red satin by 1934" read as if the name was on the uniforms. | Reworded. |
| The Pass Was Already Legal | **Error:** 1913 was the *second* season under the 1912 rules, not the first. The yards-per-completion arithmetic was cited to the rules rather than the passing line. | Both corrected. |
| The Pass Was Already Legal | The Cochems precedent was stated flatly while the claim was single-source. | Corroborated: Wikipedia's Cochems and Dorais articles and West Virginia University's CFB150 history, with Dorais in 1952 saying Cochems deserved the credit. Now established. |
| Forty-Nine to Nothing | "Decided not to have another one" overclaimed. "The usual account" upgraded a single-source claim. | "Not to hold another for fourteen years"; "according to one account". |
| Six to Nothing | "The Crimson counted" implied a contemporary count. | Now "The Harvard Crimson has put the crowd at…", since the source is a 2011 retrospective. |
| The Margin Nobody Needed | "The usual account" upgraded a single-source claim. | Now "according to one account". |
| The Crisis, Counted | The 1906 changes came from the amalgamated committee. | Now "the combined rules committee". |
| Seventy-One Thousand | Optional: one sentence was uncited. | Cited to `doubt`. |

**Not independently confirmed by either reviewer**, and relied on from the research records:
- the Birmingham News's 60 yards;
- the 1902 crowd figures;
- the 26–32 range for 1909 deaths;
- Notre Dame's 13 of 17.
