# Draft: permission questions to CollegeFootballData

**Status: draft for the owner's review. Not sent.** Send it only after you approve the wording and choose the sender and
channel (CFBD lists support and contact options on its site). Remove anything you do not want to disclose.

---

**Subject:** Questions about display of names and individual records under the CFBD Terms of Use

Hello,

I run a college football analytics web application that uses the CFBD API under the Terms
of Use effective August 12, 2026. We cache responses privately and publish derived outputs (ratings, forecasts,
summaries). We do not offer bulk downloads or raw API access to anyone. Before we use more endpoints, we would like to
confirm the following.

1. **Factual names of coaches and players.** Section 8 says the terms grant no rights to "player names or likenesses".
   May an application display a coach's or player's name as part of a factual statement derived from your data (for
   example "Head coach in 2024: [name]", or a player's name on a roster or a transfer record), with no images and no
   endorsement-style use? If not, is there an arrangement under which this is permitted?

2. **Individual player and recruiting records.** May we publish individual-level facts derived from `/roster`,
   `/player/portal` and `/recruiting/players` (for example a player's position, class year, transfer origin and
   destination), as individual records rather than aggregates? Are there limits on how many individual records a page
   or application may show before it counts as a "standalone dataset"?

3. **Upstream recruiting ratings.** Recruiting ratings and rankings appear to originate with third-party publishers.
   Do the CFBD terms cover publishing individual ratings or star counts, or only CFBD's own aggregates? If rights rest
   with the publisher, what attribution or permission do you recommend?

4. **Historical retention.** The terms allow retaining a private historical corpus after access ends. Does that include
   continuing to publish derived outputs computed from that corpus after our access ends?

5. **Draft and professional outcomes.** May we publish derived records from `/draft/picks` (pick, round, team, linked
   to a college player's record), including the player's name, under the same answer as question 1?

6. **Display and redistribution limits.** For public pages: is there a size or granularity threshold (for example
   one team-season, one game) below which showing derived tables is clearly not "bulk"? May our public application
   serve its own derived files (not raw responses) to browsers in many small pieces, as a web application must?

7. **Attribution.** What attribution wording and placement do you prefer on pages that show derived data?

Thank you. We will keep raw responses private either way and will follow your answers.

---

## Notes for the owner (not part of the message)

- These questions follow the verified terms (`PERMISSION-REGISTER.md`). No answer from CFBD is assumed.
- Your approval of the message is not a permission from CFBD; only CFBD's written answer is.
- Even with CFBD's answers, publishing names is your separate decision; likeness (photos, video) remains out of scope.
- Question 6 matters for the partitioned Records Room index: it serves derived records in small verified pieces and
  never raw API responses.
