"""The same thing, today: a shut page has a twin that its makers, or an open base, publish to all. BrowRhogo reads
it live, names its source, and keeps the dated copy of the page beside it."""
import asyncio, os, re, time
from urllib.parse import quote, unquote, urlsplit

import mind

MB, LB = "https://musicbrainz.org/ws/2/", "https://api.listenbrainz.org/1/popularity/"
MUSIC = [r"last\.fm/(?:\w\w/)?music/([^/?#]+)(?:/([^/?#+][^/?#]*))?/?(?:[?#].*)?$", r"genius\.com/artists/([^/?#]+)()", r"rateyourmusic\.com/artist/([^/?#]+)()",
         r"rateyourmusic\.com/release/[\w-]+/([^/?#]+)/([^/?#]+)"]


def plain(s):
    return re.sub(r"[-_+]+", " ", unquote(s)).strip()


def same(a, b):
    k = lambda s: re.sub(r"[\W_]+", "", mind.norm(s))
    return bool(k(a)) and k(a) == k(b)


def kind(url):
    m = re.search(r"//(?:www\.)?instagram\.com/([\w.]{2,30})/?(?:[?#].*)?$", url)
    if m and m[1] not in ("explore", "reels", "accounts", "about", "p", "reel"):
        return "threads", m[1], ""
    m = re.search(r"//(?:www\.)?vimeo\.com/(?:\w+/)*(\d{6,})", url)
    if m:
        return "vimeo", m[1], ""
    for p in MUSIC:
        m = re.search(p, url)
        if m:
            return "music", plain(m[1]), plain(m[2] or "")
    return None


async def js(b, u, post=None):
    try:
        for turn in range(3):
            if "musicbrainz" in u:
                await b.turn("musicbrainz", 50)
            r = await (b.http.post(u, json=post, timeout=15) if post else b.get(u, tries=2))
            if r.status_code not in (429, 503):
                break
            await asyncio.sleep(2 * (turn + 1))
        return r.json() if r.status_code == 200 else None
    except Exception:
        return None


def pick(cands, copy):
    """Namesakes: the one whose titles stand in the copy of the page. Zero shared title, zero answer."""
    low = mind.norm(copy)
    score = lambda c: sum(len(t) > 3 and re.search(r"(?<!\w)" + re.escape(t) + r"(?!\w)", low) is not None for t in {mind.norm(g["title"]) for g in c["groups"]} - {mind.norm(c["name"])})
    best = max(cands, key=score, default=None)
    if not best:
        return None
    if score(best) >= (1 if len(cands) == 1 else 2):
        return best
    return best if not copy and len(cands) == 1 else None


async def music(b, name, album, copy):
    found = await js(b, MB + "artist?fmt=json&limit=10&query=" + quote(f'artist:"{name}"'))
    hits = [a for a in (found or {}).get("artists", []) if same(a["name"], name)][:5]
    for a in hits:
        g = await js(b, MB + f"release-group?artist={a['id']}&inc=ratings&fmt=json&limit=100")
        a["groups"] = (g or {}).get("release-groups", [])
    a = pick(hits, copy)
    if not a:
        return None
    people, songs, top, deezer = await asyncio.gather(js(b, LB + "artist", {"artist_mbids": [a["id"]]}), js(b, LB + "top-recordings-for-artist/" + a["id"]),
                                                      js(b, LB + "top-release-groups-for-artist/" + a["id"]), js(b, "https://api.deezer.com/search/artist?limit=10&q=" + quote(name)))
    md, src = [f"{a['name']}" + (f", {a['disambiguation']}" if a.get("disambiguation") else "") + f" · https://musicbrainz.org/artist/{a['id']}"], ["MusicBrainz"]
    if people and people[0].get("total_listen_count"):
        md.append(f"ListenBrainz: {people[0]['total_listen_count']} listens, {people[0].get('total_user_count')} listeners.")
        src.append("ListenBrainz")
    if isinstance(songs, list) and songs:
        md.append("Most played tracks (ListenBrainz):\n" + "\n".join(f"- {s.get('recording_name')} · {s.get('release_name') or ''} · {s.get('total_listen_count')} listens, {s.get('total_user_count')} listeners" for s in songs[:15]))
    # Deezer has namesakes too: its artist counts when one of its albums is an album of ours.
    titles = {mind.norm(g["title"]) for g in a["groups"]}
    for d in [x for x in (deezer or {}).get("data", []) if same(x["name"], name)][:3]:
        al = await js(b, f"https://api.deezer.com/artist/{d['id']}/albums?limit=50")
        if sum(mind.norm(x["title"]) in titles for x in (al or {}).get("data", [])) >= 1:
            md.append(f"Deezer: {d.get('nb_fan')} fans, {d.get('nb_album')} albums · {d['link']}")
            src.append("Deezer")
            break
    plays = {t.get("release_group_mbid"): t for t in top or []} if isinstance(top, list) else {}
    rows = [{"title": g["title"], "type": "/".join(x for x in [g.get("primary-type")] + (g.get("secondary-types") or []) if x), "date": g.get("first-release-date", ""), "rating": (g.get("rating") or {}).get("value") or "", "votes": (g.get("rating") or {}).get("votes-count") or "",
             "listens": plays.get(g["id"], {}).get("total_listen_count", ""), "url": "https://musicbrainz.org/release-group/" + g["id"]} for g in a["groups"]]
    if album:
        rows = [r for r in rows if same(r["title"], album)]
        if not rows:
            return None
    rows.sort(key=lambda r: r["date"] or "9999")
    md.append("Releases (MusicBrainz, rating out of 5):\n" + "\n".join(f"- {r['date'] or '?'} {r['title']} ({r['type']})" + (f" · {r['rating']}/5, {r['votes']} votes" if r["rating"] else "") + (f" · {r['listens']} listens" if r["listens"] else "") for r in rows))
    return {"from": ", ".join(src), "text": "\n\n".join(md), "records": rows}


async def threads(b, handle):
    d = await b.read(f"https://www.threads.com/@{handle}", hunt=False, last=False)
    return {"from": "Threads, same account", "text": d["text"][:60000], "records": []} if d["ok"] and not d["closed"] and f"(@{handle.lower()})" in d["title"].lower() else None


async def vimeo(b, n):
    o, d = await asyncio.gather(js(b, f"https://vimeo.com/api/oembed.json?url=https://vimeo.com/{n}"), b.read(f"https://player.vimeo.com/video/{n}", hunt=False, last=False))
    facts = "\n".join(f"- {k}: {o[k]}" for k in ("title", "author_name", "author_url", "upload_date", "duration", "description") if (o or {}).get(k))
    body = d["text"] if d["ok"] and not d["closed"] else ""
    return {"from": "Vimeo, official player and oEmbed", "text": facts + "\n\n" + body, "records": []} if facts or body else None


async def twin(b, url, copy=""):
    """What an open source says of the same thing now, with its name and the hour."""
    k = kind(url)
    if not k:
        return None
    what, name, more = k
    got = await (threads(b, name) if what == "threads" else vimeo(b, name) if what == "vimeo" else music(b, name, more, copy))
    if got:
        got["head"] = f"## Live, {time.strftime('%Y-%m-%d %H:%M', time.gmtime())} UTC: {got['from']}"
    return got
