# College Football Analytics — Master Knowledge Architecture Package

Start with Executive-Decision-Brief.md. Master-Knowledge-Architecture.md combines the detailed architecture. Knowledge-Catalog-Preview.html is an interactive frozen private review copy; it does not fetch football sources or change the production application.

## Deliverables

1. Executive decision brief — Executive-Decision-Brief.md.
2. Cabinet inventory — CabinetInventory.md and cabinet-specs.json.
3. Drawer/folder/record directory — DetailedFolderRecordDirectory.md.
4. Master catalog — docs/Master-Catalog-Specification.md.
5. Shared filing — docs/Universal-Filing-Standards.md and proof/filing.py.
6. Relationship map — docs/Knowledge-Relationship-Map.md.
7. Five destinations and seven scenarios — Application-Retrieval-Guide.md and results/scenario-receipts.json.
8. Shared research integration — Research-Integration.md.
9. Existing migration inventory — sourceaudit.md, migration.csv and audit-evidence/ manifests.
10. Missing information/admission — Missing-Information-And-Acquisition.md and sourcesregister.csv.
11. Storage/scalability/cost — Storage-And-Infrastructure-Decision.md and resources.md.
12. Working local proof — proof/, results/ receipts and interactive HTML.
13. Revised roadmap — Knowledge-First-Roadmap.md.
14.104-row traceability — Requirements-Knowledge-Traceability.csv and Requirements-Preservation.json.

Preservation-And-Reuse-Register.md records what is retained from earlier work. The complete earlier prototypes remain in the previously saved Hosted Validation RC; selected receipts/baseline are included here to avoid duplicating every dataset.

## Run the proof

From the directory containing knowledge-architecture/:

    python knowledge-architecture/proof/demo.py
    python knowledge-architecture/proof/build_preview.py
    python -m unittest discover -s knowledge-architecture/proof -p 'test_*.py' -v
    python knowledge-architecture/proof/verify_http.py

Python standard library only; no account, token, service, provider acquisition or model inference. See Proof-Validation-And-Limits.md for local API commands and scope. Run build_traceability.py only against the included original prior ledger path; it asserts exact cell preservation. The audit source checkout/archive is intentionally omitted, with immutable commit/tree hashes and build_inventory.py retained for independently authorized reproduction.

The delivery is a design and bounded local demonstration. It does not populate all162 target record types, approve public raw-data redistribution, establish an actual film/scouting capability, demonstrate five-minute real-event service, prove hosted/PWA behavior or authorize production migration. Hosted account/repository/schedule creation is paused.
