# Infrastructure and cost recommendation

**Recommendation: keep the current zero-cost stack (GitHub Actions + GitHub Pages). Add no hosted service.** The
Records Room needs no server: the catalog is a deterministic build product of committed data, and the app reads static,
hash-verified generation files. Cloudflare and other hosted resources stay paused, as instructed.

## Why no hosted database is needed now

| Question | Evidence |
|---|---|
| Can the catalog be rebuilt anywhere? | A clean build from the repository takes about 12 s and produces the same fingerprint every time (`tests/knowledge/test_kernel.py::test_rebuild_is_deterministic`). |
| How large is it? | About 60 MB on disk (SQLite + objects), but it does not need to be stored: Git already holds every source file it is built from. |
| What does the app download? | `facts.json` ≈ 0.7 MB (essential), `research.json` ≈ 0.1 MB, `catalog.json` ≈ 3.4 MB only when the Records Room is opened. |
| Is publication safe on static hosting? | Every file is listed with its SHA-256 in `manifest.json`; the app verifies before use and falls back to the existing files on any mismatch. |
| Cost | $0 recurring. Actions minutes are within the existing free allowance; no new account, key or service. |

## How it maps to the operational failure record

`operational-failure-register.json` lists the 12 incidents from championship weekend, Selection Sunday and the
maintenance transition. The foundation answers nine of them structurally:

- No dependence on a scheduler for essential facts (incidents 01, 08): publication runs at filing time.
- One dependency graph with pinned versions (02): derived outputs show Update Pending instead of silently mixing.
- Idempotent filing (03) and single-writer compare-and-swap (04).
- Workflow success is not proof (05): readback verification of every published hash.
- Missing facts stay explicit (07); structured CFP rounds, never parsed from labels on pages (09); state-specific tests (10).

Three remain outside the foundation's reach: machine-sensitive performance benchmarks (06), a release exception file
on main (11, process), and the Home two-phone-screen budget, which main already exceeds with real data (12, owner decision pending).

## The 95% / 5-minute objective

Not proven, and not claimable from this RC. Filing-to-verified-publication on the local catalog takes about 1 s per
event (`lifecycle-demonstration.json`), so the catalog is not the bottleneck. The remaining time is GitHub's: detecting
the event, running the workflow and Pages deployment. Earlier incident evidence (`docs/INCIDENT-2026-11-26-GAME-FRESHNESS.md`)
already records that 95% within five minutes is unmeasured. The way to settle it without new cost is the existing
latency ledger: record actual source-event time, filing time and public-readback time for real games once filing
replaces the JSON rewrites (roadmap step 2), then report the observed percentile.

If the observed percentile misses the objective, the next option is a free-tier edge function that serves only the
small `facts.json` generation. That requires owner approval of a hosted resource and is not recommended until
measurement shows GitHub Pages cannot meet the objective.

## PWA freshness

The generation files are fetched with `cache: 'no-store'`, like the existing live files. A cached app shell picks up a
new generation on its next load without an app update, and a stale or partial file is rejected by the hash check. The
service-worker contract is unchanged. Installed-PWA acceptance of the knowledge path is a remaining acceptance item.
