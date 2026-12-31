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
MIND = []


class M(http.server.BaseHTTPRequestHandler):
    """Stands for the model: finds the City field, fills it, answers with the greeting."""
    def do_POST(self):
        q = json.loads(self.rfile.read(int(self.headers["content-length"])))["messages"][1]["content"]
        MIND.append(q)
        if "PAGE TEXT" not in q:
            q = "Hello Korhogo"
        n = lambda w: int(__import__("re").search(r'^(\d+) \w+ "%s' % w, q, 8).group(1))
        a = {"action": "answer", "n": 0, "value": "Hello Korhogo"} if "Hello Korhogo" in q else \
            {"action": "click", "n": n("Go"), "value": ""} if "= Korhogo" in q else {"action": "fill", "n": n("City"), "value": "Korhogo"}
        body = json.dumps({"choices": [{"message": {"content": json.dumps({"why": "x", "subject": "Korhogo", **a})}}]}).encode()
        self.send_response(200)
        self.send_header("content-length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


GATE = """<html><title>Just a moment...</title><body>Verify you are human<div class='cf-turnstile'></div>
<script>setTimeout(()=>{document.title='Inside';document.body.innerHTML='<article><p>'+'behind the door the page speaks. '.repeat(40)+'</p></article>'},2500)</script></body></html>"""
state = {"watch": "one line of text about lizards. " * 30}


class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        p = self.path
        body, code = {"/art": (ART, 200), "/list": (LIST, 200), "/js": (JS, 200), "/check": (CHECK, 403), "/gate": (GATE, 403), "/app": (APP, 200),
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
        m = http.server.ThreadingHTTPServer(("127.0.0.1", 0), M)
        threading.Thread(target=m.serve_forever, daemon=True).start()
        brow.mind.MODEL = f"http://127.0.0.1:{m.server_port}"

    def go(self, text):
        return asyncio.run(brow.run(text.replace("@", self.u), self.d, self.d + "/mem", 2))[0]

    def test_read(self):
        a, j, c = self.go("@/art @/js @/check")
        self.assertTrue(a["ok"] and a["way"] == "http" and "lizard" in a["text"] and "menu" not in a["text"])
        self.assertTrue(j["ok"] and j["way"] == "chrome" and "drawn by script" in j["text"])
        self.assertEqual((c["ok"], c["closed"], c["way"]), (False, "human check", ""))

    def test_mine_waits_for_the_person(self):
        """The script of /gate stands for the person who passes the check."""
        os.environ.update(BROW_HEADLESS="1", BROW_WAIT="8")
        text = f"{self.u}/gate\nopen {self.u}/gate\nexpect behind the door\ntext\n\n{self.u}/check"
        d = tempfile.mkdtemp()
        r = asyncio.run(brow.run(text, d, d + "/mem", 2, mine=self.d + "/profile"))[0]
        self.assertTrue(r[0]["ok"] and "behind the door" in r[0]["text"], r[0])
        self.assertTrue(r[1]["ok"] and "behind the door" in r[1]["texts"][0], r[1])
        self.assertEqual((r[2]["ok"], r[2]["closed"]), (False, "human check"))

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

    def test_goal_learns_then_replays(self):
        a = self.go("goal @/app | greet the city Korhogo")[0]
        self.assertTrue(a["ok"] and a["way"] == "open model", a)
        n = len(MIND)
        b = self.go("goal @/app | greet the city Korhogo")[0]
        self.assertEqual((b["ok"], b["answer"], b["way"], len(MIND)), (True, "Hello Korhogo", "learned path, zero model", n), b)

    def test_osint_two_sites(self):
        """Two sites with the same quote establish the fact; an invented quote falls."""
        pages = {"https://a.org/1": "WordSound opened in 1994 in Brooklyn.", "https://b.org/2": "The label WordSound, born 1994.", "https://c.org/3": "WordSound sells cheese."}

        class B:
            root, http = __import__("pathlib").Path(tempfile.mkdtemp()), None
            async def search(self, q, f):
                return {"results": [{"url": u, "title": "WordSound", "text": ""} for u in pages], "engines": {}}
            async def read(self, u, hunt=True):
                return {"ok": True, "way": "http", "title": "", "text": pages[u], "links": []}

        async def ask(http, system, user, schema, tokens=0):
            if "queries" in schema["properties"]:
                return {"subject": "WordSound", "queries": ["a", "b", "c"]}
            out = [{"page": i, "quote": q, "answer": "1994"} for i in range(3) for q in ("WordSound opened in 1994", "The label WordSound, born 1994", "invented 1994") if q in user.split(f"[PAGE {i}]")[1].split("[PAGE")[0] or q[0] == "i"]
            return {"found": out}
        old, brow.mind.ask = brow.mind.ask, ask
        try:
            r = asyncio.run(brow.mind.osint(B(), "When did WordSound open?"))
        finally:
            brow.mind.ask = old
        self.assertEqual((r["ok"], r["answer"], r["state"], len(r["proof"])), (True, "1994", "established", 2), r)

    def test_variants(self):
        h = brow.chase
        ids, names = h.idents("https://www.ouvrages.gouv.fr/codes/texte_lc/ITEMTEXT000006072050/")
        self.assertEqual((h.brand("https://www.ouvrages.gouv.fr/x"), ids), ("ouvrages", ["ITEMTEXT000006072050"]))
        self.assertIn("https://x.org/data/ITEMTEXT000006072050.json", h.variants("https://x.org/data/ITEMTEXT000006070721.json", ids, names))
        ids, names = h.idents("https://www.reddit.com/r/illbient/")
        self.assertIn("https://a.org/api?subreddit=illbient&limit=5", h.variants("https://a.org/api?subreddit=videos&limit=5", ids, names))
        self.assertIn("https://a.org/feed/illbient", h.variants("https://a.org/feed/{subreddit}", ids, names))
        self.assertTrue(h.OUT.search("https://r.jina.ai/https://x.org"))
        self.assertTrue(h.ACTS.search("https://api.telegram.org/botx/sendMessage") and h.ACTS.search("https://a.org/api/delete/3") and not h.ACTS.search("https://a.org/api/posts/search?subreddit=x"))
        self.assertEqual(h.proof("https://www.discogs.com/artist/9104440-Mauk-Tenieb"), ["mauk", "tenieb"])

    def test_topic(self):
        for q, a in (("In what year was the record label WordSound founded, and by whom?", "WordSound"), ("the birth date of the author Jane Austen", "Jane Austen"),
                     ("the price of the book Sharp Objects in the Mystery category", "Sharp Objects"), ("the latest version number of the package trafilatura", "trafilatura"),
                     ("Qui a fondé l'éditeur Allia ?", "Allia"), ("What is the closing date of the club The Cooler in Manhattan?", "The Cooler"), ("How tall is the Eiffel Tower in Paris?", "Eiffel Tower"), ("Quel studio a travaillé sur l'album Crooklyn Dub Consortium Vol. 1 ?", "Crooklyn Dub Consortium Vol 1")):
            self.assertEqual(brow.mind.topic(q), a)

    def test_twin(self):
        self.assertTrue(brow.mind.twin("Certified Dope Vol 1", "certified-dope-vol-2"))
        self.assertFalse(brow.mind.twin("Certified Dope Vol 1", "Certified Dope Vol. 1"))
        self.assertFalse(brow.mind.twin("WordSound", "vol 2"))

    def test_look(self):
        self.assertIn("City", [r["name"] for r in self.go("look @/app")[0]["records"]])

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
