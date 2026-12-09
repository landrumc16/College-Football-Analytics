"""Scale evaluation of the partitioned index with clearly labelled SYNTHETIC records (never filed, never published).

    PYTHONPATH=src python -m cfa_knowledge.scale docs/knowledge/index-scale.json 250000 1000000 [--catalog build/knowledge]

Builds the same partitions as publication (index.build_index) from generated records shaped like catalog records: games,
per-game statistics, players and coaches with careers, recruiting entries and rankings over seasons 1869-2026, with links.
Reports, for each size, the number and size of partitions and the bytes a visitor fetches for typical questions. The
real 50,629-record catalog is measured the same way when a built catalog is given with --catalog.
"""
from __future__ import annotations

import json
import random
import statistics
import sys
import time
from pathlib import Path

from .catalog import TYPES
from .index import _dump, bucket, build_index, compress, words

LABEL = "SYNTHETIC scale-evaluation record (not real data)"
FIRST = ["Avery", "Blake", "Casey", "Drew", "Elliot", "Finley", "Gray", "Harper", "Jordan", "Kendall", "Logan", "Morgan",
         "Noel", "Parker", "Quinn", "Reese", "Sawyer", "Taylor", "Val", "Wren"]


def _record(rid, kind, _cabinet, title, seasons, schools, payload):
    return {"record_id": rid, "version": 1, "kind": kind, "cabinet": TYPES[kind]["cabinet"], "title": title, "epistemic": "fact",
            "verification": "synthetic", "synthetic": True, "known_at": "2026-12-08T00:00:00Z", "valid_from": None,
            "event_at": None, "sha256": "0" * 64, "stale_dependencies": [],
            "facets": {"season": [str(s) for s in seasons], "school": schools, "information_type": ["synthetic"], "source": ["synthetic"]},
            "payload": {"label": LABEL, **payload}}


def synthetic(n, seed=7):
    """About n labelled synthetic records with links; deterministic for a seed."""
    rng = random.Random(seed)
    schools = [f"urn:syn:school:{i:04d}" for i in range(800)]
    names = {s: f"Synthetic School {i:04d}" for i, s in enumerate(schools)}
    records, links = [], {}
    seasons = list(range(1869, 2027))
    surnames = [f"Surname{i:05d}" for i in range(20000)]
    i = 0
    while len(records) < n:
        season = rng.choice(seasons)
        home, away = rng.sample(schools, 2)
        gid = f"urn:syn:game:{i:07d}"
        records.append(_record(gid, "game", "GE", f"{names[away]} at {names[home]} ({season})", [season], [home, away],
                               {"home_score": rng.randint(0, 60), "away_score": rng.randint(0, 60)}))
        for side in (home, away):
            sid = f"urn:syn:stat:{i:07d}:{side[-4:]}"
            records.append(_record(sid, "team_game_stat", "ST", f"{names[side]} {season} game statistics", [season], [side],
                                   {"yards": rng.randint(150, 650), "plays": rng.randint(50, 90)}))
            links[sid] = [{"predicate": "documents", "target": gid, "target_version": 1, "dependency": False}]
        if i % 3 == 0:  # a player career with recruiting and an appointment-like coach record
            school = rng.choice(schools)
            person = f"urn:syn:person:{i:07d}"
            name = f"{rng.choice(FIRST)} {rng.choice(surnames)}"
            span = [season + k for k in range(rng.randint(1, 5)) if season + k <= 2026]
            records.append(_record(person, "person", "PL", f"{name} (synthetic player)", span, [school], {"position": rng.choice(["QB", "RB", "WR", "LB", "CB"])}))
            records.append(_record(f"urn:syn:recruit:{i:07d}", "recruit_evaluation", "RE", f"{name} recruiting entry {span[0]}", [span[0]], [school], {"stars": rng.randint(2, 5)}))
            links[f"urn:syn:recruit:{i:07d}"] = [{"predicate": "about", "target": person, "target_version": 1, "dependency": False}]
        if i % 50 == 0:
            school = rng.choice(schools)
            coach = f"urn:syn:coach:{i:07d}"
            records.append(_record(coach, "appointment", "CO", f"Coach {rng.choice(surnames)} head coach of {names[school]} {season}", [season], [school], {"role": "Head Coach"}))
        i += 1
    records = records[:n]
    keep = {r["record_id"] for r in records}
    links = {k: [e for e in v if e["target"] in keep] for k, v in links.items() if k in keep}
    return records, links, names


def measure(records, links):
    started = time.time()
    built = build_index(records, links)
    sizes, stored = {}, {}
    for name, data in built["files"].items():
        raw = _dump(data)
        sizes[name], stored[name] = len(raw), len(compress(raw))
    elapsed = time.time() - started

    def part(name):
        return sizes.get(name, 0)

    by = lambda prefix: [v for k, v in sizes.items() if k.startswith(prefix)]
    sh = {"records": built["record_shards"], "search": built["search_shards"], "school": built["school_shards"]}
    rec = next(r for r in records[len(records) // 2:] if r["facets"].get("school") and r["facets"].get("season"))
    school = rec["facets"]["school"][0] + "|" + rec["facets"]["season"][0][:3] + "0s"
    title_words = [w for w in words(rec["title"]) if w not in built["broad"]][:2]
    names = {
        "open one record": [f"records/r{bucket(rec['record_id'], sh['records']):03d}.json"],
        "one school, one decade": [f"school/s{bucket(school, sh['school']):03d}.json"],
        "two-word name or title search": [f"search/t{bucket(w, sh['search']):03d}.json" for w in title_words],
        "one cabinet x season page": [max((k for k in sizes if k.startswith("browse/")), key=sizes.get)],
    }
    questions = {q: sum(part(n) for n in ns) for q, ns in names.items()}
    total = sum(sizes.values())
    return {"records": len(records), "build_seconds": round(elapsed, 1), "partitions": len(sizes), "total_bytes": total,
            "shards": sh, "broad_words": len(built["broad"]),
            "largest_partition_bytes": {p: max(by(p + "/")) for p in ("records", "search", "school", "browse")},
            "median_partition_bytes": {p: int(statistics.median(by(p + "/"))) for p in ("records", "search", "school", "browse")},
            "bytes_per_question": questions,
            "largest_question_share_of_total": round(max(questions.values()) / total, 5),
            # Schema 2 stores every partition gzip-compressed (index.compress); these are the bytes on the static host.
            "stored_total_bytes": sum(stored.values()),
            "stored_bytes_per_question": {q: sum(stored.get(n, 0) for n in ns) for q, ns in names.items()},
            "stored_ratio": round(sum(stored.values()) / total, 4)}


def main(argv):
    catalog_root = None
    if "--catalog" in argv:
        at = argv.index("--catalog")
        catalog_root = argv[at + 1]
        argv = argv[:at] + argv[at + 2:]
    out, counts = argv[0], [int(x) for x in argv[1:]]
    report = {"label": "Index scale evaluation. Larger datasets are SYNTHETIC, generated in memory, labelled in every payload, "
                       "and never filed or published.", "runs": []}
    if catalog_root:
        from .__main__ import open_catalog
        from .index import _edges
        catalog = open_catalog(catalog_root)
        records = catalog.current(audience="public")
        result = measure(records, _edges(catalog, records))
        result["dataset"] = f"real catalog, {len(records):,} public current records"
        report["runs"].append(result)
        print(json.dumps(result))
    for n in counts:
        records, links, _ = synthetic(n)
        result = measure(records, links)
        result["dataset"] = f"synthetic, {n:,} records"
        report["runs"].append(result)
        print(json.dumps(result))
        del records, links
    Path(out).write_text(json.dumps(report, indent=1, sort_keys=True) + "\n")


if __name__ == "__main__":
    main(sys.argv[1:])
