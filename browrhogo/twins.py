"""The twins: a page stays shut, and the same thing has an open page elsewhere. BrowRhogo learns by itself which catalogue
a site is, finds the entry of the thing, tries its other addresses on the web, keeps those that say the same, and starts with them next time."""
import asyncio, re, time
from urllib.parse import quote, unquote, urlsplit

import elsewhere, hunt, mind

SPARQL = "https://query.wikidata.org/sparql?format=json&query="


def host(u):
    return urlsplit(u).netloc.lower().removeprefix("www.")


def shape(formatter):
    """The address pattern of a catalogue -> an expression that reads the identifier."""
    f = re.sub(r"^https?://(?:www\.|m\.)?", "", formatter.split("#")[0]).rstrip("/")
    return r"//(?:www\.|m\.)?" + re.escape(f).replace(r"\$1", r"([^?#]+?)") + r"/?(?:[?#].*)?$" if "$1" in f else ""


async def catalogue(b, url, known):
    """Which property of Wikidata holds the identifiers of this site: known by hand, learned before, or asked now."""
    for pat, prop in elsewhere.KEYS + [tuple(x) for x in known.get("catalogue", [])]:
        m = re.search(pat, url)
        if m:
            return prop, unquote(m[1])
    if time.time() - known.get("asked", 0) < 30 * 86400:
        return None
    known["asked"] = int(time.time())
    h = elsewhere.base(urlsplit(url).netloc)
    q = f'SELECT ?p ?f WHERE {{ ?p wikibase:propertyType wikibase:ExternalId; wdt:P1630 ?f . FILTER(CONTAINS(LCASE(STR(?f)), "{re.sub(chr(34), "", h)}")) }} LIMIT 40'
    r = await b.get(SPARQL + quote(q), headers={"Accept": "application/sparql-results+json"})
    rows = [(x["p"]["value"].rsplit("/", 1)[-1], x["f"]["value"]) for x in r.json()["results"]["bindings"]] if r.status_code == 200 else []
    known["catalogue"] = [[s, p] for p, f in rows if (s := shape(f))]
    # The longest pattern says most: « /music/$1 » before « /$1 ».
    known["catalogue"].sort(key=lambda x: -len(x[0]))
    for pat, prop in known["catalogue"]:
        m = re.search(pat, url)
        if m:
            return prop, unquote(m[1])
    return None


def marks(text):
    """The proper names, numbers and titles of a text: what two pages on the same thing share."""
    return {mind.norm(w) for w in re.findall(r"\b[A-ZÀ-Ý][\w’'-]{3,}|\b(?:1[5-9]|20)\d\d\b", text[:120000])}


async def find(b, url, copy, known, width=12):
    """The open twins of a shut page. What is learned goes into `known`: catalogue, wins and losses of each twin."""
    got = await catalogue(b, url, known)
    if not got:
        return None
    prop, ident = got
    for i in dict.fromkeys((ident, ident.replace(" ", "+"), ident.replace("+", " "), (re.match(r"\d{2,}(?=[-_.])", ident) or [ident])[0])):
        r = (await b.get(elsewhere.WD + "action=query&list=search&srlimit=2&srsearch=" + quote(f'haswbstatement:"{prop}={i}"'))).json()["query"]["search"]
        if r:
            break
    if len(r) != 1:
        return None         # zero entry, or two things under one identifier: zero guess
    q = r[0]["title"]
    e = (await b.get(elsewhere.WD + f"action=wbgetentities&languages=fr|en|mul&props=labels|claims&ids={q}")).json()["entities"][q]
    name = next((e["labels"][l]["value"] for l in ("en", "fr", "mul") if l in e.get("labels", {})), "")
    ids = {p: c[0]["mainsnak"]["datavalue"]["value"] for p, c in e["claims"].items() if c[0]["mainsnak"].get("datatype") == "external-id" and c[0]["mainsnak"].get("datavalue") and p != prop}
    form = {}
    for i in range(0, min(len(ids), 200), 50):
        g = (await b.get(elsewhere.WD + "action=wbgetentities&props=claims|labels&languages=en&ids=" + "|".join(list(ids)[i:i + 50]))).json()["entities"]
        for p, x in g.items():
            f = next((c["mainsnak"]["datavalue"]["value"] for c in x["claims"].get("P1630", []) if c["mainsnak"].get("datavalue") and c.get("rank") != "deprecated"), "")
            if f.startswith("http") and not re.search(r"//[\w.-]*(archive\.(org|is|ph)|wikidata\.org|wmflabs|toolforge)", f):
                form[p] = f.replace("$1", quote(str(ids[p]), safe="/:+@"))
    site = [c["mainsnak"]["datavalue"]["value"] for c in e["claims"].get("P856", []) if c["mainsnak"].get("datavalue")]
    if site:
        form["P856"] = site[0]
    past = known.setdefault("twins", {})
    here = elsewhere.base(urlsplit(url).netloc)

    def rank(p):
        t, s = past.get(p, {}), b.sites.get(urlsplit(form[p]).netloc, {})
        return (-(t.get("win", 0) > 0) * (1 + t.get("share", 0)), t.get("win", 0) == 0 and t.get("loss", 0) > 0, bool(s.get("closed")), not s, p)
    tries = sorted((p for p in form if elsewhere.base(urlsplit(form[p]).netloc) != here and past.get(p, {}).get("loss", 0) < 3 + 3 * past.get(p, {}).get("win", 0)), key=rank)
    won = [p for p in tries if past.get(p, {}).get("win")]
    tries = won[:4] if len(won) >= 3 else tries[:width]          # learned: straight to the twins that speak
    want = marks(copy) - marks(name)
    key = mind.norm(name)

    async def one(p):
        d = await hunt.brief(b.read(form[p], hunt=False, last=False), 30, {})
        text = d.get("text") or ""
        live = bool(d.get("ok")) and not d.get("closed") and "Wayback" not in d.get("way", "") and "index" not in d.get("way", "") and key in mind.norm(d.get("title", "") + " " + text)
        share = len(marks(text) & want)
        good = live and len(text) > 400 and share >= (min(8, max(3, len(want) // 20)) if want else 0)
        t = past.setdefault(p, {"host": host(form[p])})
        t["win" if good else "loss"] = t.get("win" if good else "loss", 0) + 1
        t["at"] = time.strftime("%Y-%m-%d")
        if good:
            t["share"] = share
        return {"url": form[p], "text": text, "share": share, "records": d.get("records") or []} if good else None
    hits = sorted((x for x in await asyncio.gather(*map(one, tries)) if x), key=lambda x: (-x["share"], -len(x["text"])))[:3]
    if not hits:
        return None
    return {"from": ", ".join(host(x["url"]) for x in hits), "records": max((x["records"] for x in hits), key=len), "head": f"## Live, {time.strftime('%Y-%m-%d %H:%M', time.gmtime())} UTC: the same subject, {name}, on open pages",
            "text": "\n\n".join(f"### {x['url']}\n\n{x['text'][:20000]}" for x in hits)}
