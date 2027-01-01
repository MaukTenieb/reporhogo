#!/usr/bin/env python3
"""BrowRhogo: reads, searches, crawls, watches and operates web pages. Zero key, zero credit.

One order per line, in a file or on standard input:
  https://example.org                 read a page (several addresses on one line work too)
  some words                          search the web
  search[news,code,science,music,social] some words
  crawl https://example.org 30 [regex]
  records https://example.org/list    turn repeated blocks, tables and JSON-LD into rows
  watch https://example.org           compare with the previous reading
  shot https://example.org            picture of the page
  phone https://example.org           the same on a 390 x 844 touch screen
  look https://example.org            buttons, links and fields of the page
  goal https://example.org | words    reaches a goal by itself, then remembers the path
  osint https://closed.site/page      searches forges and forums for a way in, tries each, keeps the one that works
  osint a task in plain words         the tools and methods that others use for it
  ask a question                      changes words, engines and doors until two sites agree
  table 8 | subject | field, field    searches, reads, fills a table with its sources
  open https://example.org            start of a recipe; the steps follow, one per line,
                                      up to an empty line (see README.md)
Code under the MIT License. By Mauk Tenieb & Korhogo.
"""
import argparse, asyncio, hashlib, importlib, io, ipaddress, json, os, re, sys, time
from html import unescape
from pathlib import Path
from urllib.parse import parse_qsl, quote, quote_plus, urljoin, urlsplit, urldefrag


class Later:
    """A module that loads at its first use: a plain page costs the memory of a plain page."""
    def __init__(self, name):
        object.__setattr__(self, "_n", name)

    def __getattr__(self, k):
        return getattr(importlib.import_module(self._n), k)

    def __setattr__(self, k, v):
        setattr(importlib.import_module(self._n), k, v)


elsewhere, holders, chase, trial, kits, mind, state, study, work, csv, difflib, httpx, today, twins = map(Later, ("elsewhere", "holders", "hunt", "trial", "kits", "mind", "state", "study", "work", "csv", "difflib", "httpx", "live", "twins"))

UA = "Mozilla/5.0 (compatible; BrowRhogo/1.0; robot reading on behalf of a person; +https://github.com/MaukTenieb/reporhogo/tree/main/browrhogo)"
THIN = 400            # characters under which a page goes to Chrome
MAX_BYTES = 15_000_000
VERBS = ("read", "crawl", "records", "watch", "shot", "phone", "look", "goal", "open", "pdf", "assets")


# ---------- text extraction (runs in worker processes) ----------
def picked(html, url, css):
    from lxml import html as LH
    from lxml.cssselect import CSSSelector
    from markdownify import markdownify
    rows = []
    full = lambda t, e: clean(e.get("title")) if re.search(r"(\.\.\.|…)$", t) and len(clean(e.get("title"))) > len(t) else t
    for e in CSSSelector(css)(LH.document_fromstring(html.encode("utf-8", "replace"), parser=LH.HTMLParser(encoding="utf-8")))[:2000]:
        link = e.get("href") or e.get("src") or next((a.get("href") for a in e.iter("a") if a.get("href")), "")
        rows.append({"text": full(re.sub(r"\n{3,}", "\n\n", markdownify(LH.tostring(e, encoding="unicode", with_tail=False), strip=["img", "a"])).strip(), e) or clean(e.get("content") or e.get("alt")), "url": urljoin(url, link) if link else ""})
    return rows


def clean(s):
    return re.sub(r"\s+", " ", unescape(s or "")).strip()


def extract(html, url, slim=False):
    """HTML -> title, meta, markdown, links, JSON-LD. The article first, the whole page when the article is a small part of it."""
    from lxml import html as LH
    out = {"title": "", "text": "", "links": [], "jsonld": [], "meta": {}, "shell": False}
    try:
        tree = LH.document_fromstring(html.encode("utf-8", "replace"), parser=LH.HTMLParser(encoding="utf-8"))
    except Exception:
        return out
    out["title"] = clean(tree.findtext(".//title"))
    for m in tree.iter("meta"):
        k, v = m.get("property") or m.get("name"), m.get("content")
        if k and v and re.match(r"(og:|description|author|article:|date|music:|citation_(?:title|author|doi|publication_date|journal_title|pdf_url))", k, re.I):
            out["meta"][k.lower()] = (out["meta"][k.lower()] + "; " if k.lower() == "citation_author" and "citation_author" in out["meta"] else "") + clean(v)[:600]
    for s in tree.xpath("//script[@type='application/ld+json']"):
        try:
            out["jsonld"].append(json.loads(s.text or ""))
        except Exception:
            pass
    og = out["meta"].get("og:title", "")
    if og.lower().startswith(out["title"].lower()) and len(og) > len(out["title"]):
        out["title"] = og[:300]
    seen, full = set(), False
    for a in tree.iter("a"):
        h = (a.get("href") or "").strip()
        if not h or h.startswith(("#", "javascript:", "mailto:", "tel:")):
            continue
        try:
            h = urldefrag(urljoin(url, h))[0]
        except ValueError:
            continue
        whole_ = clean(a.get("title"))
        if whole_ and re.search(r"(\.\.\.|…)$", clean(a.text_content())) and len(whole_) > len(clean(a.text_content())) and not len(a):
            a.text, full = whole_, True
        if h.startswith("http") and h not in seen:
            seen.add(h)
            out["links"].append([clean(a.text_content())[:160], h])
    scripts, frames = len(tree.xpath("//script")), len(tree.xpath("//iframe|//frame|//object|//meta[translate(@http-equiv,'REFSH','refsh')='refresh']"))
    if full:
        html = LH.tostring(tree, encoding="unicode")
    body = tree.find("body")
    small = slim or body is None or len(re.sub(r"<(script|style|noscript|template|svg)\b.*?</\1>|<[^>]+>|\s+", " ", html, flags=re.S | re.I)) < THIN
    try:
        if small:
            raise ValueError("a page of a few lines")
        import trafilatura      # fifteen megabytes: only an article asks for it
        art = trafilatura.extract(html, url=url, output_format="markdown", include_links=False,
                                  include_tables=True, include_comments=False, favor_recall=True) or ""
    except Exception:
        art = ""
    for bad in tree.xpath("//script|//style|//noscript|//template|//svg|//iframe|//comment()"):
        try:
            bad.drop_tree()
        except Exception:
            pass
    whole = ""
    if body is not None:
        visible = clean(body.text_content())
        if len(art) < 0.45 * len(visible):
            for bad in body.xpath(".//nav|.//footer|.//form[not(.//table or .//h1 or .//h2 or .//h3 or .//article)]"):
                if len(clean(bad.text_content())) < 0.5 * len(visible):
                    bad.drop_tree()
            if small and not body.xpath(".//table|.//li|.//h2|.//pre"):
                whole = "\n\n".join(clean(t) for t in body.itertext() if clean(t))
            else:
                from markdownify import markdownify
                whole = markdownify(LH.tostring(body, encoding="unicode"), strip=["img", "a"], heading_style="ATX")
            whole = re.sub(r"\n\s*\n\s*\n+", "\n\n", whole).strip()
        out["shell"] = len(visible) < THIN and scripts > 0
        out["still"] = not scripts and not frames      # nothing on this page draws more text
        if len(visible) < THIN and len(art) < len(visible):
            # A short page is given whole, its fields included.
            asks = [clean(e.get("placeholder") or e.get("aria-label")) for e in body.iter("input", "textarea", "button", "select")]
            art, whole = "", "\n\n".join(dict.fromkeys(x for x in [clean(t) for t in body.itertext()] + asks if x))
    out["text"] = whole if len(whole) > len(art) else art
    by = out["meta"].get("citation_author", "")
    if by and by.split(";")[0].split(",")[0] not in out["text"]:
        out["text"] = f"Authors: {by}\n\n" + out["text"]
    return out


def given(html, url):
    """The text that a page holds as data for its script, or nothing."""
    title = clean((re.search(r"<title[^>]*>(.*?)</title>", html, re.S | re.I) or ["", ""])[1])
    name = re.sub(r"\s[-|–·].*$", "", title)
    # « TikTok » as the title of a video: the page tells its visitor nothing of the thing asked.
    if len(urlsplit(url).path.strip("/").split("/")) > 1 and re.sub(r"\W", "", name.lower()) in (chase.brand(url), ""):
        return None
    text = state.read(html, name)
    if len(text) < THIN:
        return None
    x = extract(html, url)
    return {**x, "shell": False, "text": (x["text"] + "\n\n" if len(x["text"]) > 80 else "") + text}


def records(html, url):
    """Tables, then the strongest family of repeated sibling blocks, as rows."""
    from lxml import html as LH
    try:
        tree = LH.document_fromstring(html.encode("utf-8", "replace"), parser=LH.HTMLParser(encoding="utf-8"))
    except Exception:
        return []
    for bad in tree.xpath("//script|//style|//noscript|//template"):
        bad.drop_tree()
    best, score = [], 0
    for t in tree.iter("table"):
        if t.xpath(".//table"):
            continue        # a table around other tables draws the page
        rows = [[clean(c.text_content()) for c in r.xpath("./th|./td")] for r in t.iter("tr")]
        rows = [r for r in rows if any(r)]
        if len(rows) >= 3 and max(map(len, rows)) >= 2:
            head = rows[0]
            head = [h or f"c{i+1}" for i, h in enumerate(head)]
            got = [dict(zip(head + [f"c{i+1}" for i in range(len(head), len(r))], r)) for r in rows[1:]]
            s = sum(len(x) for r in rows for x in r)
            if s > score:
                best, score = got, s
    for p in tree.iter():
        if not isinstance(p.tag, str) or len(p) < 4 or p.tag in ("tr", "head", "select"):
            continue
        if p.tag in ("table", "tbody") and (p.xpath(".//th") or p.xpath("./tbody")):
            continue
        fam = {}
        for c in p:
            if isinstance(c.tag, str):
                fam.setdefault((c.tag, (c.get("class") or "").split(" ")[0]), []).append(c)
        for (tag, _), els in fam.items():
            if len(els) < 4 or tag in ("br", "option", "p", "span", "link", "meta"):
                continue
            if any(a.tag in ("nav", "footer", "header") for a in els[0].iterancestors()):
                continue
            size = [min(len(clean(e.text_content())), 600) for e in els]
            linked = sum(1 for e in els if e.xpath(".//a[@href]") or e.tag == "a") / len(els)
            s = sum(size) * (0.3 + linked)
            if s > score * 1.05 and sum(size) / len(els) > 12:
                rows = []
                for e in els:
                    links = e.xpath(".//a[@href]") or ([e] if e.tag == "a" else [])
                    head = e.xpath(".//h1|.//h2|.//h3|.//h4|.//h5")
                    named = [a for a in links if clean(a.text_content())]
                    lead = (head or named or [e])[0]
                    main = (lead.xpath(".//a[@href]") or named or links or [None])[0]
                    txt = clean(" ".join(e.itertext()))
                    row = {"title": clean((main.get("title") if main is not None else None) or lead.text_content())[:200]}
                    if main is not None:
                        row["url"] = urljoin(url, main.get("href"))
                    pr = re.search(r"[$€£¥]\s?N|N\s?(?:€|EUR|USD|GBP)".replace("N", r"\d{1,3}(?:[ .,\u202f\u00a0]?\d{3})*(?:[.,]\d{1,2})?(?!\d)"), txt)
                    if pr:
                        row["price"] = pr.group(0).strip()
                    tm = e.xpath(".//time/@datetime") or re.findall(r"\b\d{4}-\d\d-\d\d\b", txt)
                    if tm:
                        row["date"] = tm[0]
                    im = e.xpath(".//img/@src")
                    if im and not im[0].startswith("data:"):
                        row["image"] = urljoin(url, im[0])
                    row["text"] = txt[:500]
                    if row["title"] or row["text"]:
                        rows.append(row)
                if len(rows) >= 4:
                    best, score = rows, s
    return best


def pdf_text(data):
    from pypdf import PdfReader
    r = PdfReader(io.BytesIO(data))
    return clean((r.metadata or {}).get("/Title", "") or ""), "\n\n".join((p.extract_text() or "") for p in r.pages[:200])


def feed_rows(xml):
    """RSS and Atom -> rows."""
    import xml.etree.ElementTree as ET
    root = ET.fromstring(xml)
    rows = []
    for it in root.iter():
        if it.tag.split("}")[-1] not in ("item", "entry"):
            continue
        r = {}
        for c in it:
            k = c.tag.split("}")[-1]
            if k == "link":
                r.setdefault("url", (c.get("href") or c.text or "").strip())
            elif k in ("title", "description", "summary", "pubDate", "published", "updated", "source"):
                r[k] = clean(re.sub("<[^>]+>", " ", unescape("".join(c.itertext()))))[:400]
        rows.append({"title": r.get("title", ""), "url": r.get("url", ""),
                     "date": r.get("pubDate") or r.get("published") or r.get("updated") or "",
                     "text": r.get("description") or r.get("summary") or ""})
    return rows


# ---------- closed doors ----------
def closed(status, headers, html):
    """Names the door a site closes: human check, sign-in, refusal. BrowRhogo stops there."""
    low = html[:60000].lower()
    small = len(re.sub(r"<script.*?</script>|<style.*?</style>|<[^>]+>|\s+", " ", low, flags=re.S)) < 3000
    if headers.get("cf-mitigated") == "challenge" or re.search(r"<title>[^<]*(captcha|robot check)", low) or (small and re.search(
            r"captcha-delivery|px-captcha|_incapsula_|awswaf|cf-turnstile|challenge-platform|g-recaptcha|h-captcha|"
            r"just a moment\.\.\.|javascript is disabled in your browser|a required part of this site couldn|verify you are (a )?human|are you a robot|not a bot|unusual traffic|anubis_|(security )?firewall has (flagged|blocked)|you have been blocked|performing security verif|verifying your browser|automated check to get rid of|attention required! \| cloudflare|"
            r"un instant…|vérifi\w+ que vous êtes (un )?humain", low)):
        return "human check"
    if status == 401 or status == 407:
        return "sign-in"
    if status == 402:
        return "payment"
    if status == 403:
        return "refused (403)"
    if status == 429:
        return "too many requests (429)"
    if status == 451:
        return "legal block (451)"
    return ""


def signin(url, html):
    path = urlsplit(url).path.lower()
    return bool(re.search(r"/(login|signin|sign-in|log-in|connexion|accounts/login|authwall)\b", path)) and "password" in html.lower()


def public_host(url):
    u = urlsplit(url)
    if u.scheme not in ("http", "https") or not u.hostname:
        return False
    if os.environ.get("BROW_LOCAL"):
        return True
    h = u.hostname
    if h == "localhost" or h.endswith((".local", ".internal", ".localhost")):
        return False
    try:
        return ipaddress.ip_address(h).is_global
    except ValueError:
        return True


def knock(url):
    """One page asked with the standard library alone: the weight of a plain page, no more."""
    import urllib.error
    import urllib.request
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8", "Accept-Language": "fr,en;q=0.8"}), timeout=12) as r:
            return r.status, r.headers, r.read(MAX_BYTES), r.url
    except urllib.error.HTTPError as e:
        return e.code, e.headers, e.read(MAX_BYTES), e.url
    except Exception:
        return None


# ---------- official public doors of services ----------
OEMBED = [
    (r"(youtube\.com/(watch|shorts|playlist)|youtu\.be/)", "https://www.youtube.com/oembed?format=json&url={u}"),
    (r"vimeo\.com/\d", "https://vimeo.com/api/oembed.json?url={u}"),
    (r"open\.spotify\.com/", "https://open.spotify.com/oembed?url={u}"),
    (r"soundcloud\.com/", "https://soundcloud.com/oembed?format=json&url={u}"),
    (r"tiktok\.com/@[^/]+/video/", "https://www.tiktok.com/oembed?url={u}"),
    (r"(twitter|x)\.com/[^/]+/status/", "https://publish.twitter.com/oembed?omit_script=1&url={u}"),
    (r"flickr\.com/photos/", "https://www.flickr.com/services/oembed/?format=json&url={u}"),
    (r"reddit\.com/r/[^/]+/comments/", "https://www.reddit.com/oembed?url={u}"),
    (r"dailymotion\.com/video/", "https://www.dailymotion.com/services/oembed?format=json&url={u}"),
    (r"deviantart\.com/", "https://backend.deviantart.com/oembed?url={u}"),
]
DOORS = [
    (r"bsky\.app/profile/([^/?#]+)/?$", "https://public.api.bsky.app/xrpc/app.bsky.feed.getAuthorFeed?limit=30&actor={1}"),
    (r"bsky\.app/profile/([^/?#]+)/post/(\w+)", "https://public.api.bsky.app/xrpc/app.bsky.feed.getPostThread?uri=at://{1}/app.bsky.feed.post/{2}"),
    (r"news\.ycombinator\.com/item\?id=(\d+)", "https://hn.algolia.com/api/v1/items/{1}"),
    (r"//github\.com/([^/?#]+)/([^/?#]+)/?$", "https://api.github.com/repos/{1}/{2}"),
    (r"stackoverflow\.com/questions/(\d+)", "https://api.stackexchange.com/2.3/questions/{1}/answers?site=stackoverflow&order=desc&sort=votes&filter=withbody"),
    (r"archive\.org/details/([^/?#]+)", "https://archive.org/metadata/{1}"),
    (r"musicbrainz\.org/(artist|release|release-group|recording|label|work)/([0-9a-f-]{36})", "https://musicbrainz.org/ws/2/{1}/{2}?fmt=json&inc=url-rels+tags"),
    (r"(discogs\.com/)(?:\w\w/)?((?:release|master|artist|label)/\d+)", "https://musicbrainz.org/ws/2/url?fmt=json&inc=artist-rels+release-rels+release-group-rels+label-rels&resource=https://www.{1}{2}"),
    (r"reddit\.com/r/(\w+)/?$", "https://arctic-shift.photon-reddit.com/api/posts/search?limit=25&subreddit={1}"),
    (r"reddit\.com/r/\w+/comments/(\w+)", "https://arctic-shift.photon-reddit.com/api/comments/tree?limit=100&link_id={1}"),
    (r"deezer\.com/(?:\w\w/)?(artist|album|track|playlist)/(\d+)", "https://api.deezer.com/{1}/{2}"),
    (r"(?:music|podcasts|apps|books)\.apple\.com/.*?/(?:id)?(\d{6,})", "https://itunes.apple.com/lookup?id={1}"),
    (r"wikidata\.org/wiki/(Q\d+)", "https://www.wikidata.org/wiki/Special:EntityData/{1}.json"),
    (r"metmuseum\.org/art/collection/search/(\d+)", "https://collectionapi.metmuseum.org/public/collection/v1/objects/{1}"),
    (r"openlibrary\.org/(works|books|authors)/(OL\w+)", "https://openlibrary.org/{1}/{2}.json"),
    (r"(superuser|serverfault|askubuntu|mathoverflow)\.(?:com|net)/questions/(\d+)", "https://api.stackexchange.com/2.3/questions/{2}/answers?site={1}&order=desc&sort=votes&filter=withbody"),
    (r"(superuser|serverfault|askubuntu|stackoverflow)\.com/questions/tagged/([^/?#]+)", "https://api.stackexchange.com/2.3/questions?site={1}&tagged={2}&order=desc&sort=activity&filter=withbody"),
    (r"([\w-]+)\.stackexchange\.com/questions/(\d+)", "https://api.stackexchange.com/2.3/questions/{2}/answers?site={1}&order=desc&sort=votes&filter=withbody"),
    (r"gitlab\.com/([\w.-]+)/([\w.-]+)/?$", "https://gitlab.com/api/v4/projects/{1}%2F{2}"),
    (r"jstor\.org/stable/(\d+)", "https://api.crossref.org/works/10.2307/{1}"),
    (r"doi\.org/(10\..+)", "https://api.crossref.org/works/{1}"),
    (r"npmjs\.com/package/((?:@[^/]+/)?[^/?#]+)", "https://registry.npmjs.org/{1}/latest"),
    (r"pypi\.org/project/([^/?#]+)", "https://pypi.org/pypi/{1}/json"),
    (r"store\.steampowered\.com/app/(\d+)", "https://store.steampowered.com/api/appdetails?appids={1}"),
    (r"orcid\.org/([\d-]{18}[\dX])", "https://pub.orcid.org/v3.0/{1}/record"),
    (r"medium\.com/(@[^/?#]+)/?$", "https://medium.com/feed/{1}"),
    (r"youtube\.com/channel/(UC[\w-]+)", "https://www.youtube.com/feeds/videos.xml?channel_id={1}"),
    (r"(https?://[^/]+\.substack\.com)/?$", "{1}/api/v1/archive?sort=new&limit=30"),
    (r"(https?://[^/]+)/(@[\w.]+)/?$", "{1}/{2}.rss"),
]


def door_for(url):
    for pat, api in holders.DOORS:
        m = re.search(pat, url)
        if m:
            for i, g in enumerate(m.groups(), 1):
                api = api.replace("{%d}" % i, g or "")
            return api
    if re.search(r"youtube|medium|tiktok|threads|instagram", url) and re.search(r"/@[\w.]+/?$", url) and "medium" not in url:
        return None
    for pat, api in DOORS:
        m = re.search(pat, url)
        if m:
            for i, g in enumerate(m.groups(), 1):
                api = api.replace("{%d}" % i, g or "")
            return api
    for pat, api in OEMBED:
        if re.search(pat, url):
            return api.format(u=quote(url, safe=""))
    return None


def flat(o, depth=0, budget=None):
    """JSON -> short readable lines."""
    budget = budget if budget is not None else [220]
    pad, out = "  " * depth, []
    items = o.items() if isinstance(o, dict) else enumerate(o) if isinstance(o, list) else []
    for k, v in items:
        if budget[0] <= 0 or depth > 6:
            break
        if v in (None, "", [], {}):
            continue
        if isinstance(v, (dict, list)):
            sub = flat(v, depth + 1, budget)
            if sub:
                out.append(f"{pad}- {k}:\n{sub}")
        else:
            budget[0] -= 1
            s = clean(re.sub("<[^>]+>", " ", str(v)))
            out.append(f"{pad}- {k}: {s[:700]}")
    return "\n".join(out)


# ---------- engine ----------
class Brow:
    extract = staticmethod(extract)
    family = staticmethod(records)

    def __init__(self, out, memory=None, workers=None, mine=None):
        # mine: the folder of a browser profile on the person's own computer. The window is visible;
        # at a human check or a sign-in BrowRhogo waits for the person, then goes on.
        self.mine = mine
        self.out = Path(out)
        self.out.mkdir(parents=True, exist_ok=True)
        self.memory = Path(memory) if memory else self.out / "watch"
        self.root = self.memory.parent
        self.root.mkdir(parents=True, exist_ok=True)
        try:
            self.sites = json.loads((self.root / "sites.json").read_text("utf-8"))
        except (OSError, ValueError):
            self.sites = {}
        try:
            self.hunts = json.loads((self.root / "hunts.json").read_text("utf-8"))
        except (OSError, ValueError):
            self.hunts = {}
        self.tired, self.hunted, self.doors = set(), set(), {}
        self.hosts, self.pw, self.chrome = {}, None, None
        self.slim, self.wanted, self.turns = False, {}, {}
        self.lock, self.tabs = asyncio.Lock(), asyncio.Semaphore(8)
        self.quick, self.lights = os.environ.get("BROW_OBSCURA"), asyncio.Semaphore(8)
        self.net = asyncio.Semaphore(64)
        self.talks, self._pool, self.single, self.held = {}, None, False, {}

        def start():
            import multiprocessing
            from concurrent.futures import ProcessPoolExecutor
            return ProcessPoolExecutor(workers or os.cpu_count() or 2, mp_context=multiprocessing.get_context("spawn" if os.name == "nt" else "forkserver"))
        self._workers = start

    async def __aenter__(self):
        self._http, self._plain = None, None
        return self

    @staticmethod
    def client(two):
        return httpx.AsyncClient(http2=two, follow_redirects=True, timeout=httpx.Timeout(15, connect=8), limits=httpx.Limits(max_connections=80, max_keepalive_connections=40),
                                 headers={"User-Agent": UA, "Accept-Language": "fr,en;q=0.8", "Accept": "text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8"})

    @property
    def http(self):
        # One page needs one request: HTTP/2 serves the jobs that send hundreds.
        self._http = self._http or self.client(not self.slim)
        return self._http

    @property
    def plain(self):
        self._plain = self._plain or self.client(False)
        return self._plain

    async def __aexit__(self, *a):
        if self.wanted:
            (self.root / "wanted.json").write_text(json.dumps(self.wanted, ensure_ascii=False, indent=0), "utf-8")
        if self.hunts:
            (self.root / "hunts.json").write_text(json.dumps(self.hunts, ensure_ascii=False, indent=0, sort_keys=True), "utf-8")
        (self.root / "sites.json").write_text(json.dumps(self.sites, ensure_ascii=False, indent=0, sort_keys=True), "utf-8")
        if self._http:
            await self._http.aclose()
        if self._plain:
            await self._plain.aclose()
        if self.chrome:
            await self.chrome.close()
        if self.pw:
            await self.pw.stop()
        if self._pool:
            self._pool.shutdown(cancel_futures=True)

    @property
    def pool(self):
        self._pool = self._pool or self._workers()
        return self._pool

    def cpu(self, f, *a):
        return asyncio.get_running_loop().run_in_executor(None if self.slim else self.pool, f, *a)

    async def get(self, url, tries=2, limit=MAX_BYTES, **kw):
        """GET with four connections per host at most, one retry after a pause the site asks for."""
        if url in self.held and not kw:
            st, hd, data, final = self.held.pop(url)
            return httpx.Response(st, headers=[(k, v) for k, v in hd.items() if k.lower() not in ("content-length", "transfer-encoding", "content-encoding")] if not hd.get("content-encoding") else list(hd.items()), content=data, request=httpx.Request("GET", final))
        sem = self.hosts.setdefault(urlsplit(url).netloc, asyncio.Semaphore(24 if re.search(r"(^|//)(cdn|data)\.jsdelivr\.net|raw\.githubusercontent\.com", url) else 10 if re.search(r"//(web\.)?archive\.org/", url) else 4))
        http, n = self.http, 0
        while n < tries:
            n += 1
            try:
                async with self.net, sem:
                    async with http.stream("GET", url, **kw) as r:
                        data = bytearray()
                        async for c in r.aiter_bytes():
                            data += c
                            if len(data) > limit:
                                break
            except (httpx.ProtocolError, httpx.ReadError):
                # Some servers stumble on HTTP/2: the same request in HTTP/1.1.
                if http is self.plain:
                    raise
                http, n = self.plain, n - 1
                continue
            r._content = bytes(data)
            if r.status_code in (429, 503) and n < tries:
                w = r.headers.get("retry-after", "2")
                w = int(w) if w.isdigit() else 2
                if w <= 10:
                    await asyncio.sleep(w)
                    continue
            return r

    async def turn(self, name, per_minute):
        """Waits for a place, for services that count the questions of each visitor."""
        q = self.turns.setdefault(name, [])
        while True:
            q[:] = [x for x in q if time.time() - x < 61]
            if len(q) < per_minute:
                q.append(time.time())
                return
            await asyncio.sleep(61 - time.time() + q[0])

    async def browser(self):
        async with self.lock:
            if not self.chrome:
                from playwright.async_api import async_playwright
                self.pw = await async_playwright().start()
                exe = os.environ.get("BROW_CHROME")
                if self.mine:
                    self.chrome = await self.pw.chromium.launch_persistent_context(
                        str(self.mine), headless=bool(os.environ.get("BROW_HEADLESS")), no_viewport=True, **({"executable_path": exe} if exe else {"channel": "chrome"}))
                    return self.chrome
                self.chrome = await self.pw.chromium.launch(**({"executable_path": exe} if exe else {"channel": "chrome"}))
        return self.chrome

    async def tab(self, **kw):
        b = await self.browser()
        if self.mine:
            p = await b.new_page()
            p.set_default_timeout(12000)
            return p
        c = await b.new_context(**{"locale": "fr-FR", "viewport": {"width": 1280, "height": 900}, **kw})
        c.set_default_timeout(12000)
        return await c.new_page()

    async def drop(self, p):
        await (p.close() if self.mine else p.context.close())

    async def threshold(self, p, status=200, headers=None):
        """The name of the closed door, or nothing. On the person's own computer, the person opens it."""
        async def state(status, headers):
            html = await p.content()
            return closed(status, headers, html) or ("sign-in" if signin(p.url, html) else "")
        c = await state(status, headers or {})
        if not self.mine or c not in ("human check", "sign-in", "refused (403)"):
            return c
        print(f"\n>>> {urlsplit(p.url).netloc}: {c}. Your turn in the browser window; five minutes.", flush=True)
        await p.bring_to_front()
        for _ in range(int(os.environ.get("BROW_WAIT", 300))):
            await asyncio.sleep(1)
            try:
                if not await state(200, {}):
                    await self.settle(p)
                    if not await state(200, {}):
                        print(">>> open, BrowRhogo goes on", flush=True)
                        return ""
            except Exception:
                pass        # the page changes under the person's hand
        return c

    @staticmethod
    async def settle(p, ms=6000):
        """Waits until the visible text stops growing."""
        last, same, t = -1, 0, time.time()
        while (time.time() - t) * 1000 < ms:
            try:
                n = await p.evaluate("document.body ? document.body.innerText.length : 0")
            except Exception:
                n = -1
            same = same + 1 if n == last else 0
            if same >= (2 if n > 200 else 5 if ms < 9000 else 99):
                return
            last = n
            await asyncio.sleep(0.25)

    async def light(self, url):
        """The page drawn by Obscura (Apache-2.0, standard build, without its disguise): ten times lighter than Chrome."""
        if not self.quick or self.mine:
            return ""
        async with self.lights:
            p = await asyncio.create_subprocess_exec(self.quick, "fetch", url, "--dump", "html", "--timeout", "12", "--quiet",
                                                     stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL, env={"PATH": "/usr/bin:/bin", "HOME": "/tmp"})
            try:
                out, _ = await asyncio.wait_for(p.communicate(), 16)
            except asyncio.TimeoutError:
                p.kill()
                await p.wait()
                return ""
        return out[:MAX_BYTES].decode("utf-8", "replace") if p.returncode == 0 else ""

    async def drawn(self, url, floor=THIN):
        """What the light engine gives, when it gives the page whole."""
        try:
            html = await self.light(url)
        except OSError:
            return None
        if not html or closed(200, {}, html) or signin(url, html):
            return None
        x = await self.cpu(extract, html, url)
        return (x, html) if len(x["text"]) >= floor and not re.search(r"unexpected (issue|error)|application error|something went wrong|enable javascript", x["text"][:400], re.I) else None

    async def render(self, url, shot=None, **kw):
        """A page heavier than 40 seconds stops there."""
        return await asyncio.wait_for(self._render(url, shot, **kw), 400 if self.mine else 40)

    async def race(self, url, aside):
        """Chrome and the public copies run side by side: a full copy leaves Chrome three seconds, then stops it."""
        page = asyncio.ensure_future(self.render(url))
        try:
            if aside:
                await asyncio.wait({page, aside}, return_when=asyncio.FIRST_COMPLETED)
                if aside.done() and not page.done() and not aside.cancelled() and not aside.exception():
                    if any(x and len(x["text"]) > 1500 and "neighbouring" not in x["way"] for x in aside.result()):
                        await asyncio.wait({page}, timeout=3)
                        if not page.done():
                            return None
            return await page
        finally:
            page.cancel()

    async def _render(self, url, shot=None, **kw):
        async with self.tabs:
            p = await self.tab(**kw)
            try:
                if not shot and not self.mine:
                    await p.route("**/*", lambda r: r.abort() if r.request.resource_type in ("image", "media", "font") else r.continue_())
                r = None

                def main(x):
                    nonlocal r
                    if x.request.is_navigation_request() and x.frame == p.main_frame:
                        r = x
                p.on("response", main)
                try:
                    await p.goto(url, wait_until="domcontentloaded", timeout=15000)
                except Exception:
                    if r is None:       # a slow page keeps what it already shows
                        raise
                await self.settle(p, 5000)
                if not self.mine and not shot:
                    # Some doors only ask a browser to run their script, then let it in. BrowRhogo waits, and touches nothing.
                    for _ in range(8):
                        if closed(r.status if r else 200, r.headers if r else {}, await p.content()) != "human check":
                            break
                        await asyncio.sleep(1)
                    else:
                        return (r.status if r else 200), (r.headers if r else {}), await p.content(), p.url
                    await self.settle(p, 3000)
                    if await p.evaluate("document.body ? document.body.innerText.length < 200 && document.scripts.length > 0 : false"):
                        await self.settle(p, 11000)
                if self.mine:
                    shut = await self.threshold(p, r.status if r else 200, r.headers if r else {})
                    if not shut:
                        return await self._seen(p, shot)
                if shot:
                    await p.screenshot(path=str(shot), full_page=True)
                return (r.status if r else 200), (r.headers if r else {}), await p.content(), p.url
            finally:
                await self.drop(p)

    async def _seen(self, p, shot):
        if shot:
            await p.screenshot(path=str(shot), full_page=True)
        return 200, {}, await p.content(), p.url

    async def door(self, url):
        try:
            x = await holders.key_door(self, url)
            if x:
                return x
        except Exception as e:
            self.doors[url] = f"key: {type(e).__name__}"
        api = door_for(url)
        if not api:
            return None
        head = {"Accept": "application/json, application/xml;q=0.9, */*;q=0.5"}
        m = re.search(r"discogs\.com/(?:\w\w/)?(release|master|artist|label)/(\d+)", url)
        if m and not os.environ.get("DISCOGS_TOKEN"):
            try:
                await self.turn("discogs", 24)
                r = await self.get(f"https://api.discogs.com/{m[1]}s/{m[2]}", tries=1)
                if r.status_code == 200:
                    return {"api": str(r.url), "data": r.json()}
            except (httpx.HTTPError, ValueError):
                pass
        if m and os.environ.get("DISCOGS_TOKEN"):
            # The owner's free Discogs key opens the official interface.
            api, head["Authorization"] = f"https://api.discogs.com/{m[1]}s/{m[2]}", "Discogs token=" + os.environ["DISCOGS_TOKEN"]
        try:
            for turn in range(4):
                try:
                    r = await self.get(api, headers=head, limit=80_000_000)
                    if r.status_code not in (429, 502, 503, 504):
                        break
                except httpx.HTTPError:
                    if turn == 3:
                        raise
                await asyncio.sleep(1.5 * (turn + 1))       # a public service under load asks for patience
            if r.status_code != 200:
                self.doors[url] = f"{api}: HTTP {r.status_code} {r.text[:200]}"
                return None
            if "json" in r.headers.get("content-type", ""):
                d = r.json()
                if "musicbrainz.org/ws/2/url" in api:
                    # The Discogs address is a key of MusicBrainz: the matching record opens there.
                    for rel in d.get("relations", []):
                        kind = rel["target-type"].replace("_", "-")
                        inc = {"artist": "release-groups+url-rels+tags+aliases+artist-rels", "label": "releases+url-rels", "release": "recordings+labels+artist-credits", "release-group": "releases+artist-credits"}.get(kind)
                        if inc:
                            x = await self.get(f"https://musicbrainz.org/ws/2/{kind}/{rel[kind.replace('-', '_')]['id']}?fmt=json&inc={inc}")
                            if x.status_code == 200:
                                return {"api": str(x.url), "data": x.json()}
                    return None
                bad = isinstance(d, dict) and (d.get("error") or d.get("resultCount") == 0 or d.get("numFound") == 0 or isinstance(d.get("response"), dict) and d["response"].get("numFound") == 0)
                return None if bad or not d else {"api": api, "data": d}
            rows = feed_rows(r.content)
            head = [clean(unescape(x)) for x in re.findall(r"<(?:title|description|subtitle)[^>]*>(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?</", r.text.split("<item")[0].split("<entry")[0], re.S)[:2]]
            return {"api": api, "data": {"title": head[0] if head else "", "about": head[1] if len(head) > 1 else "", "items": rows}} if rows or head else None
        except Exception as e:
            self.doors[url] = f"{api}: {type(e).__name__} {str(e)[:120]}"
            return None

    async def archive(self, url):
        """Nearest public copy of a page that answers dead."""
        try:
            c = await self.get(f"https://web.archive.org/web/{time.strftime('%Y%m%d')}id_/{url}", tries=3)
            m = re.search(r"/web/(\d{14})id_/", str(c.url))
            if c.status_code == 200 and m:
                return m[1], c.text
        except Exception:
            pass
        return None

    async def first(self, page, door, d):
        """The page and the official interface start together. The first full answer leaves the other three seconds."""
        p, o = asyncio.ensure_future(page), asyncio.ensure_future(door)
        val = lambda f: f.exception() or f.result() if not f.cancelled() else None
        try:
            await asyncio.wait({p, o}, return_when=asyncio.FIRST_COMPLETED)
            if not p.done():
                full = isinstance(val(o), dict) and len(flat(val(o)["data"], budget=[2500])) > 900
                await asyncio.wait({p}, timeout=3 if full and not self.mine else None)
            elif not o.done():
                await asyncio.wait({o}, timeout=3 if d["ok"] and len(d["text"]) > THIN else None)
            return val(p) if p.done() else None, val(o) if o.done() else None
        finally:
            p.cancel()
            o.cancel()

    async def read(self, url, keep_html=False, hunt=True, last=True):
        t = time.time()
        d = {"url": url, "ok": False, "way": "", "status": 0, "title": "", "text": "", "closed": ""}
        if not public_host(url):
            d["closed"] = "private address"
            return d
        host = urlsplit(url).netloc
        if self.single and not keep_html and not self.sites.get(host, {}).get("closed"):
            k = await asyncio.to_thread(knock, url)
            if k and k[0] == 200 and "html" in (k[1].get_content_type() or "") and not k[1].get("content-encoding"):
                html = k[2].decode(k[1].get_content_charset() or "utf-8", "replace")
                x = extract(html, k[3], True) if len(html) < 20000 else {}
                if x.get("text") and (x.get("still") or len(x["text"]) >= THIN and not x["shell"]) and not closed(200, k[1], html) and not signin(k[3], html):
                    self.sites[host] = {"v": 2, "way": "http", "closed": "", "at": int(time.time()), "seconds": round(time.time() - t, 1)}
                    return {**d, **x, "ok": True, "way": "http", "status": 200, "final": k[3], "kind": "page", "seconds": round(time.time() - t, 2)}
            if k:
                self.held[url] = k      # the full path starts from this answer instead of asking twice
        if not self.mine and not keep_html:
            for first in (holders.embed(self, url), holders.results(self, url, feed_rows), holders.elsewhere_asked(self, url)):
                try:
                    x = await first
                except Exception:
                    x = None
                if x:
                    return {**d, **x, "ok": True, "status": 200, "seconds": round(time.time() - t, 2)}
        known = self.sites.get(host, {})
        # A site known for its closed door: its public index comes straight away, the door stays in peace for a week.
        rest = not self.mine and known.get("closed") and known.get("v") == 2 and known["closed"] not in ("payment", "sign-in") and time.time() - known.get("at", 0) < 7 * 86400
        page, door = await self.first(self._shut(d, known) if rest else self._page(url, d, self.mine or known.get("way") in ("chrome", "obscura")), self.door(url), d)
        aside = d.pop("aside", None)
        if isinstance(page, Exception):
            d["error"] = f"{type(page).__name__}: {page}"[:300]
        brief_ = None
        if isinstance(door, dict):
            d["door"] = door
            name_ = clean(str(door["data"].get("title") or "")) if isinstance(door["data"], dict) else ""
            if d["ok"] and name_ and name_.lower() not in (d["title"] + " " + d["text"]).lower():
                d["text"] = flat(door["data"]) + "\n\n" + d["text"]
                d["title"] = d["title"].strip(" -|") if len(d["title"].strip(" -|")) > len(name_) else name_
            if d["ok"] and len(d["text"]) < THIN:
                d["text"] += "\n\n" + flat(door["data"])
                d["way"] += " + public API"
            rec = flat(door["data"], budget=[2500])
            if not d["ok"] and d["closed"] and len(rec) < 900:
                brief_ = ("public API", rec)        # a few lines complete a copy, they replace none
            elif not d["ok"]:
                d.update(ok=True, way="public API", kind="record" if d["closed"] else "page", text=flat(door["data"], budget=[2500]))
                if not d["title"]:
                    x = door["data"] if isinstance(door["data"], dict) else {}
                    d["title"] = clean(str(x.get("title") or x.get("full_name") or x.get("name") or ""))
        near = None
        if d["ok"] and not d["closed"] and "Wayback" not in d["way"] and holders.lost(url, d.get("final"), d["text"], d["title"]):
            old = await elsewhere.before(self, url, closed, extract)
            if old:
                d.pop("records", None)
                d.update(old)
            else:
                d["gone"] = True
        if not self.mine and (not d["ok"] or len(d["text"]) < 3000) and re.search(r"10\.\d{4,9}/|/pii/|PII|/articles/|/stable/\d", url):
            try:
                x = await asyncio.wait_for(holders.article(self, url, pdf_text), 40)
                if x and (x["kind"] == "copy" or not d["ok"]):
                    d.update(x, ok=True)
            except Exception as e:
                d["article_error"] = type(e).__name__
        if not self.mine and (not d["ok"] or len(d["text"]) < 600) and (kits.VIDEO.search(url) or kits.IMAGES.search(url)):
            x, why = await kits.media(self, url, UA)
            if x:
                x["text"] += "\n\n" + d["text"] if d["ok"] else ""
                d.update(x, ok=True)
            elif why:
                d["box"] = why
        if not d["ok"] and d["closed"] in ("human check", "refused (403)") and not self.mine and re.fullmatch(r"/?|/archive/?|/news/?|/blog/?", urlsplit(url).path) and not urlsplit(url).query:
            await self.feed(url, d)
            if d["ok"] and aside:
                aside.cancel()
                aside = None
        if not d["ok"] and d["closed"] and not self.mine:
            x = await chase.brief(holders.elsewhere_asked(self, url, True), 30, None)
            if x:
                d.update(x, ok=True)
                if aside:
                    aside.cancel()
                    aside = None
        short = brief_
        for route in known.get("routes", []) if not d["ok"] and d["closed"] != "private address" else []:
            await self.follow(url, d, route)
            if d["ok"] and (len(d["text"]) < 1500 or elsewhere.base(urlsplit(route["route"]).netloc) != elsewhere.base(host)):
                # A few lines, or the data of another service, complete a copy and replace none.
                short = short or (d["way"], d["text"][:20000])
                d.update(ok=False, text="", way="")
                d.pop("kind", None)
            if d["ok"]:
                if aside:
                    aside.cancel()
                aside = None
                break
        if (not d["ok"] or today.kind(url) and d.get("kind") == "record") and d["closed"]:
            # The great collections of free programs race with the copies: live data beat a copy.
            tool = asyncio.ensure_future(trial.media(url)) if not self.mine and d["closed"] not in ("private address", "payment") and not kits.VIDEO.search(url) else None
            x, a = await (aside or self.copies(url))
            aside = None
            live = None
            if tool:
                try:
                    live = await asyncio.wait_for(tool, 3 if x or a else 36)
                except Exception:
                    pass
            if not live and known.get("program") and trial.able():
                out = await chase.brief(trial.again(known["program"], url), 115)
                live = {"way": "open program, " + known["program"]["source"], "text": out[:300000]} if out else None
            if not live and known.get("hub") and trial.able():
                f = await chase.brief(trial.hub(self, url), 120, None)
                rows = feed_rows(f["xml"].encode()) if f else []
                live = {"way": f["way"], "records": rows, "text": "\n".join(f"- {x['date']} [{x['title']}]({x['url']}) {x.get('text', '')[:600]}" for x in rows)} if len(rows) > 1 else None
            if live:
                d.update({k: v for k, v in live.items() if v}, ok=True, kind="page")
                x = a = None
            elif not self.mine and (last or today.kind(url)):
                # A dated copy alone misleads: the same thing, read today at an open source, comes first.
                body = max([y for y in (x, a) if y], key=lambda y: len(y["text"]), default=None)
                seen = body["text"] if body else ""
                # A full and recent copy answers now: the live sources get a few seconds, and --learn meets them afterwards.
                aged = re.search(r"copy of (\d{8})", body["way"]) if body else None
                full = len(seen) > 1500 and "neighbouring" not in body["way"] and not (aged and aged[1] < time.strftime("%Y%m%d", time.gmtime(time.time() - 200 * 86400)))
                now = await chase.brief(today.twin(self, url, seen), 5 if full else 60, None)
                if not now and last:
                    # Zero recipe by hand: the machine finds the twins of the page, and remembers them.
                    now = await chase.brief(twins.find(self, url, seen, known), 4 if full else 75, None)
                if now:
                    # The ledger keeps the source that spoke today: the lessons name it.
                    known["live"] = {"from": now["from"], "at": time.strftime("%Y-%m-%d")}
                    known.update(closed=known.get("closed") or d["closed"], at=int(time.time()))
                    self.sites[host] = known
                    if d["ok"]:
                        body, d["text"] = {"way": d["way"], "text": d["text"]}, ""
                    d.update(ok=True, kind="live", title=(body or {}).get("title") or d["title"], records=now["records"] or d.get("records"), way="live: " + now["from"] + (" + " + body["way"] if body else ""),
                             text=now["head"] + "\n\n" + now["text"] + (f"\n\n## The page itself, {body['way']}\n\n{body['text']}" if body else ""))
                    x = a = None
            if x and "neighbouring" in x["way"]:
                near, x = x, None
            if a and elsewhere.asked(url) and time.time() - time.mktime(time.strptime(a["way"][-8:], "%Y%m%d")) > 90 * 86400:
                a = None        # an old list of answers misleads
            # Of two copies, the fuller one.
            x = max([y for y in (x, a) if y], key=lambda y: len(y["text"]), default=None)
            if x:
                d.update(x, ok=True)
                d.setdefault("kind", "copy")
        if aside:
            aside.cancel()
        if hunt and not short and not self.mine and not d["ok"] and d["closed"] and d["closed"] != "private address" and host not in self.hunted and time.time() - known.get("hunted", 0) > 7 * 86400:
            # The way is shut: search for those who found another one.
            self.hunted.add(host)
            known["hunted"] = int(time.time())
            h = await chase.brief(chase.solve(self, url, flat, closed), 150, {"ok": False, "wins": [], "tried": []})
            d["hunt"] = {**h, "wins": [{k: v for k, v in w.items() if k != "body"} for w in h["wins"]]}
            known["routes"] = [{k: w[k] for k in ("route", "source")} for w in h["wins"] if "{" in w["route"]][:3]
            if h["ok"]:
                w = h["wins"][0]
                d.update(ok=True, way="found by osint: " + w["address"][:120], text=self.body(w["body"]))
        if last and not short and not d["ok"] and d["closed"] != "private address" and not re.match(r"localhost|[\d.]+(:\d+)?$", host):
            # The page itself stays shut: its record, its site's answers, then its subject on open pages.
            got = await asyncio.gather(elsewhere.record(self, url), elsewhere.inside(self, url), return_exceptions=True)
            got = [x for x in got if isinstance(x, dict)] or ([near] if near and len(near["text"]) > 700 else [])
            if not got:
                try:
                    hint = re.sub(r"[-|–·].*$", "", (re.findall(r"\[([^\]]+)\]", near["text"]) or [""])[0]) if near else ""
                    x = elsewhere.neighbour(url, near) or await elsewhere.subject(self, url, hint)
                except Exception as e:
                    x, d["error"] = None, f"{type(e).__name__}: {e}"[:200]
                got = [x or near] if x or near else []
            if got:
                d.update(got[0], ok=True)
                if len(got) > 1:
                    d["text"] += "\n\n" + got[1]["text"]
                d.setdefault("kind", "neighbours")
        # One closed page leaves the site itself readable: a way that worked stays.
        if d["closed"] and self.sites.get(host, {}).get("way") and not self.sites[host].get("closed"):
            pass
        elif not self.mine and not rest and (d["ok"] or d["closed"]) and "Wayback" not in d["way"]:
            self.sites[host] = {**{k: known[k] for k in ("routes", "hunted", "learned", "lv", "program", "hub", "failed", "twins", "catalogue", "asked", "taught", "live") if known.get(k)}, "v": 2, "way": d["way"], "closed": d["closed"], "at": int(time.time()), "seconds": round(time.time() - t, 1)}
        if rest and known.get("hunted"):
            self.sites[host] = known
        if short:
            d["text"] = short[1] + "\n\n" + d["text"] if d["ok"] else short[1]
            d["way"] = (d["way"] + " + " if d["ok"] else "") + short[0]
            d["ok"] = True
            d.setdefault("kind", "record")
        if hunt and not self.mine and d["closed"] and d["closed"] != "private address" and d.get("kind") != "page" and (known.get("lv") != 6 or time.time() - known.get("learned", 0) > (7 if known.get("program") or known.get("routes") or known.get("hub") else .5) * 86400):
            self.wanted.setdefault(host, url)       # the answer leaves now; the search for a better way follows it
        if not keep_html:
            d.pop("html", None)
        if self.doors.get(url):
            d["door_error"] = self.doors[url]
        if d["ok"]:
            d.setdefault("kind", "page")
        d["seconds"] = round(time.time() - t, 2)
        return d

    def teach(self, site, text):
        """A session hands on what it found. An address with {0} in it joins the ways that the machine tries."""
        host = urlsplit(site if "//" in site else "https://" + site).netloc
        if "." not in host or chase.KEYED.search(text) or re.search(r"password|mot de passe|bearer ", text, re.I) or len(text) > 1500:
            return {"url": site, "ok": False, "error": "a site, a bar, then what works; zero key, zero password: the lessons are public"}
        bare = host.removeprefix("www.")
        host = next((h for h in (host, "www." + bare, bare) if h in self.sites), host)      # one ledger per site, with or without www
        k = self.sites.setdefault(host, {})
        k["taught"] = ([t for t in k.get("taught", []) if t["text"] != text] + [{"at": time.strftime("%Y-%m-%d"), "text": text}])[-8:]
        new = [u for u in re.findall(r"https?://\S+", text) if re.search(r"\{\d\}", u) and public_host(u) and not chase.OUT.search(u) and not chase.ACTS.search(u)]
        k["routes"] = ([{"route": u, "source": "taught by a session", "at": time.strftime("%Y-%m-%d")} for u in new] + k.get("routes", []))[:5]
        return {"url": host, "title": host, "ok": True, "way": "lesson kept", "text": text + (f"\n\n{len(new)} address joins the ways of the machine." if new else "")}

    @staticmethod
    def body(s):
        try:
            return flat(json.loads(s), budget=[2500])
        except ValueError:
            return s[:300000]

    async def follow(self, url, d, route):
        keys = sum(chase.idents(url), [])
        try:
            u = re.sub(r"\{(\d)\}", lambda m: quote(keys[int(m[1])], safe=""), route["route"])
            r = await self.get(u, tries=1)
            low = r.text[:3_000_000].lower()
            if r.status_code == 200 and len(low) > 400 and not closed(200, r.headers, low[:60000]) and all(low.count(w) > u.lower().count(w) for w in chase.proof(url)):
                d.update(ok=True, kind="page", way="learned way: " + u[:120], text=self.body(r.text), source=route.get("source", ""))
        except (IndexError, httpx.HTTPError):
            pass

    async def feed(self, url, d):
        """The feed that a site publishes for robots, when its home page receives people only."""
        root = "{0.scheme}://{0.netloc}".format(urlsplit(url))
        for p in ("/feed", "/rss.xml", "/rss"):
            try:
                r = await asyncio.wait_for(self.get(root + p, tries=1), 8)
                rows = feed_rows(r.content) if r.status_code == 200 and re.search(rb"<(rss|feed|rdf:RDF)\b", r.content[:1500], re.I) else []
            except Exception:
                continue
            if r.status_code == 403:
                return          # the same door: no need to knock again
            if len(rows) > 2:
                d.update(ok=True, kind="page", way="feed of the site, " + p, records=rows, text="\n".join(f"- {x['date']} [{x['title']}]({x['url']}) {x.get('text', '')[:600]}" for x in rows))
                return

    async def copies(self, url):
        """Two copies race; a full one leaves three seconds to the other, no more."""
        a, c = (asyncio.ensure_future(x) for x in (self.index(url), elsewhere.copy(self, url, closed, extract)))
        ok = lambda f: f.done() and not f.cancelled() and not f.exception() and f.result()
        full = lambda f: ok(f) and len(f.result()["text"]) > 1500 and "neighbouring" not in f.result()["way"]
        try:
            end = time.time() + 40
            while not (a.done() and c.done()) and time.time() < end:
                await asyncio.wait({f for f in (a, c) if not f.done()}, timeout=max(.05, end - time.time()), return_when=asyncio.FIRST_COMPLETED)
                if full(a) or full(c):
                    end = min(end, time.time() + 3)
            return [f.result() if ok(f) else None for f in (a, c)]
        finally:
            for f in (a, c):
                f.cancel()

    async def _shut(self, d, known):
        d["closed"] = known["closed"]

    async def index(self, url):
        """What two public search indexes hold of an address: their own copy, open to all."""
        same = lambda u: re.sub(r"^https?://(www\.|old\.)?|[?#].*$|/$|(?<=/\d{4})(\d*)-[^/]*$", r"\2", u).lower()
        name = re.sub(r"^https?://(www\.)?|[?#].*$", "", url)
        best, site = None, []
        jobs = {asyncio.ensure_future(asyncio.wait_for(self.mcp(*a), 60)): n for n, a in (
            ("Exa", ("https://mcp.exa.ai/mcp", "web_search_exa", {"query": url, "numResults": 10})),
            ("Parallel", ("https://search.parallel.ai/mcp", "web_search", {"objective": f"The page {url}: its content", "search_queries": [name]})))}
        todo = set(jobs)
        try:
            while todo:
                done, todo = await asyncio.wait(todo, return_when=asyncio.FIRST_COMPLETED)
                for f in done:
                    for title, u, text in f.result() if not f.exception() else []:
                        if same(u) == same(url) and len(text) > len(best["text"] if best else ""):
                            best = {"title": title, "text": text.strip(), "way": f"public index, {jobs[f]}"}
                        elif urlsplit(u).netloc.removeprefix("www.") == urlsplit(url).netloc.removeprefix("www."):
                            site.append(f"- [{title}]({u}) {clean(text)[:300]}")
                if best and len(best["text"]) > 1500:
                    break       # the page itself, whole: the other index rests
        finally:
            for f in todo:
                f.cancel()
        if best:
            best["text"] += ("\n\nSame site:\n" + "\n".join(dict.fromkeys(site))) if site else ""
            return best if len(best["text"]) > 80 else None
        if site:
            return {"title": "", "text": "Neighbouring pages of the same site:\n" + "\n".join(dict.fromkeys(site)), "way": "public index, neighbouring pages"}

    async def _page(self, url, d, chrome=False):
        html, err = "", None
        if chrome and not self.mine:
            # A page drawn by script often carries its text as data: a plain request reads it.
            try:
                r = await self.get(url, tries=1)
                x = await self.cpu(given, r.text, str(r.url)) if r.status_code == 200 and not closed(200, r.headers, r.text) and not signin(str(r.url), r.text) else None
            except httpx.HTTPError:
                x = None
            if x:
                d.update(x, ok=True, way="http, data of the page", status=200, final=str(r.url), html=r.text)
                return
        if chrome:
            x = await self.drawn(url)
            if x:
                d.update(x[0], ok=True, way="obscura", status=200, final=url, html=x[1])
                return
            st, hd, html, final = await self.render(url)
            d["status"], d["final"], d["closed"] = st, final, closed(st, hd, html)
            if not d["closed"]:
                x = await self.cpu(extract, html, final)
                if signin(final, html):
                    d["closed"] = "sign-in"
                elif x["text"]:
                    d.update(x, ok=True, way="chrome", html=html)
            if d["ok"] or d["closed"]:
                return
        try:
            r = await self.get(url)
            d["status"], d["final"] = r.status_code, str(r.url)
            ct = r.headers.get("content-type", "").lower()
            if r.status_code == 200 and ("pdf" in ct or r.content[:5] == b"%PDF-"):
                d["title"], d["text"] = await self.cpu(pdf_text, r.content)
                d.update(ok=bool(d["text"].strip()), way="http, PDF")
                return
            if r.status_code == 200 and "json" in ct:
                d.update(ok=True, way="http, JSON", text=r.text[:200000])
                return
            if r.status_code == 200 and ("rss" in ct or "atom" in ct or r.content[:300].lstrip().startswith((b"<rss", b"<feed")) or b"<rss" in r.content[:600]):
                d["records"] = feed_rows(r.content)
                d.update(ok=True, way="http, feed", text="\n".join(f"- {x['date']} {x['title']} {x['url']}" for x in d["records"]))
                return
            if r.status_code == 200 and ct.startswith(("text/plain", "text/csv", "text/markdown")):
                d.update(ok=True, way="http, text", text=r.text[:500000])
                return
            if ct and not re.search("html|xml|text", ct):
                d.update(ok=r.status_code == 200, way="http, " + ct.split(";")[0], text=f"{len(r.content)} bytes")
                return
            html = r.text
            d["closed"] = closed(r.status_code, r.headers, html)
        except httpx.HTTPError as e:
            err = e
            d["error"] = f"{type(e).__name__}: {e}"[:200]
        # A human check, a sign-in or a payment stops the reading here.
        if d["closed"] in ("sign-in", "payment", "too many requests (429)", "legal block (451)"):
            return
        if d["closed"] in ("human check", "refused (403)") and not self.mine:
            # The recourses start beside Chrome: whichever comes first serves.
            d["aside"] = asyncio.ensure_future(self.copies(url))
        if err and not isinstance(err, httpx.ConnectError):
            x = await self.drawn(url)
            if x:
                d.pop("error", None)
                d.update(x[0], ok=True, way="obscura", status=200, final=url, html=x[1])
                return
        if err or d["status"] in (404, 410, 500, 502, 504):
            a = await self.archive(url)
            x = await self.cpu(extract, a[1], url) if a else None
            if x and len(x["text"]) > 200 and not holders.lost(url, url, x["text"], x["title"]):
                d.update(x, ok=True, way=f"Wayback Machine, copy of {a[0][:8]}", html=a[1], kind="copy")
            else:
                d.update(await elsewhere.before(self, url, closed, extract) or (dict(x, ok=True, way=f"Wayback Machine, copy of {a[0][:8]}", html=a[1], kind="copy") if x and x["text"] else {}))
                d["ok"] = bool(d["text"])
            return
        x = await self.cpu(extract, html, d.get("final", url))
        way = "http"
        if d["status"] == 503:
            d["closed"] = "unavailable (503)"
            return
        if x.get("still") and not d["closed"] and x["text"]:
            d.update(x, ok=True, way=way, html=html)
            return
        thin = not d["closed"] and (x["shell"] or len(x["text"]) < THIN)
        data = await self.cpu(given, html, d.get("final", url)) if thin else None
        if data and not signin(d.get("final", url), html):
            d.update(data, ok=True, way="http, data of the page", html=html)
            return
        some = thin and len(x["text"]) > 150      # a page that already speaks: a light try, and Chrome stays asleep
        quick = await chase.brief(self.drawn(url), 6 if some else 20, None) if thin else None
        if quick and len(quick[0]["text"]) > len(x["text"]):
            (x, html), way = quick, "obscura"
        elif d["closed"] or thin and not (some and self.quick):
            # Chrome under its own name: some pages answer to a browser only, others draw their text by script.
            got = await self.race(url, d.get("aside"))
            if not got:
                d["closed"] = d["closed"] or "human check"
                return
            st, hd, h2, final = got
            c = closed(st, hd, h2)
            if c:
                d["closed"], d["status"] = c, st
                return
            x2 = await self.cpu(extract, h2, final)
            if d["closed"] or len(x2["text"]) > len(x["text"]):
                x, html, way, d["status"], d["final"] = x2, h2, "chrome", st, final
            d["closed"] = ""
        if signin(d.get("final", url), html):
            d["closed"] = "sign-in"
            return
        more = await self.cpu(state.attributes, html, x["text"]) if "data-" in html else ""
        if more:
            x["text"] += "\n\n" + more
        d.update(x, ok=bool(x["text"] or x["meta"]), way=way, html=html)

    # ----- search -----
    async def mcp(self, url, tool, args):
        """An index under load asks for patience: three calls at once, then a pause and another try."""
        async with self.hosts.setdefault("mcp " + url, asyncio.Semaphore(6)):
            for turn in range(4):
                try:
                    return await asyncio.wait_for(self._mcp(url, tool, args), 12)
                except Exception as e:
                    if turn == 3 or not re.search(r"429|rate.?limit|too many", str(e), re.I):
                        raise
                    await asyncio.sleep(3 * (turn + 1))

    async def _mcp(self, url, tool, args):
        """One call to a public MCP server that answers without key or account; rows of (title, url, text)."""
        h = {"Accept": "application/json, text/event-stream", "Content-Type": "application/json"}

        async def post(body):
            r = await self.http.post(url, json=body, headers=h)
            r.raise_for_status()
            if r.headers.get("mcp-session-id"):
                h["Mcp-Session-Id"] = r.headers["mcp-session-id"]
            for l in ([x[5:] for x in r.text.splitlines() if x.startswith("data:")] or [r.text]):
                if '"result"' in l or '"error"' in l:
                    return json.loads(l)
        async def greet():
            await post({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
                "protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "BrowRhogo", "version": "1.0"}}})
            await post({"jsonrpc": "2.0", "method": "notifications/initialized"})
            return h.get("Mcp-Session-Id")
        # One greeting serves every call of the run; a session that the server forgets starts again.
        if url not in self.talks:
            self.talks[url] = asyncio.ensure_future(greet())
        try:
            sid = await asyncio.shield(self.talks[url])
        except Exception:
            self.talks.pop(url, None)
            raise
        if sid:
            h["Mcp-Session-Id"] = sid
        try:
            d = await post({"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": tool, "arguments": args}})
        except httpx.HTTPStatusError as e:
            if e.response.status_code not in (400, 404):
                raise
            self.talks.pop(url, None)
            h.pop("Mcp-Session-Id", None)
            self.talks[url] = asyncio.ensure_future(greet())
            await self.talks[url]
            d = await post({"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": tool, "arguments": args}})
        if "error" in d or d["result"].get("isError"):
            raise RuntimeError(str(d)[:200])
        rows = []

        def walk(o):
            if isinstance(o, dict):
                if isinstance(o.get("url"), str):
                    x = o.get("excerpts") or o.get("text") or o.get("highlights") or ""
                    rows.append((o.get("title") or "", o["url"], " ".join(map(str, x)) if isinstance(x, list) else str(x)))
                else:
                    for v in o.values():
                        walk(v)
            elif isinstance(o, list):
                for v in o:
                    walk(v)
        walk(d["result"].get("structuredContent"))
        for c in d["result"].get("content", []) if not rows else []:
            try:
                walk(json.loads(c["text"]))
            except (ValueError, KeyError):
                for b in re.split(r"(?m)^(?=Title: )", c.get("text", "")):
                    m = re.search(r"Title: (.*)\s+URL: (\S+)([\s\S]*)", b)
                    if m:
                        rows.append((m.group(1), m.group(2), re.sub(r"\s*(Published|Author): .*|\s*Highlights:\s*", " ", m.group(3))))
        return rows

    async def search(self, q, fields=("web", "news"), patient=False):
        t, u = time.time(), quote_plus(q)
        J = lambda r: r.json()
        tag = lambda s: clean(re.sub("<[^>]+>", " ", s or ""))
        wiki = lambda l: (f"https://{l}.wikipedia.org/w/api.php?action=query&list=search&format=json&srlimit=8&srsearch={u}",
                          lambda r: [(x["title"], f"https://{l}.wikipedia.org/wiki/" + quote(x["title"].replace(" ", "_")), tag(x["snippet"])) for x in J(r)["query"]["search"]])
        rss = lambda r: [(x["title"], x["url"], x["text"]) for x in feed_rows(r.content)]
        E = {
            "web": {
                "parallel": ("https://search.parallel.ai/mcp", ("web_search", {"objective": q, "search_queries": [q]})),
                "exa": ("https://mcp.exa.ai/mcp", ("web_search_exa", {"query": q, "numResults": 10})),
                "mwmbl": (f"https://api.mwmbl.org/search?s={u}",
                          lambda r: [("".join(p["value"] for p in x["title"]), x["url"], "".join(p["value"] for p in x["extract"])) for x in J(r)[:15]]),
                "bing": (f"https://www.bing.com/search?format=rss&count=20&q={u}", rss),
                "marginalia": (f"https://api.marginalia-search.com/public/search/{quote(q)}?count=15",
                               lambda r: [(x["title"], x["url"], x.get("description", "")) for x in J(r)["results"]]),
                "wikipedia fr": wiki("fr"), "wikipedia en": wiki("en")},
            "news": {
                "google news": (f"https://news.google.com/rss/search?hl=fr&gl=FR&ceid=FR:fr&q={u}", rss),
                "bing news": (f"https://www.bing.com/news/search?format=rss&q={u}", rss)},
            "code": {
                "github": (f"https://api.github.com/search/repositories?per_page=15&q={u}",
                           lambda r: [(x["full_name"], x["html_url"], f"{x['stargazers_count']} stars. {x['description'] or ''}") for x in J(r)["items"]]),
                "stack overflow": (f"https://api.stackexchange.com/2.3/search/excerpts?site=stackoverflow&pagesize=10&q={u}",
                                   lambda r: [(tag(x["title"]), f"https://stackoverflow.com/q/{x['question_id']}", tag(x["excerpt"])) for x in J(r)["items"]]),
                "hacker news": (f"https://hn.algolia.com/api/v1/search?tags=story&hitsPerPage=12&query={u}",
                                lambda r: [(x["title"], x.get("url") or f"https://news.ycombinator.com/item?id={x['objectID']}", f"{x['points']} points") for x in J(r)["hits"]])},
            "science": {
                "openalex": (f"https://api.openalex.org/works?per-page=12&search={u}",
                             lambda r: [(x["title"], x.get("doi") or x["id"], f"{x['publication_year']}, cited {x['cited_by_count']}") for x in J(r)["results"]]),
                "crossref": (f"https://api.crossref.org/works?rows=10&query={u}",
                             lambda r: [((x.get("title") or [""])[0], x["URL"], (x.get("container-title") or [""])[0]) for x in J(r)["message"]["items"]]),
                "arxiv": (f"https://export.arxiv.org/api/query?max_results=10&search_query=all:{u}", rss)},
            "music": {
                "musicbrainz": (f"https://musicbrainz.org/ws/2/release-group?fmt=json&limit=12&query={u}",
                                lambda r: [(x["title"], f"https://musicbrainz.org/release-group/{x['id']}", ", ".join(a["name"] for a in x.get("artist-credit", [])) + " " + x.get("first-release-date", "")) for x in J(r)["release-groups"]]),
                "itunes": (f"https://itunes.apple.com/search?media=music&limit=12&country=fr&term={u}",
                           lambda r: [(x.get("trackName") or x.get("collectionName"), x.get("trackViewUrl") or x.get("collectionViewUrl"), x["artistName"]) for x in J(r)["results"]]),
                "deezer": (f"https://api.deezer.com/search?limit=12&q={u}",
                           lambda r: [(x["title"], x["link"], x["artist"]["name"]) for x in J(r)["data"]]),
                "internet archive": (f"https://archive.org/advancedsearch.php?output=json&rows=12&fl[]=identifier&fl[]=title&fl[]=description&q={u}",
                                     lambda r: [(str(x["title"]), f"https://archive.org/details/{x['identifier']}", tag(str(x.get("description", "")))) for x in J(r)["response"]["docs"]])},
            "social": {
                "bluesky": (f"https://api.bsky.app/xrpc/app.bsky.feed.searchPosts?limit=15&q={u}",
                            lambda r: [(x["author"]["handle"], "https://bsky.app/profile/" + x["author"]["handle"] + "/post/" + x["uri"].split("/")[-1], x["record"].get("text", "")) for x in J(r)["posts"]]),
                "lemmy": (f"https://lemmy.world/api/v3/search?type_=Posts&limit=12&q={u}",
                          lambda r: [(x["post"]["name"], x["post"]["ap_id"], x["community"]["name"]) for x in J(r)["posts"]])},
        }
        words = [w for w in re.findall(r"\w{3,}", q.lower())]
        state, found = {}, {}

        async def ask(field, name, url, parse):
            if name in self.tired and not patient:
                state[name] = "resting"
                return
            try:
                if isinstance(parse, tuple):
                    rows = await asyncio.wait_for(self.mcp(url, *parse), 45 if patient else 14)
                    r = None
                else:
                    r = await asyncio.wait_for(self.get(url, tries=1), 5)
                    rows = parse(r) if r.status_code == 200 else []
                state[name] = len(rows) if r is None or r.status_code == 200 else f"HTTP {r.status_code}"
            except Exception as e:
                if re.search(r"429|rate.?limit", str(e), re.I):
                    self.tired.add(name)        # an engine that asks for a pause gets one
                state[name], rows = "resting" if name in self.tired else type(e).__name__, []
            for i, (title, link, text) in enumerate(rows):
                if not link:
                    continue
                if "/news/apiclick" in link:        # the address of the article, in place of the counter of the engine
                    link = dict(parse_qsl(urlsplit(link).query)).get("url") or link
                key = (field, re.sub(r"^https?://(www\.)?|/$", "", link))
                e = found.setdefault(key, {"field": field, "title": tag(title), "url": link, "text": tag(text)[:400], "by": [], "ranks": {}, "score": 0})
                e["by"] += [name] if name not in e["by"] else []
                e["ranks"].setdefault(name, i + 1)
                e["score"] += 1 / (20 + i)
        await asyncio.gather(*(ask(f, n, *a) for f in fields if f in E for n, a in E[f].items()))
        for e in found.values():
            hay = (e["title"] + " " + e["text"] + " " + e["url"]).lower()
            e["score"] = round(e["score"] * (0.25 + (sum(w in hay for w in words) / len(words) if words else 1)), 5)
        res = sorted(found.values(), key=lambda e: (fields.index(e["field"]), -e["score"]))
        return {"query": q, "ok": bool(res), "engines": state, "results": res, "seconds": round(time.time() - t, 2)}

    # ----- crawl -----
    async def crawl(self, start, limit=20, pattern=None, keep_html=False):
        t, host = time.time(), urlsplit(start).netloc
        root = f"{urlsplit(start).scheme}://{host}"
        import urllib.robotparser
        rp, maps = urllib.robotparser.RobotFileParser(), []
        try:
            r = await self.get(root + "/robots.txt")
            rp.parse(r.text.splitlines() if r.status_code == 200 else [])
            maps = rp.site_maps() or []
        except Exception:
            rp.parse([])
        keep = lambda u: urlsplit(u).netloc == host and public_host(u) and rp.can_fetch("BrowRhogo", u) and \
            (not pattern or re.search(pattern, u)) and not re.search(r"\.(jpe?g|png|gif|webp|svg|css|js|zip|mp[34]|woff2?)(\?|$)", u, re.I)
        todo, seen, done = [start], {start.rstrip("/")}, []

        def add(us):
            for u in us:
                k = u.rstrip("/")
                if k not in seen and keep(u):
                    seen.add(k)
                    todo.append(u)
        for m in (maps or [root + "/sitemap.xml"])[:3]:
            try:
                r = await self.get(m)
                locs = [clean(x) for x in re.findall(r"<loc>(.*?)</loc>", r.text, re.S)] if r.status_code == 200 else []
                if "<sitemapindex" in r.text[:2000]:
                    subs = await asyncio.gather(*(self.get(x) for x in locs[:5]), return_exceptions=True)
                    locs = [clean(x) for s in subs if not isinstance(s, Exception) for x in re.findall(r"<loc>(.*?)</loc>", s.text, re.S)]
                add(locs)
            except Exception:
                pass
        while todo and len(done) < limit:
            batch, todo[:] = todo[:min(8, limit - len(done))], todo[min(8, limit - len(done)):]
            for d in await asyncio.gather(*(self.read(u, keep_html) for u in batch)):
                done.append(d)
                add(u for _, u in d.get("links", []))
        return {"url": start, "ok": any(d["ok"] for d in done), "known": len(seen), "pages": done, "seconds": round(time.time() - t, 2)}

    # ----- parts of a page -----
    async def pick(self, url, css):
        """Only the parts that a CSS selector names, each as a row."""
        d = await self.read(url, keep_html=True)
        html = d.pop("html", "")
        if html:
            d["records"] = await self.cpu(picked, html, url, css)
            d["text"] = "\n\n".join(x["text"] for x in d["records"])
            d["ok"] = bool(d["records"])
            if not d["ok"]:
                d["error"] = f"zero element for {css}"
        return d

    async def inside(self, url, what, code, name):
        """In Chrome: a script of the owner, the page as a PDF, or the list of the files it calls."""
        t, d = time.time(), {"url": url, "ok": False, "way": "chrome, " + what, "text": "", "title": "", "closed": ""}
        if not public_host(url):
            return {**d, "closed": "private address"}
        async with self.tabs:
            p = await self.tab()
            seen = {}
            try:
                p.on("response", lambda r: seen.setdefault(r.url, {"kind": r.request.resource_type, "status": r.status, "type": r.headers.get("content-type", "").split(";")[0], "bytes": int(r.headers.get("content-length") or 0), "url": r.url}))
                r = await p.goto(url, wait_until="domcontentloaded", timeout=25000)
                await self.settle(p)
                d["closed"] = await self.threshold(p, r.status if r else 200, r.headers if r else {})
                d["title"] = await p.title()
                if d["closed"]:
                    return d
                if what == "js":
                    v = await p.evaluate(code)
                    d["text"] = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False, indent=1)
                    if isinstance(v, list) and v and all(isinstance(x, dict) for x in v):
                        d["records"] = v
                elif what == "pdf":
                    await p.pdf(path=str(self.out / name), format="A4", print_background=True)
                    if (self.out / name).stat().st_size > 8_000_000:     # heavy pictures stay out of a file that GitHub keeps
                        await p.evaluate("document.querySelectorAll('img,video,canvas,picture').forEach(e => e.remove())")
                        await p.pdf(path=str(self.out / name), format="A4")
                    d["shot"] = name
                else:
                    d["records"] = [x for x in seen.values() if not x["url"].startswith("data:")]
                    d["text"] = "\n".join(f"- {x['kind']} {x['status']} {x['bytes']} {x['url']}" for x in d["records"])
                d["ok"] = True
                return d
            finally:
                d["seconds"] = round(time.time() - t, 2)
                await self.drop(p)

    # ----- records, watch, shot -----
    async def rows(self, url):
        d = await self.read(url, keep_html=True)
        html = d.pop("html", "")
        if not d.get("records") and html:
            d["records"] = await self.cpu(records, html, d.get("final", url))
            if len(d["records"]) < 4 and d["way"] == "http":
                _, _, h2, final = await self.render(url)
                more = await self.cpu(records, h2, final)
                if len(more) > len(d["records"]):
                    d["records"], d["way"] = more, "chrome"
        return d

    async def watch(self, url):
        d = await self.read(url)
        self.memory.mkdir(parents=True, exist_ok=True)
        f = self.memory / (re.sub(r"\W+", "-", url.split("//")[-1])[:60] + "-" + hashlib.sha1(url.encode()).hexdigest()[:8] + ".txt")
        if not d["ok"]:
            d["change"] = "unread: the previous copy stays"
            return d
        old = f.read_text("utf-8") if f.exists() else None
        if old is None:
            d["change"] = "first reading"
        else:
            diff = [l for l in difflib.unified_diff(old.splitlines(), d["text"].splitlines(), lineterm="", n=0) if not l.startswith(("---", "+++", "@@"))]
            d["change"] = "same text" if not diff else f"{len(diff)} lines differ"
            d["diff"] = diff[:200]
        f.write_text(d["text"], "utf-8")
        return d

    async def shot(self, url, name, **kw):
        d = {"url": url, "ok": False}
        if not public_host(url):
            return {**d, "closed": "private address"}
        t = time.time()
        st, hd, html, final = await self.render(url, self.out / name, **kw)
        c = closed(st, hd, html)
        return {**d, "ok": not c, "closed": c, "final": final, "status": st, "shot": name, "way": "chrome", "seconds": round(time.time() - t, 2)}

    async def look(self, url):
        async with self.tabs:
            t, p = time.time(), await self.tab()
            try:
                r = await p.goto(url, wait_until="domcontentloaded", timeout=25000)
                await self.settle(p)
                c = await self.threshold(p, r.status if r else 200, r.headers if r else {})
                els = [] if c else await p.evaluate(mind.LOOK)
                return {"url": url, "ok": bool(els), "closed": c, "title": await p.title(), "way": "chrome", "seconds": round(time.time() - t, 2),
                        "records": [{"kind": e["kind"], "name": e["name"], "value": e["value"], "options": ", ".join(e.get("options") or [])} for e in els]}
            finally:
                await self.drop(p)

    async def goal(self, url, aim):
        async def gate(p, status=200, headers=None):
            c = await self.threshold(p, status, headers)
            if c:
                raise PermissionError(c)
        if not public_host(url):
            return {"url": url, "ok": False, "closed": "private address"}
        return await mind.goal(self, url, aim, gate, extract)

    # ----- recipes -----
    async def find(self, p, target, kind="click", wait=10):
        """One element from the words a person sees: role and name, label, placeholder, title, text. css=... goes straight."""
        if target.startswith("css="):
            return p.locator(target[4:]).first
        nth = 0
        m = re.match(r"(.*?)\s+#(\d+)$", target, re.S)
        if m:
            target, nth = m.group(1), int(m.group(2)) - 1
        roles = {"click": ("button", "link", "tab", "menuitem", "checkbox", "radio", "option", "switch", "columnheader"),
                 "fill": ("textbox", "searchbox", "combobox", "spinbutton", "slider"),
                 "select": ("combobox", "listbox"), "check": ("checkbox", "radio", "switch")}.get(kind, ())
        end = time.time() + wait
        while True:
            for frame in p.frames:
                for exact in (True, False):
                    cands = [frame.get_by_role(r, name=target, exact=exact) for r in roles]
                    if kind != "click":
                        cands += [frame.get_by_label(target, exact=exact), frame.get_by_placeholder(target, exact=exact)]
                    if kind in ("click", "hover"):
                        cands += [frame.get_by_text(target, exact=exact), frame.get_by_title(target, exact=exact), frame.get_by_alt_text(target, exact=exact)]
                    for c in cands:
                        try:
                            k = 0
                            for i in range(min(await c.count(), 40)):
                                if await c.nth(i).is_visible():
                                    if k == nth:
                                        return c.nth(i)
                                    k += 1
                        except Exception:
                            pass
            if time.time() > end:
                raise LookupError(f"{target!r} is absent from the page")
            await asyncio.sleep(0.3)

    async def act(self, start, steps, tag):
        t = time.time()
        log = {"url": start, "ok": False, "steps": [], "records": [], "texts": [], "shots": [], "way": "chrome", "closed": ""}
        if not public_host(start):
            return {**log, "closed": "private address"}
        async with self.tabs:
            p = await self.tab(accept_downloads=False)
            dialogs = {"accept": False}

            async def dialog(x):
                log["steps"].append(f"dialog: {x.message[:200]}")
                await (x.accept() if dialogs["accept"] else x.dismiss())
            p.on("dialog", lambda x: asyncio.ensure_future(dialog(x)))
            tabs = []
            p.on("popup", tabs.append)
            try:
                r = await p.goto(start, wait_until="domcontentloaded", timeout=25000)
                await self.settle(p)

                async def gate(status=200, headers=None):
                    c = await self.threshold(p, status, headers)
                    if c:
                        log["closed"] = c
                        raise PermissionError(c)
                await gate(r.status if r else 200, r.headers if r else {})
                for step in steps:
                    s0 = time.time()
                    verb, _, arg = step.strip().partition(" ")
                    verb, arg = verb.lower(), arg.strip()
                    left, eq, right = arg.partition(" = ")
                    if tabs:
                        p = tabs.pop()
                        p.on("popup", tabs.append)
                        await p.wait_for_load_state("domcontentloaded")
                    if verb == "click":
                        await (await self.find(p, arg)).click()
                    elif verb == "hover":
                        await (await self.find(p, arg, "hover")).hover()
                    elif verb == "fill":
                        e = await self.find(p, left, "fill")
                        kind = await e.evaluate("e => (e.type||'') + ' ' + (e.autocomplete||'') + ' ' + (e.name||'')")
                        if re.search(r"password|cc-|one-time-code|card.?number|cvc|cvv", kind, re.I):
                            log["closed"] = "secret field"
                            raise PermissionError("secret field: this box belongs to a person")
                        await e.fill(right)
                    elif verb == "select":
                        await (await self.find(p, left, "select")).select_option(label=right)
                    elif verb in ("check", "uncheck"):
                        await (await self.find(p, arg, "check")).set_checked(verb == "check")
                    elif verb == "press":
                        await p.keyboard.press(arg)
                    elif verb == "drag":
                        await (await self.find(p, left, "hover")).drag_to(await self.find(p, right, "hover"))
                    elif verb == "dialogs":
                        dialogs["accept"] = arg == "accept"
                    elif verb == "scroll":
                        for _ in range(int(arg) if arg.isdigit() else 25):
                            h = await p.evaluate("document.documentElement.scrollHeight")
                            await p.mouse.wheel(0, 4000)
                            await asyncio.sleep(0.5)
                            if not arg.isdigit() and h == await p.evaluate("document.documentElement.scrollHeight") and \
                                    await p.evaluate("innerHeight+scrollY >= document.documentElement.scrollHeight-4"):
                                break
                    elif verb == "wait":
                        if re.fullmatch(r"[\d.]+", arg):
                            await asyncio.sleep(min(float(arg), 30))
                        else:
                            await p.get_by_text(arg).first.wait_for(timeout=20000)
                    elif verb == "expect":
                        if arg.lower() not in (await p.inner_text("body")).lower():
                            raise AssertionError(f"{arg!r} is absent from the page")
                    elif verb in ("more", "next"):
                        m = re.match(r"(.*?)(?:\s+x(\d+))?$", arg)
                        n = 0
                        if verb == "next":
                            log["records"] += await self.cpu(records, await p.content(), p.url)
                        while n < min(int(m.group(2) or 10), 100):
                            try:
                                e = await self.find(p, m.group(1), wait=1.5 if n else 6)
                                if not await e.is_enabled():
                                    break
                                await e.click()
                            except LookupError:
                                break
                            n += 1
                            await self.settle(p, 3000)
                            await gate()
                            if verb == "next":
                                log["records"] += await self.cpu(records, await p.content(), p.url)
                        step += f"  ({n} times)"
                    elif verb == "records":
                        log["records"] += await self.cpu(records, await p.content(), p.url)
                    elif verb == "text":
                        log["texts"].append("\n".join(await p.locator(arg).all_inner_texts()) if arg else (await self.cpu(extract, await p.content(), p.url))["text"])
                    elif verb == "shot":
                        n = f"{tag}-{len(log['shots'])+1}.png"
                        await p.screenshot(path=str(self.out / n), full_page=arg == "full")
                        log["shots"].append(n)
                    elif verb == "back":
                        await p.go_back()
                    elif verb == "go":
                        if not public_host(urljoin(p.url, arg)):
                            raise PermissionError("private address")
                        await p.goto(urljoin(p.url, arg), wait_until="domcontentloaded")
                    else:
                        raise ValueError(f"unknown step {verb!r}")
                    if verb in ("click", "press", "select", "check", "uncheck", "go", "back", "drag"):
                        await asyncio.sleep(0.15)
                        await self.settle(p, 2500)
                        await gate()
                    log["steps"].append(f"{step}  [{time.time()-s0:.1f} s]")
                log["ok"] = True
            except Exception as e:
                log["error"] = f"{type(e).__name__}: {str(e).splitlines()[0][:300]}"
                n = f"{tag}-stop.png"
                try:
                    await p.screenshot(path=str(self.out / n))
                    log["shots"].append(n)
                except Exception:
                    pass
            log["final"] = p.url
            log["title"] = await p.title()
            await self.drop(p)
        seen, rows = set(), []
        for x in log["records"]:
            k = json.dumps(x, sort_keys=True)
            if k not in seen:
                seen.add(k)
                rows.append(x)
        log["records"] = rows
        log["seconds"] = round(time.time() - t, 2)
        return log


# ---------- orders ----------
def parse(text):
    jobs, recipe = [], None
    for raw in text.replace("\r", "").split("\n") + [""]:
        line = raw.strip()
        if recipe is not None and line and not re.match(r"open\s+http", line, re.I):
            if not line.startswith("//"):
                recipe.append(line)
            continue
        recipe = None
        if not line or line.startswith(("//", "```", "### ")):
            continue
        verb, _, rest = line.partition(" ")
        low = verb.lower()
        urls = re.findall(r"https?://\S+", line)
        m = re.match(r"search(?:\[([\w, ]+)\])?\s+(.+)", line, re.I)
        tb = re.match(r"table\s+(\d+)\s*\|(.+?)\|(.+)", line, re.I)
        if tb:
            jobs.append(("table", tb[2].strip(), [[c.strip() for c in tb[3].split(",") if c.strip()][:8], min(int(tb[1]), 25)]))
        elif low == "teach" and "|" in rest:
            jobs.append(("teach", rest.split("|", 1)[0].strip(), rest.split("|", 1)[1].strip()))
        elif low in ("osint", "ask", "do") and rest.strip():
            jobs.append((low, rest.strip(), None))
        elif low in ("study", "presence") and rest.strip():
            a = [x.strip() for x in rest.split("|")]
            jobs.append((low, a[0], [[y.strip() for y in x.split(",") if y.strip()] for x in a[1:3]]))
        elif low == "seo" and urls:
            a = rest.split()[1:]
            jobs.append(("seo", urls[0], min(int(a[0]), 200) if a and a[0].isdigit() else 25))
        elif low in ("pick", "js") and urls and "|" in rest:
            jobs.append((low, urls[0], rest.split("|", 1)[1].strip()))
        elif low == "goal" and urls and "|" in rest:
            jobs.append(("goal", urls[0], rest.split("|", 1)[1].strip()))
        elif low == "open" and urls:
            recipe = []
            jobs.append(("open", urls[0], recipe))
        elif m:
            jobs.append(("search", m.group(2), [x.strip() for x in m.group(1).split(",")] if m.group(1) else ["web", "news"]))
        elif low == "crawl" and urls:
            a = rest.split()[1:]
            jobs.append(("crawl", urls[0], [int(a[0]) if a and a[0].isdigit() else 20, a[1] if len(a) > 1 else None]))
        elif low in VERBS and urls:
            jobs += [(low, u, None) for u in urls]
        elif urls and line.startswith("http"):
            jobs += [("read", u, None) for u in urls]
        else:
            jobs.append(("search", line, ["web", "news"]))
    return jobs


def write_csv(path, rows):
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, keys)
        w.writeheader()
        # A leading = + - @ turns into a formula in a spreadsheet: a quote mark keeps it as text.
        w.writerows({k: ("'" + v if isinstance(v, str) and v[:1] in "=+-@" else v) for k, v in r.items()} for r in rows)


async def run(text, out, memory=None, workers=None, mine=None):
    t, jobs = time.time(), parse(text)
    async with Brow(out, memory, workers, mine) as b:
        b.slim = len(jobs) < 3 and all(j[0] in ("read", "search", "pick", "js", "pdf", "assets", "shot", "phone", "look", "watch") for j in jobs)
        gate = asyncio.Semaphore(int(os.environ.get("BROW_ATONCE", 10)))

        b.single = len(jobs) == 1 and jobs[0][0] == "read" and not mine

        async def one(i, job):
            # Ten pages at once: each one goes faster, and the whole run as well.
            if job[0] == "read" and not mine:
                async with gate:
                    return await done(i, job)
            return await done(i, job)

        async def done(i, job):
            verb, what, opt = job
            try:
                if verb == "search":
                    r = await b.search(what, opt)
                elif verb == "crawl":
                    r = await b.crawl(what, *opt)
                elif verb == "goal":
                    r = await b.goal(what, opt)
                elif verb == "do":
                    r = await work.do(b, what)
                elif verb == "ask":
                    r = await mind.osint(b, what)
                elif verb == "osint" and what.startswith("http"):
                    h, live = await asyncio.gather(chase.brief(chase.solve(b, what, flat, closed), 150, {"ok": False, "wins": [], "tried": []}), chase.brief(trial.media(what), 40, None))
                    r = {"url": what, **h}
                    log = []
                    if not live and not h["ok"] and trial.able():
                        f = await chase.brief(trial.hub(b, what), 200, None)
                        rows_ = feed_rows(f["xml"].encode()) if f else []
                        if len(rows_) > 1:
                            live = {"way": f["way"], "records": rows_, "text": "\n".join(f"- {x['date']} [{x['title']}]({x['url']}) {x.get('text', '')[:600]}" for x in rows_)}
                        else:
                            site_ = b.sites.setdefault(urlsplit(what).netloc, {})
                            p = await chase.brief(trial.programs(b, what, skip=site_.get("failed", [])), 330, {"win": None, "log": []})
                            log = p["log"]
                            if p["win"]:
                                site_["program"] = {k: v for k, v in p["win"].items() if k != "out"}
                                live = {"way": "open program, " + p["win"]["source"], "text": p["win"]["out"][:300000]}
                            site_["failed"] = (site_.get("failed", []) + [x["program"] for x in log if x["state"] != "works"])[-60:]
                    r["programs"] = log
                    if live:
                        r.update({k: v for k, v in live.items() if v}, ok=True)
                    if r["ok"]:
                        w = r["wins"][0]
                        r.update(way="found by osint: " + w["address"][:120], text=b.body(w["body"]))
                        h = urlsplit(what).netloc
                        b.sites[h] = {**b.sites.get(h, {}), "routes": [{k: w[k] for k in ("route", "source")} for w in r["wins"] if "{" in w["route"]][:3], "hunted": int(time.time())}
                    r["hunt"] = {k: r[k] for k in ("wins", "tried", "repos", "talks", "seen")}
                    for w in r["wins"]:
                        w.pop("body", None)
                elif verb == "teach":
                    r = b.teach(what, opt)
                elif verb == "osint":
                    r = await chase.task(b, what, mind.ask)
                elif verb == "study":
                    r = await study.study(b, what, opt[0] if opt else [])
                elif verb == "presence":
                    r = await study.presence(b, what, *(opt or [[]]))
                elif verb == "seo":
                    r = await study.audit(b, what, opt)
                elif verb == "table":
                    r = await mind.table(b, what, *opt)
                elif verb == "pick":
                    r = await b.pick(what, opt)
                elif verb in ("js", "pdf", "assets"):
                    r = await b.inside(what, verb, opt, f"{i:03d}.pdf")
                elif verb == "look":
                    r = await b.look(what)
                elif verb == "open":
                    r = await b.act(what, opt, f"{i:03d}")
                elif verb in ("shot", "phone"):
                    kw = {"viewport": {"width": 390, "height": 844}, "device_scale_factor": 2, "is_mobile": True, "has_touch": True}
                    r = await b.shot(what, f"{i:03d}.png", **(kw if verb == "phone" else {}))
                else:
                    r = await {"read": b.read, "records": b.rows, "watch": b.watch}[verb](what)
            except Exception as e:
                r = {"url": what, "ok": False, "error": f"{type(e).__name__}: {str(e)[:300]}"}
            return {"n": i, "order": verb, **r}
        if not b.slim:
            # The extraction workers load their libraries while the first answers travel.
            first = [b.cpu(extract, "<html><body><p>ready</p></body></html>", "https://example.org/") for _ in range(workers or os.cpu_count() or 2)]
            asyncio.ensure_future(asyncio.gather(*first, return_exceptions=True))
        # Chrome weighs ten times the rest: it starts ahead only for the orders that always use it.
        warm = asyncio.ensure_future(b.browser()) if mine or any(j[0] in ("shot", "phone", "look", "open", "goal", "js", "pdf", "assets") for j in jobs) else None        # noqa
        res = await asyncio.gather(*(one(i, j) for i, j in enumerate(jobs, 1)))
        if warm:
            await asyncio.gather(warm, return_exceptions=True)
    o = Path(out)
    md, wall = [], round(time.time() - t, 2)
    good = sum(1 for r in res if r["ok"])
    md.append(f"**{good} of {len(res)} orders answered, {wall} s**\n")
    if os.environ.get("GITHUB_ACTIONS") and os.environ.get("BROW_MANDATE", "").strip().lower() not in ("oui", "yes"):
        md.append("One agreement is missing, asked once for all: with it, BrowRhogo also installs and runs in throwaway containers the free programs that read closed sites. "
                  "Only the owner gives it: https://github.com/MaukTenieb/reporhogo/blob/main/browrhogo/MANDATE.md\n")

    def page(name, r):
        (o / name).write_text(f"# {r.get('title') or r['url']}\n\n{r['url']}\n\n{r['text']}\n", "utf-8")
    for r in res:
        i, head = r["n"], r.get("query") or r["url"]
        md.append(f"## {i}. {r['order']} {head}\n")
        note = [x for x in (r.get("title"), {"copy": "public copy", "record": "record, the page itself is shut", "subject": "same subject elsewhere, the page itself is shut", "neighbours": "neighbouring pages, the page itself is shut"}.get(r.get("kind")), r.get("way"), f"{r.get('seconds', '?')} s", r.get("change"),
                            f"closed: {r['closed']}" if r.get("closed") else "", r.get("error") if not r["ok"] else "") if x]
        md.append(" · ".join(note) + "\n")
        if r["order"] == "search":
            md.append("Engines: " + ", ".join(f"{k} {v}" for k, v in r["engines"].items()) + "\n")
            f = None
            for e in r["results"][:60]:
                if e["field"] != f:
                    f = e["field"]
                    md.append(f"### {f}\n")
                md.append(f"- [{e['title'] or e['url']}]({e['url']}) ({', '.join(e['by'])}) {e['text'][:200]}")
        elif r["order"] == "crawl":
            for k, d in enumerate(r["pages"], 1):
                if d.get("text"):
                    d["file"] = f"{i:03d}-{k:03d}.md"
                    page(d["file"], d)
                md.append(f"- {d['url']} · {d.get('title', '')} · {len(d.get('text', ''))} characters · {d.get('closed') or d.get('way')}")
        elif r["order"] in ("goal", "ask"):
            md.append(f"Goal: {r.get('goal', '')}\n")
            if r.get("answer"):
                md.append(f"**{r['answer']}**\n\n" + (f"« {r['quote']} »\n\n" if r.get("quote") else "") + f"{r.get('final', '')}\n")
            if r.get("state"):
                md.append(f"{r['state']}, {r['read']} addresses read, visit {r['visits']}\n")
            md += [f"- {c['source']} · {c['way']} · « {c['quote']} »" for c in r.get("proof", [])]
            if r.get("others"):
                md.append("\nOther answers met:\n")
                md += [f"- {c['answer']} · {c['source']}" for c in r["others"]]
            if r.get("leads"):
                md.append("\nLeads:\n")
                md += [f"- {u}" for u in r["leads"]]
            for k, x in enumerate(r.get("rounds", []), 1):
                md.append(f"\nRound {k}: {' · '.join(x['queries'])} ({x['useful']} useful pages of {x['read']}; {', '.join(f'{a} {n}' for a, n in x['engines'].items() if n)})")
            md += [f"- {s}" for s in r.get("steps", [])]
        elif r["order"] == "open":
            md += [f"- {s}" for s in r.get("steps", [])]
            md += ["\n" + x[:4000] for x in r.get("texts", [])]
            md += [f"\nPicture: {s}" for s in r.get("shots", [])]
        elif r.get("shot"):
            md.append(f"\nPicture: {r['shot']}")
        elif r.get("text"):
            r["file"] = f"{i:03d}.md"
            page(r["file"], r)
            if r["order"] == "do":
                md.append("\n" + r["text"][:30000])
                md.append("\n### Steps\n")
                md += [f"- {s}" for s in r.get("steps", [])]
            elif r["order"] in ("study", "presence", "seo"):
                md.append("\n" + r["text"][:20000])
            elif r["order"] != "records":
                md.append("\n" + (r["text"][:3000] if len(res) < 6 else r["text"][:400]))
        for k, p in enumerate(r.pop("full", []), 1):
            if p["length"] > 200:
                page(f"{i:03d}-{k:03d}.md", p)
        if r.get("plan"):
            md.append("\n### Ways\n")
            md += [f"- {p['how']} · {p['source']}" for p in r["plan"]]
        h = r.get("hunt") or (r if r.get("repos") is not None else None)
        if h:
            if h.get("seen"):
                md.append(f"\n### Osint: {h['seen']['repositories']} repositories, {h['seen']['threads']} threads, {h['seen']['addresses']} addresses met, {len(h['tried'])} tried\n")
                md += [f"- works: {w['address']} · from {w['source']}" for w in h["wins"]]
                md += [f"- {x['state']}: {x['address'][:140]}" for x in h["tried"] if x["state"] != "works"][:8]
                md += [f"- program {x['program']} ({x['stars']} stars): {x['state']}" for x in h.get("programs") or []]
            if h["repos"]:
                md.append("\n### Repositories\n")
                md += [f"- [{x['name']}]({x['url']}) {x['stars']} stars. {x['about'][:160]}" for x in h["repos"]]
            if h["talks"]:
                md.append("\n### Threads\n")
                md += [f"- [{x['name'][:120].replace('[', '(').replace(']', ')')}]({x['url']})" for x in h["talks"]]
        if r.get("diff"):
            md.append("\n```diff\n" + "\n".join(r["diff"][:80]).replace("```", "'''") + "\n```")
        if r.get("records"):
            r["csv"] = f"{i:03d}.csv"
            write_csv(o / r["csv"], r["records"])
            keys = [k for k in dict.fromkeys(k for x in r["records"] for k in x) if k not in ("image", "text")][:6]
            esc = lambda v: str(v if v is not None else "").replace("|", "/").replace("\n", " ")[:120]
            md.append(f"\n{len(r['records'])} rows, {r['csv']}\n\n|" + "|".join(map(esc, keys)) + "|\n|" + "---|" * len(keys))
            md += ["|" + "|".join(esc(x.get(k)) for k in keys) + "|" for x in r["records"][:25]]
        md.append("")
    (o / "results.md").write_text("\n".join(md), "utf-8")
    (o / "results.json").write_text(json.dumps({"seconds": wall, "orders": res}, ensure_ascii=False, indent=1), "utf-8")
    return res, wall


async def learn(memory, limit=12):
    """After the answers: for each site that gave no page of its own, a search through the forges for a way that works."""
    root = Path(memory).parent
    want = json.loads((root / "wanted.json").read_text("utf-8")) if (root / "wanted.json").exists() else {}
    got, notes = {}, []
    async with Brow(root / "learn", memory) as b:
        gate = asyncio.Semaphore(4)

        async def one(host, url):
            async with gate:
                await search(host, url)

        async def search(host, url):
            try:
                h = await asyncio.wait_for(chase.solve(b, url, flat, closed), 150)
            except Exception as e:
                h = {"wins": [], "seen": {}, "tried": [], "error": f"{type(e).__name__}"}
            routes = [{"route": w["route"], "source": w["source"], "at": time.strftime("%Y-%m-%d"), "proof": url} for w in h["wins"] if "{" in w["route"]][:3]
            try:
                await asyncio.wait_for(twins.find(b, url, "", b.sites.setdefault(host, {})), 75)
            except Exception:
                pass
            got[host] = {"lv": 6, "learned": int(time.time()), **({"routes": routes} if routes else {})}
            log = []
            if not routes and trial.able():
                # Zero open address: the programs themselves, those of the last time aside.
                old = b.sites.get(host, {}).get("failed", [])
                f = await chase.brief(trial.hub(b, url), 200, None)
                if f and len(feed_rows(f["xml"].encode())) > 1:
                    got[host]["hub"] = True
                    log.append({"program": f["way"], "state": "works"})
                else:
                    p = await chase.brief(trial.programs(b, url, skip=old), 330, {"win": None, "log": []})
                    log = p["log"]
                    if p["win"]:
                        got[host]["program"] = {k: v for k, v in p["win"].items() if k != "out"}
                    got[host]["failed"] = (old + [x["program"] for x in log if x["state"] != "works"])[-60:]
            notes.append({"site": host, "url": url, "routes": routes, "seen": h.get("seen"), "forges": h.get("forges"), "tried": [x for x in h["tried"] if x["state"] != "works"][:12], "seconds": h.get("seconds"), "error": h.get("error"), "programs": log})
        await asyncio.gather(*(one(*x) for x in list(want.items())[:limit]))
        b.wanted = {}
        for k, v in got.items():
            b.sites[k] = {**b.sites.get(k, {}), **v}
    (root / "learned.json").write_text(json.dumps(got, ensure_ascii=False), "utf-8")
    (root / "notes.json").write_text(json.dumps(notes, ensure_ascii=False, indent=1), "utf-8")
    for n in notes:
        print(n["site"], n["forges"], n["seen"], n["seconds"], n["error"] or "", [r["route"] for r in n["routes"]] or "zero address", "| programs:", [f"{x['program']}: {x['state']}" for x in n["programs"]] or "zero")


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("orders", nargs="?", help="file of orders; standard input when absent")
    a.add_argument("--out", default="out")
    a.add_argument("--memory", help="folder of the previous readings of watch")
    a.add_argument("--mine", metavar="FOLDER", help="your own computer: visible browser, profile kept in FOLDER, you pass the human checks and sign-ins")
    a.add_argument("--mcp", action="store_true", help="server for an assistant (Claude, Cursor…) on this computer, over standard input and output")
    a.add_argument("--learn", action="store_true", help="search the forges for a way into the sites that stayed shut in the last run")
    x = a.parse_args()
    if x.learn:
        asyncio.run(learn(x.memory))
        sys.exit()
    if x.mcp:
        import serve
        asyncio.run(serve.main(x.memory, x.mine))
        sys.exit()

    def orders():
        if x.orders:
            yield open(x.orders, encoding="utf-8").read()
        elif not sys.stdin.isatty():
            yield sys.stdin.read()
        else:
            while True:
                print("\nOrders, one per line; an empty line starts, an empty first line leaves.")
                lines = list(iter(lambda: input("> "), ""))
                if not lines:
                    return
                yield "\n".join(lines)
    good = True
    for text in orders():
        res, wall = asyncio.run(run(text, x.out, x.memory, mine=x.mine))
        for r in res:
            print("ok " if r["ok"] else "-- ", r["order"], r.get("query") or r["url"], r.get("way", ""), r.get("seconds", ""), r.get("closed", ""), r.get("error", "") if not r["ok"] else "")
        print(f"{sum(r['ok'] for r in res)}/{len(res)} in {wall} s")
        good = good and all(r["ok"] for r in res)
        if x.mine and os.name == "nt" and sys.stdin.isatty():
            os.startfile(Path(x.out).resolve())
    sys.exit(0 if good or not x.mine else 1)
