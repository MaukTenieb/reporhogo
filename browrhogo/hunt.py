"""The hunt: a task stops, BrowRhogo searches forges, forums and open data for those who solved it, tries their
solutions one after the other, and keeps the one that works for the next time."""
import asyncio, html, json, math, re, time
from urllib.parse import quote, quote_plus, urlsplit

# Relays that fetch a closed page in someone's place, and tools that fool a human check, stay out.
OUT = re.compile(r"jina\.ai|allorigins|corsproxy|cors-anywhere|codetabs|scraperapi|zenrows|scrapingbee|scrapfly|brightdata|oxylabs|crawlbase|"
                 r"webcache|12ft|removepaywall|flaresolverr|captcha|localhost|127\.0|example\.(com|org)|shields\.io|badge|"
                 r"\.(png|jpe?g|gif|svg|css|woff2?|ico|mp4|zip|exe|dmg)(\?|$)", re.I)
# A trial reads. An address that writes, sends or signs in stays out, and so do chat links stuffed with a prompt.
ACTS = re.compile(r"/(bot[^/]*/)?(?:(?:send|delete|create|update|upload|submit|remove|edit)\w*|post|login|logout|signin|signup|register|vote|subscribe|unsubscribe|webhooks?)(?:[/?]|$)|"
                  r"telegram\.org|grok\.com|gemini\.google|claude\.ai|chatgpt\.com|perplexity\.ai|token=|api_?key=|/issues/|/pull/|readthedocs|/docs?/", re.I)
# A key left in a source belongs to someone: the address that bears it stays out.
KEYED = re.compile(r"(key|token|secret|auth|appid|app_id|client_id|sig|signature|session|password)=(?![{$<%])[\w%.-]{6,}|//[^/@\s]+:[^/@\s]+@", re.I)
GOOD = re.compile(r"\bapi\b|/api|feed|rss|atom|\.json|json|dump|export|opendata|open-data|/data/|cdn\.|raw\.|\.csv|\.xml|graphql|oembed|sitemap", re.I)
URL = re.compile(r"https?://[^\s\"'`<>|\\)\]]+(?:<\w+>[^\s\"'`<>|\\)\]]*)*")
SHAPES = [re.compile(p) for p in (r"[A-Z]{4,}\d{6,}", r"(?<![A-Za-z\d])[a-zA-Z]{2}\d{6,}", r"(?<![A-Za-z\d])OL\d+[A-Z]", r"[0-9a-f]{8}-[0-9a-f-]{27}", r"(?<![A-Za-z\d])\d{5,}")]
HOLE = re.compile(r"\{\{?\s*[\w.\-]+\s*\}?\}|\$\{?\w+\}?|<[\w-]+>|(?<=/):[a-zA-Z_]\w*|%s|\bYOUR_\w+")
DULL = {"www", "com", "org", "net", "html", "htm", "php", "aspx", "artist", "article", "articles", "page", "pages", "item", "items", "user", "users", "codes", "texte", "texte_lc", "index", "search", "en", "fr", "r", "wiki", "id", "posts", "post", "release", "label", "view", "show", "cgi-bin", "ea.cgi", "title.cgi", "title", "name", "book", "film", "movie", "album", "song", "master", "auteur", "author", "director", "actor", "city", "hotel", "product", "publication", "project", "artists", "topic", "archive", "stable", "art", "collection", "object", "objects", "band", "bands", "boardgame", "game", "questions", "tagged", "works", "music", "what", "livres", "videos", "video", "watch"}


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


RAW = {"gitea": "/raw/branch/{}/README.md", "gitlab": "/-/raw/HEAD/README.md", "gitee": "/raw/{}/README.md"}
GITEA = ("codeberg.org", "code.forgejo.org", "gitea.com", "git.disroot.org", "notabug.org", "opendev.org", "try.gogs.io")
GITLAB = ("gitlab.com", "foss.heptapod.net", "gitgud.io", "framagit.org")
row = lambda name, url, about, stars, readme, fresh="", licence="", issues=0: {"name": name or "", "url": url, "about": about or "", "stars": stars or 0, "readme": readme, "fresh": (fresh or "")[:10], "licence": (licence or "")[:40], "issues": issues}


def worth(r):
    """Fresh, licensed, followed, with tickets that live: the order in which the projects get read."""
    age = (time.time() - time.mktime(time.strptime(r["fresh"], "%Y-%m-%d"))) / 86400 if re.fullmatch(r"\d{4}-\d\d-\d\d", r.get("fresh") or "") else 900
    return math.log10(1 + r["stars"]) + (2 if age < 120 else 1 if age < 400 else 0) + .5 * bool(r.get("licence")) + .3 * (0 < (r.get("issues") or 0) < 400)


# Each launch takes the next round of words, and leaves aside the addresses that it already tried.
ROUNDS = [("{}", "{} api", "{} scraper", "{} data", "{} archive", "{} json", "{} client"),
          ("{} dataset", "{} dump", "{} crawler", "{} rss", "{} export", "{} downloader"),
          ("{} 爬虫", "{} парсер", "{} スクレイピング", "{} extracteur", "{} raspador", "{} 크롤러"),
          ("{} unofficial", "{} mirror", "{} open data", "{} backup", "{} reverse engineering", "awesome {}")]


FORGE = re.compile(r"https?://((?:www\.)?(?:github\.com|gitlab\.com|codeberg\.org|bitbucket\.org|gitee\.com|gitcode\.com|framagit\.org|git\.sr\.ht|sourceforge\.net/projects|notabug\.org|gitea\.com|salsa\.debian\.org|gitlab\.[\w.]+|git\.[\w.]+))/([\w.~-]+(?:/[\w.-]+)?)")


def sources(q):
    """The forges of Reporhogo that answer without a key, and Software Heritage for all the others."""
    u, p = quote_plus(q), quote(q, safe="")
    yield "GitHub", f"https://api.github.com/search/repositories?q={u}&sort=stars&per_page=40", lambda d: [
        row(x["full_name"], x["html_url"], x["description"], x["stargazers_count"], f"https://raw.githubusercontent.com/{x['full_name']}/HEAD/README.md", x.get("pushed_at"), (x.get("license") or {}).get("spdx_id"), x.get("open_issues_count")) for x in d["items"] if not x.get("archived")]
    yield "npm", f"https://registry.npmjs.org/-/v1/search?text={u}&size=8", lambda d: [
        row("npm " + x["package"]["name"], x["package"]["links"]["npm"], x["package"].get("description"), 0, "https://registry.npmjs.org/" + x["package"]["name"]) for x in d["objects"]]
    yield "Docker Hub", f"https://hub.docker.com/v2/search/repositories/?query={u}&page_size=10", lambda d: [
        row("docker " + x["repo_name"], "https://hub.docker.com/r/" + x["repo_name"], x.get("short_description"), x.get("star_count"), f"https://hub.docker.com/v2/repositories/{x['repo_name']}/") for x in d["results"] if "/" in x["repo_name"]]
    yield "Hugging Face", f"https://huggingface.co/api/datasets?search={u}&limit=10&sort=downloads&direction=-1", lambda d: [
        row("dataset " + x["id"], "https://huggingface.co/datasets/" + x["id"], "dataset " + " ".join(x.get("tags", []))[:200], x.get("likes"), f"https://huggingface.co/datasets/{x['id']}/raw/main/README.md", x.get("lastModified") or "") for x in d]
    if " " not in q:
        for n in (q, q + "-api", q + "-scraper", q + "-client", "py" + q, q + "py"):
            yield "PyPI " + n, f"https://pypi.org/pypi/{quote(n.lower(), safe='')}/json", lambda d: [
                row("pypi " + d["info"]["name"], next((v for v in (d["info"].get("project_urls") or {}).values() if re.match(r"https://github\.com/[\w.-]+/[\w.-]+/?$", v)), d["info"]["package_url"]), d["info"]["summary"], 0, d["info"]["package_url"].rstrip("/").replace("/project/", "/pypi/") + "/json",
                    max((f["upload_time"] for f in d.get("urls", [])), default=""), d["info"].get("license_expression") or d["info"].get("license") or "")]
    for h in GITLAB:
        yield h, f"https://{h}/api/v4/projects?search={u}&order_by=last_activity_at&simple=true&per_page=8", lambda d: [
            row(x["path_with_namespace"], x["web_url"], x["description"], x["star_count"], x["web_url"] + RAW["gitlab"]) for x in d]
    for h in GITEA:
        yield h, f"https://{h}/api/v1/repos/search?q={u}&sort=stars&order=desc&limit=8", lambda d, h=h: [
            row(x["full_name"], x.get("html_url") or f"https://{h}/{x['full_name']}", x["description"], x["stars_count"], (x.get("html_url") or f"https://{h}/{x['full_name']}") + RAW["gitea"].format(x.get("default_branch") or "master")) for x in d["data"]]
    yield "Gitee", f"https://gitee.com/api/v5/search/repositories?q={u}&per_page=8", lambda d: [
        row(x["full_name"], x["html_url"], x["description"], x["stargazers_count"], x["html_url"].removesuffix(".git") + RAW["gitee"].format(x.get("default_branch") or "master")) for x in d]
    yield "Pagure", f"https://pagure.io/api/0/projects?pattern=*{p}*&per_page=8&short=true", lambda d: [
        row(x["fullname"], "https://pagure.io/" + x["fullname"], x["description"], 0, "https://pagure.io/" + x["fullname"]) for x in d["projects"]]
    yield "Launchpad", f"https://api.launchpad.net/1.0/projects?ws.op=search&text={u}&ws.size=8", lambda d: [
        row(x["name"], x["web_link"], x["summary"], 0, x["web_link"]) for x in d["entries"]]
    yield "Radicle", "https://seed.radicle.garden/api/v1/repos?show=all&perPage=500", lambda d: [
        row(y.get("name"), "https://app.radicle.xyz/nodes/seed.radicle.garden/" + x["rid"], y.get("description"), 0, f"https://seed.radicle.garden/api/v1/repos/{x['rid']}/readme/{x.get('payloads', {}).get('xyz.radicle.project', {}).get('meta', {}).get('head', '')}")
        for x in d for y in [x.get("payloads", {}).get("xyz.radicle.project", {}).get("data", {})] if q.split()[0].lower() in (str(y.get("name")) + str(y.get("description"))).lower()]
    yield "Software Heritage", f"https://archive.softwareheritage.org/api/1/origin/search/{p}/?limit=60&with_visit=true", lambda d: [
        row(urlsplit(x["url"]).netloc + urlsplit(x["url"]).path.rstrip("/"), x["url"], "", 0, x["url"]) for x in d if not re.search(r"//(www\.)?(github\.com|gitlab\.com|codeberg\.org|gitee\.com|registry\.npmjs|pypi\.org)", x["url"])][:10]


async def brief(job, seconds, nothing=""):
    """A slow source gives what it can in its time, and holds back none of the others."""
    try:
        return await asyncio.wait_for(job, seconds)
    except Exception:
        return nothing


async def forges(b, queries, log=None):
    """The repositories that treat the same matter, in every forge at once. The large ones get every question, the small ones the name."""
    async def one(name, u, f):
        try:
            if name == "GitHub":
                await b.turn("github search", 9)
            r = await asyncio.wait_for(b.get(u, tries=1), 9)
            got = f(r.json()) if r.status_code == 200 else []
            if log is not None:
                log[name] = max(log.get(name, 0), len(got)) if r.status_code == 200 else log.get(name, f"HTTP {r.status_code}")
            return got
        except Exception as e:
            if log is not None:
                log.setdefault(name, type(e).__name__)
            return []
    # An anonymous visitor has ten searches a minute at GitHub: one wide question serves better than seven narrow ones.
    asks = {(n, u): f for i, q in enumerate(queries) for n, u, f in sources(q) if i == 0 or (n in ("npm", "gitlab.com") and i < 3)}
    async def engines():
        """The forges without an open search, or with a door of their own, read through the open engines."""
        got = await asyncio.gather(*(b.search(q, ("web", "code"), True) for q in (f"{queries[0]} api client repository source code", f"{queries[0]} scraper git codeberg sourceforge gitee framagit sourcehut")), return_exceptions=True)
        rows = []
        for x in (x for g in got if isinstance(g, dict) for x in g["results"]):
            m = FORGE.match(x["url"])
            if m:
                rows.append(row(m[2].strip("/"), m[0], x["text"][:300], 0, f"https://raw.githubusercontent.com/{m[2]}/HEAD/README.md" if "github.com" in m[1] else m[0]))
        if log is not None:
            log["open engines"] = len(rows)
        return rows
    seen, out = set(), []
    for rows in await asyncio.gather(brief(engines(), 40, []), *(one(n, u, f) for (n, u), f in asks.items())):
        for x in rows:
            if x["url"] not in seen:
                seen.add(x["url"])
                out.append(x)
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
        await b.turn("github search", 9)
        r = await b.get(f"https://api.github.com/search/issues?q={quote_plus(q + ' comments:>1')}&per_page=6", tries=1)
        out.extend({"name": i["title"], "url": i["html_url"], "text": i.get("body") or ""} for i in r.json().get("items", []))

    async def web(q):
        s = await b.search(q, ("web", "code", "social"))
        out.extend({"name": e["title"], "url": e["url"], "text": e["text"]} for e in s["results"][:10])
    await asyncio.gather(*(stack(q) for q in queries), issues(queries[0]), *(brief(web(q), 40) for q in queries), return_exceptions=True)
    return list({x["url"]: x for x in out}.values())


def paths(code):
    """Whole addresses out of a source: a constant that holds the root, and the paths that the program joins to it."""
    roots = list(dict.fromkeys(re.findall(r"[\"'`](https?://[\w.-]+(?:/[\w./-]*)?)[\"'`]", code)))[:6]
    tails = list(dict.fromkeys(x for x in re.findall(r"[\"'`](/?[\w-]+(?:/[\w${}.:<>-]+)*(?:\?[^\"'`\s]{2,120})?)[\"'`]", code) if "/" in x or "?" in x))
    tails = [t for t in tails if HOLE.search(t) or "?" in t][:40]
    return code + "\n" + "\n".join(f'"{r.rstrip("/")}/{t.lstrip("/")}"' for r in roots for t in tails)


async def solve(b, url, flat, closed):
    """A closed page -> addresses that give the same content, tested one by one."""
    t, name, (ids, names) = time.time(), brand(url), idents(url)
    keys = ids + names
    here = urlsplit(url).netloc
    told = {}
    past = b.hunts.setdefault(here, {"round": 0, "tried": {}})
    fresh = time.strftime("%Y-%m-%d", time.gmtime(time.time() - 30 * 86400))
    past["tried"] = {k: v for k, v in past["tried"].items() if v[:10] > fresh}
    asked = [w.format(name) for w in ROUNDS[past["round"] % len(ROUNDS)]]
    repos, talks = await asyncio.gather(
        forges(b, asked, told),
        forums(b, [f"{name} public api without key json endpoint", f"{name} open data dump rss feed", f"{name} 403 alternative api"]))
    low = name.lower()
    repos = [r for r in repos if low in (r["name"] + r["about"]).lower()]
    useful = lambda r: bool(re.search(r"\bapi|data|json|archive|dump|client|wrapper|extract|crawl|scrap|feed|rss", r["name"] + " " + r["about"], re.I))
    repos = [r for r in repos if low in r["name"].lower() or useful(r)]
    repos.sort(key=lambda r: (-(low in r["name"].lower()) - useful(r), -worth(r)))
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

    async def code(r):
        """The addresses a program calls stand in its source, seldom in its manual."""
        if "raw.githubusercontent" not in r["readme"]:
            return ""
        try:
            base = f"https://cdn.jsdelivr.net/gh/{r['name']}"
            v = (await b.get(f"https://data.jsdelivr.com/v1/packages/gh/{r['name']}/resolved", tries=1)).json().get("version")
            tag = v or r["readme"].split("/")[5] if v else "HEAD"
            if not v:
                for tag in ("main", "master"):
                    x = await b.get(f"https://data.jsdelivr.com/v1/packages/gh/{r['name']}@{tag}?structure=flat", tries=1)
                    if x.status_code == 200:
                        break
            else:
                x = await b.get(f"https://data.jsdelivr.com/v1/packages/gh/{r['name']}@{tag}?structure=flat", tries=1)
            fs = [f["name"] for f in x.json().get("files", []) if re.search(r"\.(py|js|ts|mjs|go|rb|php|rs|kt|java|cs|dart)$", f["name"]) and 200 < f["size"] < 120000 and not re.search(r"test|spec|dist/|\.min\.|node_modules|vendor|example|migrations|locale", f["name"], re.I)]
            fs.sort(key=lambda f: (-len(re.findall(r"api|client|endpoint|const|request|fetch|http|url|config|service|" + re.escape(low), f, re.I)), f.count("/"), len(f)))
            return "\n".join(await asyncio.gather(*(text(f"{base}@{tag}{f}") for f in fs[:6])))
        except Exception:
            return ""

    async def page(x):
        d = await b.read(x["url"], hunt=False, last=False)
        return d["text"] + "\n" + "\n".join(h for _, h in d.get("links", []))
    readmes, pages = await asyncio.gather(asyncio.gather(*(text(r["readme"]) for r in repos[:16])),
                                          asyncio.gather(*(brief(page(x), 20) for x in about[:10])))
    extra, listed, sources_ = await asyncio.gather(asyncio.gather(*(manual(r, c) for r, c in zip(repos, readmes))), asyncio.gather(*(files(r) for r in repos[:24])),
                                                   asyncio.gather(*(brief(code(r), 30) for r in repos[:14])))
    extra = [e + "\n" + paths(c) for e, c in zip(extra, list(sources_) + [""] * len(extra))]
    direct = dict(x for l in listed for x in l)
    stock = [(r["url"], (c + "\n" + m).replace('\\"', '"')) for r, c, m in zip(repos, readmes, extra)] + [(x["url"], x["text"] + "\n" + (p if isinstance(p, str) else "")) for x, p in zip(about, pages)] + [(x["url"], x["text"]) for x in about[10:]]
    cand = {}
    for src, body in stock:
        # A package that ships data files: jsDelivr serves each of them.
        for pk in re.findall(r"registry\.npmjs\.org/((?:@[\w.-]+/)?[\w.-]+)", src) + re.findall(r"require\([\"']((?:@[\w.-]+/)?[\w.-]+/[\w./-]+\.json)[\"']\)", body):
            if pk.endswith(".json"):
                cand.setdefault("https://cdn.jsdelivr.net/npm/" + pk, src)
        for u in URL.findall(body):
            if len(u) < 220 and not OUT.search(u) and not KEYED.search(u) and not ACTS.search(u) and (GOOD.search(u) or HOLE.search(u)):
                # The site's name stands in the address, or in the lines around it.
                i = body.find(u)
                if low in u.lower() or low in body[max(0, i - 250):i + len(u) + 120].lower() or low in src.lower():
                    cand.setdefault(u, src)
    tests = {}
    for tpl, src in cand.items():
        for v in variants(tpl, ids, names):
            if v not in past["tried"] and urlsplit(v).netloc and v != url and "/github.com/" not in v and not ACTS.search(v):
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
    past["tried"].update({v: time.strftime("%Y-%m-%d ") + state for v, state, _ in log if state != "works"})
    past["tried"] = dict(list(past["tried"].items())[-400:])
    past["round"] += not any(state == "works" for _, state, _ in log)
    for v, state, body in log:
        if state == "works":
            tpl = v
            for i, k in enumerate(keys):
                tpl = tpl.replace(quote(k, safe=""), "{%d}" % i)
            wins.append({"address": v, "route": tpl, "source": tests[v][1], "size": len(body), "body": body})
    wins.sort(key=lambda w: ("{" not in w["route"], "json" not in w["address"] and "api" not in w["address"], -min(w["size"], 200000)))
    return {"ok": bool(wins), "forges": told, "wins": wins[:5], "tried": [{"address": v, "state": s} for v, s, _ in log], "repos": repos[:8],
            "talks": [{"name": x["name"], "url": x["url"]} for x in about[:8]], "round": past["round"], "seen": {"repositories": len(repos), "threads": len(about), "addresses": len(cand)}, "seconds": round(time.time() - t, 2)}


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
