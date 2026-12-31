"""The hunt: a task stops, BrowRhogo searches forges, forums and open data for those who solved it, tries their
solutions one after the other, and keeps the one that works for the next time."""
import asyncio, html, json, re, time
from urllib.parse import quote, quote_plus, urlsplit

# Relays that fetch a closed page in someone's place, and tools that fool a human check, stay out.
OUT = re.compile(r"jina\.ai|allorigins|corsproxy|cors-anywhere|codetabs|scraperapi|zenrows|scrapingbee|scrapfly|brightdata|oxylabs|crawlbase|"
                 r"webcache|12ft|removepaywall|flaresolverr|captcha|localhost|127\.0|example\.(com|org)|shields\.io|badge|"
                 r"\.(png|jpe?g|gif|svg|css|woff2?|ico|mp4|zip|exe|dmg)(\?|$)", re.I)
# A trial reads. An address that writes, sends or signs in stays out, and so do chat links stuffed with a prompt.
ACTS = re.compile(r"/(bot[^/]*/)?(?:(?:send|delete|create|update|upload|submit|remove|edit)\w*|post|login|logout|signin|signup|register|vote|subscribe|unsubscribe|webhooks?)(?:[/?]|$)|"
                  r"telegram\.org|grok\.com|gemini\.google|claude\.ai|chatgpt\.com|perplexity\.ai|token=|api_?key=|/issues/|/pull/|readthedocs|/docs?/", re.I)
GOOD = re.compile(r"\bapi\b|/api|feed|rss|atom|\.json|json|dump|export|opendata|open-data|/data/|cdn\.|raw\.|\.csv|\.xml|graphql|oembed|sitemap", re.I)
URL = re.compile(r"https?://[^\s\"'`<>|\\)\]]+(?:<\w+>[^\s\"'`<>|\\)\]]*)*")
SHAPES = [re.compile(p) for p in (r"[A-Z]{4,}\d{6,}", r"[0-9a-f]{8}-[0-9a-f-]{27}", r"(?<![A-Za-z\d])\d{5,}")]
HOLE = re.compile(r"\{\{?\s*[\w.\-]+\s*\}?\}|\$\{?\w+\}?|<[\w-]+>|(?<=/):[a-zA-Z_]\w*|%s|\bYOUR_\w+")
DULL = {"www", "com", "org", "net", "html", "htm", "php", "aspx", "artist", "article", "articles", "page", "pages", "item", "items", "user", "users", "codes", "texte", "texte_lc", "index", "search", "en", "fr", "r", "wiki", "id", "posts", "post", "release", "label", "view", "show"}


def brand(url):
    p = urlsplit(url).netloc.lower().removeprefix("www.").split(".")
    return p[-3] if len(p) > 2 and p[-2] in ("gouv", "co", "com", "ac", "gov", "org") else p[-2] if len(p) > 1 else p[0]


def idents(url):
    """What designates the target inside its address: identifiers first, names next."""
    path = urlsplit(url).path + "?" + urlsplit(url).query
    out = [m for s in SHAPES for m in s.findall(path)]
    names = [w for w in re.split(r"[/?&=]+", path) if len(w) > 1 and w.lower() not in DULL and w not in out and re.search(r"[A-Za-z]{2}", w)]
    return list(dict.fromkeys(out)), list(dict.fromkeys(n.lstrip("@") for n in names))


def proof(url):
    """The words that an answer about the target holds: the names of its address, or else its identifier."""
    ids, names = idents(url)
    w = [x.lower() for n in names for x in re.findall(r"[^\W\d_]{4,}", n) if x.lower() not in DULL]
    return w or [i.lower() for i in ids]


def variants(tpl, ids, names):
    """An address met in a README, fitted to the target."""
    tpl = html.unescape(tpl).rstrip(".,;:*_")
    keys = ids + names
    if not keys:
        return [] if HOLE.search(tpl) else [tpl]
    out = []
    for k in keys[:3]:
        if HOLE.search(tpl):
            out.append(HOLE.sub(quote(k, safe=""), tpl))
            continue
        for s in SHAPES:
            if s.fullmatch(k) and s.search(tpl):
                out.append(s.sub(k, tpl, count=1))
        m = re.search(r"(/r/|/@|/user/|/users/|/u/|subreddit=|username=|user=|name=|q=|query=)([\w.-]+)", tpl)
        if m and k in names:
            out.append(tpl[:m.start(2)] + quote(k, safe="") + tpl[m.end(2):])
    return list(dict.fromkeys(out))


async def forges(b, queries):
    """GitHub, GitLab, Codeberg, npm: the repositories that treat the same matter."""
    J = lambda r: r.json()
    asks = []
    for q in queries:
        u = quote_plus(q)
        asks += [(f"https://api.github.com/search/repositories?q={u}&sort=stars&per_page=8", lambda d: [(x["full_name"], x["html_url"], x["description"] or "", x["stargazers_count"], f"https://raw.githubusercontent.com/{x['full_name']}/HEAD/README.md") for x in d["items"]]),
                 (f"https://gitlab.com/api/v4/projects?search={u}&order_by=star_count&per_page=5", lambda d: [(x["path_with_namespace"], x["web_url"], x["description"] or "", x["star_count"], x["web_url"] + "/-/raw/HEAD/README.md") for x in d]),
                 (f"https://codeberg.org/api/v1/repos/search?q={u}&sort=stars&order=desc&limit=5", lambda d: [(x["full_name"], x["html_url"], x["description"] or "", x["stars_count"], x["html_url"] + "/raw/branch/" + x["default_branch"] + "/README.md") for x in d["data"]]),
                 (f"https://registry.npmjs.org/-/v1/search?text={u}&size=8", lambda d: [("npm " + x["package"]["name"], x["package"]["links"]["npm"], x["package"].get("description") or "", 0, "https://registry.npmjs.org/" + x["package"]["name"]) for x in d["objects"]])]

    async def one(u, f):
        try:
            r = await asyncio.wait_for(b.get(u, tries=1), 8)
            return f(J(r)) if r.status_code == 200 else []
        except Exception:
            return []
    seen, out = set(), []
    for rows in await asyncio.gather(*(one(*a) for a in asks)):
        for x in rows:
            if x[1] not in seen:
                seen.add(x[1])
                out.append(dict(zip(("name", "url", "about", "stars", "readme"), x)))
    return out


async def forums(b, queries):
    """Stack Overflow with its answers, GitHub issues, Hacker News, Lemmy, and the open web."""
    out = []

    async def stack(q):
        r = await b.get(f"https://api.stackexchange.com/2.3/search/advanced?site=stackoverflow&order=desc&sort=relevance&answers=1&pagesize=4&filter=withbody&q={quote_plus(q)}", tries=1)
        items = r.json().get("items", [])
        if items:
            a = await b.get("https://api.stackexchange.com/2.3/questions/" + ";".join(str(i["question_id"]) for i in items) + "/answers?site=stackoverflow&order=desc&sort=votes&filter=withbody", tries=1)
            by = {}
            for x in a.json().get("items", []):
                by.setdefault(x["question_id"], []).append(x["body"])
            out.extend({"name": html.unescape(i["title"]), "url": i["link"], "text": "\n".join(by.get(i["question_id"], [])[:3])} for i in items)

    async def issues(q):
        r = await b.get(f"https://api.github.com/search/issues?q={quote_plus(q + ' comments:>1')}&per_page=6", tries=1)
        out.extend({"name": i["title"], "url": i["html_url"], "text": i.get("body") or ""} for i in r.json().get("items", []))

    async def web(q):
        s = await b.search(q, ("web", "code", "social"))
        out.extend({"name": e["title"], "url": e["url"], "text": e["text"]} for e in s["results"][:10])
    await asyncio.gather(*(f(q) for q in queries for f in (stack, issues)), *(web(q) for q in queries), return_exceptions=True)
    return list({x["url"]: x for x in out}.values())


async def solve(b, url, flat, closed):
    """A closed page -> addresses that give the same content, tested one by one."""
    t, name, (ids, names) = time.time(), brand(url), idents(url)
    keys = ids + names
    here = urlsplit(url).netloc
    repos, talks = await asyncio.gather(
        forges(b, [name, f"{name} api", f"{name} data", f"{name} archive", f"{name} json"]),
        forums(b, [f"{name} public api without key json endpoint", f"{name} open data dump rss feed", f"{name} 403 alternative api"]))
    low = name.lower()
    repos = [r for r in repos if low in (r["name"] + r["about"]).lower()]
    useful = lambda r: bool(re.search(r"\bapi|data|json|archive|dump|client|wrapper|extract|crawl|scrap|feed|rss", r["name"] + " " + r["about"], re.I))
    repos = [r for r in repos if low in r["name"].lower() or useful(r)]
    repos.sort(key=lambda r: (-(low in r["name"].lower()) - useful(r), -r["stars"]))
    about = [x for x in talks if low in (x["name"] + x["text"] + x["url"]).lower()]

    async def text(u):
        try:
            r = await asyncio.wait_for(b.get(u, tries=1), 10)
            return r.text[:120000] if r.status_code == 200 else ""
        except Exception:
            return ""

    async def files(r):
        """The file list of a repository or a package: a file that bears the identifier of the target is the target."""
        pk = "npm/" + r["name"][4:] if r["name"].startswith("npm ") else "gh/" + r["name"] if "github.com" in r["url"] else ""
        if not pk or not ids:
            return []
        try:
            v = (await b.get(f"https://data.jsdelivr.com/v1/packages/{pk}/resolved", tries=1)).json().get("version") or "main"
            x = await asyncio.wait_for(b.get(f"https://data.jsdelivr.com/v1/packages/{pk}@{v}?structure=flat", tries=1), 12)
            return [(f"https://cdn.jsdelivr.net/{pk}@{v}{f['name']}", r["url"]) for f in x.json().get("files", []) if any(i in f["name"] for i in ids)][:4]
        except Exception:
            return []

    async def manual(r, t):
        """API pages that a README links to."""
        if "raw.githubusercontent" not in r["readme"]:
            return ""
        more = [m for m in re.findall(r"\]\(([^)#\s]*\.md)", t) if re.search("api|endpoint|usage", m, re.I)][:3]
        base = r["readme"].rsplit("/", 1)[0] + "/"
        return "\n".join(await asyncio.gather(*(text(base + m.split("/blob/")[-1].split("/", 1)[-1] if "/blob/" in m else base + m.lstrip("./")) for m in more if not m.startswith("http") or "/blob/" in m)))

    async def page(x):
        d = await b.read(x["url"], hunt=False)
        return d["text"] + "\n" + "\n".join(h for _, h in d.get("links", []))
    readmes, pages = await asyncio.gather(asyncio.gather(*(text(r["readme"]) for r in repos[:16])),
                                          asyncio.gather(*(page(x) for x in about[:10]), return_exceptions=True))
    extra, listed = await asyncio.gather(asyncio.gather(*(manual(r, c) for r, c in zip(repos, readmes))), asyncio.gather(*(files(r) for r in repos[:24])))
    direct = dict(x for l in listed for x in l)
    stock = [(r["url"], (c + "\n" + m).replace('\\"', '"')) for r, c, m in zip(repos, readmes, extra)] + [(x["url"], x["text"] + "\n" + (p if isinstance(p, str) else "")) for x, p in zip(about, pages)] + [(x["url"], x["text"]) for x in about[10:]]
    cand = {}
    for src, body in stock:
        # A package that ships data files: jsDelivr serves each of them.
        for pk in re.findall(r"registry\.npmjs\.org/((?:@[\w.-]+/)?[\w.-]+)", src) + re.findall(r"require\([\"']((?:@[\w.-]+/)?[\w.-]+/[\w./-]+\.json)[\"']\)", body):
            if pk.endswith(".json"):
                cand.setdefault("https://cdn.jsdelivr.net/npm/" + pk, src)
        for u in URL.findall(body):
            if len(u) < 220 and not OUT.search(u) and not ACTS.search(u) and (GOOD.search(u) or HOLE.search(u)):
                # The site's name stands in the address, or in the lines around it.
                i = body.find(u)
                if low in u.lower() or low in body[max(0, i - 250):i + len(u) + 120].lower() or low in src.lower():
                    cand.setdefault(u, src)
    tests = {}
    for tpl, src in cand.items():
        for v in variants(tpl, ids, names):
            if urlsplit(v).netloc and v != url and "/github.com/" not in v and not ACTS.search(v):
                tests.setdefault(v, (tpl, src))
    rank = sorted(tests, key=lambda v: (-sum(k.lower() in v.lower() for k in keys), -bool(GOOD.search(v)), urlsplit(v).netloc == here, len(v)))[:45]
    same = [v for v in rank if urlsplit(v).netloc == here][6:]      # six trials at most on the closed site itself
    rank = [v for v in rank if v not in same]
    tests.update({v: (v, src) for v, src in direct.items()})
    rank = list(direct) + [v for v in rank if v not in direct]
    words = proof(url)

    async def attempt(v):
        try:
            r = await asyncio.wait_for(b.get(v, tries=1, limit=80_000_000), 40)
        except Exception as e:
            return v, type(e).__name__, ""
        body = r.text if re.search("json|xml|csv|markdown|text/plain", r.headers.get("content-type", "")) else ""
        shut = closed(r.status_code, r.headers, body[:60000])
        if r.status_code != 200 or shut:
            return v, shut or f"HTTP {r.status_code}", ""
        hay = body.lower()
        # It works when the answer speaks of the target, beyond an echo of the address.
        hit = v in direct or all(hay.count(w) > v.lower().count(w) for w in words) if words else low in hay
        return v, "works" if len(body) > 400 and hit else "answers beside the target", body
    log = await asyncio.gather(*(attempt(v) for v in rank))
    wins = []
    for v, state, body in log:
        if state == "works":
            tpl = v
            for i, k in enumerate(keys):
                tpl = tpl.replace(quote(k, safe=""), "{%d}" % i)
            wins.append({"address": v, "route": tpl, "source": tests[v][1], "size": len(body), "body": body})
    wins.sort(key=lambda w: ("{" not in w["route"], "json" not in w["address"] and "api" not in w["address"], -min(w["size"], 200000)))
    return {"ok": bool(wins), "wins": wins[:5], "tried": [{"address": v, "state": s} for v, s, _ in log], "repos": repos[:8],
            "talks": [{"name": x["name"], "url": x["url"]} for x in about[:8]], "seen": {"repositories": len(repos), "threads": len(about), "addresses": len(cand)}, "seconds": round(time.time() - t, 2)}


INSTALL = re.compile(r"^\s*(?:[$>]\s*)?((?:pip3?|pipx|uv|uvx|npm|npx|pnpm|yarn|brew|go|cargo|docker|gem|apt|git clone|python3? -m)\s+[^\n`]{4,140})", re.M)


async def task(b, words, ask):
    """A task in plain words -> the tools that others wrote for it, with the command that their own page gives."""
    from mind import STOP, keywords, topic
    t = time.time()
    english = keywords(words)
    try:
        english = (await ask(b.http, "Turn a task into one short English keyword query for GitHub: the name of the service, the verb, the format. 2 to 5 words.", words,
                             {"type": "object", "additionalProperties": False, "required": ["query"], "properties": {"query": {"type": "string", "maxLength": 60}}}, 40))["query"]
    except Exception:
        pass
    w = [x for x in re.findall(r"[\w.+#-]{2,}", english) if x.lower() not in STOP]
    proper = [x for x in re.findall(r"\b[A-Z][\w.-]{2,}", " ".join(words.split()[1:])) if x.lower() not in STOP]
    key = next((x for x in proper if x.lower() in english.lower()), w[0] if w else words)
    rest = [x for x in w if x.lower() != key.lower()]
    # The forges join the words with AND: the long query first, then the service with one word at a time.
    qs = list(dict.fromkeys([" ".join(w)] + [f"{key} {x}" for x in rest[:4]]))
    repos, talks = await asyncio.gather(forges(b, qs), forums(b, [" ".join(w), f"{' '.join(w)} github tool", words]))
    known = {r["url"].lower().rstrip("/") for r in repos}
    for x in talks:
        m = re.match(r"https://github\.com/([\w.-]+/[\w.-]+)/?(?:$|#|\?|blob/|tree/)", x["url"])
        if m and f"https://github.com/{m[1]}".lower() not in known:
            known.add(f"https://github.com/{m[1]}".lower())
            repos.append({"name": m[1], "url": f"https://github.com/{m[1]}", "about": re.sub(r"\s+", " ", x["text"])[:200], "stars": 0, "readme": f"https://raw.githubusercontent.com/{m[1]}/HEAD/README.md"})
    want = {x.lower() for x in w}
    stem = lambda s: {x[:6] for x in re.findall(r"[a-z0-9]{3,}", s.lower())}
    score = lambda s: len({x[:6] for x in want} & stem(s))
    repos = [r for r in repos if key.lower() in (r["name"] + " " + r["about"]).lower()]
    repos.sort(key=lambda r: (-score(r["name"].replace("-", " ") + " " + r["about"]), -r["stars"]))

    async def readme(r):
        try:
            x = await asyncio.wait_for(b.get(r["readme"], tries=1), 10)
            return x.text if x.status_code == 200 else ""
        except Exception:
            return ""
    repos = repos[:14]
    for r, body in zip(repos, await asyncio.gather(*(readme(r) for r in repos))):
        r["fit"] = score(r["name"].replace("-", " ") + " " + r["about"]) + 0.5 * score(body[:6000])
        m = INSTALL.search(body)
        r["command"] = m[1].strip() if m else ""
    repos.sort(key=lambda r: (-r["fit"] - 0.5 * bool(r["command"]), -r["stars"]))
    talks = sorted((x for x in talks if key.lower() in (x["name"] + " " + x["text"]).lower() and "github.com" not in x["url"]), key=lambda x: -score(x["name"] + " " + x["text"]))[:6]
    return {"url": words, "ok": bool(repos), "way": "forges and forums, searched as: " + ", ".join(qs[:3]), "plan": [{"how": r["command"], "source": r["url"]} for r in repos[:4] if r["command"]],
            "repos": repos[:8], "talks": [{"name": x["name"], "url": x["url"]} for x in talks], "seconds": round(time.time() - t, 2)}
