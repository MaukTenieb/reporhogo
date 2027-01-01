"""BrowRhogo as a tool of an assistant: an MCP server over standard input and output."""
import asyncio
import json
import sys
import tempfile
from pathlib import Path

import brow

ORDER = {"type": "object", "properties": {"orders": {"type": "string", "description": "one order per line"}}, "required": ["orders"]}
ONE = lambda name, about: {"type": "object", "properties": {name: {"type": "string", "description": about}}, "required": [name]}
TOOLS = {
    "do": ("Takes a whole job in plain words (a list, a study, an audit, a file, a fact, a way to do something), chooses its means, changes them when one fails, and says what is missing.", ONE("job", "the job, one sentence"), lambda a: f"do {a['job']}"),
    "read": ("Reads a web page and gives its text. A page shut to robots comes as a public copy, a record or its subject elsewhere; the answer names which.", ONE("url", "address"), lambda a: f"read {a['url']}"),
    "search": ("Asks about twenty engines and bases at once.", ONE("query", "words to search"), lambda a: f"search {a['query']}"),
    "study": ("Reads up to sixty pages on a subject and sorts their passages by question.", {"type": "object", "properties": {"subject": {"type": "string"}, "questions": {"type": "array", "items": {"type": "string"}}}, "required": ["subject"]},
              lambda a: f"study {a['subject']} | {', '.join(q.replace(',', ' ') for q in a.get('questions', []))}"),
    "presence": ("Where a name appears: ranks per engine, records, accounts, third parties.", {"type": "object", "properties": {"name": {"type": "string"}, "own_sites": {"type": "array", "items": {"type": "string"}}}, "required": ["name"]},
                 lambda a: f"presence {a['name']} | {', '.join(a.get('own_sites', []))}"),
    "seo": ("Audits a site for search and answer engines, page by page.", ONE("url", "address of the site"), lambda a: f"seo {a['url']}"),
    "orders": ("Any other orders of BrowRhogo: crawl, records, table, pick, js, pdf, assets, shot, open, goal, watch, osint. See the README.", ORDER, None),
}


async def call(name, args, memory, mine):
    make = TOOLS[name][2]
    line = args["orders"] if make is None else " ".join(make(args).split())      # one argument, one line: one order
    with tempfile.TemporaryDirectory() as out:
        res, _ = await brow.run(line, out, memory, mine=mine)
        text = (Path(out) / "results.md").read_text("utf-8")
        if len(res) == 1 and res[0].get("text"):
            r = res[0]
            text = "\n".join(x for x in (r.get("title"), r["url"], r.get("kind"), r.get("way"), "", r["text"]) if x is not None)
    return text[:100000], all(r["ok"] for r in res)


async def main(memory=None, mine=None, source=None, sink=None):
    wire, loop = sink or sys.stdout, asyncio.get_running_loop()
    if not sink:
        sys.stdout = sys.stderr         # the wire carries the protocol alone
    say = lambda i, **x: (wire.write(json.dumps({"jsonrpc": "2.0", "id": i, **x}, ensure_ascii=False) + "\n"), wire.flush())
    jobs = set()

    async def work(i, p):
        try:
            text, ok = await call(p["name"], p.get("arguments") or {}, memory, mine)
        except Exception as e:
            text, ok = f"{type(e).__name__}: {e}", False
        say(i, result={"content": [{"type": "text", "text": text}], "isError": not ok})
    while True:
        line = await loop.run_in_executor(None, (source or sys.stdin).readline)
        if not line:
            break
        try:
            m = json.loads(line)
        except ValueError:
            continue
        i, what = m.get("id"), m.get("method")
        if what == "initialize":
            say(i, result={"protocolVersion": (m.get("params") or {}).get("protocolVersion", "2025-06-18"), "capabilities": {"tools": {}}, "serverInfo": {"name": "browrhogo", "version": "2.0"}})
        elif what == "tools/list":
            say(i, result={"tools": [{"name": k, "description": v[0], "inputSchema": v[1]} for k, v in TOOLS.items()]})
        elif what == "tools/call":
            t = asyncio.ensure_future(work(i, m["params"]))
            jobs.add(t)
            t.add_done_callback(jobs.discard)
        elif what == "ping":
            say(i, result={})
        elif i is not None:
            say(i, error={"code": -32601, "message": f"unknown method {what}"})
    await asyncio.gather(*jobs)
