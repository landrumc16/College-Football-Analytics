# Independent contract review

The independent suite completed 12 bounded local synthetic contract checks in 0.093 seconds. This demonstrates those interface behaviors only; it does not establish production acceptance, real publisher permissions, scheduling service levels, mobile usability, or all 104 product requirements.

Run from the package root:

```sh
python -m unittest discover -s knowledge-architecture/proof -p test_independent.py -v
python knowledge-architecture/build_traceability.py
```

The initial run exposed three issues: malformed completion flags could publish, unresolved team identity references could become verified games, and an unknown/canceled kickoff could displace the next known game through generic sequence ordering. The implementation owner corrected the validators and selector; the unchanged intended assertions passed afterward. The positive fixture was aligned with the explicit identity schema (`entity_kind: program`). Logs retain the initial failures and the subsequent successful run. Earlier review also prompted explicit-version knowledge-time gating and same-time conflicting-game rejection.

Coverage includes pinned and historical rights withdrawal, transitive forecast dependencies, immutable forecast bytes, as-of text search, atomic interrupted writes across catalog tables/search/outbox, storage relocation, analytical staleness, unsafe game identity/status/conflict handling, and January games in the explicitly selected football season. It uses no network or production model execution.

A separate adversarial probe identified a remaining ranking identity gap: a registered identity record alone is sufficient for a ranking entry, even when its payload describes a person and its verification state is unresolved. The resulting verified ranking was publicly available. `Ranking-Identity-Gap.json` preserves this result. The implementation owner corrected the ranking guard to require registered/verified program/team identities. A twelfth independent regression reproducing the exact original fixture now confirms rejection; the final log and receipt capture that corrected revision. The original failed probe remains preserved.

The 104-row traceability CSV preserves all original 20 columns and every original cell in original order, appending four architectural traceability fields. Per-row acceptance remains outstanding where only design or controlled evidence exists. `Requirements-Preservation.json` records the exact comparison. Architecture coverage is not a blanket pass.

The receipt records implementation/test/document hashes at review time; subsequent implementation changes require an updated receipt and relevant targeted verification. These are local prototype tests, not an authenticated public-service security assessment. Caller-selected audience flags need trusted boundary enforcement before a real public deployment.
