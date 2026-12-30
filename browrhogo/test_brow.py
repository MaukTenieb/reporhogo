"""Offline tests: a local site, a real Chrome. python3 -m unittest test_brow"""
import asyncio, http.server, json, os, tempfile, threading, unittest
os.environ["BROW_LOCAL"] = "1"
import brow

ART = "<html><head><title>Art</title></head><body><nav>menu</nav><article><h1>Art</h1>" + "<p>The lizard crosses the road at noon and the town sleeps under the dust.</p>" * 12 + "</article></body></html>"
LIST = "<html><title>List</title><body><ul>" + "".join(f"<li class=i><h3><a href='/p/{n}'>Lamp {n}</a></h3> <b>{n},50 €</b> brass lamp from the depot</li>" for n in range(9)) + "</ul></body></html>"
JS = "<html><title>JS</title><body><div id=a></div><script>setTimeout(()=>{a.innerHTML='<p>'+'drawn by script '.repeat(60)+'</p>'},200)</script></body></html>"
CHECK = "<html><title>Just a moment...</title><body>Verify you are human<div class='cf-turnstile'></div></body></html>"
APP = """<html><title>App</title><body><label>City <input id=c></label><label>Secret <input type=password></label>
<label>Size <select><option>small</option><option>large</option></select></label><button onclick="o.textContent='Hello '+c.value">Go</button><p id=o></p>
<button id=m onclick="n=(window.n||0)+1;l.innerHTML+='<li><a href=/r/'+n+'>Row number '+n+' of the list</a></li>';if(n>=5)m.remove()">Load more</button><ol id=l></ol>
<script>var o=document.getElementById('o'),l=document.getElementById('l'),m=document.getElementById('m'),c=document.getElementById('c')</script></body></html>"""
state = {"watch": "one line of text about lizards. " * 30}


class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        p = self.path
        body, code = {"/art": (ART, 200), "/list": (LIST, 200), "/js": (JS, 200), "/check": (CHECK, 403), "/app": (APP, 200),
                      "/robots.txt": ("User-agent: *\nDisallow: /secret", 200),
                      "/watch": (f"<html><body><article><p>{state['watch']}</p></article></body></html>", 200),
                      "/site": ("<html><body><a href=/art>a</a><a href=/list>b</a><a href=/secret>c</a>" + "<p>home page text</p>" * 40 + "</body></html>", 200)}.get(p, ("gone", 404))
        self.send_response(code)
        self.send_header("content-type", "text/plain" if p.endswith(".txt") else "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(body.encode())

    def log_message(self, *a):
        pass


class T(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=cls.s.serve_forever, daemon=True).start()
        cls.u = f"http://127.0.0.1:{cls.s.server_port}"
        cls.d = tempfile.mkdtemp()

    def go(self, text):
        return asyncio.run(brow.run(text.replace("@", self.u), self.d, self.d + "/mem", 2))[0]

    def test_read(self):
        a, j, c = self.go("@/art @/js @/check")
        self.assertTrue(a["ok"] and a["way"] == "http" and "lizard" in a["text"] and "menu" not in a["text"])
        self.assertTrue(j["ok"] and j["way"] == "chrome" and "drawn by script" in j["text"])
        self.assertEqual((c["ok"], c["closed"], c["way"]), (False, "human check", ""))

    def test_records(self):
        r = self.go("records @/list")[0]["records"]
        self.assertEqual((len(r), r[2]["title"], r[2]["price"], r[2]["url"]), (9, "Lamp 2", "2,50 €", self.u + "/p/2"))

    def test_crawl_robots(self):
        r = self.go("crawl @/site 10")[0]
        urls = [p["url"] for p in r["pages"]]
        self.assertIn(self.u + "/art", urls)
        self.assertNotIn(self.u + "/secret", urls)

    def test_watch(self):
        self.assertEqual(self.go("watch @/watch")[0]["change"], "first reading")
        self.assertEqual(self.go("watch @/watch")[0]["change"], "same text")
        state["watch"] = "another text about dust. " * 30
        self.assertIn("differ", self.go("watch @/watch")[0]["change"])

    def test_recipe(self):
        a, b = self.go("open @/app\nfill City = Korhogo\nselect Size = large\nclick Go\nexpect Hello Korhogo\nmore Load more x9\nrecords\nshot\n\nopen @/app\nfill Secret = abc")
        self.assertTrue(a["ok"], a)
        self.assertEqual(len(a["records"]), 5)
        self.assertEqual((b["ok"], b["closed"]), (False, "secret field"))

    def test_parse(self):
        j = brow.parse("two words\nsearch[code] x y\ncrawl https://a.b 5 blog\nopen https://a.b\nclick X\n\nhttps://c.d https://e.f")
        self.assertEqual([x[0] for x in j], ["search", "search", "crawl", "open", "read", "read"])
        self.assertEqual((j[1][2], j[2][2], j[3][2]), (["code"], [5, "blog"], ["click X"]))

    def test_private(self):
        os.environ.pop("BROW_LOCAL")
        try:
            self.assertFalse(any(map(brow.public_host, ("http://127.0.0.1/", "http://169.254.169.254/", "file:///etc/passwd"))))
            self.assertTrue(brow.public_host("https://example.org/"))
        finally:
            os.environ["BROW_LOCAL"] = "1"


if __name__ == "__main__":
    unittest.main()
