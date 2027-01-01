"""Whole pieces of research in one order: a subject, the presence of a name, the state of a site."""
import asyncio
import json
import re
import time
import urllib.robotparser
from collections import Counter
from urllib.parse import unquote, urlsplit

import elsewhere
import mind

TOOLS = ("web", "news", "music", "science", "social")
# Robots of the answer engines, then those that gather training data.
ANSWER = ("OAI-SearchBot", "ChatGPT-User", "PerplexityBot", "Claude-SearchBot", "Claude-User", "Googlebot", "bingbot", "Applebot")
TRAIN = ("GPTBot", "ClaudeBot", "Google-Extended", "CCBot", "Applebot-Extended", "Bytespider", "meta-externalagent")
PLATFORMS = r"archive\.org|discogs|musicbrainz|wikidata|apple\.com|deezer|spotify|tidal|qobuz|amazon|youtube|youtu\.be|vimeo|dailymotion|soundcloud|bandcamp|bandlab|bsky|facebook|instagram|threads|tiktok|flickr|linktr|x\.com|twitter"
SAME = lambda u: re.sub(r"^https?://(www\.|m\.)?|[?#].*$|/$", "", u).lower()
HOST = lambda u: urlsplit(u).netloc.removeprefix("www.")


def exact_name(text, name):
    """The name itself, its words side by side; a namesake with the words apart stays out."""
    return re.search(r"(?<!\w)" + r"[\s_\-.+]*".join(map(re.escape, re.findall(r"\w+", name))) + r"(?!\w)", unquote(text), re.I)


def quotes(text, name, extra=(), size=900):
    """The lines that name the subject, or the lines closest to the question."""
    lines = [re.sub(r"\s+", " ", l).strip() for l in text.split("\n")]
    prose = lambda l: len(re.findall(r"[^\W\d_]{2,}", re.sub(r"https?://\S+|\S*[-_]\S*[-_]\S*", " ", l))) >= 5
    hit = [l for l in dict.fromkeys(lines) if len(l) > 25 and exact_name(l, name)]
    hit = [l for l in hit if prose(l)] or hit[:2]
    if extra:
        hit.sort(key=lambda l: -sum(w in l.lower() for w in extra))
    out, n = [], 0
    for l in hit:
        m = exact_name(l, name)
        l = l if len(l) < 420 else "…" + l[max(0, m.start() - 180):m.end() + 220] + "…"
        out.append(l)
        n += len(l)
        if n > size:
            break
    return out


async def sweep(b, queries, fields):
    """Every query to every engine; one row per address, with the ranks it holds."""
    gate, rows, engines = asyncio.Semaphore(3), {}, Counter()

    async def one(q):
        async with gate:
            r = await b.search(q, fields, True)
        for k, v in r["engines"].items():
            engines[k] += v if isinstance(v, int) else 0
        for x in r["results"]:
            e = rows.setdefault(SAME(x["url"]), {**x, "score": 0, "queries": []})
            e["score"] += x["score"]
            e["queries"].append(q)
    await asyncio.gather(*(one(q) for q in queries))
    return sorted(rows.values(), key=lambda e: -e["score"]), dict(engines)


async def harvest(b, rows, name, count, extra=(), per_site=6):
    """Reads the best addresses, several per site at most, and keeps those that speak of the subject."""
    picks, n = [], Counter()
    for x in rows:
        if n[HOST(x["url"])] < per_site:
            n[HOST(x["url"])] += 1
            picks.append(x)
    picks = picks[:count]
    gate = asyncio.Semaphore(16)

    async def one(x):
        async with gate:
            try:
                d = await asyncio.wait_for(b.read(x["url"], hunt=False, last=False), 75)
            except Exception as e:
                d = {"ok": False, "text": "", "title": "", "closed": type(e).__name__, "way": ""}
        said = quotes(d["text"], name, extra) if d["ok"] else []
        seen = x["title"] + " " + x["text"]
        if not said and exact_name(seen + " " + x["url"], name):
            said = [x["text"] or x["title"]]
            d["way"] = "extract of an engine"
        meta = d.get("meta") or {}
        date = next((v[:10] for k, v in meta.items() if re.search("published|date", k)), "")
        return {"site": HOST(x["url"]), "title": d["title"] or x["title"], "url": x["url"], "date": date, "way": d["way"], "closed": d["closed"],
                "length": len(d["text"]), "engines": ", ".join(x["by"]), "said": said, "text": d["text"]}
    got = await asyncio.gather(*(one(x) for x in picks))
    keep, texts = [], set()
    for g in got:
        k = " ".join(g["said"])[:300]
        if g["said"] and k not in texts:
            texts.add(k)
            keep.append(g)
    return keep, [g for g in got if not g["said"]]


# One angle, its words in both languages: a question in French reads a page in English, and the reverse.
ANGLES = [x.split() for x in """origin origine origines coined roots born began début naissance invent
label labels records imprint éditeur publisher | artist artists artiste artistes musician musiciens producer producteur act acts band groupe
scene scène club clubs venue collective collectif party soirée | social réseaux instagram bluesky facebook youtube tiktok soundcloud bandcamp
history histoire historique chronology | date dates year année released sortie published publication | price prix cost tarif coût
critic critique critics review reviews reception accueil | place lieu lieux city ville | influence influences influenced inspired inspiré
member members membre membres | method méthode technique techniques process procédé | law loi droit legal légal | use usage usages application
risk risque risques danger | today current actuel actuels actuelle contemporary revival now aujourd'hui | money budget revenue revenu chiffre
definition définition defined genre style means signifie | book livre livres books | film films movie | concert live festival tour tournée""".replace("\n", " | ").split("|")]


def angle(q, subject):
    """The sets of words a line must meet to answer the question: one set per idea."""
    own = set(mind.words(subject))
    out = []
    for w in mind.words(q):
        if w in own or w in mind.STOP or len(w) < 4 or w in ("quel", "quels", "quelle", "quelles", "what", "which", "where", "when", "liste", "groupe", "associée", "lesquels", "auxquels", "musicale"):
            continue
        out.append(next((set(map(mind.norm, a)) for a in ANGLES if mind.norm(w) in map(mind.norm, a)), {mind.norm(w)}))
    return [s for i, s in enumerate(out) if s not in out[:i]]


async def study(b, subject, questions, count=60):
    """A subject and its questions -> a dossier of sources, with what each says."""
    t = time.time()
    queries = [subject, f'"{subject}"'] + [f"{subject} {q}" for q in questions]
    rows, engines = await sweep(b, queries, TOOLS)
    pages, rest = await harvest(b, rows, subject, count)
    md = [f"{len(rows)} addresses met, {len(pages) + len(rest)} read, {len(pages)} speak of the subject, on {len({p['site'] for p in pages})} sites.\n"]
    used = set()
    for q in questions:
        w = angle(q, subject)
        found = []
        for p in pages:
            for l in dict.fromkeys(re.sub(r"\s+", " ", x).strip() for x in p["text"].split("\n")):
                if not 40 < len(l) < 4000 or l.count("](") > 4 or l.startswith("|") or (l in used):
                    continue
                # A long paragraph gives its best sentence and the next.
                cut = re.split(r"(?<=[.!?»])\s+(?=[A-ZÀ-Ý«\"])", l) if len(l) > 420 else [l]
                best = (0, "")
                for i, s_ in enumerate(cut):
                    have = set(mind.norm(s_).split()) | set(re.findall(r"\w+", mind.norm(s_)))
                    n = sum(bool(x & have) for x in w)
                    on = bool(exact_name(s_, subject))
                    if n and (on or exact_name(p["title"], subject)):
                        best = max(best, (n + 1.5 * on + .5 * bool(exact_name(p["title"], subject)), " ".join(cut[i:i + 2])[:420]))
                if best[0]:
                    found.append((*best, p["url"], l))
        found.sort(key=lambda x: -x[0])
        # Mirrors repeat the same lines: one is enough.
        once, heads = [], set()
        for x in found:
            k = "".join(re.findall(r"[^\W\d_]+", re.sub(r"<[^>]+>|\[\d+\]", "", x[1]).lower()))[:60]
            if k not in heads:
                heads.add(k)
                once.append(x)
        # Two lines per page at most: the voices count, not the length of one.
        per = Counter()
        found = [x for x in once if not (per.update([x[2]]) or per[x[2]] > 2)]
        used |= {x[3] for x in found[:10]}
        md.append(f"## {q}\n")
        md += [f"- {l} ({u})" for _, l, u, _ in found[:10]] or ["Zero passage met."]
        md.append("")
    md.append("## Sources\n")
    for p in pages:
        md.append(f"### {p['title'] or p['url']}\n\n{p['url']} · {p['date']} · {p['way']}\n")
        md += [f"> {s}" for s in p["said"]] + [""]
    return {"url": subject, "title": subject, "ok": bool(pages), "way": "study", "text": "\n".join(md), "engines_seen": engines,
            "records": [{k: p[k] for k in ("site", "title", "url", "date", "way", "length", "engines")} for p in pages], "full": pages, "seconds": round(time.time() - t, 2)}


def page_faults(d):
    """What a search engine or an answer engine misses on a page."""
    html, f = d.get("html", ""), []
    one = lambda p: (re.search(p, html, re.I | re.S) or [None, ""])[1].strip()
    title, desc = one(r"<title[^>]*>(.*?)</title>"), (d.get("meta") or {}).get("description", "")
    h1 = len(re.findall(r"<h1[\s>]", html, re.I))
    if not title:
        f.append("title absent")
    elif len(title) > 70:
        f.append(f"title of {len(title)} characters")
    if not desc:
        f.append("description absent")
    elif len(desc) > 170:
        f.append(f"description of {len(desc)} characters")
    if h1 != 1:
        f.append(f"{h1} h1")
    if not re.search(r"<link[^>]+canonical", html, re.I):
        f.append("canonical absent")
    if not re.search(r"<html[^>]+lang=", html, re.I):
        f.append("lang absent")
    if not d.get("jsonld"):
        f.append("JSON-LD absent")
    if "og:image" not in (d.get("meta") or {}):
        f.append("og:image absent")
    if re.search(r"<meta[^>]+robots[^>]+noindex", html, re.I):
        f.append("noindex")
    img = re.findall(r"<img\b[^>]*>", html, re.I)
    mute = sum(not re.search(r"\balt=", i, re.I) for i in img)
    if mute:
        f.append(f"{mute} of {len(img)} images without alt")
    raw = len(re.sub(r"<script.*?</script>|<style.*?</style>|<[^>]+>|\s+", " ", html, flags=re.S | re.I))
    if d.get("way") == "http" and raw < 400:
        f.append("under 400 characters without script")
    return title, desc, f


def kinds(o):
    if isinstance(o, dict):
        t = o.get("@type")
        yield from ([t] if isinstance(t, str) else t or [])
        for v in o.values():
            yield from kinds(v)
    elif isinstance(o, list):
        for v in o:
            yield from kinds(v)


async def audit(b, start, limit=25):
    """The state of a site for the engines: doors, map, pages."""
    t = time.time()
    root = "{0.scheme}://{0.netloc}".format(urlsplit(start))

    async def file(p):
        try:
            r = await b.get(root + p)
            return r.text if r.status_code == 200 and "<html" not in r.text[:400].lower() else ""
        except Exception:
            return ""
    robots, llms = await asyncio.gather(file("/robots.txt"), file("/llms.txt"))
    rp = urllib.robotparser.RobotFileParser()
    rp.parse(robots.splitlines())
    seen = await b.crawl(start, limit, keep_html=True)
    rows, faults, titles = [], Counter(), Counter()
    for d in seen["pages"]:
        if not d.get("html") and not d.get("closed"):
            # A heavy page can exhaust the browser: its source still says what an engine receives.
            try:
                r = await b.get(d["url"], tries=3)
                d["status"] = r.status_code
                if r.status_code == 200 and "html" in r.headers.get("content-type", ""):
                    x = await b.cpu(b.extract, r.text, d["url"])
                    d.update(x, html=r.text, way="http")
            except Exception as e:
                d["error"] = f"{type(e).__name__}: {e}"[:160]
        if not d.get("html"):
            rows.append({"url": d["url"], "title": d["title"], "faults": d.get("closed") or d.get("error") or f"HTTP {d.get('status')}"})
            continue
        title, desc, f = page_faults(d)
        titles[title] += 1
        faults.update(re.sub(r"\d+(?! ?h1$)", "n", x) if not x.endswith("h1") else "h1 absent or multiple" for x in f)
        rows.append({"url": d["url"], "title": title[:100], "faults": ", ".join(f), "description": desc[:200], "json_ld": ", ".join(dict.fromkeys(kinds(d.get("jsonld")))), "links": len(d.get("links", [])), "length": len(d["text"])})
    yes = lambda names: ", ".join(n for n in names if rp.can_fetch(n, start)) or "zero"
    md = [f"{len(rows)} pages read, {seen['known']} addresses known.\n",
          f"- robots.txt: {'present' if robots else 'absent'}; sitemap declared: {', '.join(rp.site_maps() or []) or 'zero'}",
          f"- llms.txt: {'present' if llms else 'absent'}",
          f"- answer engines admitted: {yes(ANSWER)}", f"- training robots admitted: {yes(TRAIN)}",
          f"- titles used twice or more: {', '.join(k for k, n in titles.items() if n > 1 and k) or 'zero'}\n", "### Faults, by number of pages\n"]
    md += [f"- {k}: {n}" for k, n in faults.most_common()] or ["- zero"]
    for d in seen["pages"]:
        d.pop("html", None)
    return {"url": start, "title": f"Audit of {HOST(start)}", "ok": bool(rows), "way": "seo", "text": "\n".join(md), "records": rows, "seconds": round(time.time() - t, 2)}


async def presence(b, name, own, angles=(), count=60):
    """A name on the web: ranks per engine, records in the bases, what others say, namesakes, state of its sites."""
    t = time.time()
    mine = [SAME(o) for o in own]
    bare = re.sub(r"[^a-z0-9]", "", mind.norm(name))
    is_mine = lambda u: HOST(u).split(".")[0].replace("-", "") == bare or SAME(u).split("/")[-1].lstrip("@").replace("-", "").replace("_", "") == bare and re.search(PLATFORMS, HOST(u)) or any(SAME(u) == m or SAME(u).startswith(m + "/") or ("/" not in m and HOST(u).endswith("." + m)) for m in mine)
    alone = await b.search(name, ("web", "news", "music", "social"), True)
    rows, engines = await sweep(b, [f'"{name}"'] + [f"{name} {a}" for a in angles], ("web", "news", "music", "social"))
    known = {SAME(x["url"]) for x in rows}
    rows = [x for x in alone["results"] if SAME(x["url"]) not in known] + rows
    rows = [x for x in rows if exact_name(x["title"] + " " + x["text"] + " " + x["url"], name)] + [x for x in alone["results"] if not exact_name(x["title"] + " " + x["text"] + " " + x["url"], name)][:10]
    pages, rest = await harvest(b, rows, name, count)
    md = ["## Ranks on the bare name\n"]
    for eng, n in alone["engines"].items():
        got = sorted((x["ranks"][eng], x["url"]) for x in alone["results"] if eng in x["ranks"])
        own_ = [r for r, u in got if is_mine(u)]
        named = [x for x in alone["results"] if eng in x["ranks"] and exact_name(" ".join((x["title"], x["text"], x["url"])), name)]
        md.append(f"- {eng}: " + (f"{len(own_)} of {len(got)} are own addresses, first at rank {own_[0]}" if own_ else f"zero of {len(got)}, {len(named)} bear the name" if got else f"silent ({n})"))
    md.append("\n## Records in the bases\n")
    wd = None
    try:
        s = (await b.get(elsewhere.WD + "action=wbsearchentities&language=en&limit=5&search=" + elsewhere.quote(name))).json()["search"]
        for x in s:
            if exact_name(x.get("label", "") + " · " + " · ".join(x.get("aliases") or []), name):
                md.append(f"- Wikidata {x['id']}: {x['label']}, {x.get('description', 'zero description')}")
        wd = next((x["id"] for x in s if exact_name(x.get("label", "") + " · " + " · ".join(x.get("aliases") or []), name)), None)
        # A record under another label: the encyclopedia article of that name leads to it.
        for lang in () if wd else ("en", "fr"):
            q = (await b.get(f"https://{lang}.wikipedia.org/w/api.php?action=query&prop=pageprops&redirects=1&format=json&titles=" + elsewhere.quote(name))).json()["query"]["pages"]
            wd = next((p["pageprops"]["wikibase_item"] for p in q.values() if "wikibase_item" in p.get("pageprops", {}) and "disambiguation" not in p["pageprops"]), None)
            if wd:
                md.append(f"- Wikidata {wd}: reached through the {lang} encyclopedia article {name}")
                break
        md += [] if wd else ["- Wikidata: zero"]
    except Exception as e:
        md.append(f"- Wikidata: {type(e).__name__}")
    if wd:
        c = (await b.get(elsewhere.WD + f"action=wbgetentities&props=claims|sitelinks|descriptions&ids={wd}")).json()["entities"][wd]
        md.append(f"  {len(c['claims'])} properties, {len(c.get('sitelinks', {}))} encyclopedia articles, descriptions in {', '.join(c.get('descriptions', {})) or 'zero language'}")
    for lab, url, take in (
        ("MusicBrainz", "https://musicbrainz.org/ws/2/artist?fmt=json&limit=3&query=" + elsewhere.quote(f'artist:"{name}"'), lambda j: [f"{a['name']}, {a.get('disambiguation', '')} https://musicbrainz.org/artist/{a['id']}" for a in j["artists"] if exact_name(a["name"], name)]),
        ("Wikipedia", "https://en.wikipedia.org/w/api.php?action=query&list=search&format=json&srlimit=5&srsearch=" + elsewhere.quote(f'"{name}"'), lambda j: [f"{x['title']} (en)" for x in j["query"]["search"]]),
        ("Wikipédia", "https://fr.wikipedia.org/w/api.php?action=query&list=search&format=json&srlimit=5&srsearch=" + elsewhere.quote(f'"{name}"'), lambda j: [f"{x['title']} (fr)" for x in j["query"]["search"]]),
        ("Internet Archive", "https://archive.org/advancedsearch.php?output=json&rows=0&q=" + elsewhere.quote(f'"{name}"'), lambda j: [f"{j['response']['numFound']} items"]),
        ("OpenAlex", "https://api.openalex.org/works?per-page=1&search=" + elsewhere.quote(f'"{name}"'), lambda j: [f"{j['meta']['count']} works"]),
    ):
        try:
            j = await b.get(url)
            for wait in (2, 4):
                if j.status_code == 503:
                    await asyncio.sleep(wait)
                    j = await b.get(url)
            got = take(j.json())
            md.append(f"- {lab}: " + ("; ".join(got) or "zero"))
        except Exception as e:
            md.append(f"- {lab}: unread ({type(e).__name__})")
    # The name in the host, at the head of the path or on a platform of releases: an account. Elsewhere, a third party speaks.
    def tag(p):
        u = urlsplit(p["url"])
        if is_mine(p["url"]):
            return "his"
        if exact_name(u.netloc.replace(".", " "), name) or exact_name((u.path.strip("/").split("/") or [""])[0].lstrip("@"), name):
            return "account"
        return "account" if re.search(PLATFORMS, u.netloc) and (exact_name(u.path, name) or exact_name(p["title"], name)) else "other"
    for p in pages:
        p["whose"] = tag(p)
    his, accounts, others = ([p for p in pages if p["whose"] == k] for k in ("his", "account", "other"))
    md.append(f"\n## What others say: {len(others)} pages, {len({p['site'] for p in others})} sites\n")
    for p in others:
        md += [f"### {p['title'] or p['url']}\n\n{p['url']} · {p['date']} · {p['way']}\n"] + [f"> {s}" for s in p["said"][:4]] + [""]
    for head, ps in (("Accounts and releases under this name elsewhere", accounts), ("Own pages", his)):
        md.append(f"## {head}: {len(ps)}\n")
        md += [f"- {p['title']} · {p['url']}" for p in ps] + [""]
    strange = [x for x in alone["results"][:40] if not exact_name(x["title"] + " " + x["text"] + " " + x["url"], name)]
    md.append(f"\n## Answers of the engines that speak of something else: {len(strange)}\n")
    md += [f"- {x['title']} · {x['url']}" for x in strange[:12]]
    return {"url": name, "title": f"Presence of {name}", "ok": bool(pages), "way": "presence", "text": "\n".join(md), "full": pages, "engines_seen": engines,
            "records": [{"whose": p["whose"], **{k: p[k] for k in ("site", "title", "url", "date", "way", "length", "engines")}} for p in pages], "seconds": round(time.time() - t, 2)}
