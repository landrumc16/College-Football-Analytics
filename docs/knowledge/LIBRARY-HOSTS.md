# Blocked library and archive hosts: value, minimum permission, availability

The fifth pass found **9 blocked inventory items**:
- Spalding guides 1899 and 1915;
- Camp ×2;
- Warner, Yost and Heisman;
- Green 1955;
- Wikidata.

Two further items, the Notre Dame Joyce collection and the 1960 NCAA record book, sit on the same hosts. Their content is not yet identified individually.

They live on **six hosts**. Each was checked on 2026-12-08 and was outside this environment's network policy:
- DNS was refused for the fetch tool;
- the container proxy returned 403.

You declined adding www.gutenberg.org, so no host change is proposed here.

**"Technically available"** means whether an approved, permitted route exists today without changing this environment. For every host the answer is **no from this environment** and **yes from your own browser**. That is why each item has an external research request instead (`CITATION-RESEARCH-REQUESTS.md`).

| Host | Items held | Research value | Minimum permission needed | Available now? |
|---|---|---|---|---|
| `iro.uiowa.edu` | Green, *A Chronology of Changes in Collegiate Football Rules, 1873 to 1954* (1955 dissertation) | **Highest.** One authoritative chronology could resolve most of the 14 dated rules events before 1955 (priority 1 requests). | **Network:** read-only HTTPS to this one host. **Use:** cite facts with page references; quote at most 50 words. Confirm the repository's rights statement ("no known copyright restrictions" is claimed, not verified). | No (network policy) |
| `archive.org` | Spalding guide 1915; Camp, *How to Play Foot Ball* and *The Book of Foot-Ball*; Warner, *A Course in Football*; Heisman, *Principles of Football*; NCAA record book 1960 | **High.** First-hand rules guides and coaching texts for the early eras and lineages. NCAA record book for milestones. | **Network:** read-only HTTPS to `archive.org`. **Use:** per item, a public-domain or open rights statement on the item page. Original printings only; **never borrow-only reprints** ("do not bypass publisher access restrictions"). | No |
| `openresearchlibrary.org` | Spalding guide 1899 | **Medium.** Late-1890s rules; matches no pending entry by year. | Read-only HTTPS; item rights statement. | No |
| `en.wikisource.org` | Yost, *Football for Player and Spectator* (1905) | **Medium.** First-hand 1905 coaching text for the pre-forward-pass era entries. | Read-only HTTPS. Use the linked scan to confirm the transcription. | No |
| `libguides.library.nd.edu` | Notre Dame Joyce Sports Research Collection (media guides) | **Low for citations, high for future team history.** A guide page describes holdings only; the guides themselves are copyrighted by the schools. | Read-only HTTPS to the guide. Per-item rights review before any use; likely citation only. | No |
| `www.wikidata.org` | College football entities | **Identity crosswalk only.** Candidate identifiers, not evidence. | Read-only HTTPS. The CC0 statement for structured data must be read on the site. | No |

## Smallest change that would help

- **If you later choose to allow hosts:** the single most valuable host is `iro.uiowa.edu`, for the Green chronology.
- **Alternative:** supply that one dissertation as a file. This resolves the same requests without any network change.

## What is not proposed

- No retry of www.gutenberg.org.
- No wildcard hosts.
- No proxies.
- No borrow-only copies.
- No paywalled databases.
