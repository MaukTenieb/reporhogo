"""The data a page carries for its own script: read without a browser, they give the text that Chrome would draw."""
import json
import re
from html import unescape

NAMES = re.compile(r"(?:window\.|var |let |const |self\.)?\[?[\"']?\b(ytInitialPlayerResponse|ytInitialData|__APOLLO_STATE__|__INITIAL_STATE__|__PRELOADED_STATE__|__INITIAL_DATA__|__DATA__|SIGI_STATE)\b[\"']?\]?\s*=\s*(?=[{\[])")
TAGS = re.compile(r"<script[^>]*(?:id=[\"']?(?:__NEXT_DATA__|__NUXT_DATA__|__UNIVERSAL_DATA_FOR_REHYDRATION__)|type=[\"']?application/json)[^>]*>(.*?)</script>", re.S | re.I)
SKIP = re.compile(r"i18n|translation|messages$|locale|config|feature|flags|experiment|^env$|tracking|token|css|class(?:name)?$|style|^url$|uri$|href|^id$|[a-z]Id$|hash|query$|icon|browse|endpoint|visitor|consent|cookie|csrf|nonce|analytics|^ad[sA-Z]|player(?:Ads|Config)|streamingData|serializedShare|accessibility|buildId|scripts?$|privacy|topbar|hotkey|footer|typename", re.I)
WORDY = re.compile(r"title|name|text|label|desc|content|body|caption|summary|artist|author|headline|lyrics|transcript|count|date|publi|price|year|duration", re.I)


def walk(o, key="", depth=0):
    if depth > 40:
        return
    if isinstance(o, dict):
        for k, v in o.items():
            if not SKIP.search(str(k)):
                yield from walk(v, str(k), depth + 1)
    elif isinstance(o, list):
        for v in o:
            yield from walk(v, key, depth + 1)
    elif isinstance(o, str):
        s = re.sub(r"[ \t]+", " ", unescape(re.sub(r"<[^>]{1,300}>", " ", o))).strip()
        if len(s) > 1 and not re.match(r"(https?:)?//|data:|/[\w/]|#[0-9a-f]{3,8}$|[\w+/=-]{24,}$|[a-z]+(?:[A-Z_-][a-z0-9]+)+$|[A-Z]+(?:_[A-Z]+)+$", s) and (" " in s or WORDY.search(key)) and re.search(r"\w", s):
            yield s
    elif isinstance(o, (int, float)) and not isinstance(o, bool) and WORDY.search(key):
        yield f"{key}: {o}"


def read(html, title=""):
    """The readable strings of the data, in their order. Empty when they do not speak of the title of the page."""
    found, deco = [], json.JSONDecoder()
    for m in NAMES.finditer(html):
        try:
            found.append(deco.raw_decode(html, m.end())[0])
        except ValueError:
            pass
    for raw in TAGS.findall(html):
        try:
            d = json.loads(raw)
            found.append(d.get("props", {}).get("pageProps", d) if isinstance(d, dict) and isinstance(d.get("props"), dict) else d)
        except ValueError:
            pass
    lines = list(dict.fromkeys(s for d in found for s in walk(d)))
    text = "\n".join(lines)[:300000]
    need = [w for w in re.findall(r"[^\W\d_]{4,}", title.lower())][:6]
    low = text.lower()
    if len(re.findall(r"[^\W\d_]{3,}", text)) < 40 or need and sum(w in low for w in need) < .5 * len(need):
        return ""
    return text
