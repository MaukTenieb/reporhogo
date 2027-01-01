"""One rule for all: the expected passage is in the text, and the text is more than a door."""
import json, re, statistics as st, sys
want = dict(l.rstrip("\n").split("\t") for l in open(sys.argv[1]) if l.strip())


def good(url, text):
    return len(text) > 200 and bool(re.search(want[url], text)) and not re.search(r"just a moment\.\.\.|verify you are (?:a )?human|enable javascript to (?:proceed|continue)", text[:600], re.I)


if __name__ == "__main__":
    d = json.load(open(sys.argv[2]))
    rows = d.get("rows") or d["orders"]
    for r in rows:
        r["good"] = good(r["url"], r.get("text") or "")
        print("yes" if r["good"] else "NO ", f"{r['seconds']:6.2f}", f"{len(r.get('text') or ''):7d}", r["url"], r.get("way", ""), r.get("kind", ""), "" if r["good"] else repr(((r.get("text") or "")[:60] or r.get("error") or "")[:110]))
    s = [r["seconds"] for r in rows]
    print("TOTAL", sum(r["good"] for r in rows), "of", len(rows), "median", round(st.median(s), 2), "s, all in", d["seconds"], "s")
