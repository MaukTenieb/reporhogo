"""Who else publishes the same data: official interfaces without a key, the open version of an article, engines for a page of results."""
import asyncio
import os
import re
from urllib.parse import parse_qsl, quote, quote_plus, unquote, urlsplit

import state

# Address -> official interface of the same service, or of the base that publishes the same data.
DOORS = [
    (r"discord(?:\.gg|\.com/invite|app\.com/invite)/([\w-]+)", "https://discord.com/api/v10/invites/{1}?with_counts=true"),
    (r"imdb\.com/(?:\w\w/)?(?:title|name)/((?:tt|nm)\d+)", "https://v3.sg.media-imdb.com/suggestion/x/{1}.json"),
    (r"trends\.google\.\w+/trend\w*.*[?&]geo=(\w\w)", "https://trends.google.com/trending/rss?geo={1}"),
    (r"news\.google\.\w+/search\?(?:.*&)?q=([^&#]+)", "https://news.google.com/rss/search?hl=fr&gl=FR&ceid=FR:fr&q={1}"),
    (r"scholar\.google\.\w+/scholar\?(?:.*&)?q=([^&#]+)", "https://api.openalex.org/works?per-page=25&select=title,publication_year,doi,cited_by_count,authorships,open_access&search={1}"),
    (r"books\.google\.\w+/books\?(?:.*&)?id=([\w-]+)", "https://www.googleapis.com/books/v1/volumes/{1}"),
    (r"semanticscholar\.org/paper/(?:[^/?#]+/)?([0-9a-f]{40})", "https://api.semanticscholar.org/graph/v1/paper/{1}?fields=title,abstract,year,venue,authors.name,externalIds,openAccessPdf,citationCount,tldr"),
    (r"shazam\.com/(?:[\w-]+/)*(?:song|track)/(\d+)", "https://itunes.apple.com/lookup?id={1}"),
    (r"openstreetmap\.org/(node|way|relation)/(\d+)", "https://api.openstreetmap.org/api/0.6/{1}/{2}.json"),
    (r"listenbrainz\.org/(artist|release|release-group)/([0-9a-f-]{36})", "https://musicbrainz.org/ws/2/{1}/{2}?fmt=json&inc=url-rels+tags"),
    (r"amazon\.[\w.]+/(?:[^/]+/)?(?:dp|gp/product)/(\d{9}[\dX])\b", "https://openlibrary.org/search.json?limit=3&isbn={1}"),
    (r"hal\.science/(hal-\d+)", "https://api.archives-ouvertes.fr/search/?wt=json&fl=title_s,authFullName_s,abstract_s,producedDate_s,fileMain_s,uri_s&q=halId_s:{1}"),
    (r"data\.gouv\.fr/(?:fr/)?datasets/([\w-]+)/?$", "https://www.data.gouv.fr/api/1/datasets/{1}/"),
    (r"crates\.io/crates/([\w-]+)", "https://crates.io/api/v1/crates/{1}"),
    (r"hub\.docker\.com/_/([\w.-]+)", "https://hub.docker.com/v2/repositories/library/{1}/"),
    (r"hub\.docker\.com/r/([\w.-]+)/([\w.-]+)", "https://hub.docker.com/v2/repositories/{1}/{2}/"),
    (r"huggingface\.co/datasets/([\w.-]+/[\w.-]+)", "https://huggingface.co/api/datasets/{1}"),
    (r"rubygems\.org/gems/([\w-]+)", "https://rubygems.org/api/v1/gems/{1}.json"),
]
DOI = re.compile(r"10\.\d{4,9}/[^\s?#&]+")
GONE = re.compile(r"domain (?:name )?(?:[\w.-]+ )?(?:is |may be )?(?:for sale|available)|domaine .{0,40}(?:est )?en vente|buy this domain|this domain is parked|(?:page|profile|file) (?:not found|introuvable|doesn.t exist|does not exist)|page non trouv|n.existe (?:pas|plus)|\b404\b.{0,20}(?:not found|error|erreur)|your search did not return any results|log into facebook|log in to (?:instagram|twitter|threads|x)\b|there are no posts\.\s", re.I)
OTHER_NAMES = [(r"//(?:www\.|new\.)?reddit\.com/", "//old.reddit.com/"), (r"//(?:www\.)?x\.com/", "//twitter.com/"), (r"//(?:www\.)?threads\.(?:net|com)/", "//www.threads.net/"), (r"//(?:www\.)?twitter\.com/", "//x.com/")]


def lost(url, final, text, title=""):
    """The site answers, and the page asked is gone: domain on sale, sent to another site, « not found »."""
    u, f = urlsplit(url), urlsplit(final or url)
    tail = lambda h: ".".join((h or "").split(":")[0].split(".")[-2:])
    away = tail(u.netloc) != tail(f.netloc) and len(u.path.strip("/")) > 1 and len(f.path.strip("/")) < 2
    return away or len(text) < 3000 and bool(GONE.search(title + "\n" + text[:1500])) or bool(re.match(r"\W*404\b", title))


def names(url):
    """The other addresses of the same page: an archive may know it under one only."""
    return [re.sub(p, r, url, count=1) for p, r in OTHER_NAMES if re.search(p, url)][:1]


async def key_door(b, url):
    """Official access that the person plugs in with a free key of their own. Without the key: nothing."""
    m = re.search(r"reddit\.com/(r/\w+(?:/comments/\w+)?)", url)
    who, word = os.environ.get("REDDIT_ID"), os.environ.get("REDDIT_SECRET")
    if m and who and word:
        r = await b.http.post("https://www.reddit.com/api/v1/access_token", data={"grant_type": "client_credentials"}, auth=(who, word))
        r = await b.get(f"https://oauth.reddit.com/{m[1]}?limit=50&raw_json=1", headers={"Authorization": "bearer " + r.json()["access_token"]})
        posts = []

        def walk(o):
            for x in o if isinstance(o, list) else [o]:
                d = x.get("data", {}) if isinstance(x, dict) else {}
                if d.get("title") or d.get("body"):
                    posts.append({k: d[k] for k in ("title", "author", "score", "num_comments", "selftext", "body", "permalink") if d.get(k)})
                if d.get("children"):
                    walk(d["children"])
                if isinstance(d.get("replies"), dict):
                    walk(d["replies"])
        walk(r.json())
        return {"api": "https://oauth.reddit.com/" + m[1], "data": posts} if posts else None


async def embed(b, url):
    """The player that a service hands to every site holds the titles in its data."""
    m = re.search(r"open\.spotify\.com/(?:intl-\w+/)?(album|artist|track|playlist|show|episode)/(\w{22})", url)
    if not m:
        return None
    u = f"https://open.spotify.com/embed/{m[1]}/{m[2]}"
    r = await b.get(u)
    text = state.read(r.text) if r.status_code == 200 else ""
    return {"title": "", "text": text, "way": "official player, " + u, "kind": "page"} if text else None


async def results(b, url, rss):
    """A page of results: the engine's own feed or its page without script; the source of each rank is named."""
    u = urlsplit(url)
    q = next((v for k, v in parse_qsl(u.query) if k in ("q", "query")), "")
    if not q or not re.search(r"(?:^|\.)(bing\.com|duckduckgo\.com)$", u.netloc) or u.path not in ("/", "/search", "/html/", ""):
        return None
    if "bing" in u.netloc:
        r = await b.get(f"https://www.bing.com/search?format=rss&count=30&q={quote_plus(q)}")
        rows = [{"rank": i, "title": x["title"], "url": x["url"], "text": x["text"]} for i, x in enumerate(rss(r.content), 1)] if r.status_code == 200 else []
        way = "ranks of Bing, its own feed"
    else:
        r = await b.get(f"https://html.duckduckgo.com/html/?q={quote_plus(q)}")
        rows = []
        for a, t, s in re.findall(r'class="result__a"[^>]*href="([^"]+)"[^>]*>(.*?)</a>.*?class="result__snippet"[^>]*>(.*?)</a>', r.text if r.status_code == 200 else "", re.S):
            m = re.search(r"uddg=([^&]+)", a)
            rows.append({"rank": len(rows) + 1, "title": re.sub("<[^>]+>", "", t), "url": unquote(m[1]) if m else a, "text": re.sub("<[^>]+>", "", s)})
        way = "ranks of DuckDuckGo, its page without script"
    return {"title": q, "records": rows, "text": "\n".join(f"{x['rank']}. [{x['title']}]({x['url']}) {x['text']}" for x in rows), "way": way, "kind": "page"} if rows else None


ENGINE = re.compile(r"(?:^|\.)(?:google\.[a-z.]+|duckduckgo\.com|search\.brave\.com|mojeek\.com|qwant\.com|ecosia\.org|startpage\.com|yandex\.\w+|search\.yahoo\.com)$")


async def elsewhere_asked(b, url, sure=False):
    """An engine that receives people only: the same question to the open engines, each rank under the name of its engine."""
    u = urlsplit(url)
    q = next((v for k, v in parse_qsl(u.query) if k in ("q", "query", "text", "p")), "")
    if not q or not (ENGINE.search(u.netloc) if sure else re.search(r"(?:^|\.)(?:google\.[a-z.]+|duckduckgo\.com|bing\.com|startpage\.com)$", u.netloc)) or re.search(r"^(?:news|scholar|books|trends|maps)\.", u.netloc):
        return None
    s = await b.search(q, ("web",))
    if not s["results"]:
        return None
    return {"title": q, "kind": "subject", "way": f"{u.netloc} receives people only; the same question to the open engines, ranks named",
            "records": [{"title": x["title"], "url": x["url"], "ranks": ", ".join(f"{k} {n}" for k, n in x["ranks"].items()), "text": x["text"]} for x in s["results"]],
            "text": "\n".join(f"- [{x['title']}]({x['url']}) ({', '.join(f'{k} {n}' for k, n in x['ranks'].items())}) {x['text']}" for x in s["results"])}


async def doi(b, url):
    """The DOI of an article, read in its address, or asked to Crossref for the houses that number otherwise."""
    u = unquote(url)
    m = DOI.search(u)
    if m:
        return re.sub(r"/(?:full(?:text)?|pdf|abstract|epdf|references)$|\.pdf$|v\d+$", "", m[0].rstrip("/.)"))
    m = re.search(r"nature\.com/articles/([\w.-]+)", u)
    if m:
        return "10.1038/" + m[1]
    m = re.search(r"jstor\.org/stable/(\d+)", u)
    if m:
        return "10.2307/" + m[1]
    m = re.search(r"/(?:pii/|PII|fulltext/)(S[\dX()-]{15,24})", u)
    if m:
        for x in (re.sub(r"[()-]", "", m[1]), m[1]):
            r = await b.get(f"https://api.crossref.org/works?rows=1&select=DOI&filter=alternative-id:{quote(x)}")
            it = r.json()["message"]["items"] if r.status_code == 200 else []
            if it:
                return it[0]["DOI"]
    return ""


async def article(b, url, pdf):
    """The whole text of an article in an open version: archive of the author, HAL, arXiv, PubMed Central, open journal."""
    d = await doi(b, url)
    if not d:
        return None
    places, about = [], {}

    async def openalex():
        r = await b.get(f"https://api.openalex.org/works/doi:{quote(d, safe='/')}")
        if r.status_code == 200:
            x = r.json()
            about.update(title=x.get("title") or "", year=x.get("publication_year"), by=", ".join(a["author"]["display_name"] for a in x.get("authorships", [])[:8]))
            inv = x.get("abstract_inverted_index") or {}
            about["abstract"] = " ".join(w for _, w in sorted((i, w) for w, ii in inv.items() for i in ii))
            for l in [x.get("best_oa_location")] + x.get("locations", []):
                if l and l.get("is_oa"):
                    places.extend(y for y in (l.get("pdf_url"), l.get("landing_page_url")) if y)

    async def europe():
        r = await b.get(f"https://www.ebi.ac.uk/europepmc/webservices/rest/search?format=json&resultType=core&query=DOI:{quote(d, safe='')}")
        for x in r.json().get("resultList", {}).get("result", [])[:1] if r.status_code == 200 else []:
            about.setdefault("title", x.get("title"))
            about["abstract"] = about.get("abstract") or x.get("abstractText") or ""
            if x.get("pmcid") and x.get("isOpenAccess") == "Y":
                places.insert(0, f"https://www.ebi.ac.uk/europepmc/webservices/rest/{x['pmcid']}/fullTextXML")
    await asyncio.gather(openalex(), europe(), return_exceptions=True)
    bare = urlsplit(url).netloc
    places = [p for p in dict.fromkeys(places) if urlsplit(p).netloc != bare][:5]

    async def whole(p):
        r = await b.get(p, limit=40_000_000)
        if r.status_code != 200:
            return None
        if r.content[:5] == b"%PDF-":
            text = (await b.cpu(pdf, r.content))[1]
        elif p.endswith("fullTextXML"):
            text = re.sub(r"[ \t]+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"</(?:p|title|sec)>", "\n\n", r.text)))
        else:
            text = (await b.cpu(b.extract, r.text, p))["text"]
        words = [w for w in re.findall(r"\w{5,}", (about.get("title") or "").lower())][:6]
        return (p, text) if len(text) > 6000 and sum(w in text.lower() for w in words) >= .7 * len(words) else None
    best = None
    for f in asyncio.as_completed([asyncio.ensure_future(asyncio.wait_for(whole(p), 25)) for p in places]):
        try:
            best = await f
        except Exception:
            continue
        if best:
            break
    head = f"{about.get('title') or ''}\n{about.get('by') or ''} {about.get('year') or ''}\nhttps://doi.org/{d}\n\n{about.get('abstract') or ''}"
    if best:
        return {"title": about.get("title") or "", "text": head + "\n\n" + best[1], "way": "open version of the article, " + best[0], "kind": "copy"}
    return {"title": about.get("title") or "", "text": head + "\n\nWhole text: zero open version in OpenAlex and Europe PMC.", "way": "record of the article, OpenAlex", "kind": "record"} if about.get("title") else None
