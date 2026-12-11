# Library administration requirements (LA)

These obligations come from the Stage 2 operational acceptance directive (2026-12-11). They are **separate from the 104 product requirements** in `../REQUIREMENTS-LEDGER.md`, whose rows and identifiers are unchanged.

| ID | Obligation | Status | Evidence or remaining work |
|---|---|---|---|
| LA-01 | Five librarian functions with assigned checks (Chief, Catalog, Collections, Research, Auditor) | implemented | library.FUNCTIONS, CHECKS owner column |
| LA-02 | Capability matrix with before/after status | implemented | LIBRARY-ADMINISTRATION-CHARTER.md |
| LA-03 | Filing standards: 15 cabinets, 45 drawers, 162 types, required fields, relationships, natural keys | implemented | filing-standards.json, FILING-STANDARDS.md |
| LA-04 | Risk-based intake inspection; uncertain information never auto-promoted | implemented | library.inspect, test_library |
| LA-05 | Independent read-only audit across seven categories | implemented | library_audit, AUDIT-PROTOCOL.md |
| LA-06 | Semantic review of football knowledge | partial | Deterministic rules automated; factual judgment needs external review (0 examined) |
| LA-07 | Audit cadence (intake, daily, weekly, monthly) | partial | Designed; daily runs inside Stage 2 cycles only; no recurring schedule before Stage 2 authorization |
| LA-08 | Correction lifecycle without silent overwrite; quarantine without destruction | implemented | CORRECTION-PROCEDURES.md, findings.json, quarantine.json |
| LA-09 | Independent external audit package and response validation | partial | Package and validator ready; no review received |
| LA-10 | Deliberate error fixtures with detection metrics and near misses, outside the Records Room | implemented | library_fixtures, ERROR-DETECTION-RESULTS.md |
| LA-11 | Initial comprehensive audit with structural vs factual distinction | implemented | INITIAL-AUDIT-REPORT.md |
| LA-12 | Compact internal administration report (no fan-facing destination) | implemented | administration-report.json |
| LA-13 | Bounded backup retention with fallback when the latest backup is corrupt | implemented | parallel._start_catalog, Cycle 5 acceptance |
| LA-14 | Publication latency reported separately from maintenance | implemented | receipt phases |
| LA-15 | Queue bound and emergency stop | implemented | records-room-stage2.yml concurrency and dormant switch |
| LA-16 | Independent publication path | deferred | Planned only; activation requires owner approval |
| LA-17 | Research contributor package | implemented | RESEARCH-CONTRIBUTOR-INTAKE.md |
| LA-18 | Aggregate draft outcomes from a permitted source | partial | Approved bounded CFBD acquisition (aggregates only; no individual player records). Run 48778092273 on 2026-12-11 was **withheld by the quota preflight**: 205 calls remained until the 2027-01-01 reset, below the 300-call reserve plus 14 planned. No call was made. Rerun after the reset |

Status meanings follow the requirements ledger. **Partial** means the remaining work is named in the last column, and it usually needs external review or owner approval.
