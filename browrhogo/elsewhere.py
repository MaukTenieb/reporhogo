"""The page is shut: its archived copy, its record, its own search results, or the same subject on open pages."""
import asyncio
import re
from urllib.parse import parse_qsl, quote, unquote, urlsplit

import holders
import hunt as chase

# Address of a catalogue -> the Wikidata property that holds its identifier.
KEYS = [
    (r"imdb\.com/(?:\w\w/)?(?:title|name)/((?:tt|nm)\d+)", "P345"),
    (r"letterboxd\.com/film/([\w-]+)", "P6127"),
    (r"allmusic\.com/artist/(?:.*-)?(mn\d{10})", "P1728"),
    (r"allmusic\.com/album/(?:.*-)?(mw\d{10})", "P1729"),
    (r"discogs\.com/(?:\w\w/)?artist/(\d+)", "P1953"),
    (r"discogs\.com/(?:\w\w/)?master/(\d+)", "P1954"),
    (r"discogs\.com/(?:\w\w/)?label/(\d+)", "P1955"),
    (r"rateyourmusic\.com/artist/([^/?#]+)", "P5404"),
    (r"genius\.com/artists/([^/?#]+)", "P2373"),
    (r"goodreads\.com/book/show/(\d+)", "P2969"),
    (r"goodreads\.com/author/show/(\d+)", "P2963"),
    (r"isfdb\.org/cgi-bin/ea\.cgi\?(\d+)", "P1233"),
    (r"isfdb\.org/cgi-bin/title\.cgi\?(\d+)", "P1234"),
    (r"senscritique\.com/\w+/[^/]+/(\d+)", "P10100"),
    (r"babelio\.com/auteur/[^/]+/(\d+)", "P3630"),
    (r"instagram\.com/([\w.]+)/?$", "P2003"),
    (r"tiktok\.com/@([\w.]+)/?$", "P7085"),
    (r"facebook\.com/([\w.]+)/?$", "P2013"),
    (r"(?:twitter|x)\.com/(\w+)/?$", "P2002"),
    (r"quora\.com/topic/([^/?#]+)", "P3417"),
]
ASKS = {"q", "query", "text", "search", "s", "k", "keyword", "keywords", "search_query", "searchterm", "term", "ss"}
PLACES = {"cgi", "bin", "ea", "www", "title", "name", "book", "film", "movie", "album", "song", "master", "auteur", "author", "director", "actor", "city", "hotel", "product", "publication", "project", "artists", "topic", "archive", "archives", "stable", "about", "home", "abs", "detail", "details"}
WD = "https://www.wikidata.org/w/api.php?format=json&"


def base(host):
    return ".".join(host.split(":")[0].removeprefix("www.").split(".")[-2:])


def words(url):
    """The subject of an address, in the words of the address itself."""
    u = urlsplit(url)
    parts = [unquote(p) for p in u.path.split("/")] + ([unquote(u.query)] if u.query and "=" not in u.query else [v for _, v in parse_qsl(u.query)])
    good = []
    for p in parts:
        p = re.sub(r"\.(html?|php|cgi|aspx?|fr|en)\b", " ", p)
        w = [x for x in re.findall(r"[^\W_]+", p) if x.lower() not in chase.DULL and x.lower() not in PLACES]
        w = w[1:] if len(w) > 2 and re.match(r"\d{2,}[-._]", p.strip()) else w
        w = [x for x in w if not re.fullmatch(r"\d{5,}|[a-z]{2}\d{6,}", x)]
        if w and any(re.search(r"[^\W\d_]{3,}", x) for x in w):
            good.append(" ".join(w))
    sub = u.netloc.removeprefix("www.").split(".")
    return max(good, key=lambda s: (len(s.split()), len(s)), default=sub[0].replace("-", " ") if len(sub) > 2 and len(sub[0]) > 3 else "")


def asked(url):
    return next((v for k, v in parse_qsl(urlsplit(url).query) if k.lower() in ASKS and v.strip()), "")


async def copy(b, url, closed, extract):
    """The nearest archived copy that holds the page and not its door."""
    bare = url.split("#")[0]
    for u in dict.fromkeys([bare, bare.split("?")[0] if not asked(url) and "=" in bare else bare] + holders.names(bare)):
        for turn in range(2):
            a = await b.archive(u) if turn == 0 else await latest(b, u)
            if a and not closed(200, {}, a[1]):
                x = await b.cpu(extract, a[1], url)
                if len(x["text"]) > 200 and not holders.lost(url, url, x["text"], x["title"]):
                    return {**x, "way": f"Wayback Machine, copy of {a[0][:8]}", "html": a[1], "kind": "copy"}
    return None


async def before(b, url, closed, extract):
    """The page is gone: of one copy a year, the most recent that still holds it."""
    try:
        r = await b.get("https://web.archive.org/cdx/search/cdx?output=json&fl=timestamp&filter=statuscode:200&filter=mimetype:text/html&collapse=timestamp:4&limit=40&url=" + quote(url, safe=""))
        stamps = [x[0] for x in r.json()[1:]][::-1]
    except Exception:
        return None

    async def one(stamp):
        try:
            c = await b.get(f"https://web.archive.org/web/{stamp}id_/{url}")
            x = await b.cpu(extract, c.text, url) if c.status_code == 200 and not closed(200, {}, c.text) else None
            return {**x, "way": f"Wayback Machine, copy of {stamp[:8]}, the page is gone since", "kind": "copy"} if x and len(x["text"]) > 200 and not holders.lost(url, url, x["text"], x["title"]) else None
        except Exception:
            return None
    for i in range(0, min(len(stamps), 24), 8):
        x = next((x for x in await asyncio.gather(*map(one, stamps[i:i + 8])) if x), None)
        if x:
            return x
    return None


async def latest(b, url):
    """The archive's own list of copies, when its short answer stays empty."""
    try:
        r = await b.get("https://web.archive.org/cdx/search/cdx?output=json&fl=timestamp&filter=statuscode:200&limit=-3&url=" + quote(url, safe=""))
        for (stamp,) in reversed(r.json()[1:]):
            c = await b.get(f"https://web.archive.org/web/{stamp}id_/{url}")
            if c.status_code == 200:
                return stamp, c.text
    except Exception:
        pass
    return None


async def record(b, url):
    """The Wikidata entry that carries the identifier of the address, and its encyclopedia article."""
    for pat, prop in KEYS:
        m = re.search(pat, url)
        if not m:
            continue
        try:
            r = (await b.get(WD + "action=query&list=search&srlimit=1&srsearch=" + quote(f"haswbstatement:{prop}={unquote(m[1])}"))).json()
            q = r["query"]["search"][0]["title"]
            e = (await b.get(WD + f"action=wbgetentities&languages=fr|en&props=labels|descriptions|claims|sitelinks&ids={q}")).json()["entities"][q]
        except Exception:
            return None
        name = lambda x: next((x["labels"][l]["value"] for l in ("fr", "en") if l in x.get("labels", {})), "")
        facts, need = [], set()
        for p, cs in e["claims"].items():
            vals = []
            for c in cs[:6]:
                v = c["mainsnak"].get("datavalue", {}).get("value")
                kind = c["mainsnak"].get("datatype")
                if kind == "wikibase-item" and v:
                    vals.append(v["id"])
                    need.add(v["id"])
                elif kind == "time" and v:
                    vals.append(v["time"][1:11].replace("-00", ""))
                elif kind == "quantity" and v:
                    vals.append(v["amount"].lstrip("+"))
                elif kind in ("string", "url", "monolingualtext") and v:
                    vals.append(v if isinstance(v, str) else v["text"])
            if vals:
                facts.append((p, vals))
                need.add(p)
        need, labels = list(need)[:150], {}
        for i in range(0, len(need), 50):
            try:
                g = (await b.get(WD + "action=wbgetentities&languages=fr|en&props=labels&ids=" + "|".join(need[i:i + 50]))).json()
                labels.update({k: name(x) for k, x in g["entities"].items()})
            except Exception:
                pass
        text = [e["descriptions"][l]["value"] for l in ("fr", "en") if l in e.get("descriptions", {})][:1]
        text += [f"- {labels.get(p, p)}: " + ", ".join(labels.get(v, v) or v for v in vs) for p, vs in facts]
        for l in ("fr", "en"):
            s = e.get("sitelinks", {}).get(l + "wiki")
            if s:
                try:
                    w = (await b.get(f"https://{l}.wikipedia.org/w/api.php?action=query&prop=extracts&explaintext=1&format=json&titles=" + quote(s["title"]))).json()
                    text.append(f"\nhttps://{l}.wikipedia.org/wiki/{quote(s['title'].replace(' ', '_'))}\n" + next(iter(w["query"]["pages"].values()))["extract"])
                    break
                except Exception:
                    pass
        return {"title": name(e), "text": "\n".join(text), "way": f"record of the same identifier, Wikidata {q}", "kind": "record"}
    return None


async def inside(b, url):
    """A closed search page: the same question put to the open engines, answers of that site only."""
    q = asked(url)
    if not q:
        return None
    host = base(urlsplit(url).netloc)
    rows = [x for s in await asyncio.gather(b.search(f"{q} {host}", ("web",), True), b.search(f"{q} {host.split('.')[0]}", ("web",), True)) for x in s["results"]]
    rows = list({x["url"]: x for x in rows if base(urlsplit(x["url"]).netloc) == host}.values())
    if not rows:
        return None
    return {"title": f"{q}, {host}", "kind": "copy", "way": f"the pages of {host} on this question, open engines", "records": [{k: x[k] for k in ("title", "url", "text")} for x in rows],
            "text": "\n".join(f"- [{x['title']}]({x['url']}) {x['text']}" for x in rows)}


def about(need, *texts):
    """Every word of a short name, four fifths of a long one."""
    hay = unquote(" ".join(texts)).lower()
    return bool(need) and sum(w in hay for w in need) >= (len(need) if len(need) < 4 else round(len(need) * .8))


def neighbour(url, near):
    """Among the pages that an index holds of the same site, those whose title or address names the subject."""
    need = {w.lower() for w in re.findall(r"[^\W\d_]{3,}", words(url))}
    rows = [l for l in near["text"].splitlines()[1:] if about(need, l.split(") ")[0])] if near and len(need) > 1 else []
    return {"title": "", "text": "\n".join(rows), "way": "public index, the same subject on the same site", "kind": "neighbours"} if len("".join(rows)) > 250 else None


async def subject(b, url, hint=""):
    """The same subject, read in full on open pages. The result says so."""
    q = asked(url) or words(url) or hint
    if not q:
        return None
    host, need = base(urlsplit(url).netloc), {w.lower() for w in re.findall(r"[^\W\d_]{4,}", q)}
    if len(need) < 2 and not asked(url):
        return None         # one word designates too many things
    found = (await b.search(q, ("web",), True))["results"]
    picks, seen = [], {host}
    if len(need) < 2:       # one word brings the dictionaries, which know nothing of the page
        found = [x for x in found if not re.search(r"dictionar|dictionnaire|wiktionary|larousse|merriam|thesaurus", x["url"])]
    for x in found:
        h = base(urlsplit(x["url"]).netloc)
        if h not in seen and about(need, x["title"], x["url"]):
            seen.add(h)
            picks.append(x)
    got = await asyncio.gather(*(asyncio.wait_for(b.read(x["url"], hunt=False, last=False), 40) for x in picks[:6]), return_exceptions=True)
    good = [g for g in got if isinstance(g, dict) and g["ok"] and len(g["text"]) > 400 and about(need, g["text"])][:3]
    if not good:
        return None
    return {"title": q, "kind": "subject", "way": "same subject, " + ", ".join(urlsplit(g["url"]).netloc for g in good),
            "text": "\n\n".join(f"{g['title']}\n{g['url']}\n\n{g['text'][:20000]}" for g in good)}
