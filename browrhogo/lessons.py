"""The lessons: what BrowRhogo learned, written for the next session. LESSONS.md says what to do and how; lessons.json holds the same for programs."""
import json, re, sys, time
from collections import Counter, defaultdict
from pathlib import Path


def family(way):
    for pat, name in ((r"^live", "live twin on an open source"), (r"learned way", "address learned from a forge"), (r"open program", "free program of a forge"), (r"public API|official", "official access"), (r"Wayback|archive", "archived copy (dated)"), (r"index", "copy of an open index"), (r"feed", "feed of the site"),
                      (r"record", "record in Wikidata"), (r"open engines|subject", "same subject on other pages"), (r"data of the page", "data inside the page"), (r"chrome|obscura", "drawn page"), (r"http", "plain request")):
        if re.search(pat, way or "", re.I):
            return name
    return ""


def lesson(host, s, note):
    """One site: why it stops robots, what gives its content, what failed, the order to send."""
    does = [f"address `{r['route']}` (from {r.get('source', '')})" for r in s.get("routes", [])]
    if s.get("program"):
        does.append(f"program {s['program']['source']}, run in a container")
    if s.get("hub"):
        does.append("RSSHub, run in a container")
    tw = sorted(((t.get("win", 0), t.get("share", 0), t["host"]) for t in s.get("twins", {}).values() if t.get("win")), reverse=True)
    if tw:
        does.append("live twins: " + ", ".join(list(dict.fromkeys(h for _, _, h in tw))[:5]))
    if s.get("live") and not tw:
        does.append(f"live source: {s['live']['from']} ({s['live']['at']})")
    does += [f"{t['at']}, taught by a session: {t['text']}" for t in s.get("taught", [])]
    fam = family(s.get("way"))
    if fam and not any(fam.split()[0] in d for d in does):
        does.append("last answer: " + s["way"][:120])
    fails = [f"{x['program']}: {x['state'][:80]}" for x in note.get("programs", []) if x["state"] != "works"][:5]
    dead = [t["host"] for t in s.get("twins", {}).values() if not t.get("win")]
    if dead:
        fails.append("twins without the content: " + ", ".join(dict.fromkeys(dead))[:160])
    tried = Counter(x["state"] for x in note.get("tried", []))
    if tried:
        fails.append("addresses tried: " + ", ".join(f"{n} × {k}" for k, n in tried.most_common(3)))
    return {"site": host, "closed": s.get("closed", ""), "works": does, "failed": fails, "date": time.strftime("%Y-%m-%d", time.gmtime(s["at"])) if s.get("at") else (s.get("taught") or [{"at": "?"}])[-1]["at"], "solved": bool(s.get("routes") or s.get("program") or s.get("hub") or tw or s.get("live") or s.get("taught"))}


def write(folder):
    root = Path(folder)
    read = lambda n, e: json.loads((root / n).read_text("utf-8")) if (root / n).exists() else e
    sites = read("sites.json", {})
    for h in [h for h in sites if "www." + h in sites and sites[h].get("taught")]:
        sites["www." + h]["taught"] = (sites["www." + h].get("taught", []) + sites.pop(h)["taught"])[-8:]
    for s in sites.values():
        s["twins"] = {p: t for p, t in s.get("twins", {}).items() if "archive.org" not in t["host"]}
    (root / "sites.json").write_text(json.dumps(sites, ensure_ascii=False, indent=0, sort_keys=True), "utf-8")
    notes = {n["site"]: n for n in read("learned.json", [])}
    # The notes of one run replace those of the last: the file of lessons keeps the older ones.
    old = {l["site"]: l for l in read("lessons.json", {}).get("sites", [])}
    rows = []
    for h, s in sites.items():
        if not (s.get("closed") or s.get("taught") or s.get("twins")):
            continue
        l = lesson(h, s, notes.get(h, {}))
        l["failed"] = l["failed"] or old.get(h, {}).get("failed", [])
        rows.append(l)
    rows.sort(key=lambda l: (not l["solved"], l["site"]))
    by = defaultdict(Counter)
    for s in sites.values():
        if s.get("closed"):
            by[s["closed"]][family(s.get("way")) or "nothing yet"] += 1
    (root / "lessons.json").write_text(json.dumps({"date": time.strftime("%Y-%m-%d"), "blocks": {k: dict(v) for k, v in by.items()}, "sites": rows}, ensure_ascii=False, indent=1), "utf-8")
    md = [f"# Lessons of BrowRhogo, {time.strftime('%Y-%m-%d')}\n", "BrowRhogo writes this page after each run. A session reads it before a job, then sends the order; BrowRhogo replays what works and searches on for the rest.\n",
          "```\nbrowrhogo/ask.sh \"do <the whole job>\"            # the way learned for each site applies by itself\nbrowrhogo/ask.sh \"osint https://closed.site/page\"  # another round of search for one site\nbrowrhogo/ask.sh \"teach closed.site | what works\"  # a session hands on what it found\nbrowrhogo/ask.sh --lessons closed.site             # this page, for one site\n```\n",
          "## What gives an answer, by blockage\n", "| blockage | answers |", "|---|---|"]
    md += [f"| {k} | " + ", ".join(f"{n} × {w}" for w, n in v.most_common(6)) + " |" for k, v in sorted(by.items(), key=lambda x: -sum(x[1].values()))]
    for head, ok in (("Sites with a live way", True), ("Sites still without a live way: copies and records answer, the search goes on", False)):
        part = [l for l in rows if l["solved"] == ok]
        md.append(f"\n## {head}: {len(part)}\n")
        for l in part:
            md.append(f"### {l['site']}\n\n" + (f"Blockage: {l['closed']}. " if l["closed"] else "") + f"Last seen {l['date']}.\n" + "".join(f"- works: {w}\n" for w in l["works"]) + "".join(f"- failed: {w}\n" for w in l["failed"]))
    (root / "LESSONS.md").write_text("\n".join(md), "utf-8")
    return rows


if __name__ == "__main__":
    r = write(sys.argv[1])
    print(len(r), "lessons,", sum(l["solved"] for l in r), "with a live way")
