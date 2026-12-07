-- Inert offline proposal only. Not executed against Cloudflare or any account.
PRAGMA foreign_keys=ON;
CREATE TABLE proof_run (
 run_id TEXT PRIMARY KEY, implementation_sha256 TEXT NOT NULL,
 starts_at TEXT NOT NULL, stops_at TEXT NOT NULL, mode TEXT NOT NULL,
 source_policy_sha256 TEXT NOT NULL, reader_schema INTEGER NOT NULL
);
CREATE TABLE minute_slot (
 run_id TEXT NOT NULL REFERENCES proof_run(run_id), due_ms INTEGER NOT NULL,
 first_started_ms INTEGER NOT NULL, finished_ms INTEGER, attempt_count INTEGER NOT NULL,
 state TEXT NOT NULL, error_kind TEXT, PRIMARY KEY(run_id,due_ms)
);
CREATE TABLE source_observation (
 id TEXT PRIMARY KEY, run_id TEXT NOT NULL REFERENCES proof_run(run_id),
 source_id TEXT NOT NULL, observed_at TEXT NOT NULL,
 permitted_action TEXT NOT NULL, response_sha256 TEXT, payload_bytes INTEGER,
 available_state TEXT NOT NULL, source_event_at TEXT, actual_event_at TEXT,
 actual_event_evidence TEXT, error_kind TEXT
);
CREATE INDEX observation_by_source_time ON source_observation(source_id,observed_at);
CREATE TABLE accepted_observation (
 observation_id TEXT PRIMARY KEY, game_or_release_id TEXT NOT NULL,
 observed_at TEXT NOT NULL, accepted_at TEXT NOT NULL, status TEXT NOT NULL,
 normalized_json TEXT NOT NULL, payload_sha256 TEXT NOT NULL,
 correction_of TEXT, source_evidence_id TEXT
);
CREATE TABLE immutable_snapshot (
 revision INTEGER PRIMARY KEY, schema_version INTEGER NOT NULL,
 accepted_through TEXT NOT NULL, facts_json TEXT NOT NULL,
 content_sha256 TEXT UNIQUE NOT NULL
);
CREATE TABLE active_revision (
 singleton INTEGER PRIMARY KEY CHECK(singleton=1), revision INTEGER NOT NULL
 REFERENCES immutable_snapshot(revision)
);
CREATE TABLE public_readback (
 observer_id TEXT NOT NULL, run_id TEXT NOT NULL REFERENCES proof_run(run_id),
 observed_at TEXT NOT NULL, requested_revision INTEGER,
 returned_revision INTEGER, verified_sha256 TEXT, clock_uncertainty_ms INTEGER,
 normal_cache_path INTEGER NOT NULL, observation_class TEXT NOT NULL
);
CREATE TABLE usage_reservation (
 utc_day TEXT PRIMARY KEY, source_fetches INTEGER NOT NULL,
 app_rows_read INTEGER NOT NULL, app_rows_written INTEGER NOT NULL,
 observed_d1_bytes INTEGER NOT NULL, stop_reason TEXT
);
-- Hosted adapter must use supported D1 atomic batch/CAS semantics; SQLite
-- BEGIN IMMEDIATE is not assumed portable to D1's binding API. This schema
-- alone does not implement validation, rights enforcement, quotas or RPO.
