"""The great collections of readers, each run in a container thrown away after use: zero secret, zero folder of the machine,
memory, processes and time limited, versions fixed. yt-dlp (Unlicense), gallery-dl (GPL-2.0), under the name of BrowRhogo."""
import asyncio
import json
import re
import shutil
import uuid

VERSIONS = "yt-dlp==2026.12.12 gallery-dl==1.32.23"
IMAGE = "browrhogo-kits:" + re.sub(r"[^\d.]+", "_", VERSIONS).strip("_")
FILE = f"FROM python:3.13-alpine\nRUN pip install --no-cache-dir --no-deps {VERSIONS} requests==2.32.5 urllib3==2.5.0 idna==3.10 certifi==2025.8.3 charset-normalizer==3.4.3\nUSER 65534:65534\n"
VIDEO = re.compile(r"//(?:[\w-]+\.)*(vimeo\.com|dailymotion\.com|twitch\.tv|soundcloud\.com|tiktok\.com|ted\.com/talks|arte\.tv|mixcloud\.com|bandcamp\.com/(?:track|album)|youtube\.com/(?:watch|shorts)|youtu\.be|rumble\.com|odysee\.com|bbc\.co\.uk/(?:iplayer|sounds)|radiofrance\.fr|archive\.org/details)", re.I)
IMAGES = re.compile(r"//(?:[\w-]+\.)*(flickr\.com|deviantart\.com|artstation\.com|tumblr\.com|imgur\.com|wallhaven\.cc|newgrounds\.com|behance\.net|500px\.com)", re.I)
lock, ready = asyncio.Lock(), {}


async def run(*args, seconds=60, stdin=None):
    p = await asyncio.create_subprocess_exec(*args, stdin=asyncio.subprocess.PIPE if stdin else asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
    try:
        out, err = await asyncio.wait_for(p.communicate(stdin), seconds)
        return p.returncode, out.decode("utf-8", "replace"), err.decode("utf-8", "replace")
    except asyncio.TimeoutError:
        p.kill()
        await p.wait()
        return -1, "", "time is over"


async def image():
    async with lock:
        if "ok" not in ready:
            ready["ok"] = bool(shutil.which("docker")) and ((await run("docker", "image", "inspect", IMAGE, seconds=15))[0] == 0 or (await run("docker", "build", "-q", "--network", "host", "-t", IMAGE, "-", seconds=120, stdin=FILE.encode()))[0] == 0)
    return ready["ok"]


async def box(*command, seconds=45):
    """One command in its box. The name lets the box be stopped when its time is over."""
    if not await image():
        return -1, "", "zero container engine here"
    name = "brow-" + uuid.uuid4().hex[:12]
    got = await run("docker", "run", "--rm", "--name", name, "--dns", "1.1.1.1", "--read-only", "--tmpfs", "/tmp:size=96m", "-e", "HOME=/tmp", "--cap-drop", "ALL", "--security-opt", "no-new-privileges", "--memory", "384m", "--memory-swap", "384m",
                    "--cpus", "1", "--pids-limit", "96", IMAGE, *command, seconds=seconds)
    if got[0] == -1:
        await run("docker", "rm", "-f", name, seconds=15)
    return got


def spoken(vtt):
    """Subtitles -> text, each line once."""
    out = []
    for l in vtt.splitlines():
        l = re.sub(r"<[^>]+>", "", l).strip()
        if l and "-->" not in l and not re.fullmatch(r"\d+|WEBVTT.*|(?:Kind|Language|NOTE|STYLE)\b.*", l) and (not out or out[-1] != l):
            out.append(l)
    return "\n".join(out)


async def media(b, url, agent):
    """What yt-dlp or gallery-dl knows of the page: title, author, date, description, and the subtitles in full."""
    if VIDEO.search(url):
        code, out, err = await box("yt-dlp", "-J", "--flat-playlist", "--playlist-items", "1:60", "--no-warnings", "--user-agent", agent, "--socket-timeout", "12", "--", url)
        try:
            d = json.loads(out)
        except ValueError:
            d = None
        if not isinstance(d, dict):
            return None, err.strip()[-200:]
        keep = ("title", "uploader", "channel", "artist", "album", "upload_date", "release_date", "duration", "view_count", "like_count", "comment_count", "tags", "categories", "description")
        text = "\n".join(f"{k}: {', '.join(map(str, d[k])) if isinstance(d[k], list) else d[k]}" for k in keep if d.get(k))
        text += "".join(f"\n- {e.get('title')} {e.get('url') or ''}" for e in d.get("entries") or [] if e and e.get("title"))
        for bag in (d.get("subtitles") or {}, d.get("automatic_captions") or {}):
            lang = next((l for p in ("fr", "en", "") for l in bag if l.startswith(p) and l != "live_chat"), None)
            sub = next((s for s in bag.get(lang, []) if s.get("ext") == "vtt"), None) or next((s for s in bag.get(lang, []) if s.get("ext") in ("srt", "ttml")), None) if lang else None
            if sub:
                r = await b.get(sub["url"])
                if r.status_code == 200 and len(spoken(r.text)) > 100:
                    text += f"\n\nWords spoken, {lang}:\n{spoken(r.text)}"
                    break
        return ({"title": d.get("title") or "", "text": text, "way": "yt-dlp 2026.12.12, in a closed box", "kind": "page"} if len(text) > 80 else None), ""
    if IMAGES.search(url):
        code, out, err = await box("gallery-dl", "-j", "--no-download", "--range", "1-40", "-o", "user-agent=" + agent, "--", url)
        try:
            rows = [x[-1] for x in json.loads(out) if isinstance(x[-1], dict)]
        except (ValueError, IndexError, TypeError):
            return None, err.strip()[-200:]
        rows = [{k: str(v)[:400] for k, v in r.items() if k in ("title", "description", "date", "author", "user", "username", "tags", "content", "views", "url") and v} for r in rows]
        text = "\n".join("- " + " · ".join(f"{k}: {v}" for k, v in r.items()) for r in rows if r)
        return ({"title": rows[0].get("title", ""), "text": text, "records": rows, "way": "gallery-dl 1.32.23, in a closed box", "kind": "page"} if len(text) > 80 else None), ""
    return None, ""
