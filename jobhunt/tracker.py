#!/usr/bin/env python3
"""Opportunity tracker for the job-hunt skills. Stdlib only; data in jobhunt/opportunities.json.

  tracker.py seen                      list firm/team pairs already found (to exclude from new hunts)
  tracker.py add < json                add opportunities from a JSON list on stdin; prints only NEW ones
  tracker.py list [--stage S] [--min-fit N]
  tracker.py show ID
  tracker.py set ID key value          e.g. stage contacted | notes "..." | dossier dossiers/3-acme.md
"""
import json
import re
import sys
from datetime import date
from pathlib import Path

DB = Path(__file__).with_name("opportunities.json")
STAGES = {"new", "shortlisted", "contacted", "replied", "dismissed"}
FIELDS = ("firm", "team", "role_title", "location", "kind", "fit_score", "fit_rationale", "why_now", "source_urls")


def key(firm, team=""):
    n = lambda x: " ".join(re.sub(r"[^a-z0-9]+", " ", (x or "").lower()).split())
    return f"{n(firm)}|{n(team)}"


def load():
    return json.loads(DB.read_text()) if DB.exists() else []


def save(rows):
    DB.write_text(json.dumps(rows, indent=2, ensure_ascii=False) + "\n")


def line(o):
    role = o.get("role_title") or o.get("kind", "")
    return f"#{o['id']} [{o.get('fit_score', 0)}] {o['firm']} - {o.get('team') or role} ({o['stage']}){' *dossier' if o.get('dossier') else ''}"


def main(argv):
    cmd = argv[0] if argv else ""
    rows = load()
    if cmd == "seen":
        for o in rows:
            print(f"{o['firm']} - {o.get('team', '')}".strip(" -"))
    elif cmd == "add":
        incoming = json.load(sys.stdin)
        if isinstance(incoming, dict):
            incoming = incoming.get("opportunities", [])
        have = {o["key"] for o in rows}
        nxt = max([o["id"] for o in rows], default=0) + 1
        for o in incoming:
            k = key(o.get("firm"), o.get("team"))
            if not o.get("firm") or k in have:
                continue
            have.add(k)
            row = {f: o.get(f, [] if f == "source_urls" else "") for f in FIELDS}
            row["fit_score"] = max(0, min(100, int(o.get("fit_score") or 0)))
            row.update(id=nxt, key=k, stage="new", notes="", dossier="", found=date.today().isoformat())
            rows.append(row)
            print("NEW  " + line(row))
            nxt += 1
        save(rows)
    elif cmd == "list":
        stage = argv[argv.index("--stage") + 1] if "--stage" in argv else None
        minfit = int(argv[argv.index("--min-fit") + 1]) if "--min-fit" in argv else 0
        for o in sorted(rows, key=lambda o: -o["fit_score"]):
            if (stage and o["stage"] != stage) or (not stage and o["stage"] == "dismissed") or o["fit_score"] < minfit:
                continue
            print(line(o))
    elif cmd == "show":
        print(json.dumps(next(o for o in rows if o["id"] == int(argv[1])), indent=2, ensure_ascii=False))
    elif cmd == "set":
        o = next(o for o in rows if o["id"] == int(argv[1]))
        k, v = argv[2], argv[3]
        if k == "stage" and v not in STAGES:
            sys.exit(f"stage must be one of {sorted(STAGES)}")
        if k not in ("stage", "notes", "dossier"):
            sys.exit("can only set stage, notes, dossier")
        o[k] = v
        save(rows)
        print(line(o))
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
