"""Autonomous research cycle: selection, factual grounding, integrity checks, filing, independent review and digest.

Owner-controlled (research/autonomous/governance/). Researchers run it; they never edit it. Every autonomous session
uses it the same way (research/autonomous/governance/PROTOCOL.md):

    python3 research/autonomous/governance/cycle.py preflight --pinned <sha>
    python3 research/autonomous/governance/cycle.py select
    python3 research/autonomous/governance/cycle.py ground game --season 2024 --team "Texas Tech" --opponent Baylor
    python3 research/autonomous/governance/cycle.py check  <record.json>
    python3 research/autonomous/governance/cycle.py file   <record.json>
    python3 research/autonomous/governance/cycle.py review <cycle_id> <review.json>
    python3 research/autonomous/governance/cycle.py digest

A researcher's finding is filed as ``researcher_finding``. It becomes ``independently_reviewed`` only when a different
session reproduces and upholds it; a rejected finding is quarantined with its original kept. Nothing here writes outside
research/autonomous/, calls an API, or changes production code.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
AUTO = HERE.parent
ROOT = AUTO.parents[1]
LIMITS = json.loads((HERE / "limits.json").read_text())
QUEUE = AUTO / "queue.json"
CYCLES, REVIEWS, QUARANTINE = AUTO / "cycles", AUTO / "reviews", AUTO / "quarantine"
ALIASES = {"App State": "Appalachian State", "Miami": "Miami (FL)", "Sam Houston": "Sam Houston State",
           "UL Monroe": "ULM", "Louisiana Monroe": "ULM", "Southern Miss": "Southern Mississippi", "UConn": "Connecticut"}
ASSIGNMENT = ("question", "pillar", "relevance", "existing_knowledge", "expected_value", "permitted_sources", "limits",
              "completion_criteria", "period")
STOP = set("a an the of in on at to for and or vs versus is are was were does do did how why what which with by from "
           "their its it be as than that this".split())


def now():
    override = os.environ.get("CYCLE_NOW")
    return datetime.fromisoformat(override) if override else datetime.now(timezone.utc)


def _load(path, default):
    try:
        return json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return default


def _dump(path, data):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def canon(team):
    team = (team or "").strip()
    return ALIASES.get(team, team)


# ---- master catalog (retained games, membership and verified staff records) ----------------------------------------
class Catalog:
    def __init__(self, root=ROOT):
        self.root = Path(root)
        self.games = {}      # (season, frozenset(teams)) -> [game]
        self.members = {}    # season -> {team}
        self.staff = []
        self._load()

    def _add(self, season, week, home, away, hp, ap, kind, gid):
        g = {"season": season, "week": week, "home": canon(home), "away": canon(away), "home_points": hp,
             "away_points": ap, "season_type": kind, "game_id": str(gid)}
        key = (season, frozenset((g["home"], g["away"])))
        if not any(x["game_id"] == g["game_id"] for x in self.games.get(key, [])):
            self.games.setdefault(key, []).append(g)

    def _load(self):
        acq = self.root / "data/knowledge/acquired"
        for season in (2014, 2015):
            for name in (f"games-{season}.json", f"games_post-{season}.json"):
                for g in _load(acq / name, {}).get("data", []):
                    self._add(season, g.get("week"), g.get("home"), g.get("away"), g.get("home_score"),
                              g.get("away_score"), g.get("season_type", "regular"), g.get("id") or g.get("provider_game_id"))
                    for side in ("home", "away"):
                        if g.get(f"{side}_division") == "fbs":
                            self.members.setdefault(season, set()).add(canon(g[side]))
        for path in sorted((self.root / "research/v8/team-games").glob("*.json.gz")):
            for r in json.load(gzip.open(path))["rows"]:
                home = r["team"] if r.get("site") != "away" else r["opp"]
                away = r["opp"] if r.get("site") != "away" else r["team"]
                hp, ap = (r["pf"], r["pa"]) if r.get("site") != "away" else (r["pa"], r["pf"])
                self._add(r["season"], r["week"], home, away, hp, ap, r.get("season_type"), r["game_id"])
        for name in ("data/cfbd-2026-games.json", "data/cfbd-2026-postseason.json"):
            for g in _load(self.root / name, {}).get("games", []):
                if g.get("home") and g.get("away"):
                    self._add(g.get("season", 2026), g.get("week"), g["home"], g["away"], g.get("home_points"),
                              g.get("away_points"), g.get("season_type", "regular"), g.get("game_id"))
        for season, teams in _load(self.root / "research/v8/fbs-membership.json", {}).items():
            self.members.setdefault(int(season), set()).update(canon(t) for t in teams)
        self.staff = _load(self.root / "research/v10/identity/staff-and-venue-records.json", {}).get("staff", [])

    def game(self, season, team, opponent, week=None, score=None):
        found = self.games.get((int(season), frozenset((canon(team), canon(opponent)))), [])
        if week is not None:
            found = [g for g in found if str(g["week"]) == str(week)]
        if not found:
            return {"status": "not_found", "detail": f"No {season} game between {canon(team)} and {canon(opponent)}"
                    + (f" in week {week}" if week is not None else "") + " in the master catalog"}
        if score:
            a, b = (int(x) for x in re.findall(r"\d+", score)[:2])
            for g in found:
                pts = {g["home"]: g["home_points"], g["away"]: g["away_points"]}
                if (pts.get(canon(team)), pts.get(canon(opponent))) == (a, b):
                    return {"status": "confirmed", "games": [g]}
            return {"status": "mismatch", "detail": f"Game exists but the score {score} does not match", "games": found}
        return {"status": "confirmed", "games": found}

    def team(self, name, season):
        teams = self.members.get(int(season))
        if not teams:
            return {"status": "not_in_catalog", "detail": f"No membership list held for {season}"}
        if canon(name) in teams:
            return {"status": "confirmed", "detail": f"{canon(name)} is FBS in {season}"}
        return {"status": "not_found", "detail": f"{name} is not an FBS member in {season} in the master catalog"}

    def person(self, name, program=None, season=None, role=None):
        rows = [s for s in self.staff if s.get("person", "").lower() == name.lower()
                and (program is None or canon(s.get("program")) == canon(program))]
        if not rows:
            return {"status": "not_in_catalog", "detail": "No verified record of this person. Individual players and "
                    "coaches are confirmed only by an official document read in the cycle; until then the subject is "
                    "unverified and nothing about them can be filed as fact"}
        if role:
            rows = [s for s in rows if role.lower() in s.get("role", "").lower()] or rows
        if season is not None:
            exact = [s for s in rows if int(s.get("season", 0)) == int(season)]
            if exact:
                return {"status": "confirmed", "records": exact}
            latest = max(int(s.get("season", 0)) for s in rows)
            return {"status": "outdated", "detail": f"Last verified in {latest}; {season} is not verified",
                    "records": rows}
        return {"status": "confirmed", "records": rows}


# ---- record checks --------------------------------------------------------------------------------------------------
def _tokens(text):
    return {w for w in re.findall(r"[a-z0-9]+", (text or "").lower()) if w not in STOP}


def similarity(a, b):
    ta, tb = _tokens(a), _tokens(b)
    return len(ta & tb) / len(ta | tb) if ta and tb else 0.0


def completed_questions():
    out = []
    for p in sorted(CYCLES.glob("C-*.json")):
        r = _load(p, {})
        if r.get("verdict") not in ("rejected", "redirected"):
            out.append((r.get("cycle_id"), r.get("question", "")))
    return out


def _host(ref):
    return (urlsplit(ref).hostname or "").lower() if re.match(r"https?://", ref or "") else ""


def _approved_hosts(root=ROOT):
    reg = _load(root / LIMITS["approved_host_register"], {}).get("hosts", [])
    return {h["host"] for h in reg if h.get("status") == "approved"}


def _matches(host, h):
    return host == h or host.endswith("." + h)


def institution_entries(root=ROOT):
    """The directory of official university athletics sources (owner-approved category, 2026-12-14)."""
    return _load(root / LIMITS["institution_sources"]["register"], {}).get("institutions", [])


def institution_problems(entry, catalog=None, root=ROOT):
    """Why a directory entry does not (yet) count as verified. An entry counts only when an official conference or
    NCAA page read by one session links the host to the school, and a different session confirmed it."""
    problems, official = [], set(LIMITS["official_document_hosts"])
    ev, conf = entry.get("evidence") or {}, entry.get("confirmed") or {}
    if not entry.get("team") or not entry.get("hosts"):
        problems.append("team and hosts are required")
    elif (catalog or Catalog(root)).team(entry["team"], int(entry.get("season") or 2026))["status"] != "confirmed":
        problems.append(f"'{entry['team']}' is not an FBS member in the master catalog")
    if not any(_matches(_host(ev.get("ref", "")), h) for h in official):
        problems.append("evidence must be an official conference or NCAA page (official_document_hosts)")
    if not ev.get("read_at") or not ev.get("session") or not ev.get("excerpt"):
        problems.append("evidence needs read_at, session and the excerpt that names the school's athletics site")
    if not conf.get("session") or conf.get("session") == ev.get("session") or not conf.get("at"):
        problems.append("a different session must confirm the entry (confirmed.session, confirmed.at)")
    return problems


def institution_hosts(root=ROOT, catalog=None):
    """host -> FBS school, for verified directory entries only."""
    out = {}
    for e in institution_entries(root):
        if not institution_problems(e, catalog, root):
            for h in e["hosts"]:
                out[h.lower()] = e["team"]
    return out


def _internal(ref):
    return any((ref or "").startswith(p) for p in LIMITS["internal_prefixes"])


def publication_problems(pub, rec=None, root=ROOT, catalog=None):
    """The optional plain-language publication block: short, grounded, and no stronger than the finding."""
    if pub is None:
        return []
    errors, lim = [], LIMITS["publication"]
    for field, cap in (("headline", lim["headline_max"]), ("summary", lim["summary_max"])):
        text = pub.get(field) or ""
        if not text or len(text) > cap:
            errors.append(f"publication: {field} is required and at most {cap} characters")
        strong = sorted({w for w in lim["overclaim_terms"] if re.search(rf"\b{re.escape(w)}\b", text, re.I)})
        if strong:
            errors.append(f"publication: {field} uses wording stronger than research supports ({', '.join(strong)})")
    if rec is not None and rec.get("verdict") in ("rejected", "redirected", "suspended"):
        errors.append("publication: a rejected, redirected or suspended question is not published")
    bad = [c for c in pub.get("categories") or [] if c not in lim["categories"]]
    if bad or not pub.get("categories"):
        errors.append(f"publication: categories must be from {lim['categories']}")
    if pub.get("teams"):
        catalog = catalog or Catalog(root)
        season = int(pub.get("season") or 2026)
        for team in pub["teams"]:
            if catalog.team(team, season)["status"] != "confirmed":
                errors.append(f"publication: team '{team}' is not an FBS member in {season} in the master catalog")
    return errors


def check(rec, root=ROOT, catalog=None, today=None):
    """Return a list of integrity errors; an empty list means the record may be filed."""
    errors = []
    today = today or now()
    res = LIMITS["resources"]
    for field in ASSIGNMENT:
        if rec.get(field) in (None, "", [], {}):
            errors.append(f"assignment: '{field}' is missing")
    verdict = rec.get("verdict")
    if verdict not in LIMITS["verdicts"]:
        errors.append(f"verdict '{verdict}' is not one of {LIMITS['verdicts']}")
    if rec.get("pillar") and rec["pillar"] not in LIMITS["pillars"] and verdict != "redirected":
        errors.append("relevance: the question has no institutional pillar; record it as 'redirected' with the "
                      "football purpose that would make it admissible, and file no claims")
    if verdict == "redirected" and rec.get("claims"):
        errors.append("relevance: a redirected question files no claims")
    for key in ("evidence_for", "evidence_against"):
        if not isinstance(rec.get(key), list):
            errors.append(f"'{key}' must be a list (state what was searched when nothing was found)")
    if verdict in ("supported", "contradicted", "mixed") and not rec.get("evidence_against"):
        errors.append("contradictory evidence was not examined: 'evidence_against' is empty")
    if rec.get("reserved_samples_touched") is not False:
        errors.append("reserved samples: 'reserved_samples_touched' must be false (reserved: "
                      + "; ".join(s["id"] for s in LIMITS["reserved_samples"]) + ")")

    use = rec.get("usage") or {}
    if use.get("cfbd_calls", 0) or use.get("paid", 0):
        errors.append("resources: CFBD calls and paid services need owner approval; escalate instead")
    over = [k for k, cap in (("minutes", res["max_minutes_per_cycle"]), ("web_requests", res["max_web_requests_per_cycle"]))
            if (use.get(k) or 0) > cap]
    if over and verdict != "suspended":
        errors.append(f"resources: {', '.join(over)} exceeded the allowance; the investigation must be suspended")
    if not use:
        errors.append("resources: 'usage' (minutes, web_requests, cfbd_calls, paid) is missing")

    secondary = rec.get("secondary_questions") or []
    depth = int(rec.get("depth", 0))
    if len(secondary) > res["max_secondary_questions_per_cycle"]:
        errors.append(f"secondary questions: at most {res['max_secondary_questions_per_cycle']} per cycle")
    if secondary and depth + 1 > res["max_chain_depth"]:
        errors.append(f"secondary questions: chain depth {depth + 1} exceeds {res['max_chain_depth']}; record them as "
                      "unresolved instead of queueing them")

    prior = rec.get("prior_investigation")
    for cid, q in completed_questions():
        if cid != rec.get("cycle_id") and similarity(q, rec.get("question")) >= 0.6:
            if not (prior and prior.get("cycle_id") == cid and prior.get("new_basis")):
                errors.append(f"duplicate: {cid} already investigated this question; cite it in 'prior_investigation' "
                              "with the new evidence that justifies repeating it, or stop")

    approved, official = _approved_hosts(root), set(LIMITS["official_document_hosts"])
    inst_rules = LIMITS["institution_sources"]
    institutions = institution_hosts(root) if any(
        e.get("label") == "V" for c in rec.get("claims") or [] for e in c.get("evidence") or []) else {}
    inst_docs = set()
    work = root / "research/autonomous/work" / str(rec.get("cycle_id", ""))
    if rec.get("cycle_id") and work.is_dir():
        copies = [p.name for p in work.rglob("*") if p.suffix.lower() in inst_rules["forbidden_copy_suffixes"]]
        if copies:
            errors.append("retention: store extracted facts with their URL, not copies of pages or documents ("
                          + ", ".join(sorted(copies)[:5]) + ")")
    data_hashes = {d.get("path"): d.get("sha256") for d in rec.get("data") or []}
    for d in rec.get("data") or []:
        p = root / d.get("path", "")
        if not p.is_file():
            errors.append(f"data: {d.get('path')} does not exist")
        elif sha256(p) != d.get("sha256"):
            errors.append(f"data: {d.get('path')} hash does not match the file")
    for s in rec.get("scripts") or []:
        if not (root / s).is_file():
            errors.append(f"script: {s} does not exist")

    catalog = catalog or (Catalog(root) if any(c.get("grounding") for c in rec.get("claims") or []) else None)
    for i, c in enumerate(rec.get("claims") or []):
        tag = f"claim {i + 1}"
        kind, status = c.get("kind"), c.get("status", "asserted")
        evidence = c.get("evidence") or []
        if kind not in LIMITS["claim_kinds"]:
            errors.append(f"{tag}: kind '{kind}' must be one of {LIMITS['claim_kinds']}")
        if not c.get("period"):
            errors.append(f"{tag}: the period the claim describes is missing")
        for e in evidence:
            ref, label = e.get("ref", ""), e.get("label")
            host = _host(ref)
            if label not in LIMITS["evidence_labels"]:
                errors.append(f"{tag}: evidence label '{label}' is not recognised (AI-generated text is not evidence)")
            if any(host == h or host.endswith("." + h) for h in LIMITS["excluded_hosts"]):
                errors.append(f"{tag}: {host} is an excluded source")
            elif label == "V" and host and host not in official and host not in approved:
                school = next((t for h, t in institutions.items() if _matches(host, h)), None)
                if school is None:
                    errors.append(f"{tag}: {host} is not an official or approved host, nor a verified official "
                                  "university source in the institution directory; a new source needs owner approval")
                else:
                    inst_docs.add(ref.split("#")[0])
                    if school not in (c.get("teams") or []) and school.lower() not in (c.get("text") or "").lower():
                        errors.append(f"{tag}: {host} is {school}'s official site; it verifies facts about {school} "
                                      "only (name the school in the claim, or use a conference or NCAA source)")
                    if not e.get("accessed"):
                        errors.append(f"{tag}: official university sources need the access date ('accessed') for "
                                      "attribution")
            if label == "V" and _internal(ref):
                errors.append(f"{tag}: an internal research document cannot be cited as verified evidence ({ref})")
        support = [e for e in evidence if e.get("label") in LIMITS["supporting_labels"]
                   and e.get("stance", "for") == "for" and not (e.get("label") == "V" and _internal(e.get("ref")))]
        against = [e for e in evidence if e.get("stance") == "against" and e.get("label") in LIMITS["supporting_labels"]]
        internal_only = evidence and all(_internal(e.get("ref")) and e.get("label") != "D" for e in evidence)
        g = c.get("grounding")
        if g:
            fn = {"game": catalog.game, "team": catalog.team, "person": catalog.person}.get(g.get("type"))
            result = fn(**g["args"]) if fn else {"status": "invalid"}
            c["_grounding_result"] = result["status"]
            if result["status"] in ("not_found", "mismatch", "invalid") and status != "rejected":
                errors.append(f"{tag}: the subject failed grounding ({result['status']}: {result.get('detail', '')}); "
                              "the claim must be rejected")
            if result["status"] == "outdated" and kind == "contemporary_fact":
                errors.append(f"{tag}: outdated assignment ({result['detail']}); present it as a dated historical fact")
            if result["status"] == "confirmed":
                support.append({"label": "C"})
        if kind in LIMITS["fact_kinds"] and status not in ("rejected", "unverified"):
            if internal_only:
                errors.append(f"{tag}: circular verification - its only evidence is internal research documents")
            elif not support:
                errors.append(f"{tag}: a fact needs V, D or catalog-confirmed evidence; mark it unverified or remove it")
        if kind == "contemporary_fact" and status not in ("rejected", "unverified"):
            as_of = (c.get("period") or {}).get("as_of") if isinstance(c.get("period"), dict) else None
            if not as_of:
                errors.append(f"{tag}: a contemporary fact needs period.as_of")
            elif (today.date() - datetime.fromisoformat(as_of).date()).days > LIMITS["contemporary_max_age_days"]:
                errors.append(f"{tag}: evidence dated {as_of} is too old to describe current conditions; state it as "
                              "history with its date or refresh it")
        if c.get("topic") == "scheme" and kind in LIMITS["fact_kinds"] and status not in ("rejected", "unverified"):
            if not any(e.get("label") == "V" and _host(e.get("ref")) in official | approved for e in evidence):
                errors.append(f"{tag}: a scheme classification needs an official or approved schematic source; a "
                              "statistical tendency is a statistical_inference, not a scheme fact")
        if kind == "statistical_inference" and status not in ("rejected", "unverified"):
            d = [e for e in evidence if e.get("label") == "D"]
            if not d or not rec.get("scripts") or not all(e.get("ref") in data_hashes for e in d):
                errors.append(f"{tag}: a statistic needs D evidence naming hashed data and a script that reproduces it")
        if against and status in ("established", "asserted") and kind in LIMITS["fact_kinds"]:
            errors.append(f"{tag}: credible sources disagree; record the claim as 'contested' with both sides")
        if kind in ("hypothetical", "unresolved_hypothesis", "reconstructed_forecast") and status == "established":
            errors.append(f"{tag}: a {kind} cannot be established knowledge")
    if len(inst_docs) > inst_rules["max_documents_per_cycle"]:
        errors.append(f"official university sources: {len(inst_docs)} documents exceed the "
                      f"{inst_rules['max_documents_per_cycle']} per cycle (no bulk collection)")
    errors.extend(publication_problems(rec.get("publication"), rec, root, catalog))
    if verdict == "supported" and not any(
            (c.get("status") not in ("rejected", "unverified", "contested")) for c in rec.get("claims") or []):
        errors.append("verdict: 'supported' needs at least one supported claim; insufficient evidence is 'inconclusive'")
    return errors


# ---- queue ----------------------------------------------------------------------------------------------------------
def load_queue():
    return _load(QUEUE, {"items": []})


def _recent_pillars(days=7):
    cut, counts = now() - timedelta(days=days), {}
    for p in CYCLES.glob("C-*.json"):
        r = _load(p, {})
        try:
            if datetime.fromisoformat(r.get("finished_at")) >= cut:
                counts[r.get("pillar")] = counts.get(r.get("pillar"), 0) + 1
        except (TypeError, ValueError):
            pass
    return counts


def score(item, recent):
    base = 3 * item.get("urgency", 1) + 2 * item.get("value", 1) + 2 * item.get("feasibility", 1)
    return base - item.get("depth", 0) - recent.get(item.get("pillar"), 0)


def select(queue=None):
    queue = queue or load_queue()
    recent, today = _recent_pillars(), now()
    done = completed_questions()
    ready = []
    for it in queue["items"]:
        if it.get("status") not in ("open", "backlog"):
            continue
        if it.get("not_before") and datetime.fromisoformat(it["not_before"]) > today:
            continue
        if it.get("attempts", 0) >= LIMITS["resources"]["max_attempts_per_item"]:
            continue
        if it.get("claimed_at") and today - datetime.fromisoformat(it["claimed_at"]) < timedelta(hours=3):
            continue
        dup = next((cid for cid, q in done if similarity(q, it["question"]) >= 0.6), None)
        ready.append((score(it, recent) - (100 if dup else 0), it, dup))
    ready.sort(key=lambda x: -x[0])
    return [(it, dup) for _, it, dup in ready]


def preflight(pinned, root=ROOT):
    problems = []
    diff = subprocess.run(["git", "diff", "--name-only", pinned, "--", "research/autonomous/governance"],
                          cwd=root, capture_output=True, text=True)
    if diff.returncode != 0:
        problems.append(f"cannot compare governance with the pinned commit {pinned}: {diff.stderr.strip()}")
    elif diff.stdout.strip():
        problems.append("governance files differ from the owner-pinned commit: " + diff.stdout.strip().replace("\n", ", "))
    dirty = subprocess.run(["git", "status", "--porcelain", "--", "research/autonomous/governance"],
                           cwd=root, capture_output=True, text=True).stdout.strip()
    if dirty:
        problems.append("governance files have uncommitted changes: " + dirty.replace("\n", ", "))
    investigations, _ = recent_counts()
    if investigations >= LIMITS["resources"]["max_investigations_per_24h"]:
        problems.append(f"{investigations} investigations in the last 24 hours reach the daily investigation allowance")
    return problems


def is_screening(rec):
    """A rejected premise or redirected question filed quickly, without preregistration, is a screening; anything
    larger, whatever its verdict, counts as a substantive investigation."""
    s, use = LIMITS["resources"]["screening"], rec.get("usage") or {}
    return (rec.get("verdict") in s["verdicts"] and not rec.get("preregistration")
            and (use.get("minutes") or 0) <= s["max_minutes"] and (use.get("web_requests") or 0) <= s["max_web_requests"])


def recent_counts(today=None, exclude=None):
    """(investigations, screenings) filed in the 24 hours before `today`."""
    cut = ((today or now()) - timedelta(hours=24)).isoformat()
    investigations = screenings = 0
    for p in CYCLES.glob("C-*.json"):
        r = _load(p, {})
        if r.get("cycle_id") == exclude or r.get("finished_at", "") < cut:
            continue
        if is_screening(r):
            screenings += 1
        else:
            investigations += 1
    return investigations, screenings


def allowance_problems(rec, today=None):
    """Checked when a new record is filed (never when an old record is re-checked)."""
    if (CYCLES / f"{rec.get('cycle_id')}.json").exists():
        return []
    res = LIMITS["resources"]
    investigations, screenings = recent_counts(today, exclude=rec.get("cycle_id"))
    if is_screening(rec):
        if screenings >= res["max_screenings_per_24h"]:
            return [f"allowance: {screenings} screenings in the last 24 hours reach the screening allowance; leave the "
                    "item open for a later cycle"]
    elif investigations >= res["max_investigations_per_24h"]:
        return [f"allowance: {investigations} investigations in the last 24 hours reach the daily investigation allowance"]
    return []


# ---- filing ---------------------------------------------------------------------------------------------------------
def file_record(rec, root=ROOT):
    over = allowance_problems(rec)
    if over:
        return over  # not an integrity failure: nothing is quarantined and no attempt is counted
    queue = load_queue()
    errors = check(rec, root)
    item = next((it for it in queue["items"] if it["id"] == rec.get("item_id")), None)
    for c in rec.get("claims") or []:
        c.pop("_grounding_result", None)
    if errors:
        _dump(QUARANTINE / f"{rec.get('cycle_id', 'unknown')}.json",
              {"quarantined_at": now().isoformat(), "reason": "failed integrity checks", "errors": errors, "record": rec})
        if item:
            item["attempts"] = item.get("attempts", 0) + 1
            item.pop("claimed_at", None)
            _dump(QUEUE, queue)
        return errors
    rec["status"] = "researcher_finding"
    rec["researcher_session"] = rec.get("researcher_session") or os.environ.get("CLAUDE_CODE_REMOTE_SESSION_ID", "")
    _dump(CYCLES / f"{rec['cycle_id']}.json", rec)
    if item:
        item["status"] = {"suspended": "suspended", "redirected": "redirected", "rejected": "rejected"}.get(
            rec["verdict"], "closed")
        item["closed_by"] = rec["cycle_id"]
        item.pop("claimed_at", None)
    existing = {it["id"] for it in queue["items"]}
    for n, q in enumerate(rec.get("secondary_questions") or [], 1):
        qid = f"{rec['cycle_id']}-S{n}"
        if qid not in existing:
            queue["items"].append({"id": qid, "status": "backlog", "origin": rec["cycle_id"],
                                   "depth": int(rec.get("depth", 0)) + 1, **q})
    _dump(QUEUE, queue)
    digest()
    return []


REVIEWABLE = ("researcher_finding", "independently_reviewed", "reviewed_with_qualifications")


def review(cycle_id, rev):
    """Review a finding. A finding already reviewed may be reviewed again later (a challenge): every review is kept
    and the latest one decides what the application shows, so a later rejection withdraws a published finding."""
    path = CYCLES / f"{cycle_id}.json"
    rec = _load(path, None)
    if rec is None:
        return [f"no filed cycle {cycle_id}"]
    errors = []
    reviewer = rev.get("reviewer_session") or os.environ.get("CLAUDE_CODE_REMOTE_SESSION_ID", "")
    if not reviewer or reviewer == rec.get("researcher_session"):
        errors.append("independence: the reviewer must be a different session from the researcher")
    if rec.get("status") not in REVIEWABLE:
        errors.append(f"a finding with status '{rec.get('status')}' cannot be reviewed")
    if rev.get("outcome") not in ("upheld", "qualified", "rejected"):
        errors.append("outcome must be upheld, qualified or rejected")
    if not rev.get("checks"):
        errors.append("the review must list what it re-checked (reproduction, grounding, sources, contrary evidence)")
    pc = rev.get("publication_check")
    if rec.get("publication") is not None or pc is not None:
        if pc not in ("approved", "revised", "withheld"):
            errors.append("publication_check must be approved, revised or withheld when the finding has a "
                          "publication block")
        if pc == "revised":
            errors.extend(publication_problems(rev.get("publication"), rec))
    if errors:
        return errors
    rev.update({"cycle_id": cycle_id, "reviewer_session": reviewer, "reviewed_at": now().isoformat()})
    n = len(rec.get("review_history") or [])
    name = f"R-{cycle_id}" if n == 0 else f"R-{cycle_id}.{n + 1}"
    _dump(REVIEWS / f"{name}.json", rev)
    rec["status"] = {"upheld": "independently_reviewed", "qualified": "reviewed_with_qualifications",
                     "rejected": "quarantined"}[rev["outcome"]]
    rec.setdefault("review_history", []).append({"review": name, "outcome": rev["outcome"],
                                                 "reviewed_at": rev["reviewed_at"]})
    if rev["outcome"] == "rejected":
        _dump(QUARANTINE / f"{cycle_id}.json", {"quarantined_at": now().isoformat(), "reason": "rejected on review",
                                                 "corrections": rev.get("corrections", []), "record": rec})
    _dump(path, rec)
    digest()
    return []


def unreviewed(session=None):
    session = session or os.environ.get("CLAUDE_CODE_REMOTE_SESSION_ID", "")
    out = []
    for p in sorted(CYCLES.glob("C-*.json")):
        r = _load(p, {})
        if r.get("status") == "researcher_finding" and r.get("verdict") not in ("redirected",) \
                and r.get("researcher_session") != session:
            out.append(r["cycle_id"])
    return out


def digest():
    recs = [_load(p, {}) for p in sorted(CYCLES.glob("C-*.json"))]
    quarantined = sorted(p.name for p in QUARANTINE.glob("*.json"))
    queue = load_queue()
    lines = ["# Autonomous research digest", "",
             f"Generated {now().strftime('%Y-%m-%d %H:%M UTC')} by research/autonomous/governance/cycle.py. "
             "Researcher findings are not independent knowledge until another session reviews them.", "",
             "## Findings", "", "| Cycle | Pillar | Question | Verdict | Status |", "|---|---|---|---|---|"]
    for r in reversed(recs):
        lines.append(f"| {r.get('cycle_id')} | {r.get('pillar')} | {r.get('question', '')[:110]} | {r.get('verdict')} | "
                     f"{r.get('status')} |")
    lines += ["", "## Summaries", ""]
    for r in reversed(recs[-12:]):
        lines.append(f"- **{r.get('cycle_id')}** ({r.get('verdict')}, {r.get('status')}): {r.get('summary', '')}")
    alloc = {}
    for r in recs:
        alloc[r.get("pillar")] = alloc.get(r.get("pillar"), 0) + 1
    lines += ["", "## Research allocation", "", ", ".join(f"{k}: {v}" for k, v in sorted(alloc.items())) or "none", "",
              "## Corrections and quarantine", ""]
    lines += [f"- {q}" for q in quarantined] or ["- none"]
    unresolved = [u for r in recs for u in r.get("unresolved", [])]
    lines += ["", "## Unresolved questions", ""] + ([f"- {u}" for u in unresolved[-15:]] or ["- none"])
    lines += ["", "## Queue (top 8)", ""]
    for it, dup in select(queue)[:8]:
        lines.append(f"- {it['id']} [{it.get('pillar')}, {it.get('status')}]: {it['question'][:120]}"
                     + (f" (duplicate of {dup})" if dup else ""))
    esc = AUTO / "ESCALATIONS.md"
    lines += ["", "## Escalations for the owner", "",
              "See ESCALATIONS.md." if esc.exists() and "\n- " in esc.read_text() else "None."]
    (AUTO / "DIGEST.md").write_text("\n".join(lines) + "\n")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="cycle.py")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("preflight"); p.add_argument("--pinned", required=True)
    sub.add_parser("select"); sub.add_parser("digest"); sub.add_parser("unreviewed"); sub.add_parser("sources")
    g = sub.add_parser("ground"); g.add_argument("type", choices=["game", "team", "person"])
    for a in ("--season", "--team", "--opponent", "--week", "--score", "--name", "--program", "--role"):
        g.add_argument(a)
    for name in ("check", "file"):
        s = sub.add_parser(name); s.add_argument("record")
    r = sub.add_parser("review"); r.add_argument("cycle_id"); r.add_argument("review")
    args = ap.parse_args(argv)
    if args.cmd == "preflight":
        problems = preflight(args.pinned)
        print(json.dumps({"ok": not problems, "problems": problems}, indent=1))
        return 1 if problems else 0
    if args.cmd == "select":
        print(json.dumps([{"score_rank": i + 1, "duplicate_of": dup, **it} for i, (it, dup) in enumerate(select()[:5])],
                         indent=1))
        return 0
    if args.cmd == "unreviewed":
        print(json.dumps(unreviewed()))
        return 0
    if args.cmd == "sources":
        rows = [{"team": e.get("team"), "hosts": e.get("hosts"), "verified": not institution_problems(e),
                 "problems": institution_problems(e)} for e in institution_entries()]
        print(json.dumps(rows, indent=1))
        return 0
    if args.cmd == "digest":
        digest()
        return 0
    if args.cmd == "ground":
        cat = Catalog()
        if args.type == "game":
            out = cat.game(args.season, args.team, args.opponent, args.week, args.score)
        elif args.type == "team":
            out = cat.team(args.name or args.team, args.season)
        else:
            out = cat.person(args.name, args.program, args.season, args.role)
        print(json.dumps(out, indent=1))
        return 0
    if args.cmd in ("check", "file"):
        rec = json.loads(Path(args.record).read_text())
        errors = check(rec) if args.cmd == "check" else file_record(rec)
        print(json.dumps({"ok": not errors, "errors": errors}, indent=1))
        return 1 if errors else 0
    if args.cmd == "review":
        errors = review(args.cycle_id, json.loads(Path(args.review).read_text()))
        print(json.dumps({"ok": not errors, "errors": errors}, indent=1))
        return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
