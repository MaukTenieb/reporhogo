"""Reads the addresses of pages.tsv with the Obscura binary: one process per page, as its manual shows."""
import asyncio, json, os, sys, time
BIN, LIST, OUT, N = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])

async def main():
    gate, rows = asyncio.Semaphore(N), []

    async def one(u):
        async with gate:
            t = time.time()
            p = await asyncio.create_subprocess_exec(BIN, "fetch", u, "--dump", "markdown", "--timeout", "30", "--quiet", stdout=-1, stderr=-1)
            try:
                o, e = await asyncio.wait_for(p.communicate(), 50)
            except asyncio.TimeoutError:
                p.kill()
                o, e = b"", b"timeout"
            rows.append({"url": u, "seconds": round(time.time() - t, 2), "text": o.decode("utf-8", "replace"), "error": e.decode("utf-8", "replace")[-200:]})
    t = time.time()
    await asyncio.gather(*(one(l.strip().split("\t")[0]) for l in open(LIST) if l.strip()))
    json.dump({"seconds": round(time.time() - t, 2), "rows": rows}, open(OUT, "w"))
asyncio.run(main())
