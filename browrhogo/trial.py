"""The trial: BrowRhogo installs the free programs that others published for a closed site, runs them in a throwaway
container and keeps the one that gives the content asked. Zero key, zero sign-in, zero disguise, zero answer to a human check."""
import asyncio, json, os, re, shutil, sys, time, uuid
from urllib.parse import quote, urlsplit

import hunt, mind

UA = "Mozilla/5.0 (compatible; BrowRhogo/1.0; robot reading on behalf of a person; +https://github.com/MaukTenieb/reporhogo/tree/main/browrhogo)"
# Programs that fool a human check, or that wear the face of a person, stay out; so do those that ask for a key.
DISGUISE = r"cloudscraper|undetected|flaresolverr|curl[_-]?cffi|impersonat|camoufox|stealth|captcha|tls[_-]client|nodriver|patchright|botasaurus|rebrowser|fake[_-]?user[_-]?agent|got-scraping|cycletls|seleniumbase|zendriver|drission|cf[_-]?clearance|bypass|anti-?bot"
NEEDS = re.compile(r"api_?key|access_?token|client_?secret|client_?id|bearer|password|passwd|sessionid|cookies?\s*=|YOUR_|os\.environ|getenv|process\.env|login\(", re.I)
IMAGES = {"python": "python:3.12-slim", "node": "node:22-slim"}


def mandate():
    """The single agreement of the owner (MANDATE.md). Only a person gives it, in the settings of the repository."""
    return os.environ.get("BROW_MANDATE", "").strip().lower() in ("oui", "yes")


def able():
    return mandate() and bool(shutil.which("docker"))


async def sh(args, seconds, feed=None):
    p = await asyncio.create_subprocess_exec(*args, stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
    try:
        o, e = await asyncio.wait_for(p.communicate(feed), seconds)
        return p.returncode, o.decode("utf-8", "replace"), e.decode("utf-8", "replace")
    except BaseException as x:
        if p.returncode is None:
            p.kill()
            await p.wait()
        if isinstance(x, asyncio.TimeoutError):
            return -1, "", "time over"
        raise


async def box(lang, install, script, seconds=100):
    """One program in one container: zero secret, zero folder of the machine, memory, processes and time counted."""
    if not mandate():
        raise PermissionError("the owner has given no mandate: MANDATE.md")
    name = "trial-" + uuid.uuid4().hex[:10]
    ext = "py" if lang == "python" else "mjs"
    if lang == "python":
        put = f"python -m venv --system-site-packages v && . v/bin/activate && pip install -q --no-cache-dir --disable-pip-version-check {' '.join(map(quoted, install))} >&2 && pip list --format=freeze > l"
        go = "timeout 45 python s.py"
    else:
        put = f"npm init -y >/dev/null && npm install --silent --no-audit --no-fund --ignore-scripts {' '.join(map(quoted, install))} >&2 && ls node_modules > l"
        go = "timeout 45 node s.mjs"
    cmd = f"cat > s.{ext} && {put} && if grep -qiE '{DISGUISE}' l; then echo disguise >&2; exit 77; fi; {go}"
    args = ["docker", "run", "--rm", "-i", "--name", name, "--dns", "1.1.1.1", "--memory", "1g", "--cpus", "2", "--pids-limit", "256", "--cap-drop", "ALL", "--security-opt", "no-new-privileges", "--read-only",
            "--tmpfs", "/work:exec,size=500m,uid=1000,gid=1000", "--tmpfs", "/tmp:size=200m,uid=1000,gid=1000", "--user", "1000:1000", "-w", "/work", "-e", "HOME=/work", "-e", "PYTHONIOENCODING=utf-8", IMAGES[lang], "sh", "-c", cmd]
    try:
        return await sh(args, seconds, script.encode())
    finally:
        await sh(["docker", "rm", "-f", name], 15)


def quoted(x):
    return "'" + re.sub(r"[^\w@/.:=\[\]+~^-]", "", x) + "'"


# ---------- an example of a manual, turned towards the target ----------
DUMP = {"python": """
import json as _j
def _d(v, n=0):
    if n > 4: return str(v)[:300]
    if isinstance(v, (str, int, float, bool, type(None))): return v
    if isinstance(v, dict): return {str(k): _d(x, n + 1) for k, x in list(v.items())[:60]}
    if isinstance(v, (list, tuple, set)): return [_d(x, n + 1) for x in list(v)[:60]]
    return _d({k: x for k, x in vars(v).items() if not k.startswith('__')}, n + 1) if hasattr(v, '__dict__') and not callable(v) else str(v)[:300]
for _k, _v in list(globals().items()):
    if not _k.startswith('_') and type(_v).__name__ not in ('module', 'function', 'type', 'builtin_function_or_method', 'ABCMeta'):
        try: print(_k, '=', _j.dumps(_d(_v), ensure_ascii=False)[:60000])
        except Exception: pass
""", "node": ""}


def blocks(text, lang):
    tags = r"(?:python|py|python3)" if lang == "python" else r"(?:js|javascript|mjs|ts|typescript)"
    got = [b for b in re.findall(r"```\s*" + tags + r"[^\n]*\n(.*?)```", text, re.S | re.I) if re.search(r"^\s*(?:import|from|const|let|var)\b", b, re.M)]
    return [re.sub(r"^>>> ?|^\.\.\. ?", "", b, flags=re.M) for b in got if len(b) < 4000]


def turned(code, url, brand):
    """The example with the target in place of its own: an address of the site, or the first name given to a call."""
    ids, names = hunt.idents(url)
    key = (names + ids or [""])[0]
    new, n = re.subn(r"(?<=[\"'`])https?://[^\"'`\s]*" + re.escape(brand) + r"[^\"'`\s]*(?=[\"'`])", lambda m: url, code, flags=re.I)
    if n:
        return new
    if not key:
        return ""
    head = list(re.finditer(r"^\s*(?:import|from)\b.*$|require\([^)]*\)", code, re.M))
    at = head[-1].end() if head else 0
    body, n = re.subn(r"(\w\(\s*(?:\w+\s*[=:]\s*)?)([\"'`])(?!https?:)([^\"'`\n]{2,60})\2", lambda m: m[1] + json.dumps(key.replace("-", " ").replace("+", " ") if " " in m[3] else key), code[at:], count=1)
    return code[:at] + body if n else ""


def holds(out, script, url):
    """The output speaks of the target, beyond the echo of the order."""
    w = hunt.proof(url)
    low, own = out.lower(), script.lower()
    return len(out) > 250 and bool(w) and all(low.count(x) > own.count(x) for x in w) and not re.search(r"just a moment|verify you are human|access denied|are you a robot|enable javascript and cookies", low)


async def programs(b, url, limit=8, seconds=300, skip=()):
    """The repositories that treat the site, their examples turned towards the target, run one after the other."""
    t, brand, log = time.time(), hunt.brand(url), []
    repos = await hunt.forges(b, [brand, f"{brand} scraper", f"{brand} api", f"{brand} client", f"{brand} python", f"{brand} downloader"])
    low = brand.lower()
    repos = [r for r in repos if low in r["name"].lower() and not re.search(DISGUISE + r"|bot\b|like|follow|spam|upload", r["name"] + " " + r["about"], re.I)]
    repos = [r for r in repos if r["url"] not in skip]
    repos.sort(key=lambda r: -r["stars"])

    async def manual(r):
        try:
            x = await asyncio.wait_for(b.get(r["readme"], tries=1), 10)
            return x.text[:90000] if x.status_code == 200 else ""
        except Exception:
            return ""
    repos = repos[:30]
    texts = await asyncio.gather(*(manual(r) for r in repos))
    jobs = []
    for r, text in zip(repos, texts):
        if not text or re.search(DISGUISE, text, re.I):
            continue
        for lang, pat in (("python", r"pip3?\s+install\s+(?:-U\s+|--upgrade\s+)?([\w.\-\[\]]{3,60})"), ("node", r"(?:npm\s+(?:i|install|add)|yarn\s+add|pnpm\s+add)\s+(?:--?[\w-]+\s+)*((?:@[\w.-]+/)?[\w.-]{3,60})")):
            ex = [(e, turned(e, url, brand)) for e in blocks(text, lang)]
            ex = [c for e, c in ex if c and not NEEDS.search(c)]
            pk = next((p for p in re.findall(pat, text) if not p.startswith(("-", ".")) and low in p.lower()), "")
            if not pk and lang == "python" and "github.com/" in r["url"]:
                pk = f"https://github.com/{r['name']}/archive/HEAD.tar.gz"
            if pk and (ex or blocks(text, lang)):
                jobs.append((r, lang, pk, ex[:2], text))
                break
    gate = asyncio.Semaphore(3)
    win = []

    async def one(r, lang, pk, ex, text):
        async with gate:
            tries = list(ex)
            for i in range(3):
                left = seconds - (time.time() - t)
                if win or left < 25:
                    return
                if i >= len(tries):
                    if i > len(ex):
                        return
                    made = await written(b, url, lang, pk, text)
                    if not made or NEEDS.search(made) or re.search(DISGUISE, made, re.I) or made in tries:
                        return
                    tries.append(made)
                s = tries[i] + DUMP[lang]
                code, out, err = await box(lang, [pk], s, min(left, 110))
                ok = holds(out, tries[i], url)
                log.append({"program": r["url"], "stars": r["stars"], "state": "works" if ok else "disguise" if code == 77 else (err.strip().split("\n")[-1][:160] or "answers beside the target")})
                if code == 77 or "Could not find a version" in err:
                    return
                if ok:
                    win.append({"lang": lang, "install": [pk], "script": held(s, url), "source": r["url"], "out": out, "at": time.strftime("%Y-%m-%d")})
                    return
    await asyncio.gather(*(one(*j) for j in jobs[:limit]))
    return {"win": win[0] if win else None, "log": log, "met": len(repos), "fit": len(jobs)}


def held(script, url):
    for i, k in enumerate(sum(hunt.idents(url), [])):
        script = script.replace(json.dumps(k), "{key%d}" % i)
    return script.replace(url, "{url}")


def filled(script, url):
    keys = sum(hunt.idents(url), [])
    script = re.sub(r"\{key(\d)\}", lambda m: json.dumps(keys[int(m[1])].replace("+", " ")) if int(m[1]) < len(keys) else '""', script)
    return script.replace("{url}", url.replace('"', "%22").replace("'", "%27").replace("\\", "%5C").replace("\n", ""))


async def again(program, url):
    """A program that worked once, on another page of the same site."""
    s = filled(program["script"], url)
    _, out, _ = await box(program["lang"], program["install"], s, 110)
    return out if holds(out, s, url) else ""


async def written(b, url, lang, pk, text):
    """The open model reads the manual and writes the few lines that call the program."""
    i = text.lower().find("usage")
    part = "\n\n".join(blocks(text, lang))[:3500] or text[max(0, i):][:3500]
    try:
        r = await asyncio.wait_for(mind.ask(b.http, f"You write a short {lang} script. It uses only the package shown in the manual, without any key, login, cookie or proxy. It fetches the data about the target and prints them as JSON.",
                                            f"Package: {pk}\nTarget: {url}\n\nManual:\n{part}", {"type": "object", "additionalProperties": False, "required": ["script"], "properties": {"script": {"type": "string", "maxLength": 1500}}}, 500), 110)
        return (r or {}).get("script", "")
    except Exception:
        return ""


# ---------- the great collections: one program, hundreds of sites ----------
async def media(url, seconds=35):
    """yt-dlp and gallery-dl read the public data of some two thousand sites. Data only: zero file downloaded."""
    async def yt():
        c, o, e = await sh([sys.executable, "-m", "yt_dlp", "--ignore-config", "--user-agent", UA, "--ies", "default,-generic", "-J", "--flat-playlist", "--playlist-end", "200", "--no-warnings", url], seconds)
        if c == 0 and o.startswith("{"):
            j = json.loads(o)
            rows = [{k: x.get(k) for k in ("title", "url", "duration", "view_count", "upload_date") if x.get(k) is not None} for x in j.get("entries") or []]
            facts = [f"{k}: {j[k]}" for k in ("title", "uploader", "channel", "artist", "album", "track", "upload_date", "duration_string", "view_count", "like_count", "channel_follower_count", "description", "tags") if j.get(k)]
            if rows or len(facts) > 2:
                return {"way": "open program, yt-dlp", "title": j.get("title") or "", "text": "\n\n".join(facts) + "\n\n" + "\n".join(f"- [{r.get('title', '')}]({r.get('url', '')})" for r in rows), "records": rows}

    async def gal():
        c, o, e = await sh([sys.executable, "-m", "gallery_dl", "--config-ignore", "-o", f"user-agent={UA}", "-j", "--range", "1-40", url], seconds)
        try:
            j = json.loads(o)
        except ValueError:
            return None
        metas = [x[-1] for x in j if isinstance(x, list) and isinstance(x[-1], dict) and "error" not in x[-1]]
        if metas:
            return {"way": "open program, gallery-dl", "title": "", "text": "\n".join(json.dumps(m, ensure_ascii=False, default=str)[:3000] for m in metas), "records": []}
    got = [x for x in await asyncio.gather(yt(), gal(), return_exceptions=True) if isinstance(x, dict)]
    got = [x for x in got if all(w in (x["title"] + x["text"]).lower() for w in hunt.proof(url))] or []
    return max(got, key=lambda x: len(x["text"]), default=None)


HUB = {"up": None}


async def hub(b, url, seconds=150):
    """RSSHub, an open server of feeds: its community writes one route per site. It runs here, without key."""
    if not mandate():
        return None
    if HUB["up"] is None:
        c, o, e = await sh(["docker", "run", "-d", "--rm", "--name", "hub", "--dns", "1.1.1.1", "--memory", "1500m", "--cap-drop", "ALL", "--security-opt", "no-new-privileges", "-p", "127.0.0.1:1200:1200", "-e", f"UA={UA}", "-e", "NO_RANDOM_UA=true", "-e", "CACHE_TYPE=memory", "diygod/rsshub:latest"], seconds)
        HUB["up"] = c == 0
        for _ in range(40 if c == 0 else 0):
            c, o, e = await sh(["curl", "-fsS", "-m", "20", "http://127.0.0.1:1200/api/radar/rules"], 25)
            if c == 0:
                HUB["rules"] = json.loads(o)
                break
            await asyncio.sleep(1.5)
    rules = HUB.get("rules") or {}
    u = urlsplit(url)
    log = []
    for dom, subs in rules.items():
        if not (u.hostname == dom or (u.hostname or "").endswith("." + dom)) or not isinstance(subs, dict):
            continue
        for rows in subs.values():
            for r in rows if isinstance(rows, list) else []:
                for s in r.get("source") or []:
                    pat = re.sub(r"\\?:(\w+)(?:\\?\{[^}]*\})?(\\?\?)?", r"(?P<\1>[^/]+)", re.escape(s.split("?")[0]).replace(r"\*", ".*"))
                    try:
                        m = re.fullmatch(pat.rstrip("/") + "/?", u.path)
                    except re.error:
                        continue
                    tgt = r.get("target")
                    if not m or not isinstance(tgt, str):
                        continue
                    way = re.sub(r":(\w+)(\{[^}]*\})?\??", lambda k: quote(m.groupdict().get(k[1]) or "", safe=""), tgt).rstrip("/")
                    if way not in [x[0] for x in log] and len(log) < 5:
                        c, o, e = await sh(["curl", "-fsS", "-m", "40", "http://127.0.0.1:1200" + way + "?limit=50"], 45)
                        log.append((way, c))
                        if c == 0 and "<item>" in o:
                            return {"way": "open program, RSSHub " + way, "xml": o}
    HUB.setdefault("log", []).extend(log)
    return None
