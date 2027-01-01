"""Wikidata as a base to query: the cells of a comparison, the works of a person. Each value carries its record,
and the encyclopedia article that confirms it when it does."""
import asyncio
import json
import re
from urllib.parse import quote

WD = "https://www.wikidata.org/w/api.php?format=json&"
PROPS = [  # the word of a column -> the properties that answer it, the best first
    (r"capitale|capital\b", ("P36",)), (r"population|habitants", ("P1082",)), (r"superficie|area\b", ("P2046",)), (r"cr[ée]ateur|creator|auteur|author|concepteur|d[ée]velopp|fondateur|founder|designer", ("P287", "P112", "P170", "P50", "P178")),
    (r"licen[cs]e", ("P275", "P6216")), (r"typage|typing", ("P7078",)), (r"langage|programming language|[ée]crit en", ("P277",)), (r"protocol", ("P2700",)), (r"ann[ée]e|date|year|lanc[ée]|sortie|cr[ée]ation|released|founded", ("P571", "P577", "P580", "P1619")),
    (r"r[ée]alisateur|director", ("P57",)), (r"genre|style", ("P136",)), (r"label", ("P264",)), (r"pays|country", ("P17", "P495", "P27")), (r"si[èe]ge|headquarter", ("P159",)), (r"effectif|employ", ("P1128",)), (r"monnaie|currency", ("P38",)),
    (r"langue|language", ("P37", "P407", "P364")), (r"syst[èe]me|\bos\b|platform", ("P306",)), (r"site|url|adresse", ("P856",)), (r"directeur|pr[ée]sident|dirig|\bceo\b|head", ("P488", "P169", "P1037", "P35"))]
pids = lambda col: next((p for w, p in PROPS if re.search(w, col, re.I)), ())


async def polite(b, url):
    """Wikidata counts its visitors: an answer that asks for patience gets it, up to four times."""
    for turn in range(4):
        r = await b.get(url, limit=90_000_000)
        if r.status_code == 200:
            try:
                return r.json()
            except ValueError:
                pass
        wait = str(getattr(r, "headers", {}).get("retry-after", ""))
        await asyncio.sleep(min(int(wait), 12) if wait.isdigit() else 1 + 2 * turn)
    return {}


async def entities(b, ids, props="claims|labels|aliases|descriptions|sitelinks"):
    got = {}
    for i in range(0, len(ids), 25):        # one after the other: the record of a country weighs a megabyte
        got.update((await polite(b, WD + f"action=wbgetentities&languages=fr|en|mul&props={props}&ids=" + "|".join(ids[i:i + 25]))).get("entities", {}))
    return got


label = lambda e: next((e["labels"][l]["value"] for l in ("fr", "mul", "en") if l in e.get("labels", {})), "")


async def seek(b, name, limit=8):
    got = [await polite(b, WD + f"action=wbsearchentities&type=item&limit={limit}&uselang={l}&language={l}&search={quote(name)}") for l in ("en", "fr")]
    return list(dict.fromkeys(x["id"] for d in got for x in d.get("search", [])))


def traits(e):
    kinds = {c["mainsnak"].get("datavalue", {}).get("value", {}).get("id") for c in e.get("claims", {}).get("P31", [])} - {None}
    words = {w for d in e.get("descriptions", {}).values() for w in re.findall(r"[^\W\d_]{5,}", d["value"].lower())}
    return set() if "Q4167410" in kinds else kinds | words


async def family(b, items):
    """« Python, Ruby, Go »: of all that bear these names, the ones that share a nature."""
    found = await asyncio.gather(*(seek(b, x) for x in items))
    ents = await entities(b, list(dict.fromkeys(q for f in found for q in f)))
    weight = lambda q: len(ents.get(q, {}).get("sitelinks", {}))
    tr = {q: traits(e) for q, e in ents.items()}
    score = {}
    for t in {t for s in tr.values() for t in s}:
        holders = [max((weight(q) for q in f if t in tr.get(q, ())), default=-1) for f in found]
        score[t] = (sum(h >= 0 for h in holders), sum(h for h in holders if h > 0))
    shared = [t for t in score if score[t][0] > 1] if len(items) > 1 else []
    top = max((score[t][0] for t in shared), default=0)
    strong = {t for t in shared if score[t][0] == top}
    return [ents.get(max((q for q in f if tr.get(q)), key=lambda q: (len(tr[q] & strong), weight(q)), default="")) for f in found]


OFFICE = ("P1037", "P488", "P169", "P3975", "P6", "P35")


def values(e, props):
    """The current values of the first property that the record fills: ids, years, numbers, text."""
    for p in props:
        cs = [c for c in e.get("claims", {}).get(p, []) if c.get("rank") != "deprecated" and c["mainsnak"].get("datavalue")]
        if not cs:
            continue
        best = [c for c in cs if c["rank"] == "preferred"]
        when = lambda c: max((q["datavalue"]["value"]["time"] for k in ("P585", "P580") for q in c.get("qualifiers", {}).get(k, []) if q.get("datavalue")), default="")
        if not best:
            best = [c for c in cs if "P582" not in c.get("qualifiers", {})] or ([] if p in OFFICE else cs)
            if not best:
                continue        # every holder has left: an old name would mislead
            if p in ("P1082", "P1128"):
                best = [max(best, key=when)]
        if p in ("P571", "P577", "P580", "P1619"):
            best = [min(best, key=lambda c: c["mainsnak"]["datavalue"]["value"]["time"])]
        out = []
        for c in best[:4]:
            v = c["mainsnak"]["datavalue"]["value"]
            if isinstance(v, str):
                out.append(v)
            elif "id" in v:
                out.append(v["id"])
            elif "time" in v:
                out.append(re.sub(r"-00", "", v["time"][1:11]) if v.get("precision", 9) > 9 else v["time"][1:5])
            elif "amount" in v:
                out.append(v["amount"].lstrip("+"))
        if out:
            return p, out
    return "", []


async def cells(b, items, cols):
    """One row per item: {column: (value, sources)}."""
    ents = await family(b, items)
    need, raw = set(), []
    for e in ents:
        row = {c: values(e, pids(c)) if e else ("", []) for c in cols}
        raw.append(row)
        need |= {v for _, vs in row.values() for v in vs if re.fullmatch(r"Q\d+", v)}
    names = {k: label(x) for k, x in (await entities(b, list(need), "labels")).items()} if need else {}

    async def page(e):
        for l in ("en", "fr"):
            s = (e or {}).get("sitelinks", {}).get(l + "wiki")
            if s:
                r = await b.get(f"https://{l}.wikipedia.org/w/api.php?action=query&prop=extracts&explaintext=1&format=json&titles={quote(s['title'])}")
                return f"https://{l}.wikipedia.org/wiki/{quote(s['title'].replace(' ', '_'))}", next(iter(r.json()["query"]["pages"].values())).get("extract", "")
        return "", ""
    pages = await asyncio.gather(*(page(e) for e in ents), return_exceptions=True)
    out = []
    for e, row, pg in zip(ents, raw, pages):
        link, text = pg if isinstance(pg, tuple) else ("", "")
        res = {}
        for c, (p, vs) in row.items():
            show = [names.get(v, v) for v in vs]
            show = list(dict.fromkeys(v for v in show if v and not re.fullmatch(r"Q\d+", v)))
            if show:
                seen = any((v[:4] if re.match(r"\d{4}(-|$)", v) else v).lower() in text.lower() for v in show)
                res[c] = (", ".join(show), [f"https://www.wikidata.org/wiki/{e['id']}#{p}"] + ([link] if seen else []))
        out.append(res)
    return out


ASKED = [  # the words of a question -> the property that answers it, the shape of the answer
    (r"qui (?:dirige|pr[ée]side)|who (?:runs|leads|heads|directs)|directeur|director of|\bceo\b|pr[ée]sident", ("P1037", "P488", "P169", "P3975")), (r"population|combien d.habitants|how many (?:people|inhabitants)", ("P1082",)), (r"capitale|capital of", ("P36",)),
    (r"meurt|\bmort\b|d[ée]c[èe]s|\bdied?\b", ("P570",)), (r"\bn[ée]e?\b|na[iî]t|naissance|\bborn\b", ("P569",)), (r"sort(?:ie)?\b|para[iî]t|parution|paru|publi|released?", ("P577",)), (r"fond[ée]|cr[ée][ée]|founded|created", ("P571",)),
    (r"auteur|[ée]crit|wrote|author", ("P50",)), (r"r[ée]alis|directed", ("P57",)), (r"label", ("P264",)), (r"superficie|area of", ("P2046",)), (r"maire|mayor", ("P6",)), (r"version stable|stable version|derni[èe]re version|latest version", ("P348",))]


async def named(b, name):
    """What a name means to the readers of an encyclopedia: its article, redirects followed, a page of namesakes set aside."""
    for l in ("fr", "en"):
        r = await b.get(f"https://{l}.wikipedia.org/w/api.php?action=query&redirects=1&prop=pageprops&format=json&titles={quote(name[:1].upper() + name[1:])}")
        pp = next(iter(r.json().get("query", {}).get("pages", {"": {}}).values())).get("pageprops", {})
        if pp.get("wikibase_item") and "disambiguation" not in pp:
            return pp["wikibase_item"]
    return ""


async def answer(b, aim, who):
    """One precise answer that Wikidata states and an encyclopedia article confirms: two bases, a few seconds."""
    props = next((p for w, p in ASKED if re.search(w, aim, re.I)), ())
    if not props or not who:
        return None
    name, ctx = max(who, key=lambda w: (len(w.split()) > 1, -who.index(w))), [w.lower() for w in who]
    m = re.search(r"\b(?:de|du|d['’]|of|le|la|l['’]|the)\s*(" + re.escape(name) + r"(?:\s+[\w'’.-]+){0,2})", aim, re.I)
    ids = []
    for n in dict.fromkeys(x.strip(" ?.") for x in ((re.sub(r"\s+(?:de|d['’]|du|by|of|en|in)\b.*", "", m[1]) if m else ""), name) if x):
        ids += await seek(b, n, 7)
    ents = [e for e in (await entities(b, list(dict.fromkeys(ids))[:30])).values() if traits(e)]
    rest = [w for w in ctx if w != name.lower()]
    best, bare_ = None, lambda s: re.sub(r"^(?:the|le|la|les|l['’])\s*|[\W_]+", "", s.lower())
    called = {bare_(x.strip(" ?.")) for x in (name, m[1] if m else name)}
    exact = [e for e in ents if any(bare_(x["value"]) in called for x in list(e.get("labels", {}).values()) + [y for l in e.get("aliases", {}).values() for y in l])]
    exact.sort(key=lambda e: -len(e.get("sitelinks", {})))
    if not rest:        # one name alone: the thing that the encyclopedia files under it, and nothing beside it
        full = (m[1] if m else name).strip(" ?.")
        q = await named(b, full) or await named(b, name)
        exact = list((await entities(b, [q])).values()) if q else []
    # The best known bearer of the name, and nobody else: a neighbour's director would be a false answer.
    for e in exact[:12]:
        p, vs = values(e, props)
        if not vs:
            continue
        link = next((l for l in ("fr", "en") if l + "wiki" in e.get("sitelinks", {})), "")
        if not link:
            continue
        title = e["sitelinks"][link + "wiki"]["title"]
        r = await b.get(f"https://{link}.wikipedia.org/w/api.php?action=query&prop=revisions|extracts&rvprop=content&rvslots=main&explaintext=1&format=json&titles={quote(title)}")
        pg = next(iter(r.json()["query"]["pages"].values()))
        text = pg.get("extract", "") + "\n" + (pg.get("revisions") or [{}])[0].get("slots", {}).get("main", {}).get("*", "")
        if rest and not all(any(t in text[:30000].lower() for t in w.split()) for w in rest):
            continue        # another work of the same name
        names = {k: label(x) for k, x in (await entities(b, [v for v in vs if re.fullmatch(r"Q\d+", v)], "labels")).items()}
        show = [names.get(v, v) for v in vs]
        bare = re.sub(r"(?<=\d)[\s\u202f\u00a0.,](?=\d{3}\b)", "", text)
        hit = next((l.strip() for l in bare.split("\n") for v in show if (v[:4] if re.match(r"\d{4}(-|$)", v) else v).lower() in l.lower()), "")
        if show and hit:
            best = (", ".join(show), e, p, link, title, hit)
            break
    if not best:
        return await box(b, aim, exact[0] if exact and not rest else None) or (await press(b, aim, name) if props[0] in OFFICE else None)
    v, e, p, link, title, hit = best
    if p in OFFICE:
        # An office changes hands: the name has to stand as the holder of today in the article. Otherwise the press decides.
        now = await box(b, aim, e)
        if not now or not {w for w in re.findall(r"[^\W\d_]{4,}", now["answer"].lower())} & {w for w in re.findall(r"[^\W\d_]{4,}", v.lower())}:
            return await press(b, aim, name)
        return {**now, "state": "established", "proof": now["proof"] + [{"answer": v, "source": f"https://www.wikidata.org/wiki/{e['id']}#{p}", "quote": f"{label(e)}: {v}", "way": "record"}]}
    if re.search(r"ann[ée]e|year", aim, re.I):
        v = v[:4]
    at = hit.lower().find(v[:4].lower())
    return {"ok": True, "answer": v, "state": "established", "others": [], "proof": [
        {"answer": v, "source": f"https://www.wikidata.org/wiki/{e['id']}#{p}", "quote": f"{label(e)}, {next((d['value'] for d in e.get('descriptions', {}).values()), '')}: {v}", "way": "record"},
        {"answer": v, "source": f"https://{link}.wikipedia.org/wiki/{quote(title.replace(' ', '_'))}", "quote": re.sub(r"[\[\]{}|']+", " ", hit[max(0, at - 120):at + 140]).strip(), "way": "http"}]}


FIELDS = [(r"qui (?:dirige|pr[ée]side)|who (?:runs|leads|heads)|directeur|director|pr[ée]sident", r"dirigeants?|pr[ée]sident\w*|directeur\w*|direction|director|president|leader_name|chairman|ceo|head"),
          (r"version", r"derni[èe]re version|latest[ _]release[ _]version|version stable"), (r"maire|mayor", r"maire|mayor|leader_name")]


async def box(b, aim, e):
    """The summary table of the encyclopedia article, when the base itself stays empty: one source, and the answer says so."""
    want = next((f for w, f in FIELDS if re.search(w, aim, re.I)), "")
    for l in ("fr", "en") if e and want else ():
        s = e.get("sitelinks", {}).get(l + "wiki")
        if not s:
            continue
        r = await b.get(f"https://{l}.wikipedia.org/w/api.php?action=query&prop=revisions&rvprop=content&rvslots=main&format=json&titles={quote(s['title'])}")
        text = next(iter(r.json()["query"]["pages"].values())).get("revisions", [{}])[0].get("slots", {}).get("main", {}).get("*", "")
        for m in re.finditer(rf"^\s*\|\s*({want})\s*=\s*(.+)$", text[:30000], re.M | re.I):
            v = re.sub(r"<ref.*?(?:</ref>|/>)|<!--.*?-->", "", m[2])
            v = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]+)\]\]", r"\1", v)
            v = re.sub(r"\{\{[^{}]*\}\}|<[^>]+>|'{2,}|[{}\[\]]", " ", v)
            v = re.sub(r"\s+", " ", v).strip(" ,;|")
            if 2 < len(v) < 120 and re.search(r"[A-ZÀ-Ý]|\d", v):
                return {"ok": True, "answer": v, "state": "one source", "others": [], "proof": [{"answer": v, "source": f"https://{l}.wikipedia.org/wiki/{quote(s['title'].replace(' ', '_'))}", "quote": f"{m[1].strip()} : {v}", "way": "http"}]}
        # The list of the holders of an office: « Depuis 2021 : X » under the heading « Présidents ».
        for part in re.split(r"^(?==+[^=])", text, flags=re.M) if want != FIELDS[1][1] else []:
            head = part.split("\n", 1)[0]
            m = re.search(r"^\*+\s*(?:depuis|since|from)\b([^\[\n]{0,40})\[\[(?:[^\]|]*\|)?([^\]]+)\]\]", part, re.M | re.I) or re.search(r"^\*+\s*(\d{4}\s*[-–—]\s*(?:pr[ée]sent|aujourd.hui|en cours|\.{3}|…)?\s*:)[^\[\n]{0,10}\[\[(?:[^\]|]*\|)?([^\]]+)\]\]", part, re.M | re.I)
            if m and re.search(rf"(?:{want})", head, re.I):
                v = m[2].strip()
                return {"ok": True, "answer": v, "state": "one source", "others": [], "proof": [{"answer": v, "source": f"https://{l}.wikipedia.org/wiki/{quote(s['title'].replace(' ', '_'))}", "quote": f"{head.strip('= ')} : {re.sub(r'[*]+ *', '', m[0].split('[[')[0]).strip(' :')}, {v}", "way": "http"}]}
    return None


NAME = r"(?:[A-ZÀ-Ý][\w’'-]+\s+(?:(?:de|des|du|d['’]|le|la|von|van|der|ben|el|al)\s+)?){1,2}[A-ZÀ-Ý][\w’'-]+"
TAKES = r"nomm[ée]e?|reconduite?|[ée]lue?|prend (?:la t[êe]te|les commandes|ses fonctions|officiellement)|succ[èe]de|remplace|nouve(?:au|lle) (?:patronn?e?|pr[ée]sidente?|directeur|directrice)|(?:actuel(?:le)?\s+)?(?:pr[ée]sidente?(?:[- ](?:directeur|directrice))?|directeur|directrice|PDG)|(?:is |has been |was )?(?:named|appointed|re-?elected|elected)|takes over|new (?:director|president|head|chief|ceo)|(?:current )?(?:director|president|chief executive|ceo|chair(?:man|woman)?)"
LEAVES = r"(?:remplace(?:ment de|r)?|succ[èe]de(?:r)? [àa]|successeur de|d[ée]mission de|d[ée]part de|ancien(?:ne)?|ex-?|former|replac(?:es|ing)|succeed(?:s|ing)|resignation of|predecessor|apr[èe]s)\s+(?:\w+\s+){0,3}?$"


def holders_met(rows, name):
    """Names that titles and first lines give to an office: one vote per site, those who leave set aside."""
    key = [w for w in re.findall(r"[^\W\d_]{4,}", name.lower())]
    votes = {}
    for x in rows:
        for s in re.split(r"(?<=[.!?…])\s+|\s[|–—]\s", x["title"] + " . " + x["text"]):
            low = s.lower()
            if not all(w in low for w in key):
                continue
            for m in re.finditer(NAME, s):
                who = m[0].strip()
                if any(w in who.lower() for w in key) or re.search(r"^(?:Le|La|Les|The|Un|Une|Son|Sa|Mus[ée]e|Centre|Radio|Minist|Pr[ée]sident|Conseil|Palais|Ch[âa]teau)\b", who):
                    continue
                if re.search(LEAVES, s[max(0, m.start() - 60):m.start()], re.I) or re.search(r"^\W{0,3}(?:d[ée]missionne|quitte|a quitt[ée]|resign|steps? down|leaves)", s[m.end():m.end() + 30], re.I):
                    continue
                if re.search(TAKES, s[m.end():m.end() + 90], re.I) or re.search(rf"(?:{TAKES})\W+(?:\w+\W+){{0,2}}$", s[max(0, m.start() - 60):m.start()], re.I):
                    site = ".".join(re.sub(r"^https?://", "", x["url"]).split("/")[0].split(".")[-2:])
                    votes.setdefault(who.split()[-1].lower(), {}).setdefault(site, {"answer": who, "source": x["url"], "quote": s.strip()[:260], "way": "press"})
    return sorted(votes.values(), key=len, reverse=True)


async def press(b, aim, name):
    """Who holds an office today: the base and the encyclopedia come late, the press votes. Three sites at least, and a clear lead."""
    y = __import__("time").strftime("%Y")
    got = await asyncio.gather(*(b.search(q, ("web", "news")) for q in (f"{name} nommé président directeur", f"{name} président directeur {y}", f"{name} new director president appointed", f"qui dirige {name}")), return_exceptions=True)
    rows = list({x["url"]: x for g in got if isinstance(g, dict) for x in g["results"]}.values())
    top = holders_met(rows, name)
    if not top or len(top[0]) < 3 or len(top) > 1 and len(top[0]) < 1.4 * len(top[1]):
        return None
    proof = list(top[0].values())
    full = max((p["answer"] for p in proof), key=lambda a: sum(p["answer"] == a for p in proof))
    return {"ok": True, "answer": full, "state": "established", "others": [list(v.values())[0] for v in top[1:3]], "proof": proof[:6]}


async def datasets(b, words, shape):
    """Open data: the catalogue of the French State, Zenodo and the European portal, each file with its format and its holder."""
    async def france():
        r = await b.get(f"https://www.data.gouv.fr/api/1/datasets/?page_size=12&q={quote(words)}")
        return [{"title": d["title"] + " / " + (f.get("title") or ""), "url": f["url"], "format": (f.get("format") or "").lower(), "holder": (d.get("organization") or {}).get("name", ""), "date": (f.get("last_modified") or "")[:10], "page": d["page"], "weight": (d.get("metrics") or {}).get("followers", 0) or 0} for d in r.json().get("data", []) for f in d.get("resources", [])[:12]]

    async def zenodo():
        r = await b.get(f"https://zenodo.org/api/records?size=8&type=dataset&q={quote(words)}")
        return [{"title": d["metadata"]["title"] + " / " + f["key"], "url": f["links"]["self"], "format": f["key"].rsplit(".", 1)[-1].lower(), "holder": "Zenodo", "date": d["metadata"].get("publication_date", ""), "page": d["links"].get("self_html", ""), "weight": 0} for d in r.json()["hits"]["hits"] for f in d.get("files", [])[:6]]
    got = [x for g in await asyncio.gather(france(), zenodo(), return_exceptions=True) if isinstance(g, list) for x in g]
    need = [w[:5].lower() for w in re.findall(r"[^\W\d_]{4,}", words)]
    got = [x for x in got if (not shape or shape in x["format"] or x["url"].lower().split("?")[0].endswith("." + shape)) and sum(w in x["title"].lower() for w in need) >= max(1, len(need) // 2)]
    file_ = lambda x: (x["title"].rsplit(" / ", 1)[-1] + " " + x["url"].rsplit("/", 1)[-1]).lower()
    got.sort(key=lambda x: (-sum(w in x["title"].lower() for w in need) - 2 * sum(w in file_(x) for w in need), -x["weight"], x["date"] and -int(re.sub(r"\D", "", x["date"])[:8] or 0)))
    return got[:15]


async def members(b, aim, cols):
    """« les pays de l'Union européenne avec capitale et population »: the members of today, one row each, one property per column."""
    m = re.search(r"\b(?:pays|[ée]tats|countries|states|members?|membres)\b(?:\s+membres)?\s+(?:de|du|des|of)\s*(?:l['’]|la |le |les |the )?(.+?)(?:\s+(?:avec|with|et leur|:)\b|[.?!]|$)", aim, re.I)
    q = await named(b, m[1].strip()) if m else ""
    if not q:
        return []
    s = f"SELECT DISTINCT ?w WHERE {{ ?w p:P463 ?s . ?s ps:P463 wd:{q} . FILTER NOT EXISTS {{ ?s pq:P582 ?e }} ?w wdt:P31 ?k . VALUES ?k {{ wd:Q3624078 wd:Q6256 }} }} LIMIT 300"
    r = await b.get("https://query.wikidata.org/sparql?format=json&query=" + quote(s), headers={"Accept": "application/sparql-results+json"})
    ids = [x["w"]["value"].rsplit("/", 1)[-1] for x in r.json()["results"]["bindings"]]
    if len(ids) < 3:
        return []
    ents = await entities(b, ids)
    raw = [(e, {c: values(e, pids(c))[1] for c in cols[1:] if pids(c)}) for e in ents.values()]
    need = list({v for _, row in raw for vs in row.values() for v in vs if re.fullmatch(r"Q\d+", v)})
    names = {k: label(x) for k, x in (await entities(b, need, "labels")).items()} if need else {}
    return sorted(({cols[0]: label(e), **{c: ", ".join(dict.fromkeys(names.get(v, v) for v in vs)) for c, vs in row.items()}, "url": "https://www.wikidata.org/wiki/" + e["id"]} for e, row in raw), key=lambda r: r[cols[0]])


async def works(b, who, aim):
    """The films or the books of a person, with their first year: rows of title and date."""
    film = bool(re.search(r"films?\b|movies?|filmograph", aim, re.I))
    if not film and not re.search(r"\blivres?\b|\bbooks?\b|romans?\b|novels?|bibliograph|nouvelles\b", aim, re.I):
        return []
    ents = await entities(b, await seek(b, who))
    people = [e for e in ents.values() if "Q5" in traits(e)]
    if not people:
        return []
    q = max(people, key=lambda e: len(e.get("sitelinks", {})))["id"]
    part = "?w wdt:P57 wd:%s." % q if film else "?w wdt:P50 wd:%s." % q
    novel = " { ?w wdt:P7937 wd:Q8261 } UNION { ?w wdt:P31 wd:Q8261 }" if re.search(r"romans?\b|novels?", aim, re.I) and not film else ""
    for extra in ([novel, ""] if novel else [""]):
        s = f'SELECT ?w ?wLabel (MIN(?d) AS ?y) (COUNT(DISTINCT ?l) AS ?n) WHERE {{ {part}{extra} OPTIONAL {{ ?w wdt:P577 ?d }} OPTIONAL {{ ?l schema:about ?w }} SERVICE wikibase:label {{ bd:serviceParam wikibase:language "fr,en,mul". }} }} GROUP BY ?w ?wLabel ORDER BY ?y LIMIT 300'
        r = await b.get("https://query.wikidata.org/sparql?format=json&query=" + quote(s), headers={"Accept": "application/sparql-results+json"})
        rows = [{"title": x["wLabel"]["value"], "date": x.get("y", {}).get("value", "")[:4], "url": x["w"]["value"].replace("http:", "https:").replace("/entity/", "/wiki/")} for x in r.json()["results"]["bindings"]
                if not re.fullmatch(r"Q\d+", x["wLabel"]["value"]) and (film or extra or int(x["n"]["value"]) > 0)]
        if len(rows) > 3:
            return rows
    return []
