"""The bench: 200 pages and 30 jobs, one rule for every tool.
bench.py orders LIST K N          the orders of shard K of N, one per line
bench.py score PAGES FILES...     results of BrowRhogo, Obscura or TinyFish -> one table
bench.py jobs JOBS FILES...       results of the 30 jobs"""
import collections, json, re, statistics as st, sys

lines = lambda p: [l.rstrip("\n").split("\t") for l in open(p, encoding="utf-8") if l.strip()]
DOOR = re.compile(r"just a moment\.\.\.|verify you are (?:a )?human|enable javascript to (?:proceed|continue)|access denied|unusual traffic|pardon our interruption|robot or human", re.I)
OTHER = {"neighbours", "subject"}       # another page than the one asked: a failure


def good(text, want, kind=""):
    """The expected words stand in the text, outside the addresses; a door or another page fails."""
    bare = re.sub(r"https?://[^\s\"'<>)\]]+", " ", text or "")
    return kind not in OTHER and len(bare) > 10 and bool(re.search(want, bare)) and not (len(bare) < 1500 and DOOR.search(bare))


def rows(files):
    out = []
    for f in files:
        d = json.load(open(f, encoding="utf-8"))
        out += d.get("rows") or d.get("orders") or []
    return out


def score(pages, files):
    want = {u: (w, c) for u, w, c in lines(pages)}
    got = {r["url"]: r for r in rows(files)}
    by, secs, res = collections.defaultdict(lambda: [0, 0]), [], []
    for u, (w, c) in want.items():
        r = got.get(u, {})
        ok = good((r.get("title") or "") + "\n" + (r.get("text") or ""), w, r.get("kind", ""))
        by[c][0] += ok
        by[c][1] += 1
        if r.get("seconds"):
            secs.append(r["seconds"])
        res.append({"url": u, "class": c, "ok": ok, "seconds": r.get("seconds"), "way": r.get("way", ""), "kind": r.get("kind", ""), "closed": r.get("closed", ""),
                    "start": (r.get("text") or r.get("error") or "")[:160]})
    return {"ok": sum(x["ok"] for x in res), "of": len(res), "median": round(st.median(secs or [0]), 2), "p90": round(sorted(secs or [0])[int(len(secs) * .9)], 2), "classes": dict(by), "rows": res}


def jobs(path, files):
    flat = lambda s: re.sub(r"\s+", " ", s)
    got = {flat(r["url"]): r for r in rows(files)}
    res = []
    for what, want in lines(path):
        r = got.get(flat(what), {})
        text = (r.get("text") or "") + json.dumps(r.get("records") or [], ensure_ascii=False)
        miss = [w for w in want.split(";") if not re.search(w, text)]
        if re.match(r"Rien d.obtenu|Nothing obtained|Réponse exacte introuvable|Zero exact answer", text):
            miss = ["the job itself: " + text[:40]]       # the words may stand in a page beside the subject
        res.append({"job": what, "ok": len(text) > 4 and not miss, "missing": miss, "seconds": r.get("seconds"), "length": len(text)})
    return {"ok": sum(x["ok"] for x in res), "of": len(res), "median": st.median([x["seconds"] or 0 for x in res]), "rows": res}


if __name__ == "__main__":
    verb, path, *rest = sys.argv[1:]
    if verb == "orders":
        k, n = map(int, rest[:2])
        for i, l in enumerate(lines(path)):
            if i % n == k:
                print(("read " if l[0].startswith("http") else "do ") + l[0])
    else:
        d = {"score": score, "jobs": jobs}[verb](path, rest)
        json.dump(d, sys.stdout, ensure_ascii=False, indent=1)
        print({k: v for k, v in d.items() if k != "rows"}, file=sys.stderr)
        for x in d["rows"]:
            if not x["ok"]:
                print("NO", x.get("url") or x["job"], "|", x.get("way", ""), "|", x.get("kind", ""), "|", x.get("closed", ""), x.get("missing", ""), x["seconds"], repr(x.get("start", "")[:70]), file=sys.stderr)
