"""Commercial publication gateway: the Commercial Division publishes only what the Institute's records make eligible.

The Institute (GitHub Pages and the repository) keeps every record with its original provenance. The commercial domain
receives a copy of that publication, passed through this gateway when its files are packaged
(.github/workflows/cloudflare-mirror.yml). The gateway never collects anything and never changes Institute data.

For every published JSON file, the gateway scans the provenance keys. It uses the commercial guard's scanner, so the
same keys count, and the publishers in operations/source-rights.json. Any value naming a publisher whose class is
research_only or unresolved (and whose permission variable is not "true") is ineligible. It then applies the
registry's publication rules:
  - re-credit: a poll whose ranks are exactly those of a commercially authorized source (cfbd_reconciled) is credited
    to that source;
  - withhold: otherwise that poll's list is emptied in the commercial copy, and {poll}_withheld says why.
Any ineligible provenance that no rule handles is "unhandled". With --require-clean, or once advertising is active,
an unhandled finding fails, so nothing restricted reaches the commercial domain.

    python scripts/commercial_gateway.py --site DIR [--package-report FILE] [--receipt FILE] [--apply] [--require-clean]

Without --apply (and while advertising is off) it only reports what the commercial copy would contain.
"""
import argparse
import copy
import hashlib
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))
import commercial_guard as guard  # noqa: E402
from cfb_analytics import commercial_mode  # noqa: E402

RIGHTS = ROOT / "operations/source-rights.json"
ELIGIBLE = {"unrestricted_fact", "commercially_authorized"}
POLLS = ("ap", "coaches", "cfp")
AUTHORIZED_RECONCILER = "CollegeFootballData"


OFFICIAL_FEEDS = ROOT / "operations/official-feeds.json"


def _official_domains(path=OFFICIAL_FEEDS):
    """Hosts of the verified official athletics feeds (the registry's 'Official athletics calendars')."""
    if not Path(path).exists():
        return []
    feeds = json.loads(Path(path).read_text())
    sites = [v.get("site", "") for group in ("teams", "conferences") for v in (feeds.get(group) or {}).values()]
    return sorted({h.lower().removeprefix("www.") for s in sites for h in guard.HOST.findall(s)})


def load_rights(path=RIGHTS):
    rights = json.loads(Path(path).read_text())
    official = rights["publishers"].get("Official athletics calendars")
    if official is not None:
        official["domains"] = sorted(set(official.get("domains", [])) | set(_official_domains()))
    for name, entry in rights["publishers"].items():
        if entry["class"] not in rights["classes"]:
            raise ValueError(f"{name}: unknown class {entry['class']}")
    # The guard's restricted publishers can never be eligible here (the registry may not loosen the guard).
    for name in commercial_mode.RESTRICTED:
        if rights["publishers"].get(name, {}).get("class") in ELIGIBLE:
            raise ValueError(f"{name} is restricted by commercial_mode and cannot be commercially eligible")
    return rights


def ineligible_publishers(rights):
    """{name: [domains]} for publishers that may not be published commercially (permission not on record)."""
    out = {}
    for name, entry in rights["publishers"].items():
        permitted = entry.get("permission") and os.environ.get(entry["permission"].split()[0]) == "true"
        if entry["class"] not in ELIGIBLE and not permitted:
            out[name] = entry.get("domains", [])
    return out


def names_ineligible(value, blocked):
    """The ineligible publisher a provenance string names (exact name within text, or URL host), else None."""
    if not isinstance(value, str):
        return None
    for name in blocked:
        if re.search(r"(?<![\w.])" + re.escape(name) + r"(?![\w])", value, re.I):
            return name
    for host in guard.HOST.findall(value):
        host = host.lower()
        for name, domains in blocked.items():
            if any(host == d or host.endswith("." + d) for d in domains):
                return name
    return None


def findings(doc, blocked):
    """[(path, publisher)] of ineligible provenance in a document (citations are links, not republication)."""
    out = []

    def walk(node, path, citation=False, provenance=False):
        if isinstance(node, dict):
            for key, value in node.items():
                walk(value, f"{path}.{key}", citation or key in guard.CITATION_KEYS, provenance or guard.provenance_key(key))
        elif isinstance(node, list):
            for i, value in enumerate(node):
                walk(value, f"{path}[{i}]", citation, provenance)
        elif provenance and not citation:
            hit = names_ineligible(node, blocked)
            if hit:
                out.append((path, hit))
    walk(doc, "")
    return out


def _poll_provenance(doc, poll):
    keys = [f"{poll}_publisher", f"{poll}_source"]
    return [k for k in keys if k in doc]


LABELS = {"ap": "AP Top 25", "coaches": "Coaches Poll", "cfp": "CFP Rankings"}


CURRENT_WITHHELD = ("The current-season view (including the 2026 preseason polls) is not shown here until its sources are "
                    "verified for this edition; completed seasons 2016–2025 are shown.")


def preseason_uncorroborated(doc, blocked, eligible):
    """True for a report-card document whose current-season preseason polls cite an ineligible source and no
    eligible, registered one (owner fallback, 2026-12-29: withhold, never re-attribute)."""
    season = doc.get("current_season") if isinstance(doc, dict) else None
    preseason = season.get("preseason") if isinstance(season, dict) else None
    if not isinstance(preseason, dict):
        return False
    for poll in preseason.values():
        sources = [s for s in (poll or {}).get("sources", []) if isinstance(s, str)]
        if any(names_ineligible(s, blocked) for s in sources) and not any(_host_in(s, eligible) for s in sources):
            return True
    return False


# poll_refresh statuses whose source text is the NCAA.com free publication (poll_refresh.AP_SOURCE). The app then
# falls back to the poll snapshot, which the gateway has already credited to an eligible source.
NCAA_STATUSES = {"authoritative_secondary_pending", "disputed", "two_publisher_verified"}
DERIVED = ROOT / "operations/derived-provenance.json"
DERIVED_WITHHELD = ("Not shown in this edition until its historical poll source is verified for commercial publication; "
                    "the Institute's research edition shows it.")


def load_derived(path=None):
    """Derived views with their archives' publishers, minus everything released by an agreeing corroboration."""
    registry = json.loads((path or DERIVED).read_text())
    record = ROOT / registry["corroboration"]["record"]
    checked = json.loads(record.read_text()).get("archives", {}) if record.exists() else {}

    def released(name):         # agreement recorded for exactly the archive bytes now held
        entry, archive = checked.get(name) or {}, ROOT / registry["archives"][name]["path"]
        return (entry.get("agrees") is True and archive.exists()
                and entry.get("sha256") == hashlib.sha256(archive.read_bytes()).hexdigest())
    return [dict(v, publishers=registry["archives"][v["archive"]]["publishers"]) for v in registry["views"]
            if not released(v["archive"])]


def derived_views(views, rel, blocked):
    return [v for v in views if v["file"] == rel and set(v["publishers"]) & set(blocked)]


def _withhold_path(doc, dotted):
    """Remove one dotted dict path (e.g. history.ranking_movement), leaving a note beside it; False if absent."""
    *parents, leaf = dotted.split(".")
    node = doc
    for key in parents:
        node = node.get(key) if isinstance(node, dict) else None
    if not isinstance(node, dict) or leaf not in node:
        return False
    node.pop(leaf)
    node[f"{leaf}_withheld"] = DERIVED_WITHHELD
    return True


def has_current_view(doc):
    return isinstance(doc, dict) and isinstance(doc.get("views"), dict) and "current" in doc["views"]


def transform(doc, blocked, eligible=(), withhold_current=False):
    """(commercial copy, actions) for one published document. The input is never modified. withhold_current: the
    current-season preseason polls lack an eligible source somewhere in the package, so every current-season view
    derived from them is withheld from the commercial copy (the Institute records are unchanged)."""
    out, actions = copy.deepcopy(doc), []
    season = out.get("current_season") if isinstance(out, dict) else None
    if preseason_uncorroborated(out, blocked, eligible) or (withhold_current and isinstance(season, dict)
                                                            and "preseason" in season):
        out.pop("current_season")
        for program in out.get("programs", []):
            if isinstance(program, dict):
                program.pop("current", None)
        out["current_season_withheld"] = CURRENT_WITHHELD
        actions.append({"rule": "uncorroborated-preseason", "action": "withhold", "fields": ["current_season", "programs[].current"]})
    latest = (out.get("rankings") or {}).get("latest") if isinstance(out, dict) and isinstance(out.get("rankings"), dict) else None
    if isinstance(latest, dict):                 # Records Room facts: releases whose verification names NCAA.com
        held = [name for name, rel in latest.items() if isinstance(rel, dict) and
                (names_ineligible(rel.get("verification_note"), blocked) or rel.get("verification_note") in NCAA_STATUSES)]
        for name in held:
            latest.pop(name)
        if held:
            out["rankings"]["latest_withheld"] = held
            actions.append({"rule": "knowledge-latest-release", "action": "withhold", "fields": [f"rankings.latest.{n}" for n in held]})
    if withhold_current and has_current_view(out):
        out["views"].pop("current")
        out["current_withheld"] = CURRENT_WITHHELD
        actions.append({"rule": "uncorroborated-preseason", "action": "withhold", "fields": ["views.current"]})
    if isinstance(out, dict) and isinstance(out.get("poll_weeks"), dict):
        for poll in POLLS:
            bad = [k for k in _poll_provenance(out, poll) if names_ineligible(out[k], blocked)]
            if not bad:
                continue
            if out.get(f"{poll}_verification") == "cfbd_reconciled":
                out[f"{poll}_publisher"] = AUTHORIZED_RECONCILER
                out[f"{poll}_source"] = "CFBD rankings endpoint"
                actions.append({"rule": "poll-reconciled-by-cfbd", "action": "recredit", "poll": poll,
                                "fields": bad, "credited": AUTHORIZED_RECONCILER})
            else:
                rows = f"{poll}_top25"
                for k in bad:
                    out.pop(k, None)
                if rows in out:
                    out[rows] = []
                out[f"{poll}_withheld"] = ("Not shown on this site: this poll's only current source does not permit "
                                           "commercial use. It remains in the Institute's research record.")
                actions.append({"rule": "poll-reconciled-by-cfbd", "action": "withhold", "poll": poll, "fields": [*bad, rows]})
        # The snapshot-level description names each poll's source; rebuild it from the commercial fields.
        if any(a.get("poll") for a in actions) and names_ineligible(out.get("source"), blocked):
            weeks = out["poll_weeks"]
            def week(poll):
                w = weeks.get(f"{poll}_top25") or out.get("week")
                return f" week {w}" if w else ""
            parts = [f"{LABELS[p]}: not shown" if out.get(f"{p}_withheld") else
                     f"{LABELS[p]}{week(p)}: {out.get(f'{p}_source') or out.get(f'{p}_publisher') or 'CFBD rankings endpoint'}"
                     for p in ("ap", "coaches") if f"{p}_top25" in out]
            out["source"] = "; ".join(parts)
            actions.append({"rule": "poll-reconciled-by-cfbd", "action": "describe", "fields": ["source"]})
    _official_results(out, blocked, actions)
    _drop_corroborated_links(out, "", blocked, actions, eligible)
    return out, actions


RESULT_WITHHELD = ("Not shown on this site yet: this result's only current sources do not permit commercial use. It is "
                   "shown once a commercially authorized source confirms it, and remains in the Institute's record.")


PAIRING_WITHHELD = ("Not shown on this site yet: this matchup's only current sources do not permit commercial use. It is "
                    "shown once a commercially authorized source lists it, and remains in the Institute's record.")


def _official_results(out, blocked, actions):
    """Rule official-result-confirmed-by-cfbd (source-rights publication_rules). A game result whose score a
    commercially authorized source confirmed keeps that score, credited to that source; its first-report provenance
    (statistics_source, with no statistics taken from it) is re-credited. A result that only ineligible sources state is
    withheld from the commercial copy."""
    if not isinstance(out, dict):
        return
    events = out.get("events")
    if isinstance(events, list) and all(isinstance(e, dict) and "game_id" in e for e in events):
        kept, held, recredited = [], [], []
        for e in events:
            if not (names_ineligible(e.get("source"), blocked) or names_ineligible(e.get("statistics_source"), blocked)):
                kept.append(e)
            elif (not names_ineligible(e.get("source"), blocked) and e.get("model_ingestion_allowed")
                  and e.get("status") in ("confirmed", "corrected") and not e.get("basic_stats")):
                e["statistics_source"] = e["source"]
                kept.append(e)
                recredited.append(e["game_id"])
            else:
                held.append(e["game_id"])
        out["events"] = kept
        if held:
            out["results_withheld"] = {"games": held, "reason": RESULT_WITHHELD}
        if recredited or held:
            actions.append({"rule": "official-result-confirmed-by-cfbd", "action": "recredit/withhold",
                            "recredited": recredited, "withheld": held, "fields": ["events"]})
    games = out.get("games")
    if isinstance(games, list):
        # A pairing known only from official calendars: a bracket game the official-feed merge created (its id starts
        # "calendar-"; it carries no provenance key, so the scan cannot see it), or an announced-pairing record whose
        # every source is ineligible. Withheld until an eligible source (CFBD's calendar, the CFP's release) lists it.
        def official_only(g):
            if not isinstance(g, dict):
                return False
            if str(g.get("game_id", "")).startswith("calendar-"):
                return "Official athletics calendars" in blocked
            sources = g.get("sources")
            return isinstance(sources, list) and bool(sources) and all(
                names_ineligible(x.get("url") if isinstance(x, dict) else x, blocked) or
                names_ineligible(x.get("publisher") if isinstance(x, dict) else x, blocked) for x in sources)
        pairings = [g.get("game_id") or f"{g.get('away')} at {g.get('home')}" for g in games if official_only(g)]
        if pairings:
            games[:] = [g for g in games if not official_only(g)]
            out["pairings_withheld"] = {"games": pairings, "reason": PAIRING_WITHHELD}
            actions.append({"rule": "official-result-confirmed-by-cfbd", "action": "withhold", "withheld": pairings,
                            "fields": ["games[] (official-only pairings)"]})
        held = []
        for g in games:
            result = g.get("result") if isinstance(g, dict) else None
            if isinstance(result, dict) and names_ineligible(result.get("source"), blocked):
                g.pop("result")
                g["home_score"] = g["away_score"] = None      # the same official-only result, at the game level
                g["result_withheld"] = RESULT_WITHHELD
                held.append(g.get("game_id") or g.get("id"))
        if held:
            actions.append({"rule": "official-result-confirmed-by-cfbd", "action": "withhold", "withheld": held,
                            "fields": ["games[].result"]})


def _drop_corroborated_links(node, path, blocked, actions, eligible_domains=()):
    """A list of corroborating source links under a provenance key drops its ineligible links only when a link to an
    eligible, registered publisher still supports the fact. Otherwise the list is left for 'unhandled': an
    unassessed host never becomes the commercial authority for a fact by elimination."""
    if isinstance(node, dict):
        for key, value in node.items():
            here = f"{path}.{key}"
            if (guard.provenance_key(key) and isinstance(value, list) and value
                    and all(isinstance(v, str) and guard.HOST.search(v) for v in value)):
                keep = [v for v in value if not names_ineligible(v, blocked)]
                supported = any(_host_in(v, eligible_domains) for v in keep)
                if supported and len(keep) < len(value):
                    node[key] = keep
                    actions.append({"rule": "corroborated-links", "action": "drop-links", "path": here,
                                    "dropped": [names_ineligible(v, blocked) for v in value if v not in keep],
                                    "remaining": len(keep)})
            else:
                _drop_corroborated_links(value, here, blocked, actions, eligible_domains)
    elif isinstance(node, list):
        for i, value in enumerate(node):
            _drop_corroborated_links(value, f"{path}[{i}]", blocked, actions, eligible_domains)


def _host_in(value, domains):
    return any(h.lower() == d or h.lower().endswith("." + d) for h in guard.HOST.findall(value) for d in domains)


def eligible_domains(rights):
    """Domains of publishers whose class permits commercial publication."""
    return {d for e in rights["publishers"].values() if e["class"] in ELIGIBLE for d in e.get("domains", [])}


def registered_domains(rights):
    return {d for e in rights["publishers"].values() for d in e.get("domains", [])}


def unregistered_hosts(doc, known):
    """Hosts named in provenance that the rights registry does not cover yet (reported for review, not blocked)."""
    hosts = set()

    def walk(node, provenance=False):
        if isinstance(node, dict):
            for key, value in node.items():
                walk(value, provenance or guard.provenance_key(key))
        elif isinstance(node, list):
            for value in node:
                walk(value, provenance)
        elif provenance and isinstance(node, str):
            for host in guard.HOST.findall(node):
                host = host.lower()
                if not any(host == d or host.endswith("." + d) for d in known):
                    hosts.add(host)
    walk(doc)
    return hosts


def run(site, rights=None, apply=False, package_report=None, exclude=()):
    rights = rights or load_rights()
    blocked = ineligible_publishers(rights)
    eligible = eligible_domains(rights)
    site = Path(site)
    report = {"site": str(site), "ineligible_publishers": sorted(blocked), "files": {}, "unhandled": []}
    known, unregistered = registered_domains(rights), set()
    sha = None
    if package_report:
        package = json.loads(Path(package_report).read_text())
        sha = package.get("sha256", {})
    documents = []
    for path in sorted(site.rglob("*.json")):
        if exclude and any(part in exclude for part in path.relative_to(site).parts):
            continue
        try:
            raw = path.read_bytes()
            documents.append((path, raw, json.loads(raw)))
        except (OSError, ValueError):
            continue
    withhold_current = any(preseason_uncorroborated(doc, blocked, eligible) for _, _, doc in documents)
    views = load_derived()
    report["current_season_withheld"] = withhold_current
    for path, raw, doc in documents:
        unregistered |= unregistered_hosts(doc, known)
        before = findings(doc, blocked)
        derived = derived_views(views, str(path.relative_to(site)), blocked)
        out, actions = transform(doc, blocked, eligible, withhold_current)
        if not before and not actions and not derived:
            continue
        for view in derived:
            if view["withhold"]:                     # an absent view publishes nothing and needs no action
                if _withhold_path(out, view["path"]):
                    actions.append({"rule": "derived-provenance", "action": "withhold", "fields": [view["path"]],
                                    "archive": view["archive"]})
            else:
                report["unhandled"].append({"file": str(path.relative_to(site)), "path": view["path"],
                                            "publisher": ", ".join(view["publishers"]), "derived_from": view["archive"]})
        after = findings(out, blocked)
        rel = str(path.relative_to(site))
        report["files"][rel] = {"findings": [p for p, _ in before], "actions": actions}
        report["unhandled"] += [{"file": rel, "path": p, "publisher": n} for p, n in after]
        if apply and actions:
            text = raw.decode()
            indent = 2 if text.startswith("{\n  ") else None
            body = (json.dumps(out, indent=indent, ensure_ascii="\\u" in text) + ("\n" if text.endswith("\n") else "")).encode()
            path.write_bytes(body)
            if sha is not None and rel in sha:
                sha[rel] = hashlib.sha256(body).hexdigest()
    if apply and sha is not None:
        package["sha256"] = sha
        package["commercial_gateway"] = {f: v["actions"] for f, v in report["files"].items() if v["actions"]}
        Path(package_report).write_text(json.dumps(package, indent=2) + "\n")
    report["unregistered_hosts"] = sorted(unregistered)
    report["applied"] = bool(apply)
    report["clean"] = not report["unhandled"]
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--site", required=True)
    parser.add_argument("--package-report")
    parser.add_argument("--receipt")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--require-clean", action="store_true")
    args = parser.parse_args(argv)
    active = commercial_mode.advertising_active()
    report = run(args.site, apply=args.apply or active, package_report=args.package_report)
    report["advertising_active"] = active
    text = json.dumps(report, indent=2)
    if args.receipt:
        Path(args.receipt).write_text(text + "\n")
    print(text)
    if report["unhandled"] and (args.require_clean or active):
        print("::error::commercial gateway: ineligible provenance that no rule handles", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
